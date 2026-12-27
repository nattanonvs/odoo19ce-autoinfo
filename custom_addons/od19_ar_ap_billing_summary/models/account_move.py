from odoo import api, fields, models


class AccountMove(models.Model):
    """Flag invoices/bills that feed the order settlement figures.

    Used by the drill-down list opened from the sale/purchase order smart
    button to make it explicit that draft and cancelled documents are shown
    for traceability but excluded from the Collected / Outstanding totals.
    """

    _inherit = "account.move"

    od19_counted_in_order_settlement = fields.Boolean(
        string="Counted",
        compute="_compute_od19_counted_in_order_settlement",
        help="Posted documents are counted in the order's collected and "
        "outstanding figures. Draft and cancelled ones are not.",
    )

    @api.depends("state")
    def _compute_od19_counted_in_order_settlement(self):
        for move in self:
            move.od19_counted_in_order_settlement = move.state == "posted"
