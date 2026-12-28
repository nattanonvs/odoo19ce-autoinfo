# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""Central, server-side validation helper.

`od19.validation.mixin` provides an actionable, aggregated validation surface
for business models. It is the implementation of the OD19 Validation &
Feedback Standard (Phase P2): every blocking error must answer three
questions -- **What is wrong? Where? What should the user do?**

The message building is kept in module-level pure functions so it can be unit
tested without a database model, while the ORM glue (field labels, missing
value detection) lives on the mixin. The helper is intentionally
dependency-free (`base` only) and lives entirely on the server so that a gate
cannot be bypassed through RPC/import.
"""

import logging

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pure message builders (EN msgid; translated through i18n/th.po)
# ---------------------------------------------------------------------------

def od19_missing_problem(field_label):
    """Answer "What is wrong?" for a field that holds no value."""
    return _("%(field)s is missing.") % {"field": field_label}


def od19_build_single_error(action, field_label, section=None, fix=None):
    """Build the actionable message for a single missing field.

    The result answers What / Where / What-to-do:
    ``Cannot {action} because {field} is missing. Go to {section} › {field},
    then {fix} and try again.``
    """
    return _(
        "Cannot %(action)s because %(problem)s. "
        "Go to %(section)s \u203a %(field)s, then %(fix)s and try again."
    ) % {
        "action": action,
        "problem": od19_missing_problem(field_label),
        "section": section or _("the form"),
        "field": field_label,
        "fix": fix or _("fill in the required information"),
    }


def od19_build_error_summary(action, items):
    """Build one aggregated summary that names every missing field.

    :param items: iterable of ``{"label": str, "section": str|None,
        "fix": str|None}``
    """
    lines = [
        _("\u2022 %(problem)s \u2014 go to %(section)s \u203a %(field)s, then %(fix)s.")
        % {
            "problem": od19_missing_problem(item["label"]),
            "section": item.get("section") or _("the form"),
            "field": item["label"],
            "fix": item.get("fix") or _("fill in the required information"),
        }
        for item in items
    ]
    header = _(
        "Cannot %(action)s because %(count)s required fields are missing:"
    ) % {
        "action": action,
        "count": len(lines),
    }
    return "\n".join([header, *lines])


def od19_format_amount(value):
    """Format a monetary/numeric value for a human-readable message."""
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return str(value)


def od19_build_duplicate_error(action, field_label, value, existing_display):
    """Build the actionable message for a duplicate identity value.

    Answers What / Where / What-to-do:
    ``Cannot {action} because {field} '{value}' is already used by {existing}.
    Open that record and edit it, or tick 'Confirmed not a duplicate' with a
    reason, then try again.``
    """
    return _(
        "Cannot %(action)s because %(field)s '%(value)s' is already used by "
        "%(existing)s. Open that record and edit it, or tick "
        "'Confirmed not a duplicate' with a reason, then try again."
    ) % {
        "action": action,
        "field": field_label,
        "value": value,
        "existing": existing_display,
    }


def od19_build_mismatch_error(action, label, expected, actual, section=None, fix=None):
    """Build the actionable message for a value that is off from its expected.

    Answers What / Where / What-to-do:
    ``Cannot {action} because {label} is {actual} but should be {expected}
    (off by {diff}). Go to {section}, then {fix} and try again.``
    """
    diff = abs(float(expected) - float(actual))
    return _(
        "Cannot %(action)s because %(label)s is %(actual)s but should be "
        "%(expected)s (off by %(diff)s). Go to %(section)s, then %(fix)s and "
        "try again."
    ) % {
        "action": action,
        "label": label,
        "actual": od19_format_amount(actual),
        "expected": od19_format_amount(expected),
        "diff": od19_format_amount(diff),
        "section": section or _("the form"),
        "fix": fix or _("correct the amount so it matches the document"),
    }


def od19_build_mismatch_summary(action, items):
    """Aggregate several off-amount mismatches into one actionable summary.

    :param items: iterable of ``{"label", "expected", "actual", "section",
        "fix"}``
    """
    lines = [
        _("\u2022 %(label)s is %(actual)s but should be %(expected)s (off by %(diff)s) \u2014 go to %(section)s, then %(fix)s.")
        % {
            "label": item["label"],
            "actual": od19_format_amount(item["actual"]),
            "expected": od19_format_amount(item["expected"]),
            "diff": od19_format_amount(abs(float(item["expected"]) - float(item["actual"]))),
            "section": item.get("section") or _("the form"),
            "fix": item.get("fix") or _("correct the amount so it matches the document"),
        }
        for item in items
    ]
    header = _(
        "Cannot %(action)s because %(count)s amounts do not match the document:"
    ) % {
        "action": action,
        "count": len(lines),
    }
    return "\n".join([header, *lines])


class Od19ValidationMixin(models.AbstractModel):
    _name = "od19.validation.mixin"
    _description = "OD19 Validation Helper"

    # -- internal helpers -----------------------------------------------------

    def _od19_field_label(self, field_name):
        """Return the human label of a field to answer the "Where" question."""
        self.ensure_one()
        field = self._fields.get(field_name)
        if field is None:
            return field_name
        return field.get_description(self.env)["string"] or field_name

    def _od19_is_empty(self, field_name):
        """A field counts as missing when it holds no value.

        Relations are missing when the recordset is empty; scalars are missing
        when falsy (``False``/``None``/``""``/``0``), matching Odoo's own
        required-field semantics.
        """
        self.ensure_one()
        return not self[field_name]

    def _od19_missing_items(self, fields, section_map=None, fix_map=None):
        """Return one ``{label, section, fix}`` entry per missing field."""
        self.ensure_one()
        section_map = section_map or {}
        fix_map = fix_map or {}
        items = []
        for field_name in fields:
            if not self._od19_is_empty(field_name):
                continue
            items.append(
                {
                    "label": self._od19_field_label(field_name),
                    "section": section_map.get(field_name),
                    "fix": fix_map.get(field_name),
                }
            )
        return items

    # -- public API -----------------------------------------------------------

    def _od19_require(self, fields, action, section_map=None, fix_map=None):
        """Block the action while any of ``fields`` is missing.

        Collects *every* missing field so the user fixes them in one pass, then
        raises a single :class:`~odoo.exceptions.UserError` carrying the
        aggregated, actionable Error Summary.

        :param fields: iterable of field names that must be present
        :param action: human action phrase, e.g. ``"post this advance"``
        :param section_map: optional ``{field: "Section \u203a Tab"}``
        :param fix_map: optional ``{field: "instruction"}``
        :raises UserError: when one or more fields are missing
        """
        self.ensure_one()
        missing = self._od19_missing_items(list(fields), section_map, fix_map)
        if not missing:
            return

        if len(missing) == 1:
            item = missing[0]
            message = od19_build_single_error(
                action, item["label"], item["section"], item["fix"]
            )
        else:
            message = od19_build_error_summary(action, missing)

        _logger.info("OD19 validation blocked '%s': %s", action, message)
        raise UserError(message)

    def _od19_require_unique(
        self, key_fields, action, extra_domain=None, labels=None
    ):
        """Block the action when another record shares the same key values.

        Only compares when *every* key field holds a value, so a half-filled
        identity never blocks (missing data is handled by :meth:`_od19_require`).

        :param key_fields: iterable of field names forming the identity
        :param action: human action phrase, e.g. ``"create this partner"``
        :param extra_domain: optional extra domain terms to scope the search
            (e.g. ``[("company_id", "=", self.company_id.id)]``)
        :param labels: optional ``{field: "Label"}`` overrides
        :raises UserError: when a different record already holds the same key
        """
        self.ensure_one()
        key_fields = list(key_fields)
        values = []
        for field_name in key_fields:
            value = self[field_name]
            if not value:
                return
            values.append((field_name, value))

        domain = [(field_name, "=", value) for field_name, value in values]
        domain.append(("id", "!=", self.id))
        if extra_domain:
            domain += list(extra_domain)

        other = self.search(domain, limit=1)
        if not other:
            return

        first_field = key_fields[0]
        field_label = (labels or {}).get(first_field) or self._od19_field_label(
            first_field
        )
        message = od19_build_duplicate_error(
            action, field_label, self[first_field], other.display_name
        )
        _logger.info("OD19 duplicate blocked '%s': %s", action, message)
        raise UserError(message)

    def _od19_check_arithmetic(self, checks, action, tolerance=0.005):
        """Block the action when computed amounts drift from the document.

        :param checks: iterable of ``{"label", "expected", "actual",
            "section"?, "fix"?}`` mappings. ``expected``/``actual`` are the two
            amounts that must agree within ``tolerance``.
        :param action: human action phrase, e.g. ``"post this invoice"``
        :param tolerance: maximum accepted difference (default 0.005)
        :raises UserError: when one or more amounts are off
        """
        self.ensure_one()
        mismatches = []
        for check in checks:
            expected = check.get("expected")
            actual = check.get("actual")
            if expected is None or actual is None:
                continue
            if abs(float(expected) - float(actual)) <= tolerance:
                continue
            mismatches.append(check)

        if not mismatches:
            return

        if len(mismatches) == 1:
            item = mismatches[0]
            message = od19_build_mismatch_error(
                action,
                item["label"],
                item["expected"],
                item["actual"],
                item.get("section"),
                item.get("fix"),
            )
        else:
            message = od19_build_mismatch_summary(action, mismatches)

        _logger.info("OD19 arithmetic blocked '%s': %s", action, message)
        raise UserError(message)

    def _od19_warn(self, message, title=None, sticky=False):
        """Return a non-blocking notification (does not raise).

        The caller returns this dict from a button to surface a warning while
        still allowing the user to continue.

        :param message: the warning text
        :param title: optional notification title (defaults to "Warning")
        :param sticky: keep the notification on screen until dismissed
        :return: an ``ir.actions.client`` notification dict
        """
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": title or _("Warning"),
                "message": message,
                "type": "warning",
                "sticky": sticky,
            },
        }
