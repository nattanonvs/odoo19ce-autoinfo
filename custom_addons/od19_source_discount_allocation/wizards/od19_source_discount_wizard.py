from odoo import _, api, fields, models
from odoo.exceptions import UserError


class Od19SourceDiscountWizard(models.TransientModel):
    """Wizard กรอก/พรีวิว/ปันส่วนลดเหมาของเอกสารต้นทาง.

    เปิดจากเอกสารต้นทาง (PO / SO / ใบรับ-ส่งของ) · แสดงข้อมูลกองกลางส่วนลด
    ปรับแก้ส่วนลดเหมาได้ตราบใดที่ต้นทางยัง editable · พรีวิวการกระจายลงบรรทัด
    และสั่งปันส่วนให้บิลร่างทั้งหมดที่ดึงบรรทัดจากต้นทาง
    """

    _name = "od19.source.discount.wizard"
    _description = "OD19 Source Discount Allocation Wizard"

    source_res_model = fields.Char(string="โมเดลต้นทาง", required=True)
    source_res_id = fields.Many2oneReference(
        string="เอกสารต้นทาง",
        model_field="source_res_model",
        required=True,
    )
    source_ref = fields.Char(
        string="เอกสารต้นทาง",
        compute="_compute_from_source",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="สกุลเงิน",
        compute="_compute_from_source",
    )
    lumpsum = fields.Monetary(
        string="ส่วนลดเหมาท้ายบิล",
        currency_field="currency_id",
    )
    lumpsum_editable = fields.Boolean(
        string="แก้ไขส่วนลดได้",
        compute="_compute_from_source",
    )
    source_net = fields.Monetary(
        string="มูลค่าสุทธิต้นทาง",
        currency_field="currency_id",
        compute="_compute_from_source",
    )
    allocated = fields.Monetary(
        string="ปันไปแล้ว",
        currency_field="currency_id",
        compute="_compute_from_source",
    )
    remaining = fields.Monetary(
        string="คงเหลือ",
        currency_field="currency_id",
        compute="_compute_from_source",
    )
    line_ids = fields.One2many(
        "od19.source.discount.wizard.line",
        "wizard_id",
        string="พรีวิวการกระจายส่วนลด",
    )
    note = fields.Char(string="หมายเหตุ")

    # ------------------------------------------------------------------
    # Defaults
    # ------------------------------------------------------------------
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        model = res.get("source_res_model")
        res_id = res.get("source_res_id")
        if model and res_id:
            source = self.env[model].browse(res_id).exists()
            if source and "lumpsum" in fields_list:
                res["lumpsum"] = source.od19_src_discount_lumpsum
        return res

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends("source_res_model", "source_res_id")
    def _compute_from_source(self):
        for wiz in self:
            source = wiz._source()
            if not source:
                wiz.source_ref = False
                wiz.currency_id = False
                wiz.lumpsum_editable = False
                wiz.source_net = 0.0
                wiz.allocated = 0.0
                wiz.remaining = 0.0
                continue
            wiz.source_ref = source.display_name
            wiz.currency_id = source.od19_src_discount_currency_id
            wiz.lumpsum_editable = source.state in source._od19_sdd_editable_states()
            wiz.source_net = source.od19_src_discount_net
            wiz.allocated = source.od19_src_discount_allocated
            wiz.remaining = source.od19_src_discount_remaining

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _source(self):
        self.ensure_one()
        if not self.source_res_model or not self.source_res_id:
            return None
        return self.env[self.source_res_model].browse(self.source_res_id).exists() or None

    # ------------------------------------------------------------------
    # Preview
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        for wiz in wizards:
            wiz._rebuild_preview()
        return wizards

    @api.onchange("lumpsum")
    def _onchange_lumpsum(self):
        self._rebuild_preview()

    def _rebuild_preview(self):
        """สร้างบรรทัดพรีวิวการกระจายส่วนลดเหมาลงบรรทัดต้นทาง (คำนวณสด)."""
        self.ensure_one()
        source = self._source()
        commands = [(5, 0, 0)]
        if source:
            lines = source._od19_sdd_net_lines()
            line_nets = [line["net"] for line in lines]
            shares = source._od19_sdd_distribute_lines(
                self.lumpsum or 0.0, line_nets
            )
            for line, share in zip(lines, shares):
                commands.append(
                    (
                        0,
                        0,
                        {
                            "res_name": line["name"],
                            "net_amount": line["net"],
                            "allocated_preview": share,
                        },
                    )
                )
        self.line_ids = commands

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_allocate(self):
        """ยืนยัน: บันทึกส่วนลดเหมา (ถ้าแก้ได้) แล้วปันส่วนให้บิลร่างทั้งหมด."""
        self.ensure_one()
        source = self._source()
        if not source:
            raise UserError(_("ไม่พบเอกสารต้นทางสำหรับปันส่วนลด"))
        if (self.lumpsum or 0.0) < 0:
            raise UserError(_("ส่วนลดเหมาท้ายบิลต้องไม่ติดลบ"))

        if self.lumpsum_editable and source.od19_src_discount_lumpsum != self.lumpsum:
            source.write({"od19_src_discount_lumpsum": self.lumpsum})

        if not source.od19_src_discount_lumpsum:
            raise UserError(_("เอกสารต้นทาง %s ไม่มีส่วนลดเหมา", source.display_name))

        moves = self.env["account.move"]._od19_sdd_bills_of_source(source)
        count = 0
        allocated_total = 0.0
        for move in moves:
            try:
                allocated_total += move._od19_sdd_allocate_for_source(source)
                count += 1
            except UserError:
                continue

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _(
                    "ปันส่วนลดให้ %(count)s บิล รวม %(amount).2f",
                    count=count,
                    amount=allocated_total,
                ),
                "next": {"type": "ir.actions.client", "tag": "reload"},
            },
        }
