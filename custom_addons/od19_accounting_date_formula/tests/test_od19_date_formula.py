# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from datetime import date

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.od19_accounting_date_formula.models.od19_date_formula import (
    od19_compute_due_date,
    od19_is_valid_formula,
)


@tagged("-at_install", "post_install")
class TestOd19DateFormula(TransactionCase):

    def test_valid_formulas(self):
        for formula in (
            "invoice_date",
            "document_date",
            "document_date + 30d",
            "invoice_date + 45d",
            "end_of_month + 15d",
            "end_of_next_month + 10d",
            "next_month_day(10)",
            "today - 1m + 5d",
        ):
            self.assertTrue(od19_is_valid_formula(formula), formula)

    def test_invalid_formulas(self):
        for formula in (
            "",
            "drop table",
            "invoice_date + 30",
            "invoice_date + 30x",
            "__import__('os')",
            "invoice_date + 30d; rm -rf /",
        ):
            self.assertFalse(od19_is_valid_formula(formula), formula)

    def test_compute_offsets(self):
        base = date(2026, 1, 15)
        self.assertEqual(od19_compute_due_date("invoice_date + 30d", base), date(2026, 2, 14))
        self.assertEqual(od19_compute_due_date("document_date + 30d", base), date(2026, 2, 14))
        self.assertEqual(od19_compute_due_date("document_date", base), date(2026, 1, 15))
        self.assertEqual(od19_compute_due_date("invoice_date + 1m", base), date(2026, 2, 15))
        self.assertEqual(od19_compute_due_date("end_of_month", base), date(2026, 1, 31))
        self.assertEqual(od19_compute_due_date("end_of_month + 15d", base), date(2026, 2, 15))
        self.assertEqual(od19_compute_due_date("end_of_next_month", base), date(2026, 2, 28))
        self.assertEqual(od19_compute_due_date("next_month_day(10)", base), date(2026, 2, 10))
        self.assertEqual(od19_compute_due_date("next_month_day(31)", base), date(2026, 2, 28))

    def test_compute_month_end_clamp(self):
        base = date(2026, 1, 31)
        self.assertEqual(od19_compute_due_date("invoice_date + 1m", base), date(2026, 2, 28))

    def test_today_token(self):
        base = date(2026, 1, 15)
        self.assertEqual(
            od19_compute_due_date("today", base, today=date(2026, 3, 1)),
            date(2026, 3, 1),
        )
