# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""T9/T10 — line-sum and total consistency on posted documents (L4).

A posted invoice must be internally consistent:

* the sum of its untaxed line subtotals equals ``amount_untaxed``;
* ``amount_untaxed`` + ``amount_tax`` equals ``amount_total``.

The check runs only on *posted* documents (and at the moment of posting) so it
never disturbs the user while the form is being filled (risk R4). When a
document drifts from its own lines, the shared
:meth:`~od19.validation.mixin._od19_check_arithmetic` helper raises a single
actionable error that answers **What / Where / What-to-do**.
"""

from odoo import _, api, models

# Same "untaxed" display types that ``account.move._compute_amount`` uses when
# it accumulates ``amount_untaxed`` (note: ``cogs`` is intentionally excluded).
_OD19_UNTAXED_DISPLAY_TYPES = (
    "product",
    "rounding",
    "non_deductible_product",
    "non_deductible_product_total",
)


class AccountMove(models.Model):
    _inherit = ["account.move", "od19.validation.mixin"]

    @api.constrains(
        "state", "line_ids", "amount_untaxed", "amount_tax", "amount_total"
    )
    def _od19_check_move_totals(self):
        for move in self:
            if move.state != "posted" or not move.is_invoice(
                include_receipts=True
            ):
                continue
            move._od19_check_arithmetic(
                move._od19_total_checks(),
                _("post this document"),
            )

    def _od19_total_checks(self):
        """Return the arithmetic checks (``label`` / ``expected`` / ``actual``).

        Kept apart from the constraint so the comparison can be unit-tested and
        reused, e.g. by a future consistency report.
        """
        self.ensure_one()
        lines = self.line_ids.filtered(
            lambda line: line.display_type in _OD19_UNTAXED_DISPLAY_TYPES
        )
        subtotal = sum(line.price_subtotal or 0.0 for line in lines)
        return [
            {
                "label": _("Untaxed amount from lines"),
                "expected": subtotal,
                "actual": self.amount_untaxed,
                "section": _("the invoice lines"),
                "fix": _(
                    "correct the line amounts so they add up to the untaxed amount"
                ),
            },
            {
                "label": _("Total"),
                "expected": self.amount_untaxed + self.amount_tax,
                "actual": self.amount_total,
                "section": _("the invoice lines"),
                "fix": _(
                    "fix the tax lines so the untaxed + tax equals the total"
                ),
            },
        ]
