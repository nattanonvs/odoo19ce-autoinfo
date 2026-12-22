from odoo import _, fields, models


class PurchaseOrder(models.Model):
    """Settlement smart button on the purchase order form.

    Mirrors ``sale.order``: the figures come from the AR/AP billing summary
    view (proportional split, posted bills only) so the button agrees with the
    report.
    """

    _inherit = "purchase.order"

    od19_billing_paid = fields.Monetary(
        string="Paid",
        compute="_compute_od19_billing_settlement",
        currency_field="currency_id",
        help="Gross amount already paid on the vendor bills linked to this "
        "order, split proportionally when one bill covers several orders. "
        "Only posted bills are counted.",
    )
    od19_billing_unpaid = fields.Monetary(
        string="Unpaid",
        compute="_compute_od19_billing_settlement",
        currency_field="currency_id",
        help="Gross amount still due on the vendor bills linked to this "
        "order. Only posted bills are counted.",
    )

    def _compute_od19_billing_settlement(self):
        Summary = self.env["od19.ar.ap.billing.summary"].sudo()
        amounts = {}
        if self.ids:
            for row in Summary.search_read(
                [
                    ("document_type", "=", "purchase"),
                    ("order_id", "in", self.ids),
                ],
                ["order_id", "amount_paid", "amount_unpaid"],
            ):
                amounts[row["order_id"]] = row
        for order in self:
            data = amounts.get(order.id)
            order.od19_billing_paid = data["amount_paid"] if data else 0.0
            order.od19_billing_unpaid = data["amount_unpaid"] if data else 0.0

    def action_od19_open_billing_documents(self):
        """Open the vendor bills linked to this order (draft/cancelled shown
        but not counted)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Bills"),
            "res_model": "account.move",
            "view_mode": "list,form",
            "views": [
                (
                    self.env.ref(
                        "od19_ar_ap_billing_summary."
                        "view_od19_order_bills_list"
                    ).id,
                    "list",
                ),
                (False, "form"),
            ],
            "domain": [("id", "in", self.invoice_ids.ids)],
            "context": {"create": False},
        }
