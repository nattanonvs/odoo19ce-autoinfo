# -*- coding: utf-8 -*-
from odoo import _, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_client_order_ref_date = fields.Date(
        string="Customer Reference Date",
        tracking=True,
        help="Date on which the customer's reference / purchase order "
        "confirmation number (recorded in 'Your Reference') was received.",
    )

    def action_confirm(self):
        self._od19_check_client_order_ref_date()
        return super().action_confirm()

    def _prepare_invoice(self):
        vals = super()._prepare_invoice()
        if self.od19_client_order_ref_date:
            vals["od19_customer_ref_date"] = self.od19_client_order_ref_date
        return vals

    def _od19_check_client_order_ref_date(self):
        """Require a reference date whenever a customer reference is given.

        The customer reference number is the confirmation of their purchase
        order, so the date it was received must be recorded alongside it.
        """
        for order in self:
            if order.client_order_ref and not order.od19_client_order_ref_date:
                raise UserError(
                    _(
                        "Cannot confirm order %s: a customer reference was "
                        "provided ('%s'), so the 'Customer Reference Date' "
                        "must also be filled in."
                    )
                    % (order.display_name, order.client_order_ref)
                )
