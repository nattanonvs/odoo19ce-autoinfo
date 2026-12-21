# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .od19_date_formula import (
    OD19_DATE_FORMULA_HELP,
    od19_compute_due_date,
    od19_is_valid_formula,
    od19_normalize_formula,
)

# Ready-made formulas offered in the preset drop-down. They are stored as the
# normalized formula text so that picking a preset simply fills the editable
# formula field, which the accountant may then fine-tune by hand.
OD19_DATE_FORMULA_PRESETS = [
    ("document_date", "Document date"),
    ("document_date+30d", "Document date + 30 days"),
    ("document_date+45d", "Document date + 45 days"),
    ("end_of_month+15d", "End of month + 15 days"),
    ("end_of_next_month+10d", "End of next month + 10 days"),
    ("next_month_day(10)", "Next month, day 10"),
]


class Od19DateFormulaMixin(models.AbstractModel):
    """Shared, editable date-formula field for the accounting documents.

    A model inheriting this mixin gets:

    * ``od19_due_formula``         — the editable, sandboxed formula text;
    * ``od19_due_formula_preset``  — a convenience drop-down of presets;
    * a constraint rejecting anything outside the grammar;
    * ``_od19_formula_date()``     — helper returning the computed date.

    The mixin deliberately carries no base-date logic: the consumer decides
    which document date the formula is relative to and calls
    :meth:`_od19_formula_date`.
    """

    _name = "od19.date.formula.mixin"
    _description = "Editable Date Formula (shared)"

    od19_due_formula = fields.Char(
        string="Date Formula",
        help=OD19_DATE_FORMULA_HELP,
    )
    od19_due_formula_preset = fields.Selection(
        selection=OD19_DATE_FORMULA_PRESETS,
        string="Preset",
        store=False,
        readonly=False,
        compute="_compute_od19_due_formula_preset",
        inverse="_inverse_od19_due_formula_preset",
        help="Pick a ready-made formula, then fine-tune it in the Date Formula field.",
    )

    @api.depends("od19_due_formula")
    def _compute_od19_due_formula_preset(self):
        presets = dict(OD19_DATE_FORMULA_PRESETS)
        for record in self:
            normalized = od19_normalize_formula(record.od19_due_formula)
            record.od19_due_formula_preset = normalized if normalized in presets else False

    def _inverse_od19_due_formula_preset(self):
        for record in self:
            if record.od19_due_formula_preset:
                record.od19_due_formula = record.od19_due_formula_preset

    @api.constrains("od19_due_formula")
    def _check_od19_due_formula(self):
        for record in self:
            record._od19_validate_formula(record.od19_due_formula)

    def _od19_validate_formula(self, formula):
        """Raise a ``ValidationError`` when ``formula`` is outside the grammar."""
        if formula and not od19_is_valid_formula(formula):
            raise ValidationError(
                _(
                    "The date formula '%(formula)s' is not valid.\n%(help)s",
                    formula=formula,
                    help=OD19_DATE_FORMULA_HELP,
                )
            )

    def _od19_formula_date_for(self, formula, base_date, today=None):
        """Return the date computed from an arbitrary ``formula`` or ``None``.

        ``base_date`` is the document date the formula is relative to. When no
        (valid) formula is given the method returns ``None`` so the caller can
        fall back to its own default. Consumers that own a second, independent
        date formula call this helper directly.
        """
        self.ensure_one()
        if not formula or not od19_is_valid_formula(formula):
            return None
        base = fields.Date.to_date(base_date) or fields.Date.today()
        return od19_compute_due_date(formula, base, today=today)

    def _od19_formula_date(self, base_date, today=None):
        """Date computed from the shared ``od19_due_formula`` field (or ``None``)."""
        return self._od19_formula_date_for(self.od19_due_formula, base_date, today=today)
