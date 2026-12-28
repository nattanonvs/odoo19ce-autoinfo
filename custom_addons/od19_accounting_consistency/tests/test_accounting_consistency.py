# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo.addons.od19_accounting_consistency.models.account_payment import (
    od19_build_payment_mismatch_warning,
)
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon

# User-facing msgids emitted by ``od19_accounting_consistency`` (EN source).
OD19_ACCOUNTING_CONSISTENCY_MSGIDS = (
    "post this document",
    "Untaxed amount from lines",
    "the invoice lines",
    "correct the line amounts so they add up to the untaxed amount",
    "fix the tax lines so the untaxed + tax equals the total",
    "Total",
    "The paid amount %(amount)s differs from the expected %(expected)s "
    "(invoice residual %(residual)s \u2212 withholding %(wht)s) for "
    "%(documents)s. A partial payment is allowed, but please double-check "
    "the amount before reconciling.",
)

_PLACEHOLDER = re.compile(r"%\(([^)]+)\)s")


@tagged("post_install", "-at_install")
class TestAccountingConsistency(AccountTestInvoicingCommon):
    """T9/T10 (L4): posted documents must agree with their own lines.
    T11 (L3): a payment that drifts from the invoice residual only warns."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bank_journal = cls.company_data["default_journal_bank"]

    def _post_simple_invoice(self, price=1000.0):
        return self._create_invoice_one_line(
            product_id=self.product_a.id,
            price_unit=price,
            post=True,
        )

    def _make_payment(self, invoice, amount):
        return self.env["account.payment"].create(
            {
                "payment_type": "inbound",
                "partner_type": "customer",
                "partner_id": self.partner_a.id,
                "amount": amount,
                "journal_id": self.bank_journal.id,
                "invoice_ids": [Command.set(invoice.ids)],
            }
        )

    # -- T9: amount_total must equal untaxed + tax -----------------------------
    def test_t9_total_mismatch_blocks(self):
        invoice = self._post_simple_invoice()
        with self.assertRaises(UserError) as caught:
            invoice.write({"amount_total": invoice.amount_total + 100.0})
        self.assertIn("Total", str(caught.exception))

    # -- T10: amount_untaxed must equal the sum of the line subtotals ----------
    def test_t10_untaxed_mismatch_blocks(self):
        invoice = self._post_simple_invoice()
        with self.assertRaises(UserError) as caught:
            invoice.write({"amount_untaxed": invoice.amount_untaxed + 100.0})
        self.assertIn("Untaxed amount from lines", str(caught.exception))

    def test_post_consistent_invoice_is_allowed(self):
        invoice = self._post_simple_invoice()
        self.assertEqual(invoice.state, "posted")

    def test_draft_mismatch_is_not_blocked(self):
        """R4: a draft document must never be disturbed while being filled."""
        invoice = self._create_invoice(move_type="out_invoice")
        invoice.amount_total = invoice.amount_total + 100.0
        self.assertEqual(invoice.state, "draft")

    # -- T11: payment amount vs invoice residual (L3 warning) ------------------
    def test_t11_amount_mismatch_returns_warning(self):
        invoice = self._post_simple_invoice(price=1000.0)
        payment = self._make_payment(invoice, amount=300.0)
        self.assertTrue(payment._od19_check_payment_amount())
        result = payment.action_post()
        self.assertEqual(result.get("tag"), "display_notification")

    def test_t11_matching_amount_does_not_warn(self):
        invoice = self._post_simple_invoice(price=1000.0)
        payment = self._make_payment(invoice, amount=invoice.amount_residual)
        self.assertFalse(payment._od19_check_payment_amount())

    def test_t11_expected_uses_wht_when_available(self):
        if "od19_wht_amount" not in self.env["account.payment"]._fields:
            self.skipTest("od19_accounting_features is not installed")
        invoice = self._post_simple_invoice(price=1000.0)
        payment = self._make_payment(invoice, amount=1000.0)
        payment.od19_wht_amount = 30.0
        # expected = residual (1000) - WHT (30) = 970 != 1000 -> warn
        self.assertTrue(payment._od19_check_payment_amount())


class TestAccountingConsistencyHelpers(AccountTestInvoicingCommon):
    """Pure message builders (no posting needed)."""

    def test_payment_warning_names_the_amounts(self):
        message = od19_build_payment_mismatch_warning(
            300.0, 1000.0, 1000.0, 0.0, "INV/2026/00001"
        )
        self.assertIn("300.00", message)
        self.assertIn("1000.00", message)
        self.assertIn("INV/2026/00001", message)


class TestAccountingConsistencyI18n(AccountTestInvoicingCommon):
    """T13: accounting feedback must be served in Thai and English."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("th_TH")

    def _lang_env(self, lang):
        return self.env(context={**self.env.context, "lang": lang})

    def test_msgids_translate_to_thai(self):
        env_en = self._lang_env("en_US")
        env_th = self._lang_env("th_TH")
        for msgid in OD19_ACCOUNTING_CONSISTENCY_MSGIDS:
            with self.subTest(msgid=msgid):
                self.assertEqual(env_en._(msgid), msgid)
                thai = env_th._(msgid)
                self.assertTrue(thai, "missing Thai translation for %r" % msgid)
                self.assertNotEqual(thai, msgid, "untranslated msgid: %r" % msgid)
                self.assertEqual(
                    sorted(_PLACEHOLDER.findall(thai)),
                    sorted(_PLACEHOLDER.findall(msgid)),
                    "placeholder mismatch in Thai translation of %r" % msgid,
                )
