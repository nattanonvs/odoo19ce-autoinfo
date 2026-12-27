# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo.tests import tagged, TransactionCase


@tagged("post_install", "-at_install")
class TestBillsPaymentNumber(TransactionCase):
    """OD15 parity: the vendor bill list (Accounting > Vendors > Bills) must
    expose the reconciled payment number, just like the vendor bill form."""

    def test_payment_number_in_bills_list_view(self):
        view = self.env.ref("account.view_invoice_tree")
        arch = self.env["account.move"].get_view(view.id, "list")["arch"]
        self.assertIn(
            "od19_payment_number",
            arch,
            "The Bills list view must show the OD19 payment number column",
        )
