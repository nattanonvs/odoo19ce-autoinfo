# -*- coding: utf-8 -*-
from odoo import _, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    od19_customer_ref_date = fields.Date(
        string="Customer Reference Date",
        tracking=True,
        help="Date on which the customer's reference or purchase order "
        "confirmation number (recorded in the 'Customer Reference' field) "
        "was received.",
    )

    def _post(self, soft=True):
        self._od19_check_customer_ref_date()
        return super()._post(soft=soft)

    def _od19_requires_customer_ref_date(self):
        """Whether this move must carry a customer reference date.

        Only customer invoices / credit notes whose 'Customer Reference'
        really comes from the customer require the matching date. Core
        ``sale._prepare_invoice`` sets ``ref`` to ``client_order_ref or
        order.name``; when no customer reference exists, the raw sale order
        name ends up in ``ref`` (and in ``invoice_origin``) and must not
        trigger the requirement.
        """
        self.ensure_one()
        if self.move_type not in ("out_invoice", "out_refund"):
            return False
        if not self.ref:
            return False
        return self.ref != self.invoice_origin

    def _od19_check_customer_ref_date(self):
        """Require a reference date whenever a customer reference is given."""
        for move in self:
            if (
                move._od19_requires_customer_ref_date()
                and not move.od19_customer_ref_date
            ):
                raise UserError(
                    _(
                        "Cannot post %(move)s: a customer reference was "
                        "provided ('%(ref)s'), so the 'Customer Reference "
                        "Date' must also be filled in."
                    )
                    % {"move": move.display_name, "ref": move.ref}
                )
