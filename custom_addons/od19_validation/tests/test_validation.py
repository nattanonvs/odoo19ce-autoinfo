# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo.addons.od19_validation.models.od19_validation_mixin import (
    od19_build_duplicate_error,
    od19_build_error_summary,
    od19_build_mismatch_error,
    od19_build_mismatch_summary,
    od19_build_single_error,
    od19_format_amount,
    od19_missing_problem,
)
from odoo.tests.common import TransactionCase

# Validation msgids emitted by ``od19.validation.mixin`` (the EN source text).
# They are authored in English and translated through ``i18n/th.po``.
OD19_VALIDATION_MSGIDS = (
    "%(field)s is missing.",
    "Cannot %(action)s because %(problem)s. "
    "Go to %(section)s \u203a %(field)s, then %(fix)s and try again.",
    "Cannot %(action)s because %(count)s required fields are missing:",
    "\u2022 %(problem)s \u2014 go to %(section)s \u203a %(field)s, then %(fix)s.",
    "the form",
    "fill in the required information",
    "Warning",
    "Cannot %(action)s because %(field)s '%(value)s' is already used by "
    "%(existing)s. Open that record and edit it, or tick "
    "'Confirmed not a duplicate' with a reason, then try again.",
    "Cannot %(action)s because %(label)s is %(actual)s but should be "
    "%(expected)s (off by %(diff)s). Go to %(section)s, then %(fix)s and "
    "try again.",
    "Cannot %(action)s because %(count)s amounts do not match the document:",
    "\u2022 %(label)s is %(actual)s but should be %(expected)s (off by %(diff)s) \u2014 go to %(section)s, then %(fix)s.",
    "correct the amount so it matches the document",
)

_PLACEHOLDER = re.compile(r"%\(([^)]+)\)s")


class TestOd19ValidationMessages(TransactionCase):
    """Unit tests for the P2 validation helper (OD19 Feedback Standard §8).

    The message builders are pure functions, so these tests need no database
    model and run under the standard ``run-tests.ps1`` update path.
    """

    # -- L4/L5: single error answers What / Where / What-to-do ----------------
    def test_single_error_answers_what_where_and_todo(self):
        message = od19_build_single_error(
            "post this advance",
            "Journal",
            "Accounting \u203a Journal",
            "select a journal",
        )
        # What is wrong?
        self.assertIn("post this advance", message)
        self.assertIn("Journal is missing", message)
        # Where?
        self.assertIn("Accounting \u203a Journal", message)
        # What should I do?
        self.assertIn("select a journal", message)
        self.assertIn("try again", message)

    def test_single_error_uses_safe_defaults(self):
        message = od19_build_single_error("post this record", "Amount")
        self.assertIn("the form", message)
        self.assertIn("fill in the required information", message)

    # -- T10: Error Summary names every missing field -------------------------
    def test_summary_lists_every_missing_field(self):
        items = [
            {"label": "Amount", "section": "General \u203a Amount"},
            {"label": "Partner", "section": "General \u203a Partner"},
        ]
        message = od19_build_error_summary("post this record", items)
        self.assertIn("2 required fields are missing", message)
        self.assertIn("Amount is missing", message)
        self.assertIn("Partner is missing", message)
        self.assertIn("General \u203a Amount", message)
        self.assertIn("General \u203a Partner", message)

    def test_summary_lines_are_actionable(self):
        message = od19_build_error_summary("post this record", [{"label": "Amount"}])
        self.assertIn("\u2022", message)
        self.assertIn("Amount is missing", message)
        self.assertIn("fill in the required information", message)

    # -- Standard §8.2: forbid generic / non-actionable messages --------------
    def test_no_generic_messages(self):
        message = od19_build_single_error("post this record", "Amount")
        for forbidden in ("\u0e02\u0e49\u0e2d\u0e21\u0e39\u0e25\u0e44\u0e21\u0e48\u0e04\u0e23\u0e1a", "Invalid Data", "Validation Error"):
            self.assertNotIn(forbidden, message)

    def test_missing_problem_is_explicit(self):
        self.assertEqual(od19_missing_problem("Cost Center"), "Cost Center is missing.")

    # -- L3: warning is a non-blocking notification ---------------------------
    def test_warn_builds_non_blocking_notification(self):
        action = self.env["od19.validation.mixin"]._od19_warn("No attachment yet.")
        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "display_notification")
        self.assertEqual(action["params"]["type"], "warning")
        self.assertEqual(action["params"]["message"], "No attachment yet.")
        self.assertFalse(action["params"]["sticky"])


