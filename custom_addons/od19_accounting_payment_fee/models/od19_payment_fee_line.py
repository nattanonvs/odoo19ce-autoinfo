# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Od19PaymentFeeLine(models.Model):
    _name = "od19.payment.fee.line"
    _description = "Payment Fee Line"
    _check_company_auto = True
    _inherit = ["analytic.mixin"]
    _order = "id"

    payment_id = fields.Many2one(
        comodel_name="account.payment",
        string="Payment",
        required=True,
        index=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        string="Company",
        related="payment_id.company_id",
        store=True,
        readonly=True,
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        string="Currency",
        related="payment_id.currency_id",
        store=True,
        readonly=True,
    )
    name = fields.Char(
        string="Description",
        required=True,
    )
    account_id = fields.Many2one(
        comodel_name="account.account",
        string="Fee Account",
        required=True,
        ondelete="restrict",
        domain="[('account_type', 'in', ('expense', 'expense_direct_cost'))]",
        check_company=True,
    )
    percent = fields.Float(
        string="Percent",
        digits=(5, 2),
        help="Specify a percentage to compute the fee amount from the net received amount before deducting the fee (amount - WHT); if not specified, the manually entered amount is used",
    )
    amount = fields.Monetary(
        string="Amount",
        currency_field="currency_id",
        compute="_compute_amount",
        store=True,
        readonly=False,
        help="Fee amount; computed from the percentage when specified, otherwise entered manually",
    )
    is_profit = fields.Boolean(
        string="Profit",
        help="Enable when this fee is income received by the company (e.g. an extra service charge collected from the customer) instead of an expense",
    )

    @api.depends(
        "percent",
        "payment_id.amount",
        "payment_id.od19_wht_amount",
        "payment_id.currency_id",
    )
    def _compute_amount(self):
        for line in self:
            if line.percent and line.payment_id:
                base = (line.payment_id.amount or 0.0) - (
                    line.payment_id.od19_wht_amount or 0.0
                )
                line.amount = line.currency_id.round(base * line.percent / 100.0)

    @api.constrains("amount")
    def _check_amount(self):
        for line in self:
            if line.amount < 0:
                raise ValidationError(_(
                    "Cannot save this fee line because the Amount cannot be "
                    "negative. Go to the Fees tab, set the Amount to zero or a "
                    "positive value \u2014 tick Profit if this fee is income "
                    "the company earns \u2014 then try again."
                ))
