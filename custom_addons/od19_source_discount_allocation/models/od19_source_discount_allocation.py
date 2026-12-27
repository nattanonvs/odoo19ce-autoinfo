from odoo import _, api, fields, models


class Od19SourceDiscountAllocation(models.Model):
    """Ledger การปันส่วนลดเอกสารต้นทาง (Source Discount Allocation Ledger).

    หนึ่งแถว = การปันส่วนลดเหมาของต้นทางหนึ่ง ให้บิลหนึ่งครั้ง
    UNIQUE(source_res_model, source_res_id, move_id) กันการปันซ้ำ (idempotent)
    """

    _name = "od19.source.discount.allocation"
    _description = "OD19 Source Discount Allocation Ledger"
    _order = "allocated_at desc, id desc"

    # --- polymorphic parent (generic source document) ------------------
    source_res_model = fields.Char(
        string="โมเดลต้นทาง",
        required=True,
        index=True,
    )
    source_res_id = fields.Many2oneReference(
        string="เอกสารต้นทาง",
        model_field="source_res_model",
        required=True,
        index=True,
    )
    source_display_name = fields.Char(
        string="เอกสารต้นทาง (อ้างอิง)",
        compute="_compute_source_display_name",
    )

    # --- destination invoice -------------------------------------------
    move_id = fields.Many2one(
        "account.move",
        string="บิล",
        required=True,
        ondelete="cascade",
        index=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="คู่ค้า",
        related="move_id.partner_id",
        store=True,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="บริษัท",
        related="move_id.company_id",
        store=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="สกุลเงิน",
        related="move_id.currency_id",
        store=True,
    )

    # --- allocation figures --------------------------------------------
    source_net = fields.Monetary(
        string="มูลค่าสุทธิต้นทาง",
        currency_field="currency_id",
    )
    billed_amount = fields.Monetary(
        string="มูลค่าที่เปิดบิล",
        currency_field="currency_id",
    )
    proportion = fields.Float(
        string="สัดส่วน",
        digits=(6, 6),
    )
    allocated_amount = fields.Monetary(
        string="ส่วนลดที่ปัน",
        currency_field="currency_id",
    )
    is_final = fields.Boolean(
        string="บิลปิดยอด",
        help="บิลนี้เป็นใบที่เปิดครบยอดต้นทาง → ดูดเศษส่วนลดที่เหลือทั้งหมด",
    )
    state = fields.Selection(
        [
            ("draft", "ร่าง"),
            ("applied", "ใช้แล้ว"),
            ("cancelled", "ยกเลิก"),
        ],
        string="สถานะ",
        default="applied",
        required=True,
        index=True,
    )
    note = fields.Char(string="หมายเหตุ")
    allocated_at = fields.Datetime(
        string="เวลาที่ปัน",
        default=fields.Datetime.now,
    )
    allocated_by = fields.Many2one(
        "res.users",
        string="ผู้ปัน",
        default=lambda self: self.env.user,
    )

    _od19_sdd_alloc_unique = models.Constraint(
        "UNIQUE(source_res_model, source_res_id, move_id)",
        "เอกสารต้นทางนี้ถูกปันส่วนลดให้บิลนี้ไปแล้ว",
    )
    _od19_sdd_alloc_amount_positive = models.Constraint(
        "CHECK(allocated_amount >= 0)",
        "ส่วนลดที่ปันต้องไม่ติดลบ",
    )

    @api.depends("source_res_model", "source_res_id")
    def _compute_source_display_name(self):
        for rec in self:
            if rec.source_res_model and rec.source_res_id:
                source = self.env[rec.source_res_model].browse(rec.source_res_id).exists()
                rec.source_display_name = source.display_name if source else ""
            else:
                rec.source_display_name = ""
