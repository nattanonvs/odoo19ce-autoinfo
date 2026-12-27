# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestSupplierQualityBlock(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.PO = cls.env["purchase.order"]
        cls.Partner = cls.env["res.partner"]

        cls.approved_supplier = cls.Partner.create(
            {"name": "Approved Supplier", "company_type": "company"}
        )
        cls.approved_supplier.od19_iso_supplier_status = "approved"

        cls.suspended_supplier = cls.Partner.create(
            {"name": "Suspended Supplier", "company_type": "company"}
        )
        cls.suspended_supplier.od19_iso_supplier_status = "suspended"

        cls.disqualified_supplier = cls.Partner.create(
            {"name": "Disqualified Supplier", "company_type": "company"}
        )
        cls.disqualified_supplier.od19_iso_supplier_status = "disqualified"

        cls.env.company.enable_supplier_quality_block = True

    def test_po_create_with_approved_supplier_ok(self):
        order = self.PO.create({"partner_id": self.approved_supplier.id})
        self.assertTrue(order.id)

    def test_po_create_with_suspended_supplier_blocked(self):
        with self.assertRaises(UserError):
            self.PO.create({"partner_id": self.suspended_supplier.id})

    def test_po_create_with_disqualified_supplier_blocked(self):
        with self.assertRaises(UserError):
            self.PO.create({"partner_id": self.disqualified_supplier.id})

    def test_po_write_to_suspended_supplier_blocked(self):
        order = self.PO.create({"partner_id": self.approved_supplier.id})
        with self.assertRaises(UserError):
            order.write({"partner_id": self.suspended_supplier.id})

    def test_po_override_allowed_with_reason(self):
        # As admin/system, override should work with a reason.
        order = self.PO.create(
            {
                "partner_id": self.suspended_supplier.id,
                "override_supplier_block": True,
                "override_supplier_block_reason": "Urgent procurement",
            }
        )
        self.assertTrue(order.id)

    def test_po_override_without_reason_blocked(self):
        with self.assertRaises(UserError):
            self.PO.create(
                {
                    "partner_id": self.suspended_supplier.id,
                    "override_supplier_block": True,
                }
            )

    def test_block_disabled_allows_po(self):
        self.env.company.enable_supplier_quality_block = False
        order = self.PO.create({"partner_id": self.suspended_supplier.id})
        self.assertTrue(order.id)


class TestSupplierEvaluationGate(TransactionCase):
    """OD19 gates on the supplier evaluation workflow."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {"name": "Eval Supplier", "company_type": "company"}
        )

    def _create_evaluation(self, **overrides):
        vals = {"partner_id": self.partner.id, "eval_type": "initial"}
        vals.update(overrides)
        return self.env["od19.iso.supplier.evaluation"].create(vals)

    def _add_criteria(self, evaluation, score=8):
        return self.env["od19.iso.supplier.eval.criteria"].create({
            "evaluation_id": evaluation.id,
            "name": "Quality",
            "category": "quality",
            "weight": 100,
            "max_score": 10,
            "score": score,
        })

    def test_done_blocked_without_criteria_and_result(self):
        evaluation = self._create_evaluation()
        evaluation.action_start()
        with self.assertRaises(UserError) as ctx:
            evaluation.action_done()
        self.assertEqual(evaluation.status, "in_progress")
        message = str(ctx.exception)
        self.assertIn("Evaluation Criteria", message)
        self.assertIn("Evaluation Result", message)

    def test_done_allowed_with_criteria_and_result(self):
        evaluation = self._create_evaluation()
        evaluation.action_start()
        self._add_criteria(evaluation)
        evaluation.result = "approved"
        evaluation.action_done()
        self.assertEqual(evaluation.status, "done")
        self.assertEqual(self.partner.od19_iso_supplier_status, "approved")

    def test_done_gate_is_server_side(self):
        evaluation = self._create_evaluation()
        evaluation.action_start()
        with self.assertRaises(UserError):
            evaluation.sudo().action_done()
        self.assertEqual(evaluation.status, "in_progress")


class TestSupplierQualityActionableFeedback(TransactionCase):
    """P5: gate/validation messages must be actionable (What / Where / fix)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.PO = cls.env["purchase.order"]
        cls.Partner = cls.env["res.partner"]
        cls.suspended_supplier = cls.Partner.create(
            {"name": "Blocked Feedback Supplier", "company_type": "company"}
        )
        cls.suspended_supplier.od19_iso_supplier_status = "suspended"
        cls.env.company.enable_supplier_quality_block = True

    def _assert_actionable(self, message, *needles):
        for needle in needles:
            self.assertIn(needle, message)
        self.assertIn("try again", message)

    def test_po_block_message_is_actionable(self):
        with self.assertRaises(UserError) as ctx:
            self.PO.create({"partner_id": self.suspended_supplier.id})
        self._assert_actionable(
            str(ctx.exception), "Purchase Order", "Override Reason"
        )

    def test_evaluation_score_message_is_actionable(self):
        partner = self.Partner.create(
            {"name": "Eval Feedback Supplier", "company_type": "company"}
        )
        evaluation = self.env["od19.iso.supplier.evaluation"].create(
            {"partner_id": partner.id, "eval_type": "initial"}
        )
        with self.assertRaises(ValidationError) as ctx:
            self.env["od19.iso.supplier.eval.criteria"].create({
                "evaluation_id": evaluation.id,
                "name": "Quality",
                "category": "quality",
                "weight": 100,
                "max_score": 10,
                "score": 20,
            })
        self._assert_actionable(
            str(ctx.exception), "Supplier Evaluation", "Achieved Score"
        )
