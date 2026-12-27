from odoo import _, fields, models


class SaleOrder(models.Model):
    """Settlement smart button on the sale order form.

    The amounts are read from the AR/AP billing summary view so they match
    the report exactly, including the proportional split when one customer
    invoice covers several sale orders. Only posted invoices are counted, so
    draft and cancelled invoices never change the button figures.
    """

    _inherit = "sale.order"

    od19_billing_paid = fields.Monetary(
        string="Collected",
        compute="_compute_od19_billing_settlement",
        currency_field="currency_id",
        help="Gross amount already collected on the customer invoices linked "
        "to this order, split proportionally when one invoice covers several "
        "orders. Only posted invoices are counted.",
    )
    od19_billing_unpaid = fields.Monetary(
        string="Outstanding",
        compute="_compute_od19_billing_settlement",
        currency_field="currency_id",
        help="Gross amount still due on the customer invoices linked to this "
        "order. Only posted invoices are counted.",
    )

    def _compute_od19_billing_settlement(self):
        Summary = self.env["od19.ar.ap.billing.summary"].sudo()
        amounts = {}
        if self.ids:
            for row in Summary.search_read(
                [("document_type", "=", "sale"), ("order_id", "in", self.ids)],
                ["order_id", "amount_paid", "amount_unpaid"],
            ):
                amounts[row["order_id"]] = row
        for order in self:
            data = amounts.get(order.id)
            order.od19_billing_paid = data["amount_paid"] if data else 0.0
            order.od19_billing_unpaid = data["amount_unpaid"] if data else 0.0

    def action_od19_open_billing_documents(self):
        """Open the invoices linked to this order.

        Draft and cancelled invoices are listed too (decorated in the list
        view) so the user can trace them, but only posted ones feed the
        Collected / Outstanding figures on the button.
        """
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
