# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo.addons.od19_reference_guard.models.od19_reference_mixin import (
    od19_build_reference_error,
    od19_reference_duplicate_problem,
    od19_reference_format_problem,
)
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase

# User-facing msgids emitted by ``od19_reference_guard`` (EN source text).
OD19_REFERENCE_GUARD_MSGIDS = (
    "save this partner",
    "save this record",
    "%(field)s '%(value)s' does not match the required format %(pattern)s",
    "%(field)s '%(value)s' is already used by %(existing)s",
    "Cannot %(action)s because %(problem)s. Go to %(section)s \u203a "
    "%(field)s, then %(fix)s and try again.",
    "Cannot %(action)s because %(count)s reference values are not valid:",
    "\u2022 %(problem)s \u2014 go to %(section)s \u203a %(field)s, "
    "then %(fix)s.",
    "The format pattern of rule '%(name)s' is not a valid regular expression: "
    "%(error)s",
)

_PLACEHOLDER = re.compile(r"%\(([^)]+)\)s")


class TestOd19ReferenceGuardHelpers(TransactionCase):
    """Pure message builders (no database model needed)."""

    def test_format_problem_mentions_field_and_value(self):
        message = od19_reference_format_problem("Reference", "abc", r"^\d+$")
        self.assertIn("Reference", message)
        self.assertIn("abc", message)

    def test_duplicate_problem_mentions_existing(self):
        message = od19_reference_duplicate_problem("Reference", "X1", "ACME Co")
        self.assertIn("X1", message)
        self.assertIn("ACME Co", message)

    def test_build_reference_error_single(self):
        message = od19_build_reference_error(
            "save this partner",
            [{"label": "Reference", "problem": "Reference 'X1' is bad"}],
        )
        self.assertIn("save this partner", message)
        self.assertIn("Reference 'X1' is bad", message)

    def test_build_reference_error_many(self):
        message = od19_build_reference_error(
            "save this partner",
            [
                {"label": "Reference", "problem": "a"},
                {"label": "Company ID", "problem": "b"},
            ],
        )
        self.assertIn("2 reference values are not valid", message)


class TestOd19ReferenceGuard(TransactionCase):
    """Registry enforcement against the ORM (T7, T8, T12)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Partner = cls.env["res.partner"]

    def _partner(self, **kwargs):
        vals = {"name": kwargs.pop("name", "Partner")}
        vals.update(kwargs)
        return self.Partner.create(vals)

    # -- T7: company_registry is unique globally -------------------------------
    def test_t7_company_registry_global_duplicate_is_blocked(self):
        self._partner(
            name="A Co", is_company=True, company_registry="0105550000001"
        )
        with self.assertRaises(UserError):
            self._partner(
                name="B Co", is_company=True, company_registry="0105550000001"
            )

    def test_t7b_company_registry_blocks_across_companies(self):
        other = self.env["res.company"].create({"name": "Other Company"})
        self._partner(
            name="A Co", is_company=True, company_registry="0105550000002"
        )
        with self.assertRaises(UserError):
            self._partner(
                name="B Co",
                is_company=True,
                company_registry="0105550000002",
                company_id=other.id,
            )

    # -- T8: ref is unique per company ----------------------------------------
    def test_t8_ref_company_scope_allows_across_companies(self):
        other = self.env["res.company"].create({"name": "Other Company"})
        self._partner(name="A", ref="VEND-001")
        second = self._partner(name="B", ref="VEND-001", company_id=other.id)
        self.assertTrue(second.id)

    def test_t8b_ref_company_scope_blocks_same_company(self):
        self._partner(name="A", ref="VEND-002")
        with self.assertRaises(UserError):
            self._partner(name="B", ref="VEND-002")

    # -- format rules ----------------------------------------------------------
    def test_format_pattern_blocks_invalid_value(self):
        self.env["od19.reference.rule"].create(
            {
                "name": "Partner Ref Format",
                "model_name": "res.partner",
                "field_name": "ref",
                "label": "Reference",
                "unique_scope": "none",
                "format_pattern": r"^[A-Z]{3}-\d{3}$",
            }
        )
        good = self._partner(name="Good", ref="ABC-123")
        self.assertTrue(good.id)
        with self.assertRaises(UserError):
            self._partner(name="Bad", ref="abc")

    def test_invalid_regex_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env["od19.reference.rule"].create(
                {
                    "name": "Bad Regex",
                    "model_name": "res.partner",
                    "field_name": "ref",
                    "format_pattern": "(",
                }
            )

    def test_disabled_rule_does_not_block(self):
        self.env.ref("od19_reference_guard.rule_partner_ref").active = False
        self._partner(name="A", ref="DUP-1")
        second = self._partner(name="B", ref="DUP-1")
        self.assertTrue(second.id)

    # -- T12: bypass through a plain ORM create is still gated -----------------
    def test_t12_bypass_via_orm_is_blocked(self):
        self._partner(name="A", ref="RPC-1")
        with self.assertRaises(UserError):
            self.Partner.create({"name": "B", "ref": "RPC-1"})


class TestOd19ReferenceGuardI18n(TransactionCase):
    """T13: reference feedback must be served in Thai and English."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("th_TH")

    def _lang_env(self, lang):
        return self.env(context={**self.env.context, "lang": lang})

    def test_reference_msgids_translate_to_thai(self):
        env_en = self._lang_env("en_US")
        env_th = self._lang_env("th_TH")
        for msgid in OD19_REFERENCE_GUARD_MSGIDS:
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
