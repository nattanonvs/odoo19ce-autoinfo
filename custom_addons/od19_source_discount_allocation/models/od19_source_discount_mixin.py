from odoo import _, api, fields, models
from odoo.exceptions import UserError

SOURCE_DISCOUNT_MODELS = [
    ("purchase.order", "ใบสั่งซื้อ (Purchase Order)"),
    ("sale.order", "ใบสั่งขาย (Sales Order)"),
    ("stock.picking", "ใบรับ/ส่งของ (Transfer)"),
]


class Od19SourceDiscountMixin(models.AbstractModel):
    """กองกลางส่วนลดเอกสารต้นทาง (Source Document Discount Mixin).

    ให้เอกสารต้นทาง (PO / SO / ใบรับ-ส่งของ) เก็บ "ส่วนลดเหมาท้ายบิล" ไว้ที่ต้นทาง
    แล้วปันส่วนให้บิลตามสัดส่วนมูลค่าที่เปิดจริง · ยอดคงเหลือกลางตรวจสอบได้
    """

    _name = "od19.source.discount.mixin"
    _description = "OD19 Source Document Discount Mixin"

    od19_src_discount_lumpsum = fields.Monetary(
        string="ส่วนลดเหมาท้ายบิล",
        currency_field="od19_src_discount_currency_id",
        help="ส่วนลดเหมาท้ายบิลของเอกสารต้นทาง (0 = ไม่มีส่วนลด)",
    )
    od19_src_discount_currency_id = fields.Many2one(
        "res.currency",
        string="สกุลเงินส่วนลด",
        compute="_compute_od19_src_discount_currency_id",
    )
    od19_src_discount_net = fields.Monetary(
        string="มูลค่าสุทธิต้นทาง",
        currency_field="od19_src_discount_currency_id",
        compute="_compute_od19_src_discount_net",
    )
    od19_src_discount_allocated = fields.Monetary(
        string="ปันไปแล้ว",
        currency_field="od19_src_discount_currency_id",
        compute="_compute_od19_src_discount_allocated",
    )
    od19_src_discount_remaining = fields.Monetary(
        string="คงเหลือ",
        currency_field="od19_src_discount_currency_id",
        compute="_compute_od19_src_discount_remaining",
    )
    od19_src_discount_state = fields.Selection(
        [
            ("none", "ไม่มีส่วนลด"),
            ("open", "ยังเปิดไม่ครบ"),
            ("closed", "ปันครบแล้ว"),
        ],
        string="สถานะกองกลาง",
        compute="_compute_od19_src_discount_state",
    )
    od19_src_discount_allocation_ids = fields.One2many(
        "od19.source.discount.allocation",
        "source_res_id",
        string="กองกลางส่วนลด",
    )
    od19_src_discount_allocation_count = fields.Integer(
        string="จำนวนการปัน",
        compute="_compute_od19_src_discount_allocation_count",
    )

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends("company_id")
    def _compute_od19_src_discount_currency_id(self):
        for rec in self:
            rec.od19_src_discount_currency_id = rec.company_id.currency_id

    def _compute_od19_src_discount_net(self):
        for rec in self:
            rec.od19_src_discount_net = rec._od19_sdd_source_net()

    def _compute_od19_src_discount_allocated(self):
        Allocation = self.env["od19.source.discount.allocation"]
        for rec in self:
            rows = Allocation.search(
                rec._od19_sdd_allocation_domain() + [("state", "=", "applied")]
            )
            rec.od19_src_discount_allocated = sum(rows.mapped("allocated_amount"))

    def _compute_od19_src_discount_remaining(self):
        for rec in self:
            rec.od19_src_discount_remaining = max(
                (rec.od19_src_discount_lumpsum or 0.0) - rec.od19_src_discount_allocated,
                0.0,
            )

    def _compute_od19_src_discount_state(self):
        for rec in self:
            if not rec.od19_src_discount_lumpsum:
                rec.od19_src_discount_state = "none"
            elif rec.od19_src_discount_remaining <= 0.01:
                rec.od19_src_discount_state = "closed"
            else:
                rec.od19_src_discount_state = "open"

    @api.depends("od19_src_discount_allocation_ids")
    def _compute_od19_src_discount_allocation_count(self):
        for rec in self:
            rec.od19_src_discount_allocation_count = len(
                rec.od19_src_discount_allocation_ids
            )

    # ------------------------------------------------------------------
    # Contract — override in each concrete source model
    # ------------------------------------------------------------------
    def _od19_sdd_editable_states(self):
        """States of the source document in which the lumpsum can be edited."""
        return ("draft",)

    def _od19_sdd_net_lines(self):
        """Return a list of ``{"name": str, "net": float}`` for every line of
        the source document that can be billed (used as the proportion base)."""
        raise NotImplementedError(
            "_od19_sdd_net_lines() must be implemented by %s" % self._name
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _od19_sdd_source_net(self):
        self.ensure_one()
        return round(sum(line["net"] for line in self._od19_sdd_net_lines()), 2)

    def _od19_sdd_allocation_domain(self):
        self.ensure_one()
        return [("source_res_model", "=", self._name), ("source_res_id", "=", self.id)]

    def _od19_sdd_check_editable(self):
        self.ensure_one()
        if self.state not in self._od19_sdd_editable_states():
            raise UserError(
                _("เอกสารต้นทางอยู่ในสถานะที่แก้ไขไม่ได้ (%s) สำหรับปันส่วนส่วนลด", self.state)
            )

    def _od19_sdd_clear_cache(self):
        """ล้างค่า compute ของกองกลางหลัง ledger เปลี่ยน.

        ฟิลด์เหล่านี้ไม่ store และพึ่งพา record ของ ledger จึงต้องสั่งล้าง
        แคชเองเพื่อให้ค่าที่อ่านครั้งถัดไปสะท้อนการปัน/ยกเลิกล่าสุด
        """
        self.invalidate_recordset(
            [
                "od19_src_discount_allocated",
                "od19_src_discount_remaining",
                "od19_src_discount_state",
            ]
        )

    @api.model
    def _od19_sdd_compute_allocated(
        self, source_net, billed_amount, lumpsum, already_allocated, is_final
    ):
        """คำนวณส่วนลดที่ปันให้บิลหนึ่ง ตามสูตร §7.1.

        :param source_net: มูลค่าสุทธิต้นทางรวม
        :param billed_amount: มูลค่าที่บิลนี้เปิดจากต้นทาง
        :param lumpsum: ส่วนลดเหมาทั้งก้อน
        :param already_allocated: ส่วนลดที่ปันไปแล้ว (บิลก่อนหน้า)
        :param is_final: บิลนี้ปิดยอดหรือไม่ (ดูดเศษ)
        :return: dict ``{"proportion", "allocated", "is_final"}``
        """
        lumpsum = lumpsum or 0.0
        already_allocated = already_allocated or 0.0
        if source_net <= 0:
            return {"proportion": 0.0, "allocated": 0.0, "is_final": bool(is_final)}
        proportion = billed_amount / source_net
        remaining = lumpsum - already_allocated
        if lumpsum <= 0:
            return {"proportion": proportion, "allocated": 0.0, "is_final": bool(is_final)}
        if is_final:
            allocated = max(remaining, 0.0)
        else:
            allocated = round(lumpsum * proportion, 2)
            allocated = min(allocated, max(remaining, 0.0))
        return {
            "proportion": proportion,
            "allocated": round(allocated, 2),
            "is_final": bool(is_final),
        }

    @api.model
    def _od19_sdd_distribute_lines(self, allocated, line_nets):
        """กระจายส่วนลดลงบรรทัดตามสัดส่วน (บรรทัดสุดท้ายดูดเศษ → รวมลงตัว)."""
        total = sum(line_nets)
        if not line_nets or total <= 0:
            return [0.0 for _ in line_nets]
        shares = []
        acc = 0.0
        last = len(line_nets) - 1
        for index, net in enumerate(line_nets):
            if index == last:
                share = round(allocated - acc, 2)
            else:
                share = round(allocated * (net / total), 2)
            acc = round(acc + share, 2)
            shares.append(share)
        return shares

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def od19_action_open_source_discount_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("กองกลางส่วนลดเอกสารต้นทาง"),
            "res_model": "od19.source.discount.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_source_res_model": self._name,
                "default_source_res_id": self.id,
            },
        }
