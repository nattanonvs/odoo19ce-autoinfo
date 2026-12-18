# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
"""Layer 4 - surface over-billed documents in the billing summary.

A document whose invoiced amount is greater than its order total is the
symptom of the same line being billed twice (R3). The flag is computed, not
stored, so the summary's SQL view stays untouched; a search method translates
it into a plain domain the audit filter can use.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Tolerance so rounding on the view never trips the flag.
_OD19_OVER_BILL_EPS = 0.01


class Od19ArApBillingSummary(models.Model):
    _inherit = "od19.ar.ap.billing.summary"

    od19_over_billed = fields.Boolean(
        string="Over-billed / เบิ้ลยอด",
        compute="_compute_od19_over_billed",
        search="_search_od19_over_billed",
        help="Set when more was invoiced than the order is worth - a symptom "
        "of the same line having been billed twice.",
    )

    @api.depends("amount_invoiced", "amount_total")
    def _compute_od19_over_billed(self):
        for row in self:
            row.od19_over_billed = (
                row.amount_invoiced - row.amount_total > _OD19_OVER_BILL_EPS
            )

    def _search_od19_over_billed(self, operator, value):
        # The ORM normalises a boolean equality into ``in`` / ``not in`` before
        # dispatching here (``_operator_equal_as_in``), so accept both forms.
        if operator in ("=", "in"):
            wants_over_billed = True
        elif operator in ("!=", "not in"):
            wants_over_billed = False
        else:
            raise UserError(
                _("Unsupported operator for the over-billed filter.")
            )
        # The condition compares two columns, which a domain can not express,
        # so resolve it here and filter by id.
        over_ids = self.search([]).filtered("od19_over_billed").ids
        if wants_over_billed:
            return [("id", "in", over_ids)]
        return [("id", "not in", over_ids)]
