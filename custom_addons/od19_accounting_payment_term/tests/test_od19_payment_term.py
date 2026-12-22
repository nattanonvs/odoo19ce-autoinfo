# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from datetime import date

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.od19_accounting_payment_term.models.od19_due_formula import (
    od19_compute_due_date,
    od19_is_valid_formula,
)


@tagged("-at_install", "post_install")
class TestOd19DueFormula(TransactionCase):

    def test_valid_formulas(self):
        for formula in (
            "invoice_date",
            "invoice_date + 30d",
            "invoice_date+45d",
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


@tagged("-at_install", "post_install")
class TestOd19PaymentTermSide(TransactionCase):

    def test_default_term_type_is_both(self):
        term = self.env["account.payment.term"].create({"name": "OD19 Test Term"})
        self.assertEqual(term.od19_term_type, "both")

    def test_line_formula_due_date(self):
        term = self.env["account.payment.term"].create({
            "name": "OD19 Formula Term",
            "line_ids": [(0, 0, {
                "value": "percent",
                "value_amount": 100.0,
                "nb_days": 0,
                "od19_due_formula": "invoice_date + 30d",
            })],
        })
        self.assertEqual(term.line_ids._get_due_date(date(2026, 1, 15)), date(2026, 2, 14))

    def test_line_without_formula_falls_back(self):
        term = self.env["account.payment.term"].create({
            "name": "OD19 Plain Term",
            "line_ids": [(0, 0, {
                "value": "percent",
                "value_amount": 100.0,
                "nb_days": 15,
                "delay_type": "days_after",
            })],
        })
        self.assertEqual(term.line_ids._get_due_date(date(2026, 1, 15)), date(2026, 1, 30))

    def test_invalid_formula_raises(self):
        with self.assertRaises(ValidationError):
            self.env["account.payment.term"].create({
                "name": "OD19 Bad Formula",
                "line_ids": [(0, 0, {
                    "value": "percent",
                    "value_amount": 100.0,
                    "nb_days": 0,
                    "od19_due_formula": "invoice_date + 30x",
                })],
            })
