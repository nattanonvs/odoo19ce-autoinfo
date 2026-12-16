# -*- coding: utf-8 -*-
from datetime import date

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestSaleCustomerRef(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {"name": "Customer Ref Partner", "is_company": True}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Customer Ref Product", "list_price": 100.0}
        )

    def _make_order(self, **values):
        base = {
            "partner_id": self.partner.id,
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
        base.update(values)
        return self.env["sale.order"].create(base)

    def test_field_exists(self):
        self.assertIn(
            "od19_client_order_ref_date", self.env["sale.order"]._fields
        )

    def test_confirm_without_reference_is_allowed(self):
        order = self._make_order()
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    def test_confirm_reference_without_date_is_blocked(self):
        order = self._make_order(client_order_ref="PO-2026-001")
        with self.assertRaises(UserError):
            order.action_confirm()
        self.assertEqual(order.state, "draft")

    def test_confirm_reference_with_date_is_allowed(self):
        order = self._make_order(
            client_order_ref="PO-2026-001",
            od19_client_order_ref_date="2026-12-01",
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")
        self.assertEqual(order.od19_client_order_ref_date, date(2026, 12, 1))

    def test_report_view_is_installed(self):
        view = self.env.ref(
            "od19_sale_customer_ref.report_saleorder_document_od19_customer_ref"
        )
        self.assertIn("od19_client_order_ref_date", view.arch)

    def test_form_view_exposes_date_field(self):
        view = self.env.ref(
            "od19_sale_customer_ref.view_order_form_od19_sale_customer_ref"
        )
        self.assertIn("od19_client_order_ref_date", view.arch)

    def test_quotation_report_renders_reference_date(self):
        order = self._make_order(
            client_order_ref="PO-2026-001",
            od19_client_order_ref_date="2026-12-01",
        )
        html, _report_type = self.env[
            "ir.actions.report"
        ]._render_qweb_html("sale.report_saleorder", order.ids)
        html = html.decode("utf-8") if isinstance(html, bytes) else html
        self.assertIn("PO-2026-001", html)
        self.assertIn("2026", html)
