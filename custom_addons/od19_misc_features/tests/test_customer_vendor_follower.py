# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

PARAM = "od19_misc_features.add_customer_vendor_follower"


@tagged("post_install", "-at_install")
class TestCustomerVendorFollower(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer/Vendor"})
        cls.param = cls.env["ir.config_parameter"].sudo()

    def _create_order(self):
        return self.env["sale.order"].create({"partner_id": self.partner.id})

    def test_default_off(self):
        """Setting off by default: customer is not added as follower."""
        self.param.set_param(PARAM, "False")
        order = self._create_order()
        self.assertNotIn(self.partner, order.message_partner_ids)

    def test_enabled_adds_customer(self):
        """When enabled, the customer is automatically added as follower."""
        self.param.set_param(PARAM, "True")
        order = self._create_order()
        self.assertIn(self.partner, order.message_partner_ids)

    def test_toggle_back_off(self):
        """Turning the setting back off restores the default behaviour."""
        self.param.set_param(PARAM, "True")
        self.param.set_param(PARAM, "False")
        order = self._create_order()
        self.assertNotIn(self.partner, order.message_partner_ids)
