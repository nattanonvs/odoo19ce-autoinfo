from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    od19_pr_shortfall_tol_pct = fields.Float(
        string="PR Shortfall Tolerance (%)",
        default=10.0,
        help="Maximum percentage of the purchase request total value that may be "
        "left unpurchased when closing the request without a manager approval. "
        "A close is allowed without a manager when the shortfall stays within "
        "EITHER this percentage OR the amount ceiling below.",
    )
    od19_pr_shortfall_tol_amount = fields.Monetary(
        string="PR Shortfall Tolerance (Amount)",
        default=0.0,
        currency_field="currency_id",
        help="Maximum absolute value (in company currency) of the shortfall that "
        "may be closed without a manager approval. Acts as a safety floor for "
        "small amounts.",
    )
