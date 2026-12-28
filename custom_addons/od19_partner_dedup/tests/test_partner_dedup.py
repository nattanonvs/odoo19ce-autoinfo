# Part of Odoo. See LICENSE file for full copyright and licensing details.
import re

from odoo.addons.od19_partner_dedup.models.res_partner import (
    od19_build_tax_key,
    od19_name_similarity,
    od19_normalize_branch,
    od19_normalize_name,
    od19_normalize_vat,
)
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase

# User-facing msgids emitted by ``od19_partner_dedup`` (EN source text).
OD19_PARTNER_DEDUP_MSGIDS = (
    "Duplicate",
    "Check",
    "Possible duplicate partner",
    "Another partner already uses this identity:\n%(names)s\n"
    "Open it to edit, or tick 'Confirmed not a duplicate' with a reason if "
    "these are genuinely different records.",
    "save this partner",
    "Tax ID",
    "A reason is required to confirm that '%(partner)s' is not a duplicate. "
    "Fill in 'Confirmation Reason' and try again.",
    "Merge Duplicate Partners",
)

_PLACEHOLDER = re.compile(r"%\(([^)]+)\)s")


class TestOd19PartnerDedupHelpers(TransactionCase):
    """Pure identity helpers (no database model needed)."""

    def test_build_tax_key_combines_vat_and_branch(self):
        self.assertEqual(
            od19_build_tax_key("0-1055-55555-55-5", "00000"), "0105555555555|00000"
        )
        # A blank branch defaults to the head office (00000).
        self.assertEqual(
            od19_build_tax_key("0105555555555", ""), "0105555555555|00000"
        )
        # A different branch yields a different key -> different branch entity.
        self.assertEqual(
            od19_build_tax_key("0105555555555", "00001"), "0105555555555|00001"
        )
        # An invalid VAT yields no key at all (never blocks).
        self.assertEqual(od19_build_tax_key("", "00000"), "")
        self.assertEqual(od19_build_tax_key("123", "00000"), "")

    def test_normalizers(self):
        self.assertEqual(od19_normalize_vat("0-1055-55555-55-5"), "0105555555555")
        self.assertEqual(od19_normalize_vat("12345"), "")
        self.assertEqual(od19_normalize_branch(" 00001 "), "00001")
        self.assertEqual(od19_normalize_branch("1"), "")
        self.assertEqual(od19_normalize_name("ACME Co., Ltd."), "acmecoltd")

    def test_name_similarity_threshold(self):
        close = od19_name_similarity(
            "Bangkok Trading Co., Ltd.", "Bangkok Tradng Co., Ltd."
        )
        self.assertGreaterEqual(close, 0.85)
        self.assertLess(od19_name_similarity("Alpha", "Omega"), 0.85)


class TestOd19PartnerDedup(TransactionCase):
    """Option B + C behaviour against the ORM (T1-T6, T12)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Partner = cls.env["res.partner"]

    def _partner(self, **kwargs):
        vals = {"name": kwargs.pop("name", "Partner")}
        vals.update(kwargs)
        return self.Partner.create(vals)

    # -- T1 / T12: an exact duplicate is blocked at the server gate ------------
    def test_t1_exact_duplicate_is_blocked(self):
        self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        with self.assertRaises(ValidationError):
            self._partner(
                name="ACME B", vat="0105555555555", branch_code="00000"
            )

    def test_t12_duplicate_blocks_bypass_via_orm(self):
        # A plain ORM ``create`` (as an RPC/import would do) is still gated.
        self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        with self.assertRaises(ValidationError):
            self._partner(name="ACME via RPC", vat="0105555555555")

    # -- T2: a different branch is a different entity -> allowed ---------------
    def test_t2_different_branch_is_allowed(self):
        self._partner(name="ACME Head", vat="0105555555555", branch_code="00000")
        branch = self._partner(
            name="ACME Branch", vat="0105555555555", branch_code="00001"
        )
        self.assertTrue(branch.id)

    # -- T3: confirmed + reason passes and keeps the override trail ------------
    def test_t3_confirmed_with_reason_is_allowed(self):
        self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        dup = self._partner(
            name="ACME A (legacy)",
            vat="0105555555555",
            branch_code="00000",
            od19_dedup_confirmed=True,
            od19_dedup_confirmed_reason="Imported from the old system.",
        )
        self.assertTrue(dup.od19_dedup_confirmed)
        self.assertEqual(dup.od19_dedup_confirmed_by, self.env.user)
        self.assertTrue(dup.od19_dedup_confirmed_date)

    # -- T4: confirming without a reason is blocked ----------------------------
    def test_t4_confirmed_without_reason_is_blocked(self):
        with self.assertRaises(ValidationError):
            self._partner(
                name="Lonely",
                vat="0105555555555",
                branch_code="00000",
                od19_dedup_confirmed=True,
            )

    # -- T5: the onchange returns a non-blocking warning -----------------------
    def test_t5_onchange_returns_warning(self):
        self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        new = self.Partner.new(
            {"name": "ACME B", "vat": "0105555555555", "branch_code": "00000"}
        )
        result = new._od19_onchange_duplicate_warning()
        self.assertTrue(result)
        self.assertIn("warning", result)

    # -- T6: a fuzzy name match is reported as a suspect -----------------------
    def test_t6_fuzzy_name_suspect(self):
        first = self._partner(
            name="Bangkok Trading Co., Ltd.",
            vat="0100000000001",
            branch_code="00000",
        )
        second = self._partner(
            name="Bangkok Tradng Co., Ltd.",
            vat="0100000000002",
            branch_code="00000",
        )
        self.assertIn(second, first._od19_dup_find_suspects())

    # -- Option C: dashboard search + merge wizard -----------------------------
    def test_dashboard_search_finds_suspects(self):
        first = self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        second = self._partner(
            name="ACME B",
            vat="0105555555555",
            branch_code="00000",
            od19_dedup_confirmed=True,
            od19_dedup_confirmed_reason="Legacy duplicate.",
        )
        found = self.Partner.search([("od19_dup_suspect_count", ">", 0)])
        self.assertIn(first, found)
        self.assertIn(second, found)

    def test_merge_action_opens_core_wizard(self):
        first = self._partner(name="ACME A", vat="0105555555555", branch_code="00000")
        second = self._partner(
            name="ACME B",
            vat="0105555555555",
            branch_code="00000",
            od19_dedup_confirmed=True,
            od19_dedup_confirmed_reason="Legacy duplicate.",
        )
        action = first.action_od19_merge_suspects()
        self.assertEqual(action["res_model"], "base.partner.merge.automatic.wizard")
        wizard = self.env["base.partner.merge.automatic.wizard"].browse(
            action["res_id"]
        )
        self.assertIn(first, wizard.partner_ids)
        self.assertIn(second, wizard.partner_ids)


class TestOd19PartnerDedupI18n(TransactionCase):
    """T13: dedup feedback must be served in Thai and English."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._activate_lang("th_TH")

    def _lang_env(self, lang):
        return self.env(context={**self.env.context, "lang": lang})

    def test_dedup_msgids_translate_to_thai(self):
        env_en = self._lang_env("en_US")
        env_th = self._lang_env("th_TH")
        for msgid in OD19_PARTNER_DEDUP_MSGIDS:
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
