# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""T11 — paid amount against the invoice residual (L3).

When a payment is posted while linked to invoices, the amount paid should
usually equal the open residual of those invoices (minus any withholding tax).
A different amount is legitimate for a partial payment, so this guard only
*warns* (non-blocking, L3) and lists the amounts involved so the user can
double-check before reconciling.

The withholding-tax amount is optional: it is provided by
``od19_accounting_features`` when that module is installed, and treated as
zero otherwise.
"""

from odoo import _, models


def _od19_format_amount(value):
    """Format an amount for a user-facing message (2 decimals)."""
    return "%.2f" % (value or 0.0)


def od19_build_payment_mismatch_warning(
    amount, expected, residual, wht_amount, documents
):
    """Build the non-blocking warning shown when a payment amount drifts.

    Answers What / Where / What-to-do without blocking: it names the amounts
    and explains that a partial payment is allowed.
    """
    return _(
        "The paid amount %(amount)s differs from the expected %(expected)s "
        "(invoice residual %(residual)s \u2212 withholding %(wht)s) for "
        "%(documents)s. A partial payment is allowed, but please double-check "
        "the amount before reconciling."
    ) % {
        "amount": _od19_format_amount(amount),
        "expected": _od19_format_amount(expected),
        "residual": _od19_format_amount(residual),
        "wht": _od19_format_amount(wht_amount),
        "documents": documents,
    }


class AccountPayment(models.Model):
    _inherit = ["account.payment", "od19.validation.mixin"]

    def action_post(self):
        result = super().action_post()
        warning = self._od19_check_payment_amount()
        if warning:
            return self._od19_warn(warning, sticky=True)
        return result

    def _od19_wht_amount(self):
        """Withholding-tax amount of the payment.

        Provided by ``od19_accounting_features`` when installed; ``0.0``
        otherwise so this module works standalone.
        """
        self.ensure_one()
        if "od19_wht_amount" in self._fields:
            return self.od19_wht_amount or 0.0
        return 0.0

    def _od19_check_payment_amount(self):
        """Return a non-blocking warning when a payment drifts from its
        invoices' residual (minus withholding tax), or ``None`` when fine (L3).
        """
        messages = []
        for payment in self:
            invoices = payment.invoice_ids
            if not invoices:
                continue
            residual = sum(invoices.mapped("amount_residual"))
            wht_amount = payment._od19_wht_amount()
            expected = residual - wht_amount
            if abs(payment.amount - expected) <= 0.005:
                continue
            messages.append(
                od19_build_payment_mismatch_warning(
                    payment.amount,
                    expected,
                    residual,
                    wht_amount,
                    ", ".join(invoices.mapped("name")),
                )
            )
        return "\n".join(messages) if messages else None
