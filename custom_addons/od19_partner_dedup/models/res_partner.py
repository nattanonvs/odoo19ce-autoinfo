# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""Thai-Tax-ID partner de-duplication (Option B + C).

The identity of a Thai partner is *(13-digit Tax ID) + (5-digit branch code)*.
Two partners sharing that key are the same legal entity and must not be created
twice; two partners sharing the Tax ID but with a *different* branch are
different branches and must never be blocked.

* **Option B (warn + confirm):** an ``onchange`` warns as soon as an identity
  value is entered (non-blocking, L1) and a ``constrains`` blocks an exact
  duplicate unless the user ticked *"Confirmed not a duplicate"* with a reason
  (L4), keeping an override trail (``by / date / reason``).
* **Option C (full suite):** a fuzzy suspect finder, a merge button that reuses
  the core ``base.partner.merge.automatic.wizard`` (never modified) and a
  duplicate dashboard action.

All message building reuses the actionable builders from ``od19_validation`` so
every blocking error answers **What / Where / What-to-do**.
"""

import re
import unicodedata
from difflib import SequenceMatcher

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.od19_validation.models.od19_validation_mixin import (
    od19_build_duplicate_error,
)

_DIGITS = re.compile(r"\D")
DEFAULT_BRANCH = "00000"
FUZZY_THRESHOLD = 0.85


# ---------------------------------------------------------------------------
# Pure identity helpers (unit-testable without a database)
# ---------------------------------------------------------------------------

def od19_normalize_vat(vat):
    """Return the 13-digit Tax ID, or '' when it is not a valid Thai VAT."""
    digits = _DIGITS.sub("", vat or "")
    return digits if len(digits) == 13 else ""


def od19_normalize_branch(branch_code):
    """Return the 5-digit branch code, or '' when it is malformed."""
    code = (branch_code or "").strip()
    return code if len(code) == 5 and code.isdigit() else ""


def od19_build_tax_key(vat, branch_code):
    """Build ``vat13|branch5``; '' when no usable Tax ID is present.

    A missing branch defaults to ``00000`` (head office) so a partner that
    leaves the branch empty still collides with the head office record.
    """
    vat13 = od19_normalize_vat(vat)
    if not vat13:
        return ""
    return "%s|%s" % (vat13, od19_normalize_branch(branch_code) or DEFAULT_BRANCH)


def od19_normalize_name(name):
    """Fold a name to a comparable key (case/diacritics/punctuation free)."""
    text = unicodedata.normalize("NFKC", name or "").lower()
    return "".join(char for char in text if char.isalnum())


def od19_name_similarity(name_a, name_b):
    """Return a 0..1 similarity ratio between two (blank-normalised) names."""
    first = od19_normalize_name(name_a)
    second = od19_normalize_name(name_b)
    if not first or not second:
        return 0.0
    return SequenceMatcher(None, first, second).ratio()


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

class ResPartner(models.Model):
    _inherit = ["res.partner", "od19.validation.mixin"]

    od19_dup_tax_key = fields.Char(
        string="Tax Identity Key",
        compute="_compute_od19_dup_keys",
        store=True,
        index=True,
        compute_sudo=True,
        help="vat13|branch5 — partners sharing this key are the same entity.",
    )
    od19_dup_name_key = fields.Char(
        string="Name Key",
        compute="_compute_od19_dup_keys",
        store=True,
        index=True,
        compute_sudo=True,
        help="Normalised partner name used for fuzzy duplicate search.",
    )
    od19_dup_suspect_count = fields.Integer(
        string="Duplicate Suspects",
        compute="_compute_od19_dup_risk",
        search="_search_od19_dup_suspect_count",
        compute_sudo=True,
    )
    od19_dup_risk_label = fields.Char(
        string="Duplicate Risk",
        compute="_compute_od19_dup_risk",
        compute_sudo=True,
    )
    od19_dedup_confirmed = fields.Boolean(
        string="Confirmed not a duplicate",
        help="Tick only when this partner really shares its identity key with "
        "another record on purpose (e.g. a legitimate separate branch).",
    )
    od19_dedup_confirmed_reason = fields.Text(
        string="Confirmation Reason",
        help="Required when 'Confirmed not a duplicate' is ticked.",
    )
    od19_dedup_confirmed_by = fields.Many2one(
        comodel_name="res.users",
        string="Confirmed By",
        readonly=True,
    )
    od19_dedup_confirmed_date = fields.Datetime(
        string="Confirmed On",
        readonly=True,
    )

    # -- computes -------------------------------------------------------------

    @api.depends("vat", "branch_code", "name", "tax_name")
    def _compute_od19_dup_keys(self):
        for partner in self:
            partner.od19_dup_tax_key = od19_build_tax_key(
                partner.vat, partner.branch_code
            )
            partner.od19_dup_name_key = od19_normalize_name(
                partner.tax_name or partner.name
            )

    @api.depends("od19_dup_tax_key", "od19_dup_name_key")
    def _compute_od19_dup_risk(self):
        for partner in self:
            suspects = partner._od19_dup_find_suspects()
            partner.od19_dup_suspect_count = len(suspects)
            exact = bool(partner.od19_dup_tax_key) and bool(
                suspects.filtered(
                    lambda other: other.od19_dup_tax_key
                    == partner.od19_dup_tax_key
                )
            )
            if exact:
                partner.od19_dup_risk_label = _("Duplicate")
            elif suspects:
                partner.od19_dup_risk_label = _("Check")
            else:
                partner.od19_dup_risk_label = ""

    def _search_od19_dup_suspect_count(self, operator, value):
        """Let the dashboard filter on ``od19_dup_suspect_count > 0``."""
        value = int(value)
        counts = {}
        for key_field in ("od19_dup_tax_key", "od19_dup_name_key"):
            records = self.sudo().search([(key_field, "!=", False)])
            grouped = {}
            for record in records:
                grouped.setdefault(record[key_field], []).append(record.id)
            for ids in grouped.values():
                if len(ids) < 2:
                    continue
                for record_id in ids:
                    counts[record_id] = counts.get(record_id, 0) + len(ids) - 1
        compare = {
            ">": lambda count: count > value,
            ">=": lambda count: count >= value,
            "<": lambda count: count < value,
            "<=": lambda count: count <= value,
            "=": lambda count: count == value,
            "!=": lambda count: count != value,
            "<>": lambda count: count != value,
        }.get(operator)
        ids = [record_id for record_id, count in counts.items() if compare(count)] \
            if compare else []
        return [("id", "in", ids)]

    # -- suspect finder -------------------------------------------------------

    def _od19_dup_find_suspects(self, limit=None, threshold=FUZZY_THRESHOLD):
        """Return partners that may duplicate ``self`` (Option C, L1).

        Candidates come from three signals, worst-first: an identical
        ``od19_dup_tax_key`` (same entity), an identical name key, and a fuzzy
        name match above ``threshold``. The result excludes ``self`` and is
        de-duplicated.
        """
        self.ensure_one()
        Partner = self.sudo()
        suspects = Partner
        if self.od19_dup_tax_key:
            suspects |= Partner.search(
                [("od19_dup_tax_key", "=", self.od19_dup_tax_key),
                 ("id", "!=", self.id)],
                limit=limit,
            )
        if self.od19_dup_name_key:
            suspects |= Partner.search(
                [("od19_dup_name_key", "=", self.od19_dup_name_key),
                 ("id", "!=", self.id)],
                limit=limit,
            )
        # Fuzzy pass: bound the candidate pool with an ilike on the first word.
        first_word = (self.tax_name or self.name or "").strip().split(" ")[0]
        if first_word:
            candidates = Partner.search(
                [("name", "ilike", first_word), ("id", "!=", self.id)],
                limit=limit,
            )
            suspects |= candidates.filtered(
                lambda other: od19_name_similarity(
                    self.tax_name or self.name,
                    other.tax_name or other.name,
                )
                >= threshold
            )
        return suspects - self

    # -- Option B: live warning (L1) ------------------------------------------

    @api.onchange("vat", "branch_code", "name", "tax_name", "email", "phone")
    def _od19_onchange_duplicate_warning(self):
        """Warn (non-blocking) as soon as a duplicate identity is detected."""
        if self.od19_dedup_confirmed:
            return
        origin_id = self._origin.id if self._origin else 0
        key = od19_build_tax_key(self.vat, self.branch_code)
        suspects = self.env["res.partner"]
        if key:
            suspects |= self.search(
                [("od19_dup_tax_key", "=", key), ("id", "!=", origin_id)],
                limit=5,
            )
        name_key = od19_normalize_name(self.tax_name or self.name)
        if name_key:
            suspects |= self.search(
                [("od19_dup_name_key", "=", name_key), ("id", "!=", origin_id)],
                limit=5,
            )
        if not suspects:
            return
        names = "\n".join("• %s" % partner.display_name for partner in suspects[:5])
        return {
            "warning": {
                "title": _("Possible duplicate partner"),
                "message": _(
                    "Another partner already uses this identity:\n%(names)s\n"
                    "Open it to edit, or tick 'Confirmed not a duplicate' with "
                    "a reason if these are genuinely different records."
                ) % {"names": names},
                "type": "notification",
            }
        }

    # -- Option B: server gate (L4) -------------------------------------------

    @api.constrains("vat", "branch_code", "od19_dedup_confirmed")
    def _od19_check_duplicate_tax_key(self):
        for partner in self:
            if partner.od19_dedup_confirmed or not partner.od19_dup_tax_key:
                continue
            other = self.search(
                [("od19_dup_tax_key", "=", partner.od19_dup_tax_key),
                 ("id", "!=", partner.id)],
                limit=1,
            )
            if other:
                raise ValidationError(
                    od19_build_duplicate_error(
                        _("save this partner"),
                        _("Tax ID"),
                        partner.vat,
                        other.display_name,
                    )
                )

    @api.constrains("od19_dedup_confirmed", "od19_dedup_confirmed_reason")
    def _od19_check_confirmation_reason(self):
        for partner in self:
            if partner.od19_dedup_confirmed and not (
                partner.od19_dedup_confirmed_reason or ""
            ).strip():
                raise ValidationError(
                    _(
                        "A reason is required to confirm that '%(partner)s' is "
                        "not a duplicate. Fill in 'Confirmation Reason' and try "
                        "again."
                    ) % {"partner": partner.display_name}
                )

    # -- override audit trail (R7) --------------------------------------------

    def write(self, vals):
        if vals.get("od19_dedup_confirmed") and not vals.get(
            "od19_dedup_confirmed_by"
        ):
            vals["od19_dedup_confirmed_by"] = self.env.user.id
            vals["od19_dedup_confirmed_date"] = fields.Datetime.now()
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("od19_dedup_confirmed") and not vals.get(
                "od19_dedup_confirmed_by"
            ):
                vals["od19_dedup_confirmed_by"] = self.env.user.id
                vals["od19_dedup_confirmed_date"] = fields.Datetime.now()
        return super().create(vals_list)

    # -- Option C: merge wizard + dashboard -----------------------------------

    def action_od19_merge_suspects(self):
        """Open the core merge wizard pre-filled with this partner + suspects."""
        self.ensure_one()
        suspects = self._od19_dup_find_suspects()
        partner_ids = (self + suspects).ids
        wizard = self.env["base.partner.merge.automatic.wizard"].create(
            {
                "partner_ids": [(6, 0, partner_ids)],
                "dst_partner_id": self.id,
                "state": "selection",
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Merge Duplicate Partners"),
            "res_model": "base.partner.merge.automatic.wizard",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_od19_open_duplicate_dashboard(self):
        """Open the read-only list of every partner flagged as a suspect."""
        action = self.env["ir.actions.actions"]._for_xml_id(
            "od19_partner_dedup.action_od19_duplicate_dashboard"
        )
        return action
