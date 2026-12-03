# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
"""Smart button on the product form (Inventory > Products).

The button counts the billing requests whose lines reference the product and
opens that filtered list.
"""

from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestBillingRequestProductButton(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Billing Button Product", "type": "consu"}
        )
        cls.partner = cls.env["res.partner"].create({"name": "Billing Button Partner"})

    def _request_with_product(self):
        request = self.env["od19.billing.request"].create(
            {"direction": "ar", "partner_id": self.partner.id}
        )
        self.env["od19.billing.request.line"].create(
            {
                "request_id": request.id,
                "product_id": self.product.id,
                "quantity": 1.0,
            }
        )
        return request

    def test_count_reflects_requests_with_product(self):
        template = self.product.product_tmpl_id
        self._request_with_product()
        self.assertEqual(template.od19_billing_request_count, 1)

    def test_count_zero_when_no_request(self):
        other = self.env["product.product"].create(
            {"name": "No Request Product", "type": "consu"}
        )
        self.assertEqual(other.product_tmpl_id.od19_billing_request_count, 0)

    def test_action_opens_filtered_list(self):
        self._request_with_product()
        action = self.product.product_tmpl_id.action_od19_open_billing_requests()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "od19.billing.request")
        self.assertIn(
            ("line_ids.product_id", "in", self.product.product_variant_ids.ids),
            action["domain"],
        )

    def test_product_form_button_view_exists(self):
        self.assertTrue(
            self.env.ref(
                "od19_billing_request.product_template_form_view_od19_billing_request"
            )
        )
