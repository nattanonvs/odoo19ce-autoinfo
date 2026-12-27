# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import models


class AccountPaymentTermLine(models.Model):
    _inherit = ["account.payment.term.line", "od19.date.formula.mixin"]

    def _get_due_date(self, date_ref):
        self.ensure_one()
        computed = self._od19_formula_date(date_ref)
        if computed:
            return computed
        return super()._get_due_date(date_ref)
