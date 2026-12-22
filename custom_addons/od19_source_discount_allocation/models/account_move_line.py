from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    od19_doc_discount_amt = fields.Monetary(
        string="ส่วนลดเอกสาร",
        currency_field="currency_id",
        copy=False,
        help="ส่วนลดเหมาที่กระจายลงบรรทัดนี้ จากกองกลางส่วนลดเอกสารต้นทาง",
    )
    od19_doc_discount_base = fields.Monetary(
        string="มูลค่าก่อนส่วนลดเอกสาร",
        currency_field="currency_id",
        copy=False,
        help="มูลค่าสุทธิของบรรทัดก่อนหักส่วนลดเอกสาร (ฐานเดิม สำหรับคำนวณซ้ำ)",
    )

    def _od19_sdd_is_from_source(self):
        """บรรทัดนี้ดึงมาจากเอกสารต้นทางหรือไม่."""
        self.ensure_one()
        return bool(
            self.purchase_line_id
            or self.sale_line_ids
            or self.od19_source_picking_id
        )

    def _od19_sdd_line_net(self):
        """มูลค่าสุทธิของบรรทัด **ก่อน** หักส่วนลดเอกสาร (เสถียร/idempotent)."""
        self.ensure_one()
        return self.od19_doc_discount_base or self.price_subtotal

    def unlink(self):
        moves = self.move_id.filtered(
            lambda m: m.state == "draft"
            and m.move_type in ("in_invoice", "out_invoice")
            and m.od19_src_discount_ids
        )
        res = super().unlink()
        moves._od19_sdd_recompute_allocation()
        return res
