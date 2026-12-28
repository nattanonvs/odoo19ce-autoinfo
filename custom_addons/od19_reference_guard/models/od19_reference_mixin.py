# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""Central reference-field guard.

``od19.reference.mixin`` validates every reference field that is declared in
the ``od19.reference.rule`` registry for the model: the value must match the
optional ``format_pattern`` and be unique within its ``unique_scope``. Every
problem is collected and raised as a single actionable error that answers
**What / Where / What-to-do** (OD19 Validation & Feedback Standard, L4).

The message building lives in module-level pure functions so it can be unit
tested without a database model, while the ORM glue (rule lookup, uniqueness
search) lives on the mixin. The guard runs on the server, so a gate cannot be
bypassed through RPC/import.
"""

import logging
import re

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pure message builders (EN msgid; translated through i18n/th.po)
# ---------------------------------------------------------------------------

def od19_reference_format_problem(label, value, pattern):
    """Answer "What is wrong?" for a value that breaks its rule pattern."""
    return _(
        "%(field)s '%(value)s' does not match the required format %(pattern)s"
    ) % {
        "field": label,
        "value": value,
        "pattern": pattern,
    }


def od19_reference_duplicate_problem(label, value, existing):
    """Answer "What is wrong?" for a value already used by another record."""
    return _("%(field)s '%(value)s' is already used by %(existing)s") % {
        "field": label,
        "value": value,
        "existing": existing,
    }


def od19_build_reference_error(action, items, fix=None):
    """Aggregate reference problems into one actionable error message.

    :param items: iterable of ``{"label", "problem", "section"?, "fix"?}``
    :param fix: default "what-to-do" instruction used when an item has none
    """
    items = list(items)
    default_fix = fix or _("correct the value so it is unique and well-formed")
    if len(items) == 1:
        item = items[0]
        return _(
            "Cannot %(action)s because %(problem)s. "
            "Go to %(section)s \u203a %(field)s, then %(fix)s and try again."
        ) % {
            "action": action,
            "problem": item["problem"],
            "section": item.get("section") or _("the form"),
            "field": item["label"],
            "fix": item.get("fix") or default_fix,
        }
    lines = [
        _(
            "\u2022 %(problem)s \u2014 go to %(section)s \u203a %(field)s, "
            "then %(fix)s."
        ) % {
            "problem": item["problem"],
            "section": item.get("section") or _("the form"),
            "field": item["label"],
            "fix": item.get("fix") or default_fix,
        }
        for item in items
    ]
    header = _(
        "Cannot %(action)s because %(count)s reference values are not valid:"
    ) % {
        "action": action,
        "count": len(lines),
    }
    return "\n".join([header, *lines])


# ---------------------------------------------------------------------------
# Mixin
# ---------------------------------------------------------------------------

class Od19ReferenceMixin(models.AbstractModel):
    _name = "od19.reference.mixin"
    _inherit = "od19.validation.mixin"
    _description = "OD19 Reference Guard Mixin"

    # -- rule lookup ----------------------------------------------------------

    def _od19_reference_rules(self):
        """Return every active registry rule that targets this model."""
        self.ensure_one()
        return self.env["od19.reference.rule"].sudo().search(
            [("model_name", "=", self._name), ("active", "=", True)]
        )

    def _od19_reference_scope_domain(self, rule):
        """Return the extra domain terms that scope a rule's uniqueness.

        Overridable per model: the base implementation handles the
        ``company`` and ``partner`` scopes when the matching field exists.
        """
        self.ensure_one()
        scope = rule.unique_scope
        if scope == "company" and "company_id" in self._fields:
            return [("company_id", "=", self.company_id.id)]
        if scope == "partner":
            if "partner_id" in self._fields:
                return [("partner_id", "=", self.partner_id.id)]
            if "commercial_partner_id" in self._fields:
                return [
                    ("commercial_partner_id", "=", self.commercial_partner_id.id)
                ]
        return []

    def _od19_reference_duplicate(self, rule, value):
        """Return another record that already holds ``value``, or an empty set."""
        self.ensure_one()
        if rule.unique_scope in (False, "none"):
            return self.browse()
        domain = [(rule.field_name, "=", value), ("id", "!=", self.id)]
        domain += self._od19_reference_scope_domain(rule)
        return self.sudo().search(domain, limit=1)

    # -- public API -----------------------------------------------------------

    def _od19_validate_reference_rules(self, action=None):
        """Validate every registry rule of this model (format + uniqueness).

        Collects every problem across the recordset and raises a single
        actionable :class:`~odoo.exceptions.UserError` (L4). Empty values are
        skipped, so a half-filled reference never blocks.

        :param action: human action phrase, e.g. ``"save this partner"``
        :raises UserError: when one or more reference values are invalid
        """
        action = action or _("save this record")
        problems = []
        for record in self:
            for rule in record._od19_reference_rules():
                if rule.field_name not in record._fields:
                    continue
                value = record[rule.field_name]
                if not value:
                    continue
                label = rule.label or record._od19_field_label(rule.field_name)
                if rule.format_pattern and not re.match(
                    rule.format_pattern, str(value)
                ):
                    problems.append(
                        {
                            "label": label,
                            "problem": od19_reference_format_problem(
                                label, value, rule.format_pattern
                            ),
                        }
                    )
                other = record._od19_reference_duplicate(rule, value)
                if other:
                    problems.append(
                        {
                            "label": label,
                            "problem": od19_reference_duplicate_problem(
                                label, value, other.display_name
                            ),
                        }
                    )
        if problems:
            message = od19_build_reference_error(action, problems)
            _logger.info("OD19 reference guard blocked '%s': %s", action, message)
            raise UserError(message)
