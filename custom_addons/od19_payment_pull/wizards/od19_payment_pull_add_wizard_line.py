# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import fields, models


class Od19PaymentPullAddWizardLine(models.TransientModel):
    _name = "od19.payment.pull.add.wizard.line"
    _description = "OD19 Payment Pull Add Bills Wizard Line"

    wizard_id = fields.Many2one(
        "od19.payment.pull.add.wizard",
        string="Wizard",
        required=True,
        ondelete="cascade",
    )
    selected = fields.Boolean(string="Select", default=True)
    move_id = fields.Many2one(
        "account.move",
        string="Document",
        required=True,
        ondelete="cascade",
        readonly=True,
    )
    ref = fields.Char(
        string="Number",
        related="move_id.name",
        readonly=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        related="move_id.partner_id",
        readonly=True,
    )
    invoice_date = fields.Date(
        string="Invoice date",
        related="move_id.invoice_date",
        readonly=True,
    )
    date_due = fields.Date(
        string="Due date",
        related="move_id.invoice_date_due",
        readonly=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="move_id.currency_id",
        readonly=True,
    )
    amount_residual = fields.Monetary(
        string="Residual",
        related="move_id.amount_residual",
        currency_field="currency_id",
        readonly=True,
    )
