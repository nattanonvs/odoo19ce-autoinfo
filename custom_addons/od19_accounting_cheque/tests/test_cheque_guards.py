# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""P3 server-side gates + actionable feedback for account.cheque.

Covers the OD19 Validation & Feedback Standard §6 workflow gate matrix
(rows 15-17) and the T12 "no bypass through RPC/import" requirement:

* ``partner_id`` / ``pay_to`` -- always required (received: partner,
  issued: pay_to)
* ``amount`` / ``cheque_date`` / ``due_date`` -- always required
* ``bank_id`` -- conditionally required (issued cheque)

Every blocking message must answer *What is wrong? / Where? / What should
the user do?*, and the gate must live on the server so it cannot be skipped
by calling the method directly (no UI).
"""

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestChequeGuards(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create(
            {"name": "Guard Customer", "is_company": True}
        )
        cls.supplier = cls.env["res.partner"].create(
            {"name": "Guard Supplier", "is_company": True}
        )
        cls.bank = cls.env["res.bank"].create({"name": "Guard Bank"})
        cls.cash_account = cls.env["account.account"].create({
            "name": "Guard Cash",
            "code": "111901",
            "account_type": "asset_cash",
        })
        cls.cheque_received_account = cls.env["account.account"].create({
            "name": "Guard Cheque Received",
            "code": "112901",
            "account_type": "asset_current",
            "reconcile": True,
        })
        cls.cheque_paid_account = cls.env["account.account"].create({
            "name": "Guard Cheque Paid",
            "code": "212901",
            "account_type": "liability_current",
        })
        cls.bank_journal = cls.env["account.journal"].create({
            "name": "Guard Bank",
            "code": "GRDB",
            "type": "bank",
            "company_id": cls.env.company.id,
            "default_account_id": cls.cash_account.id,
        })
        cls.env.company.write({
            "cheque_received_account_id": cls.cheque_received_account.id,
            "cheque_paid_account_id": cls.cheque_paid_account.id,
        })

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _base_vals(self, **overrides):
        vals = {
            "cheque_type": "customer",
            "partner_id": self.customer.id,
            "amount": 100000.0,
            "cheque_date": "2024-01-15",
            "due_date": "2024-02-15",
            "name": "GCHQ",
        }
        vals.update(overrides)
        return vals

    # ------------------------------------------------------------------
    # Confirm gate -- supplier (issued): payee + issuing bank
    # ------------------------------------------------------------------
    def test_confirm_supplier_requires_payee(self):
        """T12: server gate blocks an issued cheque without a payee."""
        cheque = self.env["account.cheque"].create(self._base_vals(
            cheque_type="supplier",
            partner_id=self.supplier.id,
            bank_id=self.bank.id,
            journal_id=self.bank_journal.id,
        ))
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this cheque", message)
        self.assertIn("Pay To is missing", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertIn("try again", message)
        self.assertEqual(cheque.state, "draft")

    def test_confirm_supplier_requires_issuing_bank(self):
        """The issuing bank is required to print an issued cheque."""
        cheque = self.env["account.cheque"].create(self._base_vals(
            cheque_type="supplier",
            partner_id=self.supplier.id,
            pay_to="Guard Supplier",
            journal_id=self.bank_journal.id,
        ))
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this cheque", message)
        self.assertIn("Bank is missing", message)
        self.assertIn("select the issuing bank", message)
        self.assertEqual(cheque.state, "draft")

    def test_confirm_supplier_aggregates_missing_fields(self):
        """Every missing field is reported in one actionable summary."""
        cheque = self.env["account.cheque"].create(self._base_vals(
            cheque_type="supplier",
            partner_id=self.supplier.id,
            journal_id=self.bank_journal.id,
        ))
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("2 required fields are missing", message)
        self.assertIn("Pay To is missing", message)
        self.assertIn("Bank is missing", message)

    # ------------------------------------------------------------------
    # Confirm gate -- customer (received): bank account
    # ------------------------------------------------------------------
    def test_confirm_customer_requires_bank_account(self):
        """A received cheque needs the bank account it is posted through."""
        cheque = self.env["account.cheque"].create(self._base_vals())
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this cheque", message)
        self.assertIn("Bank Account is missing", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertEqual(cheque.state, "draft")

    def test_confirm_blocked_does_not_post_any_entry(self):
        """A blocked confirm leaves the cheque untouched (no journal entry)."""
        cheque = self.env["account.cheque"].create(self._base_vals())
        with self.assertRaises(UserError):
            cheque.action_confirm()
        self.assertEqual(cheque.state, "draft")
        self.assertFalse(cheque.received_move_id)
        self.assertFalse(cheque.payment_id)

    def test_confirm_state_guard_is_actionable(self):
        """Re-confirming a confirmed cheque answers what / why / how."""
        cheque = self.env["account.cheque"].create(self._base_vals(
            journal_id=self.bank_journal.id,
        ))
        cheque.action_confirm()
        self.assertEqual(cheque.state, "confirmed")
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this cheque", message)
        self.assertIn("Confirmed", message)
        self.assertIn("Only available or draft cheques can be confirmed", message)

    # ------------------------------------------------------------------
    # Confirm gate -- register payment (customer)
    # ------------------------------------------------------------------
    def test_register_payment_without_journal_is_actionable(self):
        cheque = self.env["account.cheque"].create(self._base_vals())
        with self.assertRaises(UserError) as ctx:
            cheque.action_register_payment()
        message = str(ctx.exception)
        self.assertIn("Cannot register this cheque as a receipt", message)
        self.assertIn("Bank Account is missing", message)
        self.assertIn("try again", message)

    # ------------------------------------------------------------------
    # Constraints -- actionable messages (L4)
    # ------------------------------------------------------------------
    def test_negative_amount_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self.env["account.cheque"].create(self._base_vals(amount=-100.0))
        message = str(ctx.exception)
        self.assertIn("Cannot save this cheque", message)
        self.assertIn("Amount cannot be negative", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertIn("try again", message)

    def test_zero_amount_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self.env["account.cheque"].create(self._base_vals(amount=0.0))
        message = str(ctx.exception)
        self.assertIn("Cannot save this cheque", message)
        self.assertIn("Amount must be greater than zero", message)
        self.assertIn("try again", message)

    def test_due_date_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self.env["account.cheque"].create(self._base_vals(
                cheque_date="2024-02-15",
                due_date="2024-01-15",
            ))
        message = str(ctx.exception)
        self.assertIn("Cannot save this cheque", message)
        self.assertIn("Due Date is before the Cheque Date", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertIn("try again", message)

    def test_unique_cheque_number_message_is_actionable(self):
        book = self.env["account.cheque.book"].create({
            "journal_id": self.bank_journal.id,
            "first_cheque_no": "9001",
        })
        self.env["account.cheque"].create(self._base_vals(
            name="9001", cheque_book_id=book.id,
        ))
        with self.assertRaises(ValidationError) as ctx:
            self.env["account.cheque"].create(self._base_vals(
                name="9001", cheque_book_id=book.id,
            ))
        message = str(ctx.exception)
        self.assertIn("Cannot save this cheque", message)
        self.assertIn("is already used in this book", message)
        self.assertIn("try again", message)

    # ------------------------------------------------------------------
    # Company / journal configuration gates (L4)
    # ------------------------------------------------------------------
    def test_confirm_customer_requires_cheque_received_account(self):
        """A missing Cheque Received Account points at the settings."""
        self.env.company.cheque_received_account_id = False
        cheque = self.env["account.cheque"].create(self._base_vals(
            journal_id=self.bank_journal.id,
        ))
        with self.assertRaises(UserError) as ctx:
            cheque.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot post this cheque", message)
        self.assertIn("Cheque Received Account is not set", message)
        self.assertIn("Go to Settings", message)
        self.assertIn("try again", message)
        self.assertEqual(cheque.state, "draft")

    def test_cheque_paid_account_missing_is_actionable(self):
        self.env.company.cheque_paid_account_id = False
        cheque = self.env["account.cheque"].create(self._base_vals())
        with self.assertRaises(UserError) as ctx:
            cheque._get_cheque_paid_account_id()
        message = str(ctx.exception)
        self.assertIn("Cannot post this cheque", message)
        self.assertIn("Cheque Paid Account is not set", message)
        self.assertIn("Go to Settings", message)

    def test_bank_account_not_set_is_actionable(self):
        """A cheque without a usable bank account names the cheque field."""
        cheque = self.env["account.cheque"].create(self._base_vals())
        with self.assertRaises(UserError) as ctx:
            cheque._get_bank_account_id()
        message = str(ctx.exception)
        self.assertIn("Cannot post this cheque", message)
        self.assertIn("Bank Account is not set", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertIn("try again", message)

    # ------------------------------------------------------------------
    # Register payment / deposit gates (L4)
    # ------------------------------------------------------------------
    def test_register_payment_supplier_is_actionable(self):
        cheque = self.env["account.cheque"].create(self._base_vals(
            cheque_type="supplier",
            partner_id=self.supplier.id,
            pay_to="Guard Supplier",
            bank_id=self.bank.id,
            journal_id=self.bank_journal.id,
        ))
        with self.assertRaises(UserError) as ctx:
            cheque.action_register_payment()
        message = str(ctx.exception)
        self.assertIn("Cannot register this cheque as a receipt", message)
        self.assertIn("Go to Cheque Details", message)
        self.assertIn("try again", message)

    def test_deposit_requires_cheque_received_account(self):
        cheque = self.env["account.cheque"].create(self._base_vals(
            journal_id=self.bank_journal.id,
        ))
        cheque.action_register_payment()
        self.assertTrue(cheque.payment_id)
        self.env.company.cheque_received_account_id = False
        with self.assertRaises(UserError) as ctx:
            cheque.action_deposit()
        message = str(ctx.exception)
        self.assertIn("Cannot deposit this cheque", message)
        self.assertIn("Cheque Received Account is not set", message)
        self.assertIn("Go to Settings", message)

    # ------------------------------------------------------------------
    # Cheque book gates (L4)
    # ------------------------------------------------------------------
    def test_cheque_book_list_requires_digit(self):
        book = self.env["account.cheque.book"].create({
            "journal_id": self.bank_journal.id,
            "first_cheque_no": "ABCD",
        })
        with self.assertRaises(ValidationError) as ctx:
            book.list_cheques()
        message = str(ctx.exception)
        self.assertIn("Cannot generate cheque leaves", message)
        self.assertIn("has no digit", message)
        self.assertIn("Go to the cheque book", message)
        self.assertIn("try again", message)

    def test_cheque_book_confirm_requires_leaves(self):
        book = self.env["account.cheque.book"].create({
            "journal_id": self.bank_journal.id,
            "first_cheque_no": "7001",
        })
        with self.assertRaises(UserError) as ctx:
            book.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this cheque book", message)
        self.assertIn("List Cheques", message)
        self.assertIn("try again", message)
