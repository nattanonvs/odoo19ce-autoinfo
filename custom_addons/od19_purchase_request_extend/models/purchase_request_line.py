from odoo import fields, models


class PurchaseRequestLine(models.Model):
    _inherit = "purchase.request.line"

    od19_justification = fields.Text(
        string="Line Justification",
    )
    od19_asset_id = fields.Many2one(
        comodel_name="account.asset",
        string="Related Asset",
        ondelete="set null",
        help="If this line relates to an existing asset",
    )
