from odoo import fields
from odoo.tests.common import TransactionCase


class TestArApBillingSummary(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Summary = cls.env["od19.ar.ap.billing.summary"]
        cls.customer = cls.env["res.partner"].create({"name": "AR/AP Test Customer"})
        cls.vendor = cls.env["res.partner"].create({"name": "AR/AP Test Vendor"})
        cls.sale_product = cls.env["product.product"].create({
            "name": "AR/AP Test Service",
            "type": "service",
            "list_price": 100.0,
            "invoice_policy": "order",
        })
        cls.purchase_product = cls.env["product.product"].create({
            "name": "AR/AP Test Material",
            "type": "consu",
            "standard_price": 50.0,
        })
        # Bill on ordered quantities: with the default ('receive') policy a
        # confirmed PO would show nothing to bill until goods are received.
        cls.purchase_product.purchase_method = "purchase"

    def _create_confirmed_sale(self):
        order = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [(0, 0, {
                "product_id": self.sale_product.id,
                "product_uom_qty": 2.0,
                "price_unit": 100.0,
            })],
        })
        order.action_confirm()
        return order

    def _create_confirmed_purchase(self):
        order = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [(0, 0, {
                "product_id": self.purchase_product.id,
                "product_qty": 3.0,
                "price_unit": 50.0,
            })],
        })
        order.button_confirm()
        return order

    def _register_payment(self, invoice, amount):
        wizard = self.env["account.payment.register"].with_context(
            active_model="account.move",
            active_ids=invoice.ids,
            active_id=invoice.id,
        ).create({
            "amount": amount,
            "payment_date": fields.Date.today(),
        })
        wizard._create_payments()

    def test_sale_order_appears_in_summary(self):
        order = self._create_confirmed_sale()
        row = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertAlmostEqual(row.amount_total, 200.0, places=2)
        self.assertAlmostEqual(row.amount_invoiced, 0.0, places=2)
        self.assertAlmostEqual(row.amount_to_invoice, 200.0, places=2)

    def test_purchase_order_appears_in_summary(self):
        order = self._create_confirmed_purchase()
        row = self.Summary.search([
            ("document_type", "=", "purchase"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertAlmostEqual(row.amount_total, 150.0, places=2)
        self.assertAlmostEqual(row.amount_invoiced, 0.0, places=2)
        self.assertAlmostEqual(row.amount_to_invoice, 150.0, places=2)

    def test_draft_orders_are_excluded(self):
        draft = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "order_line": [(0, 0, {
                "product_id": self.sale_product.id,
                "product_uom_qty": 1.0,
                "price_unit": 100.0,
            })],
        })
        rows = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", draft.id),
        ])
        self.assertFalse(rows)

    def test_read_group_aggregates_remaining_amount(self):
        self._create_confirmed_sale()
        groups = self.Summary._read_group(
            [("document_type", "=", "sale")],
            ["document_type"],
            ["amount_to_invoice:sum"],
        )
        self.assertTrue(groups)
        self.assertGreater(groups[0][1], 0.0)

    def test_wizard_generates_partner_lines(self):
        self._create_confirmed_sale()
        self._create_confirmed_purchase()
        wizard = self.env["od19.ar.ap.billing.summary.wizard"].create({
            "document_type": "all",
            "granularity": "partner",
        })
        wizard.action_generate()
        self.assertTrue(wizard.line_ids)
        self.assertTrue(all(line.document_count > 0 for line in wizard.line_ids))

    def test_sale_invoice_without_payment_is_fully_unpaid(self):
        order = self._create_confirmed_sale()
        invoice = order._create_invoices()
        invoice.invoice_date = fields.Date.today()
        invoice.action_post()
        invoice.invalidate_recordset()

        row = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertAlmostEqual(row.amount_paid, 0.0, places=2)
        self.assertAlmostEqual(row.amount_unpaid, invoice.amount_total, places=2)

    def test_sale_invoice_settlement_splits_paid_and_unpaid(self):
        order = self._create_confirmed_sale()
        invoice = order._create_invoices()
        invoice.invoice_date = fields.Date.today()
        invoice.action_post()
        invoice.invalidate_recordset()
        total = invoice.amount_total
        self._register_payment(invoice, total / 2.0)
        invoice.invalidate_recordset()

        row = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertAlmostEqual(row.amount_paid, total / 2.0, places=2)
        self.assertAlmostEqual(row.amount_unpaid, total / 2.0, places=2)
        self.assertAlmostEqual(
            row.amount_paid,
            invoice.amount_total - invoice.amount_residual,
            places=2,
        )
        self.assertAlmostEqual(row.amount_unpaid, invoice.amount_residual, places=2)

    def test_purchase_bill_settlement_splits_paid_and_unpaid(self):
        order = self._create_confirmed_purchase()
        order.action_create_invoice()
        bill = self.env["account.move"].search([
            ("invoice_origin", "=", order.name),
            ("move_type", "=", "in_invoice"),
        ], limit=1)
        self.assertTrue(bill, "The purchase order should have generated a vendor bill")
        bill.invoice_date = fields.Date.today()
        bill.action_post()
        bill.invalidate_recordset()
        total = bill.amount_total
        self._register_payment(bill, total / 2.0)
        bill.invalidate_recordset()

        row = self.Summary.search([
            ("document_type", "=", "purchase"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertAlmostEqual(row.amount_paid, total / 2.0, places=2)
        self.assertAlmostEqual(row.amount_unpaid, total / 2.0, places=2)
