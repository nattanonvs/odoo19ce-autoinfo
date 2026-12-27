# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo.addons.od19_validation.models.od19_validation_mixin import (
    od19_build_error_summary,
    od19_build_single_error,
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
