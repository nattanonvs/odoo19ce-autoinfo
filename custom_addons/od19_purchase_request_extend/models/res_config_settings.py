from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    od19_pr_shortfall_tol_pct = fields.Float(
        related="company_id.od19_pr_shortfall_tol_pct",
        readonly=False,
        string="PR Shortfall Tolerance (%)",
    )
    od19_pr_shortfall_tol_amount = fields.Monetary(
        related="company_id.od19_pr_shortfall_tol_amount",
        readonly=False,
        currency_field="company_currency_id",
        string="PR Shortfall Tolerance (Amount)",
    )
