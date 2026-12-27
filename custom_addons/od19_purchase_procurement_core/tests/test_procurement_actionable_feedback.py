from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestProcurementActionableFeedback(TransactionCase):
    """Regression tests for the actionable messages on the requisition gate.

    Every blocking message must answer *What is wrong? Where? What should the
    user do?* and end with "try again" (OD19 Validation & Feedback Standard
    §8.2). The gate itself runs on the server so it cannot be bypassed through
    RPC/import.
    """

    def setUp(self):
        super().setUp()
        self.vendor = self.env["res.partner"].create(
            {"name": "Gate Vendor", "company_type": "company"}
        )
        self.product = self.env["product.product"].create(
            {"name": "Gate Product", "purchase_ok": True, "type": "consu"}
        )
        base_user_group = self.env.ref("base.group_user")
        purchase_user_group = self.env.ref("purchase.group_purchase_user")
        purchase_manager_group = self.env.ref("purchase.group_purchase_manager")
        self.manager = (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": "Gate Manager",
                    "login": "gate.manager@example.com",
                    "email": "gate.manager@example.com",
                    "company_id": self.env.company.id,
                    "company_ids": [(6, 0, [self.env.company.id])],
                    "group_ids": [
                        (
                            6,
                            0,
                            [
                                base_user_group.id,
                                purchase_user_group.id,
                                purchase_manager_group.id,
                            ],
                        )
                    ],
                }
            )
        )

    def _line(self, **overrides):
        vals = {
            "product_id": self.product.id,
            "product_qty": 2,
            "product_uom_id": self.product.uom_id.id,
            "price_unit": 50,
        }
        vals.update(overrides)
        return (0, 0, vals)

    def _create_requisition(self, **overrides):
        vals = {
            "vendor_id": self.vendor.id,
            "requisition_type": "blanket_order",
            "line_ids": [self._line()],
        }
        vals.update(overrides)
        return self.env["purchase.requisition"].create(vals)

    def _assert_actionable(self, message, needle):
        self.assertIn(needle, message)
        self.assertIn("try again", message)

    def test_submit_without_lines_is_actionable(self):
        requisition = self._create_requisition(line_ids=False)
        with self.assertRaises(UserError) as caught:
            requisition.action_od19_submit_for_approval()
        self._assert_actionable(
            caught.exception.args[0], "add at least one product line"
        )

    def test_submit_without_vendor_for_blanket_order_is_actionable(self):
        requisition = self._create_requisition(vendor_id=False)
        with self.assertRaises(UserError) as caught:
            requisition.action_od19_submit_for_approval()
        self._assert_actionable(
            caught.exception.args[0], "select the vendor for this agreement"
        )

    def test_purchase_template_does_not_require_vendor(self):
        requisition = self._create_requisition(
            requisition_type="purchase_template", vendor_id=False
        )
        requisition.action_od19_submit_for_approval()
        self.assertEqual(requisition.od19_approval_state, "submitted")

    def test_confirm_without_approval_is_actionable(self):
        requisition = self._create_requisition()
        with self.assertRaises(UserError) as caught:
            requisition.action_confirm()
        self._assert_actionable(caught.exception.args[0], "Approval State")

    def test_direct_write_of_approval_state_is_actionable(self):
        requisition = self._create_requisition()
        with self.assertRaises(UserError) as caught:
            requisition.write({"od19_approval_state": "approved"})
        self._assert_actionable(caught.exception.args[0], "Approval State")

    def test_approve_without_submit_is_actionable(self):
        requisition = self._create_requisition()
        with self.assertRaises(UserError) as caught:
            requisition.with_user(self.manager).action_od19_approve()
        self._assert_actionable(caught.exception.args[0], "Submit for Approval")

    def test_submit_and_approve_succeeds_when_complete(self):
        requisition = self._create_requisition()
        requisition.action_od19_submit_for_approval()
        requisition.with_user(self.manager).action_od19_approve()
        self.assertEqual(requisition.od19_approval_state, "approved")
