# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestPaymentAddBillPicker(AccountTestInvoicingCommon):
    """Manual tick-to-select picker of the Invoices tab on a payment."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.od19_require_vendor_bill_for_payment = False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _bill(self, amount, partner=None):
        return self.init_invoice(
            "in_invoice",
            partner=partner or self.partner_a,
            invoice_date="2016-01-01",
            post=True,
            amounts=[amount],
        )

    def _payment(self, bill):
        wizard = (
            self.env["account.payment.register"]
            .with_context(active_model="account.move", active_ids=bill.ids)
            .create({"payment_date": "2016-01-01", "od19_prepare_payment": True})
        )
        return wizard._create_payments()

    def _picker(self, payment):
        return self.env["od19.payment.add.bill.wizard"].create(
            {"res_model": payment._name, "res_id": payment.id}
        )

    # ------------------------------------------------------------------
    # Opening the picker
    # ------------------------------------------------------------------
    def test_action_opens_the_picker(self):
        bill_a = self._bill(1000.0)
        payment = self._payment(bill_a)
        bill_b = self._bill(500.0, partner=self.partner_b)

        action = payment.action_open_add_bill()

        self.assertEqual(action["res_model"], "od19.payment.add.bill.wizard")
        self.assertEqual(action["target"], "new")
        picker = self.env["od19.payment.add.bill.wizard"].browse(
            action["res_id"]
        )
        # The already-staged bill is hidden; the other open bill is offered.
        self.assertNotIn(bill_a, picker.line_ids.move_id)
        self.assertEqual(picker.line_ids.move_id, bill_b)

    # ------------------------------------------------------------------
    # Adding the ticked documents
    # ------------------------------------------------------------------
    def test_add_selected_links_to_the_payment(self):
        bill_a = self._bill(1000.0)
        payment = self._payment(bill_a)
        bill_b = self._bill(500.0, partner=self.partner_b)
        picker = self._picker(payment)

        result = picker.action_add()

        self.assertEqual(result["type"], "ir.actions.act_window_close")
        self.assertIn(bill_b, payment.od19_source_move_ids)
        self.assertIn(bill_a, payment.od19_source_move_ids)

    def test_picker_hides_documents_already_on_the_payment(self):
        bill_a = self._bill(1000.0)
        payment = self._payment(bill_a)

        picker = self._picker(payment)

        self.assertFalse(picker.line_ids)

    def test_add_without_selection_raises(self):
        bill_a = self._bill(1000.0)
        payment = self._payment(bill_a)
        self._bill(500.0, partner=self.partner_b)
        picker = self._picker(payment)
        picker.line_ids.selected = False

        with self.assertRaises(UserError):
            picker.action_add()
