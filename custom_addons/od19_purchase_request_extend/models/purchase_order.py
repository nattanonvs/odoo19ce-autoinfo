from odoo import models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def button_confirm(self):
        result = super().button_confirm()
        # Once a purchase order linked to an approved request is confirmed,
        # the request moves to "In progress" on its own. Closing the request
        # (Done) stays a human decision handled in button_done.
        requests = (
            self.order_line.mapped("purchase_request_lines").mapped("request_id")
        )
        requests.sudo().filtered(lambda r: r.state == "approved").write(
            {"state": "in_progress"}
        )
        return result
