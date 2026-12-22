# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestProductReturn(TransactionCase):
    """Tests for the product return (RMA) workflow."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Return = cls.env["od19.product.return"]
        cls.Wizard = cls.env["od19.product.return.reject.wizard"]
        cls.partner = cls.env["res.partner"].create({"name": "Returning Customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Returned Product",
                "type": "consu",
                "is_storable": True,
            }
        )
        # stock.picking.od19_department_code is required (defined by
        # od19_delivery_label) and auto-filled from the current user's department.
        cls.department = cls.env["hr.department"].create(
            {"name": "Return Dept", "code": "RMA"}
        )
        employees = cls.env["hr.employee"].search(
            [("user_id", "=", cls.env.user.id)]
        )
        if employees:
            employees.write({"department_id": cls.department.id})
        else:
            cls.env["hr.employee"].create(
                {
                    "name": "Return Test User",
                    "user_id": cls.env.user.id,
                    "department_id": cls.department.id,
                }
            )

    def _create_return(self, **overrides):
        vals = {
            "partner_id": self.partner.id,
            "product_id": self.product.id,
            "reason": "defective",
            "return_date": fields.Date.today(),
        }
        vals.update(overrides)
        return self.Return.create(vals)

    # ------------------------------------------------------------------
    # Creation / sequence
    # ------------------------------------------------------------------
    def test_name_auto_sequence(self):
        ret = self._create_return()
        self.assertTrue(ret.name)
        self.assertNotEqual(ret.name, "/")
        self.assertTrue(ret.name.startswith("PR-"))

    def test_defaults(self):
        ret = self._create_return()
        self.assertEqual(ret.state, "draft")
        self.assertEqual(ret.quantity, 1.0)
        self.assertEqual(ret.responsible_id, self.env.user)
        self.assertEqual(ret.uom_id, self.product.uom_id)

    def test_currency_follows_company(self):
        ret = self._create_return()
        self.assertEqual(ret.currency_id, ret.company_id.currency_id)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    def test_quantity_must_be_positive(self):
        with self.assertRaises(ValidationError):
            self._create_return(quantity=0)

    def test_quantity_negative_rejected(self):
        with self.assertRaises(ValidationError):
            self._create_return(quantity=-1)

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def test_confirm_and_approve(self):
        ret = self._create_return()
        ret.action_confirm()
        self.assertEqual(ret.state, "confirmed")
        ret.action_approve()
        self.assertEqual(ret.state, "approved")

    def test_reject_wizard_sets_state_and_reason(self):
        ret = self._create_return()
        wizard = self.Wizard.create(
            {
                "return_id": ret.id,
                "rejection_reason": "Out of warranty period",
            }
        )
        wizard.action_reject()
        self.assertEqual(ret.state, "rejected")
        self.assertEqual(ret.rejection_reason, "Out of warranty period")

    # ------------------------------------------------------------------
    # OD19 validation gates -- actionable feedback
    # ------------------------------------------------------------------
    def test_confirm_when_not_draft_reports_current_state(self):
        ret = self._create_return()
        ret.action_confirm()
        ret.action_approve()
        with self.assertRaises(UserError) as ctx:
            ret.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this product return", message)
        self.assertIn("'approved'", message)

    def test_confirm_requires_lot_for_tracked_product(self):
        tracked = self.env["product.product"].create(
            {
                "name": "Serialized Return Product",
                "type": "consu",
                "is_storable": True,
                "tracking": "serial",
            }
        )
        ret = self._create_return(product_id=tracked.id)
        with self.assertRaises(UserError) as ctx:
            ret.action_confirm()
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this product return", message)
        self.assertIn("Serial/Lot", message)
        self.assertIn("select the Serial/Lot being returned", message)
        self.assertEqual(ret.state, "draft")

    def test_confirm_gate_reports_missing_fields_actionably(self):
        """The gate stays server-side and names the missing field.

        ``new()`` builds an in-memory record that skips the database required
        check, standing in for an RPC/import caller that never filled the form.
        """
        rec = self.Return.new(
            {
                "product_id": self.product.id,
                "quantity": 1.0,
                "reason": "defective",
                "return_date": fields.Date.today(),
            }
        )
        with self.assertRaises(UserError) as ctx:
            rec._od19_gate("confirm", "confirm this product return")
        message = str(ctx.exception)
        self.assertIn("Cannot confirm this product return", message)
        self.assertIn("Customer", message)

    def test_confirm_gate_cannot_be_bypassed_server_side(self):
        """Calling the action directly (as RPC would) still hits the gate."""
        ret = self._create_return()
        # Force a non-draft status the way a rogue caller might.
        ret.write({"state": "approved"})
        with self.assertRaises(UserError) as ctx:
            ret.action_confirm()
        self.assertIn("Cannot confirm this product return", str(ctx.exception))

    def test_approve_when_not_confirmed_reports_current_state(self):
        ret = self._create_return()
        with self.assertRaises(UserError) as ctx:
            ret.action_approve()
        message = str(ctx.exception)
        self.assertIn("Cannot approve this product return", message)
        self.assertIn("'draft'", message)

    def test_return_when_not_approved_reports_current_state(self):
        ret = self._create_return()
        with self.assertRaises(UserError) as ctx:
            ret.action_return()
        message = str(ctx.exception)
        self.assertIn("Cannot receive this product return", message)
        self.assertIn("'draft'", message)

    def test_refund_when_invalid_state_reports_current_state(self):
        ret = self._create_return()
        with self.assertRaises(UserError) as ctx:
            ret.action_refund()
        message = str(ctx.exception)
        self.assertIn("Cannot refund this product return", message)
        self.assertIn("'draft'", message)

    def test_reject_when_already_returned_reports_current_state(self):
        ret = self._create_return()
        ret.action_confirm()
        ret.action_approve()
        ret.action_return()
        with self.assertRaises(UserError) as ctx:
            ret.action_reject()
        message = str(ctx.exception)
        self.assertIn("Cannot reject this product return", message)
        self.assertIn("'returned'", message)

    # ------------------------------------------------------------------
    # action_return
    # ------------------------------------------------------------------
    def test_action_return_requires_approved_state(self):
        ret = self._create_return()
        with self.assertRaises(UserError):
            ret.action_return()
        self.assertFalse(ret.return_picking_id)

    def test_action_return_creates_picking(self):
        ret = self._create_return()
        ret.action_confirm()
        ret.action_approve()
        ret.action_return()
        self.assertEqual(ret.state, "returned")
        self.assertTrue(ret.return_picking_id)
        self.assertEqual(ret.return_picking_id.origin, ret.name)
        self.assertEqual(
            ret.return_picking_id.move_ids.product_id,
            self.product,
        )

    # ------------------------------------------------------------------
    # action_refund
    # ------------------------------------------------------------------
    def test_action_refund_requires_valid_state(self):
        ret = self._create_return()
        with self.assertRaises(UserError):
            ret.action_refund()
        self.assertFalse(ret.refund_move_id)

    def test_action_refund_creates_credit_note(self):
        ret = self._create_return(refund_amount=500.0)
        ret.action_confirm()
        ret.action_approve()
        ret.action_refund()
        self.assertEqual(ret.state, "refunded")
        self.assertTrue(ret.refund_move_id)
        self.assertEqual(ret.refund_move_id.move_type, "out_refund")
        self.assertEqual(ret.refund_move_id.partner_id, self.partner)

    def test_action_refund_is_idempotent(self):
        """Re-running refund must reuse the existing credit note."""
        ret = self._create_return(refund_amount=250.0)
        ret.action_confirm()
        ret.action_approve()
        ret.action_refund()
        first_refund = ret.refund_move_id
        result = ret.action_refund()
        self.assertEqual(ret.refund_move_id, first_refund)
        self.assertEqual(result["res_id"], first_refund.id)
        self.assertEqual(
            self.env["account.move"].search_count(
                [("partner_id", "=", self.partner.id), ("move_type", "=", "out_refund")]
            ),
            1,
        )

    def test_action_refund_falls_back_to_invoice_price(self):
        """Without an explicit amount the linked invoice line price is used."""
        invoice = self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "Original sale",
                            "product_id": self.product.id,
                            "quantity": 1,
                            "price_unit": 750.0,
                        },
                    )
                ],
            }
        )
        ret = self._create_return(invoice_id=invoice.id)
        ret.action_confirm()
        ret.action_approve()
        ret.action_refund()
        self.assertEqual(ret.refund_move_id.invoice_line_ids.price_unit, 750.0)
        self.assertEqual(ret.refund_move_id.company_id, ret.company_id)

    def test_action_return_uses_company_picking_type(self):
        """The return picking must use the record's company operation type."""
        ret = self._create_return()
        ret.action_confirm()
        ret.action_approve()
        ret.action_return()
        self.assertEqual(
            ret.return_picking_id.picking_type_id.company_id,
            ret.company_id,
        )
        self.assertEqual(ret.return_picking_id.move_ids.location_id, ret.return_picking_id.location_id)
        self.assertEqual(
            ret.return_picking_id.move_ids.location_dest_id,
            ret.return_picking_id.location_dest_id,
        )
