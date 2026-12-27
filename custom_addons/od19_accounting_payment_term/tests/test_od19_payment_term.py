# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from datetime import date

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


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
