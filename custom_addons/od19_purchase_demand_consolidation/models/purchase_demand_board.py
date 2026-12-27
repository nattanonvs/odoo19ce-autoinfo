# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import _, api, fields, models
from odoo.exceptions import UserError

# เกณฑ์มูลค่ารวมขั้นต่ำของผู้ขายหนึ่งรายที่ถือว่ามี "อำนาจต่อรอง"
LEVERAGE_THRESHOLD = 50000.0


class Od19PurchaseDemandBoard(models.TransientModel):
    _name = "od19.purchase.demand.board"
    _description = "OD19 Purchase Demand Consolidation Board"

    asof_date = fields.Date(
        string="ณ วันที่",
        default=fields.Date.context_today,
        required=True,
    )
    department_id = fields.Many2one(
        comodel_name="hr.department",
        string="แผนก",
    )
    line_ids = fields.One2many(
        comodel_name="od19.purchase.demand.board.line",
        inverse_name="board_id",
        string="รายการความต้องการซื้อ",
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="สกุลเงิน",
        default=lambda self: self.env.company.currency_id,
    )
    vendor_count = fields.Integer(
        string="จำนวนผู้ขาย",
        compute="_compute_vendor_count",
    )
    total_amount = fields.Monetary(
        string="มูลค่ารวม",
        compute="_compute_total_amount",
        currency_field="currency_id",
    )

    # ฟิลด์กรอกส่วนลดเร็ว (ใช้กับ action_apply_vendor_discount)
    new_vendor_id = fields.Many2one(
        comodel_name="res.partner",
        string="ผู้ขาย",
        domain=[("supplier_rank", ">", 0)],
        context={"res_partner_search_mode": "supplier"},
    )
    new_discount_type = fields.Selection(
        selection=[
            ("percent", "เปอร์เซ็นต์"),
            ("fixed", "จำนวนเงิน"),
        ],
        string="ประเภทส่วนลด",
        default="percent",
    )
    new_discount_value = fields.Float(
        string="มูลค่าส่วนลด",
        default=0.0,
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("line_ids.selected", "line_ids.vendor_id")
    def _compute_vendor_count(self):
        for board in self:
            vendors = board.line_ids.filtered("selected").mapped("vendor_id")
            board.vendor_count = len(vendors)

    @api.depends("line_ids.selected", "line_ids.price_subtotal")
    def _compute_total_amount(self):
        for board in self:
            board.total_amount = sum(
                board.line_ids.filtered("selected").mapped("price_subtotal")
            )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @api.model
    def _get_pr_line_domain(self):
        """Domain ของใบขอซื้อที่พร้อมรวมความต้องการซื้อ.

        พิจารณาเฉพาะใบขอซื้อที่อนุมัติแล้ว/กำลังดำเนินการ และยังมียอดค้างรับ.
        ถ้ามีการระบุแผนก (จาก context หรือจาก record) จะกรองตามแผนกนั้นด้วย.
        """
        domain = [
            ("request_id.state", "in", ["approved", "in_progress"]),
            ("pending_qty_to_receive", ">", 0),
        ]
        department = False
        if self and "department_id" in self._fields:
            department = self.department_id
        if not department:
            department_id = self.env.context.get("default_department_id")
            if department_id:
                department = self.env["hr.department"].browse(department_id)
        if department:
            domain.append(("request_id.department_id", "=", department.id))
        return domain

    @api.model
    def _build_line_vals(self, pr_line):
        """สร้างค่าบรรทัดบอร์ดจากใบขอซื้อ 1 บรรทัด."""
        # หา sellerinfo ไว้ทั้งเป็น fallback ผู้ขายและราคา
        sellerinfo = self.env["product.supplierinfo"].search(
            [
                "|",
                ("product_id", "=", pr_line.product_id.id),
                ("product_tmpl_id", "=", pr_line.product_id.product_tmpl_id.id),
            ],
            order="sequence,min_qty desc,price",
            limit=1,
        )

        vendor = pr_line.supplier_id
        if not vendor and sellerinfo:
            vendor = sellerinfo.partner_id

        # ราคา: ใช้ราคาที่เจรจาไว้ในใบขอซื้อก่อน ถ้าไม่มีจึงใช้ราคาจาก sellerinfo
        price_unit = 0.0
        if "od19_price_unit" in pr_line._fields and pr_line.od19_price_unit:
            price_unit = pr_line.od19_price_unit
        if not price_unit and sellerinfo:
            price_unit = sellerinfo.price

        vals = {
            "pr_line_id": pr_line.id,
            "vendor_id": vendor.id if vendor else False,
            "quantity": pr_line.pending_qty_to_receive,
            "price_unit": price_unit,
            "discount": 0.0,
            "selected": True,
        }
        if "od19_discount" in pr_line._fields and pr_line.od19_discount:
            vals["discount"] = pr_line.od19_discount
        if "od19_taxes_id" in pr_line._fields and pr_line.od19_taxes_id:
            vals["taxes_id"] = [(6, 0, pr_line.od19_taxes_id.ids)]
        return vals

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if not res.get("asof_date"):
            res["asof_date"] = fields.Date.context_today(self)
        if "line_ids" in fields_list:
            pr_lines = self.env["purchase.request.line"].search(
                self._get_pr_line_domain()
            )
            res["line_ids"] = [
                (0, 0, self._build_line_vals(pr_line)) for pr_line in pr_lines
            ]
        return res

    def _open_board_action(self):
        """Action สำหรับ reload หน้าจอบอร์ด (ให้ KPI/บรรทัดอัปเดต)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("รวมความต้องการซื้อ"),
            "res_model": "od19.purchase.demand.board",
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_refresh(self):
        """สร้างบรรทัดใหม่ตามแผนกที่เลือกในบอร์ด."""
        self.ensure_one()
        self.line_ids.unlink()
        pr_lines = self.env["purchase.request.line"].search(self._get_pr_line_domain())
        self.line_ids = [
            (0, 0, self._build_line_vals(pr_line)) for pr_line in pr_lines
        ]
        return self._open_board_action()

    def _apply_discount_to_lines(self, lines, discount_type, discount_value):
        """กระจายส่วนลดลงบรรทัด (ลอจิกเดียวกับ purchase_trade_discount)."""
        if not lines:
            return
        if discount_type == "percent":
            if discount_value < 0 or discount_value > 100:
                raise UserError(_("ส่วนลดเปอร์เซ็นต์ต้องอยู่ระหว่าง 0 ถึง 100"))
            factor = 1 - discount_value / 100.0
            for line in lines:
                current = line.discount or 0.0
                line.discount = (1 - (1 - current / 100.0) * factor) * 100.0
        else:
            if discount_value <= 0:
                raise UserError(_("ส่วนลดแบบจำนวนเงินต้องมากกว่าศูนย์"))
            subtotal_map = {}
            total_subtotal = 0.0
            for line in lines:
                subtotal = (
                    line.price_unit
                    * line.quantity
                    * (1 - (line.discount or 0.0) / 100.0)
                )
                subtotal_map[line.id] = subtotal
                total_subtotal += subtotal
            if total_subtotal <= 0:
                raise UserError(
                    _("ไม่สามารถกระจายส่วนลดเมื่อมูลค่ารวมของบรรทัดเป็นศูนย์")
                )
            for line in lines:
                share = discount_value * (subtotal_map[line.id] / total_subtotal)
                base = line.price_unit * line.quantity
                if base <= 0:
                    continue
                current = line.discount or 0.0
                line.discount = current + (share / base) * 100.0

    def action_apply_vendor_discount(self):
        """กระจายส่วนลดเร็วลงบรรทัดของผู้ขายที่เลือก (เฉพาะผู้ขายนั้น)."""
        self.ensure_one()
        if not self.new_vendor_id:
            raise UserError(_("กรุณาเลือกผู้ขาย"))
        lines = self.line_ids.filtered(
            lambda line: line.vendor_id == self.new_vendor_id
        )
        if not lines:
            raise UserError(_("ไม่พบบรรทัดของผู้ขายที่เลือกในบอร์ด"))
        self._apply_discount_to_lines(
            lines, self.new_discount_type, self.new_discount_value
        )
        return self._open_board_action()

    def action_create_rfqs(self):
        """สร้าง RFQ แยกผู้ขาย (One-click vendor-split)."""
        self.ensure_one()
        selected = self.line_ids.filtered("selected")
        if not selected:
            raise UserError(_("กรุณาเลือกอย่างน้อย 1 รายการ"))
        if selected.filtered(lambda line: not line.vendor_id):
            raise UserError(
                _("มีรายการที่ยังไม่ระบุผู้ขาย กรุณาเลือกผู้ขายให้ครบ")
            )

        po_ids = []
        po_line_obj = self.env["purchase.order.line"]
        for vendor in selected.mapped("vendor_id"):
            vendor_lines = selected.filtered(
                lambda line, v=vendor: line.vendor_id == v
            )
            wiz = self.env["purchase.request.line.make.purchase.order"].create(
                {"supplier_id": vendor.id}
            )
            item_vals = []
            for line in vendor_lines:
                pr = line.pr_line_id
                item_vals.append(
                    (0, 0, {
                        "wiz_id": wiz.id,
                        "line_id": pr.id,
                        "request_id": pr.request_id.id,
                        "product_id": pr.product_id.id,
                        "name": pr.name or pr.product_id.name,
                        "product_qty": line.quantity,
                        "product_uom_id": pr.product_uom_id.id,
                    })
                )
            wiz.item_ids = item_vals
            # ใช้ wizard เดิมของ OCA/od19_purchase_wizards (มี override ราคา/ส่วนลดอยู่แล้ว)
            result = wiz.make_purchase_order()
            new_po_ids = []
            for leaf in result.get("domain", []) if isinstance(result, dict) else []:
                if (
                    isinstance(leaf, (list, tuple))
                    and len(leaf) == 3
                    and leaf[0] == "id"
                ):
                    new_po_ids = leaf[2]
            po_ids += new_po_ids
            # apply ราคา/ส่วนลดของบอร์ดลง PO line ที่เพิ่งสร้าง
            orders = self.env["purchase.order"].browse(new_po_ids)
            po_lines = orders.mapped("order_line")
            for line in vendor_lines:
                pr = line.pr_line_id
                po_line = po_lines.filtered(
                    lambda pl, pr=pr: pl.product_id == pr.product_id
                )[:1]
                if po_line:
                    po_line.write(
                        {"discount": line.discount, "price_unit": line.price_unit}
                    )

        return {
            "type": "ir.actions.act_window",
            "name": _("RFQ"),
            "res_model": "purchase.order",
            "view_mode": "list,form",
            "domain": [("id", "in", po_ids)],
            "target": "current",
        }
