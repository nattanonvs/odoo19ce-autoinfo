# -*- coding: utf-8 -*-
"""§O Spare parts requirement line for a Maintenance Request.

PHASE 1 บันทึก *ความต้องการอะไหล่* (requested/issued/used/returned) ไว้เป็นตัวเลข
ที่กรอกได้เอง ส่วน **PHASE 2** เพิ่มการเบิก/คืน/ทิ้งจริงผ่าน ``stock.move`` /
``stock.picking`` / ``stock.scrap`` (ตาม guardrail: stock เป็นแหล่งความจริง) โดย
``action_issue`` / ``action_return`` / ``action_scrap`` จะอัปเดตจำนวนในบรรทัดให้
สอดคล้องกับใบโอนที่ validate แล้ว — ไม่แก้จำนวนคงคลังด้วยมือ

Issue != Consume: ``issued_qty`` (เบิกให้ช่าง) ต่างจาก ``used_qty`` (ใช้จริง)
"""
from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import float_compare

# ชื่อคลังอะไหล่ภาคสนาม (internal) ที่สร้างอัตโนมัติต่อบริษัทเมื่อยังไม่มี
SERVICE_LOCATION_NAME = "Service Parts (Field)"

PARTS_SOURCE = [
    ("stock", "Company Stock"),
    ("technician_stock", "Technician Stock"),
    ("site_stock", "Site Stock"),
    ("purchase", "Purchase"),
    ("customer", "Customer"),
    ("warranty", "Warranty"),
]


