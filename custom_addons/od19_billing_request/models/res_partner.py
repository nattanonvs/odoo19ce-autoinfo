from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    od19_ar_billing_mode = fields.Selection(
        [
            ("default", "Use Company Default"),
            ("direct", "Direct"),
            ("two_step", "Two Step"),
        ],
        string="AR Billing Mode",
        default="default",
    )
