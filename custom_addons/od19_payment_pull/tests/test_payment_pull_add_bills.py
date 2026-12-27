# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPaymentPullAddBills(AccountTestInvoicingCommon):
    """Manual tick-to-select picker of the payment-pull wizard."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.od19_require_vendor_bill_for_payment = False
        cls.bank_journal = cls.company_data["default_journal_bank"]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _bill(self, amount, partner=None, **kwargs):
        return self._create_invoice_one_line(
            price_unit=amount,
            move_type="in_invoice",
            partner_id=partner or self.partner_a,
            tax_ids=[],
            post=True,
            **kwargs,
        )

    def _wizard(self, **kwargs):
        values = {"journal_id": self.bank_journal.id, "payment_type": "outbound"}
        values.update(kwargs)
        return self.env["od19.payment.pull.wizard"].create(values)

    def _picker(self, wizard):
        return self.env["od19.payment.pull.add.wizard"].create(
            {"res_model": wizard._name, "res_id": wizard.id}
        )

    # ------------------------------------------------------------------
    # Opening the picker
    # ------------------------------------------------------------------
    def test_action_opens_the_picker(self):
        bill = self._bill(1000.0)
        wizard = self._wizard(partner_id=self.partner_b.id)
        self.assertFalse(wizard.line_ids)

        action = wizard.action_open_add_bills()

        self.assertEqual(action["res_model"], "od19.payment.pull.add.wizard")
        self.assertEqual(action["target"], "new")
        picker = self.env["od19.payment.pull.add.wizard"].browse(
            action["res_id"]
        )
        self.assertEqual(picker.line_ids.move_id, bill)
        self.assertTrue(picker.line_ids.selected)

    # ------------------------------------------------------------------
    # Adding the ticked documents
    # ------------------------------------------------------------------
    def test_add_selected_appends_to_the_pull_wizard(self):
        bill = self._bill(1000.0)
        wizard = self._wizard(partner_id=self.partner_b.id)
        picker = self._picker(wizard)

        result = picker.action_add()

        self.assertEqual(result["type"], "ir.actions.act_window_close")
        self.assertEqual(wizard.line_ids.move_id, bill)
        self.assertEqual(wizard.line_ids.amount_to_pay, 1000.0)

    def test_picker_hides_documents_already_on_the_wizard(self):
        self._bill(1000.0)
        wizard = self._wizard()
        self.assertEqual(len(wizard.line_ids), 1)

        picker = self._picker(wizard)

        self.assertFalse(picker.line_ids)

    def test_add_without_selection_raises(self):
        self._bill(1000.0)
        wizard = self._wizard(partner_id=self.partner_b.id)
        picker = self._picker(wizard)
        picker.line_ids.selected = False

        with self.assertRaises(UserError):
            picker.action_add()

    def test_partner_filter_limits_the_picker(self):
        self._bill(1000.0, partner=self.partner_a)
        self._bill(2000.0, partner=self.partner_b)
        wizard = self._wizard(partner_id=self.partner_a.id)
        picker = self._picker(wizard)
        # bill_a is already staged on the wizard, so only bill_b is offered.
        self.assertEqual(picker.line_ids.partner_id, self.partner_b)

        picker.partner_id = self.partner_a.id
        picker._onchange_partner_id()

        # bill_a matches the filter but is already staged -> nothing left.
        self.assertFalse(picker.line_ids)