class MaintenanceRequestPart(models.Model):
    _name = "maintenance.request.part"
    _description = "Maintenance Request Part"
    _order = "maintenance_request_id, id"
    _check_company_auto = True

    maintenance_request_id = fields.Many2one(
        "maintenance.request",
        string="Maintenance Request",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="maintenance_request_id.company_id",
        store=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="maintenance_request_id.currency_id",
    )
    product_id = fields.Many2one(
        "product.product",
        string="Part",
        required=True,
    )
    description = fields.Char(string="Description")
    product_uom_id = fields.Many2one("uom.uom", string="Unit")

    requested_qty = fields.Float(string="Requested", digits="Product Unit of Measure", default=0.0)
    issued_qty = fields.Float(string="Issued", digits="Product Unit of Measure", default=0.0)
    used_qty = fields.Float(string="Used", digits="Product Unit of Measure", default=0.0)
    returned_qty = fields.Float(string="Returned", digits="Product Unit of Measure", default=0.0)

    source_type = fields.Selection(
        PARTS_SOURCE,
        string="Source",
        default="stock",
        required=True,
    )
    stock_location_id = fields.Many2one(
        "stock.location",
        string="Location",
        domain="[('usage', '=', 'internal')]",
        check_company=True,
    )
    lot_id = fields.Many2one(
        "stock.lot",
        string="Lot/Serial",
        domain="[('product_id', '=', product_id)]",
        check_company=True,
    )

    # ------------------------------------------------------------------
    # §P–§U PHASE 2 — Inventory integration
    # ------------------------------------------------------------------
    picking_ids = fields.One2many(
        "stock.picking",
        "od19_sc_part_id",
        string="Transfers",
        copy=False,
        help="ใบโอน (เบิก/คืน) ที่เกิดจากบรรทัดอะไหล่นี้",
    )
    scrap_ids = fields.One2many(
        "stock.scrap",
        "od19_sc_part_id",
        string="Scraps",
        copy=False,
    )
    transfer_count = fields.Integer(
        string="Transfer Count",
        compute="_compute_transfer_count",
    )
    destination_location_id = fields.Many2one(
        "stock.location",
        string="Issue To",
        domain="[('usage', '=', 'internal')]",
        check_company=True,
        help="คลังปลายทางภายในเมื่อเบิกอะไหล่ให้ช่าง (ค่าเริ่มต้น: คลังอะไหล่ภาคสนาม)",
    )
    scrapped_qty = fields.Float(
        string="Scrapped",
        digits="Product Unit of Measure",
        default=0.0,
        help="จำนวนที่ทิ้ง/ตัดจำหน่าย (อะไหล่ชำรุด) — นับรวมในกระทบยอด",
    )
    qty_available = fields.Float(
        string="On Hand",
        digits="Product Unit of Measure",
        compute="_compute_qty_available",
        help="คงเหลือของอะไหล่ที่คลังต้นทาง (ตามแหล่งที่มา)",
    )
    qty_to_issue = fields.Float(
        string="To Issue",
        digits="Product Unit of Measure",
        compute="_compute_qty_to_issue",
        help="จำนวนที่ยังต้องเบิกเพิ่ม (requested - issued)",
    )

    unit_cost = fields.Monetary(string="Unit Cost", currency_field="currency_id")
    actual_cost = fields.Monetary(
        string="Actual Cost",
        currency_field="currency_id",
        compute="_compute_actual_cost",
        store=True,
        readonly=False,
        help="อิงจากจำนวน *ใช้จริง* (used_qty) ไม่ใช่จำนวนที่เบิก — ไม่ hard-code ต้นทุนคลัง",
    )

    old_serial = fields.Char(string="Old Serial")
    new_serial = fields.Char(string="New Serial")
    warranty_replacement = fields.Boolean(string="Warranty Replacement")

    is_ready = fields.Boolean(
        string="Ready",
        compute="_compute_flags",
        help="เบิกครบตามจำนวนที่ขอแล้ว",
    )
    is_reconciled = fields.Boolean(
        string="Reconciled",
        compute="_compute_flags",
        help="จำนวนที่เบิกถูกใช้/คืนครบแล้ว (ไม่มีของค้าง)",
    )

    @api.depends("unit_cost", "used_qty")
    def _compute_actual_cost(self):
        for line in self:
            line.actual_cost = line.unit_cost * line.used_qty

    @api.depends("requested_qty", "issued_qty", "used_qty", "returned_qty", "scrapped_qty")
    def _compute_flags(self):
        for line in self:
            line.is_ready = line.requested_qty > 0 and float_compare(
                line.issued_qty, line.requested_qty, precision_rounding=0.0001
            ) >= 0
            line.is_reconciled = float_compare(
                line.used_qty + line.returned_qty + line.scrapped_qty,
                line.issued_qty,
                precision_rounding=0.0001,
            ) >= 0

    @api.depends("picking_ids")
    def _compute_transfer_count(self):
        for line in self:
            line.transfer_count = len(line.picking_ids)

    @api.depends("product_id", "stock_location_id", "company_id")
    def _compute_qty_available(self):
        for line in self:
            line.qty_available = 0.0
            if line.product_id and line.company_id:
                location = line._od19_source_location()
                if location:
                    line.qty_available = line.product_id.with_context(
                        location=location.id, company_owned=True
                    ).qty_available

    @api.depends("requested_qty", "issued_qty")
    def _compute_qty_to_issue(self):
        for line in self:
            line.qty_to_issue = max(line.requested_qty - line.issued_qty, 0.0)

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for line in self:
            if line.product_id:
                if not line.description:
                    line.description = line.product_id.display_name
                if not line.product_uom_id:
                    line.product_uom_id = line.product_id.uom_id
                if not line.unit_cost:
                    line.unit_cost = line.product_id.standard_price

    @api.constrains(
        "requested_qty",
        "issued_qty",
        "used_qty",
        "returned_qty",
        "scrapped_qty",
        "unit_cost",
    )
    def _check_non_negative(self):
        for line in self:
            for fname in (
                "requested_qty",
                "issued_qty",
                "used_qty",
                "returned_qty",
                "scrapped_qty",
                "unit_cost",
            ):
                if line[fname] < 0:
                    raise ValidationError(_("Quantities and costs cannot be negative."))

    # ------------------------------------------------------------------
    # §P/§Q PHASE 2 — Inventory integration
    # ------------------------------------------------------------------
    def _od19_require_stock_access(self):
        """การเบิก/คืน/ทิ้งอะไหล่เป็นการเคลื่อนไหวสต๊อก → ต้องมีสิทธิ Inventory.

        ตรวจใน business method (ไม่พึ่ง XML) — AccessError สืบทอดจาก UserError
        """
        if not self.env.user.has_group("stock.group_stock_user"):
            raise AccessError(
                _("You need Inventory access to move spare parts.")
            )

    def _od19_source_location(self):
        """คลังต้นทาง: stock_location_id ที่ระบุ ไม่งั้นใช้คลังหลักของบริษัท."""
        self.ensure_one()
        if self.stock_location_id:
            return self.stock_location_id
        if not self.company_id:
            return self.env["stock.location"]
        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", self.company_id.id)], limit=1
        )
        return warehouse.lot_stock_id if warehouse else self.env["stock.location"]

    def _od19_service_location(self):
        """คลังอะไหล่ภาคสนาม (internal) — สร้างต่อบริษัทเมื่อยังไม่มี."""
        self.ensure_one()
        Location = self.env["stock.location"]
        location = Location.search(
            [
                ("usage", "=", "internal"),
                ("name", "=", SERVICE_LOCATION_NAME),
                ("company_id", "=", self.company_id.id),
            ],
            limit=1,
        )
        if location:
            return location
        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", self.company_id.id)], limit=1
        )
        if not warehouse:
            raise UserError(_("No warehouse is configured for this company."))
        return Location.create(
            {
                "name": SERVICE_LOCATION_NAME,
                "usage": "internal",
                "location_id": warehouse.view_location_id.id,
                "company_id": self.company_id.id,
            }
        )

    def _od19_internal_picking_type(self):
        """ประเภทการโอนภายในของบริษัท.

        ค่าเริ่มต้นของ Odoo 19 คือ ``stock.warehouse.int_type_id`` ซึ่งมักถูก
        เก็บเป็น *inactive* (ซ่อนจากเมนูแต่ยังใช้ได้) — จึงต้องค้นด้วย
        ``active_test=False`` ไม่เช่นนั้นจะไม่พบ operation type ทั้งที่บริษัท
        ตั้งค่าไว้แล้ว
        """
        self.ensure_one()
        for warehouse in self.env["stock.warehouse"].search(
            [("company_id", "=", self.company_id.id)]
        ):
            if warehouse.int_type_id:
                return warehouse.int_type_id
        return self.env["stock.picking.type"].with_context(active_test=False).search(
            [("code", "=", "internal"), ("company_id", "=", self.company_id.id)],
            limit=1,
        )

    def _od19_create_internal_transfer(self, qty, src, dest, origin):
        """สร้าง + validate ใบโอนภายใน (internal) ตามแพตเทิร์น Odoo 19."""
        self.ensure_one()
        uom = self.product_uom_id or self.product_id.uom_id
        picking_type = self._od19_internal_picking_type()
        if not picking_type:
            raise UserError(
                _("No 'Internal Transfer' operation type is configured for this company.")
            )
        picking = self.env["stock.picking"].create(
            {
                "picking_type_id": picking_type.id,
                "location_id": src.id,
                "location_dest_id": dest.id,
                "origin": origin,
                "company_id": self.company_id.id,
                "od19_sc_part_id": self.id,
                "od19_sc_request_id": self.maintenance_request_id.id,
            }
        )
        move = self.env["stock.move"].create(
            {
                "product_id": self.product_id.id,
                "product_uom_qty": qty,
                "product_uom": uom.id,
                "location_id": src.id,
                "location_dest_id": dest.id,
                "picking_id": picking.id,
                "company_id": self.company_id.id,
                "od19_sc_part_id": self.id,
            }
        )
        picking.action_confirm()
        picking.action_assign()
        if self.lot_id:
            # สินค้าติดตามล็อต/ซีเรียล — ต้องระบุ lot บนบรรทัดการเคลื่อนไหว
            lines = move.move_line_ids
            if lines:
                lines.write({"lot_id": self.lot_id.id, "quantity": qty, "picked": True})
            else:
                self.env["stock.move.line"].create(
                    {
                        "move_id": move.id,
                        "product_id": self.product_id.id,
                        "product_uom_id": uom.id,
                        "quantity": qty,
                        "location_id": src.id,
                        "location_dest_id": dest.id,
                        "lot_id": self.lot_id.id,
                        "picked": True,
                        "company_id": self.company_id.id,
                    }
                )
        else:
            move.quantity = qty
            move.picked = True
        picking.with_context(skip_backorder=True).button_validate()
        return picking

    def _od19_validate_move_qty(self, requested, outstanding, label):
        self.ensure_one()
        qty = outstanding if requested is None else requested
        if float_compare(qty, 0.0, precision_rounding=0.0001) <= 0:
            raise UserError(_("Nothing left to %(label)s on this line.", label=label))
        if float_compare(qty, max(outstanding, 0.0), precision_rounding=0.0001) > 0:
            raise UserError(
                _("Cannot %(label)s more than the outstanding quantity.", label=label)
            )
        return qty

    def action_issue(self, qty=None):
        """§Q เบิกอะไหล่จากคลังต้นทาง → คลังช่าง แล้วเพิ่ม issued_qty."""
        for line in self:
            line._od19_require_stock_access()
            if line.maintenance_request_id.service_state == "cancelled":
                raise UserError(_("Cannot move parts on a cancelled request."))
            if not line.product_id:
                raise UserError(_("Select the part before issuing."))
            if line.product_id.tracking != "none" and not line.lot_id:
                raise UserError(
                    _("This part is tracked: select a Lot/Serial before issuing.")
                )
            to_issue = line._od19_validate_move_qty(qty, line.qty_to_issue, "issue")
            if float_compare(to_issue, line.qty_available, precision_rounding=0.0001) > 0:
                raise UserError(
                    _(
                        "Not enough stock on hand for %(product)s (available %(available).2f).",
                        product=line.product_id.display_name,
                        available=line.qty_available,
                    )
                )
            src = line._od19_source_location()
            dest = line.destination_location_id or line._od19_service_location()
            line._od19_create_internal_transfer(
                to_issue, src, dest, line.maintenance_request_id.name or ""
            )
            line.issued_qty += to_issue

    def action_return(self, qty=None):
        """§R คืนอะไหล่ที่เหลือจากคลังช่าง → คลังต้นทาง แล้วเพิ่ม returned_qty."""
        for line in self:
            line._od19_require_stock_access()
            outstanding = (
                line.issued_qty - line.used_qty - line.returned_qty - line.scrapped_qty
            )
            to_return = line._od19_validate_move_qty(qty, outstanding, "return")
            src = line.destination_location_id or line._od19_service_location()
            dest = line._od19_source_location()
            line._od19_create_internal_transfer(
                to_return, src, dest, line.maintenance_request_id.name or ""
            )
            line.returned_qty += to_return

    def action_scrap(self, qty=None):
        """§S ทิ้งอะไหล่ชำรุด (stock.scrap) แล้วเพิ่ม scrapped_qty."""
        for line in self:
            line._od19_require_stock_access()
            outstanding = (
                line.issued_qty - line.used_qty - line.returned_qty - line.scrapped_qty
            )
            to_scrap = line._od19_validate_move_qty(qty, outstanding, "scrap")
            location = line.destination_location_id or line._od19_service_location()
            scrap = self.env["stock.scrap"].create(
                {
                    "product_id": line.product_id.id,
                    "scrap_qty": to_scrap,
                    "product_uom_id": (line.product_uom_id or line.product_id.uom_id).id,
                    "location_id": location.id,
                    "company_id": line.company_id.id,
                    "od19_sc_part_id": line.id,
                }
            )
            if line.lot_id:
                scrap.lot_id = line.lot_id
            scrap.action_validate()
            line.scrapped_qty += to_scrap

    # ------------------------------------------------------------------
    # §AC PHASE 3 — Purchase integration
    # ------------------------------------------------------------------
    purchase_line_ids = fields.One2many(
        "purchase.order.line",
        "od19_sc_part_id",
        string="Purchase Lines",
        copy=False,
        help="บรรทัดใบขอซื้อ (RFQ/PO) ที่จัดหาอะไหล่นี้",
    )
    purchase_qty = fields.Float(
        string="Ordered",
        digits="Product Unit of Measure",
        compute="_compute_purchase_qty",
        help="จำนวนที่สั่งซื้อแล้ว (รวมทุกใบขอซื้อที่ยังไม่ถูกยกเลิก)",
    )
    purchase_order_count = fields.Integer(
        string="Purchase Orders",
        compute="_compute_purchase_order_count",
    )
    qty_to_purchase = fields.Float(
        string="To Purchase",
        digits="Product Unit of Measure",
        compute="_compute_qty_to_purchase",
        help="จำนวนที่ยังต้องจัดหา (ขอ - เบิก - สั่งซื้อแล้ว)",
    )

    @api.depends("purchase_line_ids.product_qty", "purchase_line_ids.order_id.state")
    def _compute_purchase_qty(self):
        for line in self:
            line.purchase_qty = sum(
                line.purchase_line_ids.filtered(
                    lambda pl: pl.order_id.state != "cancel"
                ).mapped("product_qty")
            )

    @api.depends("purchase_line_ids.order_id")
    def _compute_purchase_order_count(self):
        for line in self:
            line.purchase_order_count = len(line.purchase_line_ids.order_id)

    @api.depends("requested_qty", "issued_qty", "purchase_qty")
    def _compute_qty_to_purchase(self):
        for line in self:
            line.qty_to_purchase = max(
                line.requested_qty - line.issued_qty - line.purchase_qty, 0.0
            )

    def _od19_require_purchase_access(self):
        """การสร้างใบขอซื้อเป็นการกระทำฝั่งจัดซื้อ → ต้องมีสิทธิ Purchase."""
        if not self.env.user.has_group("purchase.group_purchase_user"):
            raise AccessError(
                _("You need Purchase access to create a request for quotation.")
            )

    def _od19_vendor_seller(self):
        """ผู้ขาย (supplierinfo) รายแรกของสินค้า — ใช้กำหนดผู้ขาย/ราคาเริ่มต้นของ RFQ."""
        self.ensure_one()
        return self.product_id.seller_ids[:1]

    def _od19_vendor(self):
        """ผู้ขายที่ใช้สร้าง RFQ — seller รายแรกของสินค้า (ถ้ามี)."""
        self.ensure_one()
        seller = self._od19_vendor_seller()
        return seller.partner_id if seller else self.env["res.partner"]

    def action_create_rfq(self, qty=None):
        """§AC สร้างใบขอซื้อ (RFQ) สำหรับอะไหล่ที่ไม่มี/ไม่พอในคลัง.

        จำนวนที่สั่ง = ``qty`` ที่ระบุ หรือค่าที่ขาด (ขอ - เบิก - สั่งแล้ว) ·
        ตั้ง ``od19_sc_part_id`` / ``od19_sc_request_id`` เพื่อตรวจสอบย้อนกลับได้ ·
        RFQ เกิดเป็น ``purchase.order`` สถานะ ``draft`` (ยังไม่ยืนยัน — ผู้จัดซื้อ
        ตรวจราคา/ผู้ขายก่อน)
        """
        self.ensure_one()
        self._od19_require_purchase_access()
        if not self.product_id:
            raise UserError(_("Select the part before creating a request for quotation."))
        if self.maintenance_request_id.service_state == "cancelled":
            raise UserError(_("Cannot procure parts on a cancelled request."))
        seller = self._od19_vendor_seller()
        vendor = seller.partner_id if seller else self.env["res.partner"]
        if not vendor:
            raise UserError(
                _(
                    "No vendor is configured for '%(product)s'. "
                    "Add a vendor to the product before creating a request for quotation.",
                    product=self.product_id.display_name,
                )
            )
        to_order = self.qty_to_purchase if qty is None else qty
        if float_compare(to_order, 0.0, precision_rounding=0.0001) <= 0:
            raise UserError(_("Nothing left to purchase on this line."))
        uom = self.product_uom_id or self.product_id.uom_id
        request = self.maintenance_request_id
        # ราคาเริ่มต้น: ต้นทุนบรรทัด → ราคาผู้ขาย → ต้นทุนมาตรฐานสินค้า
        price_unit = (
            self.unit_cost
            or (seller.price if seller else 0.0)
            or self.product_id.standard_price
        )
        order = self.env["purchase.order"].create(
            {
                "partner_id": vendor.id,
                "company_id": self.company_id.id,
                "origin": request.name or "",
                "od19_sc_request_id": request.id,
                "od19_sc_part_id": self.id,
                "od19_sc_site_id": request.site_id.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product_id.id,
                            "name": self.description or self.product_id.display_name,
                            "product_qty": to_order,
                            "product_uom_id": uom.id,
                            "price_unit": price_unit,
                            "date_planned": fields.Datetime.now(),
                            "od19_sc_part_id": self.id,
                        },
                    )
                ],
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Request for Quotation"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": order.id,
            "target": "current",
        }

