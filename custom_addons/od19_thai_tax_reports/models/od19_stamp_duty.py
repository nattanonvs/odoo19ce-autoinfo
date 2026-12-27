# Part of Odoo. See LICENSE file for full copyright and licensing details.

"""อากรแสตมป์ (Stamp Duty) ตามประมวลรัษฎากร หมวด 6.

โมดูลนี้มี 2 โมเดล

* ``od19.stamp.duty.rate`` — บัญชีอัตราอากรแสตมป์ (ลักษณะแห่งตราสาร + อัตรา)
  ใช้กำหนดว่าแต่ละตราสารคำนวณอากรอย่างไร (อัตราตามมูลค่า หรืออัตราคงที่)
* ``od19.stamp.duty`` — รายการอากรแสตมป์ที่ต้องนำส่ง/ปิดอากร
  โดยคำนวณอากรอัตโนมัติจากอัตราที่เลือกและมูลค่าแห่งตราสาร

กติกาการคำนวณตามบัญชีอัตราอากรแสตมป์: "ทุกจำนวนเงิน X บาท หรือเศษของ X บาท"
หมายถึงปัดขึ้นเป็นจำนวนเต็มหน่วย (ceil) เช่น ค่าเช่า 5,500 บาท อัตรา 1 บาท/1,000
= ceil(5.5) = 6 บาท
"""

import math

from odoo import api, fields, models


class StampDutyRate(models.Model):
    """บัญชีอัตราอากรแสตมป์ (ลักษณะแห่งตราสาร)."""

    _name = "od19.stamp.duty.rate"
    _description = "Stamp Duty Rate (บัญชีอัตราอากรแสตมป์)"
    _order = "code, id"

    name = fields.Char(
        string="Instrument Type",
        required=True,
        help="Instrument type name per the stamp duty rate table",
    )
    code = fields.Char(
        string="Item No.",
        help="Instrument Type No. per Stamp Duty Rate Table (1-28)",
    )
    rate_type = fields.Selection(
        [
            ("scale", "อัตราตามมูลค่าตราสาร"),
            ("fixed", "อัตราคงที่ต่อฉบับ"),
        ],
        string="Rate Format",
        required=True,
        default="scale",
    )
    rate_amount = fields.Monetary(
        string="Duty Rate (THB)",
        required=True,
        default=1.0,
        currency_field="currency_id",
        help="Stamp duty per base unit, or a fixed duty per instrument",
    )
    base_unit = fields.Monetary(
        string="Base Unit (THB)",
        default=1000.0,
        currency_field="currency_id",
        help="Unit of the instrument value to which the rate applies, e.g. 1,000 THB or 2,000 THB",
    )
    max_amount = fields.Monetary(
        string="Maximum Duty (THB)",
        currency_field="currency_id",
        help="Duty cap per instrument (0 = unlimited)",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    notes = fields.Text(string="Note")
    active = fields.Boolean(default=True)


class StampDuty(models.Model):
    """รายการอากรแสตมป์."""

    _name = "od19.stamp.duty"
    _description = "Stamp Duty (รายการอากรแสตมป์)"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "instrument_date desc, id desc"

    name = fields.Char(
        string="Line Number",
        required=True,
        copy=False,
        default="/",
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="company_id.currency_id",
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Counterparty",
        help="Counterparty Related to the Instrument",
    )
    rate_id = fields.Many2one(
        "od19.stamp.duty.rate",
        string="Instrument Type",
        required=True,
        ondelete="restrict",
    )
    rate_code = fields.Char(
        string="Item No.",
        related="rate_id.code",
        store=True,
    )
    document_reference = fields.Char(string="Instrument Number")
    instrument_date = fields.Date(
        string="Instrument Date",
        required=True,
        default=fields.Date.context_today,
    )
    base_amount = fields.Monetary(
        string="Instrument Value (THB)",
        currency_field="currency_id",
        help="Reference value used to compute duty (rent/service fee/loan amount)",
    )
    duty_amount = fields.Monetary(
        string="Duty Payable (THB)",
        currency_field="currency_id",
        compute="_compute_duty_amount",
        store=True,
        readonly=True,
    )
    state = fields.Selection(
        [
            ("draft", "ร่าง"),
            ("paid", "ปิดอากรแล้ว"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
    )
    note = fields.Html(string="Memo")

    @api.depends("rate_id", "rate_id.rate_type", "rate_id.rate_amount",
                 "rate_id.base_unit", "rate_id.max_amount", "base_amount")
    def _compute_duty_amount(self):
        for rec in self:
            duty = 0.0
            rate = rec.rate_id
            if rate:
                if rate.rate_type == "fixed":
                    duty = rate.rate_amount
                elif rate.base_unit:
                    # A negative instrument value is invalid; clamp it so the
                    # duty can never become negative.
                    base = max(rec.base_amount or 0.0, 0.0)
                    units = math.ceil(base / rate.base_unit)
                    duty = units * rate.rate_amount
                if rate.max_amount and duty > rate.max_amount:
                    duty = rate.max_amount
            rec.duty_amount = duty

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "od19.stamp.duty"
                ) or "/"
        return super().create(vals_list)

    def action_mark_paid(self):
        self.write({"state": "paid"})

    def action_reset_draft(self):
        self.write({"state": "draft"})
