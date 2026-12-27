# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .od19_due_formula import (
    OD19_DUE_FORMULA_HELP,
    od19_compute_due_date,
    od19_is_valid_formula,
    od19_normalize_formula,
)


class AccountPaymentTermLine(models.Model):
    _inherit = "account.payment.term.line"

    od19_due_formula = fields.Char(
        string="Due Formula",
        help=OD19_DUE_FORMULA_HELP,
    )
    od19_due_formula_preset = fields.Selection(
        selection=[
            ("invoice_date", "Invoice date"),
            ("invoice_date+30d", "Invoice date + 30 days"),
            ("invoice_date+45d", "Invoice date + 45 days"),
            ("end_of_month+15d", "End of month + 15 days"),
            ("end_of_next_month+10d", "End of next month + 10 days"),
            ("next_month_day(10)", "Next month, day 10"),
        ],
        string="Preset",
        store=False,
        readonly=False,
        compute="_compute_od19_due_formula_preset",
        inverse="_inverse_od19_due_formula_preset",
        help="Pick a ready-made formula, then fine-tune it in the Due Formula field.",
    )

    @api.depends("od19_due_formula")
    def _compute_od19_due_formula_preset(self):
        presets = dict(self._fields["od19_due_formula_preset"].selection)
        for line in self:
            normalized = od19_normalize_formula(line.od19_due_formula)
            line.od19_due_formula_preset = normalized if normalized in presets else False

    def _inverse_od19_due_formula_preset(self):
        for line in self:
            if line.od19_due_formula_preset:
                line.od19_due_formula = line.od19_due_formula_preset

    @api.constrains("od19_due_formula")
    def _check_od19_due_formula(self):
        for line in self:
            if line.od19_due_formula and not od19_is_valid_formula(line.od19_due_formula):
                raise ValidationError(
                    _(
                        "The due formula '%(formula)s' is not valid.\n%(help)s",
                        formula=line.od19_due_formula,
                        help=OD19_DUE_FORMULA_HELP,
                    )
                )

    def _get_due_date(self, date_ref):
        self.ensure_one()
        if self.od19_due_formula and od19_is_valid_formula(self.od19_due_formula):
            base_date = fields.Date.to_date(date_ref) or fields.Date.today()
            computed = od19_compute_due_date(self.od19_due_formula, base_date)
            if computed:
                return computed
        return super()._get_due_date(date_ref)
