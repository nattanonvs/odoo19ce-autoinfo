# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import api, fields, models


class AccountPaymentTerm(models.Model):
    _inherit = "account.payment.term"

    od19_term_type = fields.Selection(
        selection=[
            ("receivable", "Receivable (Customer)"),
            ("payable", "Payable (Vendor)"),
            ("both", "Both"),
        ],
        string="Term Side",
        default="both",
        required=True,
        help="Which side of the business this payment term applies to. "
        "Receivable terms are proposed on customer documents, payable terms on "
        "vendor documents, and 'Both' on either side.",
    )

    @api.depends("line_ids.od19_due_formula")
    def _compute_example_preview(self):
        super()._compute_example_preview()
