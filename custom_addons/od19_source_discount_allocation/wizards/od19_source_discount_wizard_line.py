from odoo import fields, models


class Od19SourceDiscountWizardLine(models.TransientModel):
    _name = "od19.source.discount.wizard.line"
    _description = "OD19 Source Discount Wizard Line (Preview)"

    wizard_id = fields.Many2one(
        "od19.source.discount.wizard",
        string="Wizard",
        required=True,
        ondelete="cascade",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="สกุลเงิน",
        related="wizard_id.currency_id",
    )
    res_name = fields.Char(string="รายการ")
    net_amount = fields.Monetary(
        string="มูลค่าสุทธิ",
        currency_field="currency_id",
        help="มูลค่าสุทธิของบรรทัดต้นทาง (ฐานในการปันส่วน)",
    )
    allocated_preview = fields.Monetary(
        string="ส่วนลดที่จะได้รับ",
        currency_field="currency_id",
        help="ส่วนลดโดยประมาณที่บรรทัดนี้จะได้รับ (คำนวณสดตามสัดส่วน)",
    )
    selected = fields.Boolean(string="เลือก", default=True)
