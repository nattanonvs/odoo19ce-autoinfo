# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestThaiTaxReportsActionableFeedback(TransactionCase):
    """The wizard blocks an invalid period with an actionable message.

    The gate runs on the server (``action_print``) so an inverted period
    cannot be printed even through an import/RPC call that bypasses the form.
    """

    def _create_wizard(self, **overrides):
        vals = {
            "report_type": "vat_sales",
            "date_from": fields.Date.today(),
            "date_to": fields.Date.today(),
            "company_id": self.env.company.id,
        }
        vals.update(overrides)
        return self.env["thai.tax.report.wizard"].create(vals)

    def test_invalid_date_range_is_actionable(self):
        today = fields.Date.today()
        wizard = self._create_wizard(
            date_from=today.replace(day=2),
            date_to=today.replace(day=1),
        )
        with self.assertRaises(UserError) as caught:
            wizard.action_print()
        message = caught.exception.args[0]
        self.assertIn("From Date", message)
        self.assertIn("try again", message)

    def test_same_day_range_is_allowed(self):
        wizard = self._create_wizard().with_context(discard_logo_check=True)
        action = wizard.action_print()
        self.assertEqual(action["type"], "ir.actions.report")
        self.assertEqual(
            action["report_name"], "od19_thai_tax_reports.vat_sales_register"
        )
