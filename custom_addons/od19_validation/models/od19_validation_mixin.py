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
