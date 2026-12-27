from odoo import fields
from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestArApBillingSummary(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Summary = cls.env["od19.ar.ap.billing.summary"]
        cls.customer = cls.env["res.partner"].create({"name": "AR/AP Test Customer"})
        cls.vendor = cls.env["res.partner"].create({"name": "AR/AP Test Vendor"})
        # Fixtures for the department / job type breakdowns.
        cls.project_department = cls.env["hr.department"].create(
            {"name": "AR/AP Project Dept"}
        )
        cls.sales_department = cls.env["hr.department"].create(
            {"name": "AR/AP Sales Dept"}
        )
        # A dedicated salesperson with exactly one employee, so the
        # "no project -> salesperson's department" fallback is deterministic
        # and does not pick up whatever demo employee is on the admin user.
        cls.sales_user = new_test_user(
            cls.env, login="od19_ar_ap_billing_sales"
        )
        cls.env["hr.employee"].create({
            "name": "AR/AP Salesperson",
            "user_id": cls.sales_user.id,
            "department_id": cls.sales_department.id,
        })
        cls.customer_project = cls.env["project.project"].create({
            "name": "AR/AP Test Project",
            "job_no": "JBT26-0001",
            "od19_department_id": cls.project_department.id,
            "od19_project_type": "job",
        })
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

    def _create_confirmed_sale(self, **overrides):
        values = {
            "partner_id": self.customer.id,
            "order_line": [(0, 0, {
                "product_id": self.sale_product.id,
                "product_uom_qty": 2.0,
                "price_unit": 100.0,
            })],
        }
        values.update(overrides)
        order = self.env["sale.order"].create(values)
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
        # ``button_confirm`` is gated by the procurement approval flow
        # (od19_purchase_procurement_core): a purchase order must be approved
        # before it can be confirmed.
        order.action_od19_submit_for_approval()
        order.action_od19_approve()
        order.button_confirm()
        return order

    def _register_payment(self, invoice, amount):
        wizard = self.env["account.payment.register"].with_context(
            active_model="account.move",
            active_ids=invoice.ids,
            active_id=invoice.id,
            # Bypass the cross-module "Prepare -> Approve" payable gate
            # (od19_accounting_payment_voucher_reports), which is enforced on
            # some databases and would block posting a supplier payment. This
            # reporting test posts the payment directly, as it does for the
            # purchase approval flow in :meth:`_create_confirmed_purchase`.
            od19_skip_prepare_gate=True,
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
        # The Thai purchase-tax localization (l10n_th_account_tax) requires a
        # tax invoice number and date on vendor bills before posting.
        bill.tax_invoice_ids.write({
            "tax_invoice_number": "TEST-TINV-001",
            "tax_invoice_date": bill.invoice_date,
        })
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

    def test_department_and_job_type_from_project(self):
        order = self._create_confirmed_sale(
            od19_project_id=self.customer_project.id
        )
        row = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertEqual(row.department_id, self.project_department)
        self.assertEqual(row.project_type, "job")
        self.assertEqual(row.job_no, "JBT26-0001")
        self.assertEqual(row.job_type_code, "JBT")

    def test_department_falls_back_to_salesperson(self):
        order = self._create_confirmed_sale(user_id=self.sales_user.id)
        row = self.Summary.search([
            ("document_type", "=", "sale"),
            ("order_id", "=", order.id),
        ])
        self.assertEqual(len(row), 1)
        self.assertEqual(row.department_id, self.sales_department)
        self.assertFalse(row.project_type)
        self.assertFalse(row.job_type_code)

    def test_wizard_generates_department_lines(self):
        order = self._create_confirmed_sale(
            od19_project_id=self.customer_project.id
        )
        wizard = self.env["od19.ar.ap.billing.summary.wizard"].create({
            "document_type": "sale",
            "granularity": "department",
            "department_ids": [(6, 0, [self.project_department.id])],
        })
        wizard.action_generate()
        self.assertTrue(wizard.line_ids)
        line = wizard.line_ids[0]
        self.assertIn(self.project_department.name, line.group_label)
        self.assertEqual(line.document_count, 1)
        self.assertAlmostEqual(line.amount_to_invoice, 200.0, places=2)

    def test_wizard_generates_job_type_lines(self):
        self._create_confirmed_sale(od19_project_id=self.customer_project.id)
        wizard = self.env["od19.ar.ap.billing.summary.wizard"].create({
            "document_type": "sale",
            "granularity": "job_type",
            "job_type_code": "JBT",
        })
        wizard.action_generate()
        self.assertTrue(wizard.line_ids)
        self.assertTrue(
            all("JBT" in line.group_label for line in wizard.line_ids)
        )

    def test_export_xlsx_creates_attachment(self):
        self._create_confirmed_sale(
            od19_project_id=self.customer_project.id
        )
        wizard = self.env["od19.ar.ap.billing.summary.wizard"].create({
            "document_type": "sale",
            "granularity": "department",
            "department_ids": [(6, 0, [self.project_department.id])],
        })
        action = wizard.action_export_xlsx()
        self.assertEqual(action["type"], "ir.actions.act_url")
        attachment = self.env["ir.attachment"].search([
            ("res_model", "=", "od19.ar.ap.billing.summary.wizard"),
            ("res_id", "=", wizard.id),
        ], limit=1)
        self.assertTrue(attachment)
        self.assertTrue(attachment.name.endswith(".xlsx"))
        self.assertTrue(attachment.datas)

    # ------------------------------------------------------------------
    # Smart button (sale / purchase order form)
    # ------------------------------------------------------------------

    def test_sale_order_button_is_zero_without_bills(self):
        order = self._create_confirmed_sale()
        self.assertAlmostEqual(order.od19_billing_paid, 0.0, places=2)
        self.assertAlmostEqual(order.od19_billing_unpaid, 0.0, places=2)

    def test_sale_order_button_shows_paid_and_unpaid(self):
        order = self._create_confirmed_sale()
        invoice = order._create_invoices()
        invoice.invoice_date = fields.Date.today()
        invoice.action_post()
        invoice.invalidate_recordset()
        total = invoice.amount_total
        self._register_payment(invoice, total / 2.0)
        order.invalidate_recordset()

        self.assertAlmostEqual(order.od19_billing_paid, total / 2.0, places=2)
        self.assertAlmostEqual(order.od19_billing_unpaid, total / 2.0, places=2)

    def test_purchase_order_button_shows_paid_and_unpaid(self):
        order = self._create_confirmed_purchase()
        order.action_create_invoice()
        bill = self.env["account.move"].search([
            ("invoice_origin", "=", order.name),
            ("move_type", "=", "in_invoice"),
        ], limit=1)
        bill.invoice_date = fields.Date.today()
        bill.tax_invoice_ids.write({
            "tax_invoice_number": "TEST-TINV-BTN-001",
            "tax_invoice_date": bill.invoice_date,
        })
        bill.action_post()
        bill.invalidate_recordset()
        total = bill.amount_total
        self._register_payment(bill, total / 2.0)
        order.invalidate_recordset()

        self.assertAlmostEqual(order.od19_billing_paid, total / 2.0, places=2)
        self.assertAlmostEqual(order.od19_billing_unpaid, total / 2.0, places=2)

    def test_sale_order_button_excludes_draft_and_cancel_from_totals(self):
        order = self._create_confirmed_sale()
        # A draft invoice is linked (shown in the drill-down) but is not posted,
        # so it must not move the button figures.
        draft = order._create_invoices()
        self.assertIn(draft, order.invoice_ids)
        order.invalidate_recordset()
        self.assertAlmostEqual(order.od19_billing_paid, 0.0, places=2)
        self.assertAlmostEqual(order.od19_billing_unpaid, 0.0, places=2)
        self.assertFalse(draft.od19_counted_in_order_settlement)

        draft.button_cancel()
        self.assertIn(draft, order.invoice_ids)
        order.invalidate_recordset()
        self.assertAlmostEqual(order.od19_billing_unpaid, 0.0, places=2)

    def test_sale_order_button_action_lists_all_linked_bills(self):
        order = self._create_confirmed_sale()
        invoice = order._create_invoices()
        action = order.action_od19_open_billing_documents()
        self.assertEqual(action["res_model"], "account.move")
        self.assertIn(("id", "in", invoice.ids), action["domain"])
        list_view_id = self.env.ref(
            "od19_ar_ap_billing_summary.view_od19_order_bills_list"
        ).id
        self.assertEqual(action["views"][0][0], list_view_id)
