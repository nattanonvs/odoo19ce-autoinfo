# -*- coding: utf-8 -*-
from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestAccountMoveCustomerRef(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {"name": "Invoice Ref Partner", "is_company": True}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Invoice Ref Product", "list_price": 100.0}
        )

    def _make_invoice(self, **values):
        base = {
            "move_type": "out_invoice",
            "partner_id": self.partner.id,
            "invoice_date": fields.Date.today(),
            "invoice_line_ids": [
                (
                    0,
                    0,
                    {
                        "product_id": self.product.id,
                        "quantity": 1.0,
                        "price_unit": 100.0,
                    },
                )
            ],
        }
        base.update(values)
        return self.env["account.move"].create(base)

    def test_field_exists(self):
        self.assertIn(
            "od19_customer_ref_date", self.env["account.move"]._fields
        )

    def test_post_without_reference_is_allowed(self):
        move = self._make_invoice()
        move.action_post()
        self.assertEqual(move.state, "posted")

    def test_post_reference_without_date_is_blocked(self):
        move = self._make_invoice(ref="PO-2026-001")
        with self.assertRaises(UserError):
            move.action_post()
        self.assertEqual(move.state, "draft")

    def test_post_reference_with_date_is_allowed(self):
        move = self._make_invoice(
            ref="PO-2026-001",
            od19_customer_ref_date="2026-12-01",
        )
        move.action_post()
        self.assertEqual(move.state, "posted")
        self.assertEqual(move.od19_customer_ref_date, fields.Date.to_date("2026-12-01"))

    def test_sale_order_name_in_ref_does_not_require_date(self):
        """When core copies the SO name into ref, no date is required."""
        move = self._make_invoice(ref="S00001", invoice_origin="S00001")
        move.action_post()
        self.assertEqual(move.state, "posted")

    def test_invoice_from_sale_order_copies_reference_date(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "client_order_ref": "PO-2026-009",
                "od19_client_order_ref_date": "2026-12-05",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1.0,
                            "price_unit": 100.0,
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        order._create_invoices()
        invoice = order.invoice_ids
        self.assertEqual(len(invoice), 1)
        self.assertEqual(invoice.od19_customer_ref_date, fields.Date.to_date("2026-12-05"))
        invoice.action_post()
        self.assertEqual(invoice.state, "posted")

    def test_form_view_exposes_date_field(self):
        view = self.env.ref(
            "od19_sale_customer_ref.view_move_form_od19_customer_ref_date"
        )
        self.assertIn("od19_customer_ref_date", view.arch)

    def test_invoice_report_renders_reference_date(self):
        move = self._make_invoice(
            ref="PO-2026-001",
            od19_customer_ref_date="2026-12-01",
        )
        move.action_post()
        html, _report_type = self.env[
            "ir.actions.report"
        ]._render_qweb_html("account.report_invoice", move.ids)
        html = html.decode("utf-8") if isinstance(html, bytes) else html
        self.assertIn("Customer Reference Date", html)
