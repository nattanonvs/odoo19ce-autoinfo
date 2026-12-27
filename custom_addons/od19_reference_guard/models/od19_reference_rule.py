# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""Reference Rule registry.

A rule declares, for one model + field, whether the value must match a format
pattern and within which scope it must be unique. Models that inherit
``od19.reference.mixin`` enforce the rules automatically from a
``@api.constrains``.
"""

import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

UNIQUE_SCOPE_SELECTION = [
    ("none", "Not unique"),
    ("global", "Unique globally"),
    ("company", "Unique per company"),
    ("partner", "Unique per partner"),
]


class Od19ReferenceRule(models.Model):
    _name = "od19.reference.rule"
    _description = "OD19 Reference Rule"
    _order = "model_name, field_name, id"

    name = fields.Char(required=True)
    model_name = fields.Char(
        required=True,
        help="Technical model name the rule applies to, e.g. res.partner.",
    )
    field_name = fields.Char(
        required=True,
        help="Technical field name, e.g. ref or company_registry.",
    )
    label = fields.Char(
        help="User-facing label; defaults to the field's own label.",
    )
    unique_scope = fields.Selection(
        UNIQUE_SCOPE_SELECTION,
        default="none",
        required=True,
        help="Within which scope the value must be unique.",
    )
    format_pattern = fields.Char(
        help="Optional Python regex the value must match (tested with "
        "re.match). Leave empty to skip the format check.",
    )
    active = fields.Boolean(default=True)

    @api.constrains("format_pattern")
    def _check_format_pattern(self):
        for rule in self:
            if not rule.format_pattern:
                continue
            try:
                re.compile(rule.format_pattern)
            except re.error as error:
                raise ValidationError(
                    _(
                        "The format pattern of rule '%(name)s' is not a valid "
                        "regular expression: %(error)s"
                    )
                    % {"name": rule.name, "error": error}
                )