class TestOd19ValidationI18n(TransactionCase):
    """T14 (integration): validation feedback must appear in Thai and English.

    Validation messages are authored as EN msgids and translated through
    ``i18n/th.po`` (Language Standard). This test toggles the environment
    language and asserts that every validation msgid is served in both
    languages -- the P6 gate ("toggle TH/EN pass").
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("th_TH")

    def _lang_env(self, lang):
        return self.env(context={**self.env.context, "lang": lang})

    def test_validation_msgids_translate_to_thai(self):
        env_en = self._lang_env("en_US")
        env_th = self._lang_env("th_TH")
        for msgid in OD19_VALIDATION_MSGIDS:
            with self.subTest(msgid=msgid):
                # en_US is the source of truth -> msgid returned unchanged.
                self.assertEqual(env_en._(msgid), msgid)
                # Thai must be translated (po present, non-empty, not the source).
                thai = env_th._(msgid)
                self.assertTrue(thai, "missing Thai translation for %r" % msgid)
                self.assertNotEqual(thai, msgid, "untranslated msgid: %r" % msgid)
                # Placeholders must survive translation for %-formatting to work.
                self.assertEqual(
                    sorted(_PLACEHOLDER.findall(thai)),
                    sorted(_PLACEHOLDER.findall(msgid)),
                    "placeholder mismatch in Thai translation of %r" % msgid,
                )

    def test_warning_notification_toggles_th_and_en(self):
        mixin = self.env["od19.validation.mixin"]
        en = mixin.with_context(lang="en_US")._od19_warn("Please review.")
        th = mixin.with_context(lang="th_TH")._od19_warn("Please review.")
        self.assertEqual(en["params"]["title"], "Warning")
        self.assertEqual(th["params"]["title"], "\u0e04\u0e33\u0e40\u0e15\u0e37\u0e2d\u0e19")


class TestOd19ValidationDuplicateAndArithmetic(TransactionCase):
    """Unit tests for the duplicate + arithmetic builders (P1 extension)."""

    # -- duplicate (What / Where / What-to-do) --------------------------------
    def test_duplicate_error_is_actionable(self):
        message = od19_build_duplicate_error(
            "create this partner",
            "Tax ID",
            "0105555555555",
            "ACME Co., Ltd.",
        )
        # What is wrong?
        self.assertIn("create this partner", message)
        self.assertIn("Tax ID '0105555555555'", message)
        # Where? (which existing record holds it)
        self.assertIn("ACME Co., Ltd.", message)
        # What should I do?
        self.assertIn("Confirmed not a duplicate", message)
        self.assertIn("try again", message)

    # -- arithmetic mismatch --------------------------------------------------
    def test_mismatch_error_names_expected_and_actual(self):
        message = od19_build_mismatch_error(
            "post this invoice", "Total", 1070.00, 1000.00
        )
        self.assertIn("post this invoice", message)
        self.assertIn("Total", message)
        self.assertIn("1,000.00", message)
        self.assertIn("1,070.00", message)
        self.assertIn("70.00", message)  # the difference
        self.assertIn("try again", message)

    def test_mismatch_error_uses_safe_defaults(self):
        message = od19_build_mismatch_error("save this record", "Subtotal", 100, 90)
        self.assertIn("the form", message)
        self.assertIn("correct the amount so it matches the document", message)

    def test_mismatch_summary_lists_every_amount(self):
        items = [
            {"label": "Untaxed", "expected": 100.0, "actual": 90.0},
            {"label": "Total", "expected": 107.0, "actual": 100.0},
        ]
        message = od19_build_mismatch_summary("post this invoice", items)
        self.assertIn("2 amounts do not match the document", message)
        self.assertIn("Untaxed", message)
        self.assertIn("Total", message)
        self.assertIn("\u2022", message)

    def test_format_amount(self):
        self.assertEqual(od19_format_amount(1234.5), "1,234.50")
        self.assertEqual(od19_format_amount(0), "0.00")
