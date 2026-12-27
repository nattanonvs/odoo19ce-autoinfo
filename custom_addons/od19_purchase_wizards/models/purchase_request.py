# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import _, fields, models
from odoo.exceptions import UserError


class PurchaseRequest(models.Model):
    _inherit = "purchase.request"

    od19_vendor_ref = fields.Char(
        string="Vendor Reference",
        help="Reference number provided by the vendor for this purchase request.",
    )
    od19_your_ref = fields.Char(
        string="Your Reference",
        help="Your reference number for this purchase request.",
    )

    def button_to_approve(self):
        """Require a vendor and a unit price on every line before submission."""
        self._od19_check_supplier_and_price()
        return super().button_to_approve()

    def _od19_check_supplier_and_price(self):
        """Block submission while any line lacks a vendor or a unit price."""
        self.ensure_one()
        missing = self.line_ids.filtered(
            lambda line: not line.supplier_id or not line.od19_price_unit
        )
        if not missing:
            return
        labels = [
            line.product_id.display_name or line.name or _("a line")
            for line in missing
        ]
        raise UserError(
            _(
                "Please set a vendor and a unit price on every line before "
                "submitting for approval. Incomplete: %s"
            )
            % ", ".join(labels)
        )
