# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import Command, fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestDeliveryInstruction(TransactionCase):
    """Behavioural tests for the Delivery Instruction layer (spec §17)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref("base.main_company")
        cls.uom = cls.env.ref("uom.product_uom_unit")
        # od19_delivery_label requires a DEPT code on the outgoing picking that
        # ``action_confirm`` creates. The default DEPT is resolved from the
        # current user's employee department, so give the environment user one
        # (same setup as od19_billing_request tests).
        cls.department = cls.env["hr.department"].sudo().create(
            {"name": "DI Test Department", "code": "DIT"}
        )
        cls.env["hr.employee"].sudo().create(
            {
                "name": "DI Test Employee",
                "user_id": cls.env.uid,
                "department_id": cls.department.id,
            }
        )
        # The instruction is numbered from the salesperson's department, so keep
        # the order assigned to a department-free user to retain the default
        # "GEN" sequence (the env user's department above is only there to
        # satisfy the outgoing picking's DEPT requirement).
        cls.salesperson = cls.env["res.users"].create(
            {
                "name": "DI Salesperson No Dept",
                "login": "od19_di_salesperson_no_dept",
                "email": "od19_di_salesperson_no_dept@example.com",
            }
        )
        cls.partner = cls.env["res.partner"].create({"name": "DI Customer"})
        cls.product_a = cls.env["product.product"].create(
            {
                "name": "DI Product A",
                "type": "consu",
                "is_storable": True,
                "uom_id": cls.uom.id,
            }
        )
        cls.product_b = cls.env["product.product"].create(
            {
                "name": "DI Product B",
                "type": "consu",
                "is_storable": True,
                "uom_id": cls.uom.id,
            }
        )
        cls.so = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": cls.product_a.id,
                            "product_uom_qty": 10.0,
                            "price_unit": 100.0,
                            "product_uom_id": cls.uom.id,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": cls.product_b.id,
                            "product_uom_qty": 5.0,
                            "price_unit": 50.0,
                            "product_uom_id": cls.uom.id,
                        }
                    ),
                ],
            }
        )
        cls.so.user_id = cls.salesperson
        cls.so.action_confirm()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _so_line(self, product):
        return self.so.order_line.filtered(
            lambda line: line.product_id == product
        )[:1]

    def _new_di(self, qty_a=0.0, qty_b=0.0, **kwargs):
        lines = []
        if qty_a:
            lines.append(
                Command.create(
                    {
                        "sale_line_id": self._so_line(self.product_a).id,
                        "qty_instructed": qty_a,
                    }
                )
            )
        if qty_b:
            lines.append(
                Command.create(
                    {
                        "sale_line_id": self._so_line(self.product_b).id,
                        "qty_instructed": qty_b,
                    }
                )
            )
        vals = {"sale_order_id": self.so.id, "line_ids": lines}
        vals.update(kwargs)
        return self.env["od19.delivery.instruction"].create(vals)

    # ------------------------------------------------------------------
    # 1. Create from sales order pulls remaining lines
    # ------------------------------------------------------------------
    def test_create_from_sale_order_pulls_remaining(self):
        action = self.so.action_od19_create_delivery_instruction()
        di = self.env["od19.delivery.instruction"].browse(action["res_id"])
        self.assertEqual(di.sale_order_id, self.so)
        self.assertEqual(len(di.line_ids), 2)
        self.assertTrue(all(line.qty_instructed > 0 for line in di.line_ids))
        # The sales order has no project and its salesperson has no employee,
        # so the shared "GEN" sequence numbers it (DI/GEN/<YY>/#####).
        self.assertTrue(di.name.startswith("DI/GEN/"))
        self.assertEqual(di.partner_id, self.partner)
        self.assertEqual(di.salesperson_id, self.so.user_id)

    # ------------------------------------------------------------------
    # 1b. The document number carries the department code
    # ------------------------------------------------------------------
    def test_number_uses_department_code(self):
        department = self.env["hr.department"].create(
            {"name": "DI Department", "code": "IAT"}
        )
        salesperson = self.env["res.users"].create(
            {
                "name": "DI Salesperson",
                "login": "od19_di_salesperson",
                "email": "od19_di_salesperson@example.com",
            }
        )
        self.env["hr.employee"].create(
            {
                "name": "DI Salesperson Employee",
                "user_id": salesperson.id,
                "department_id": department.id,
            }
        )
        self.so.user_id = salesperson
        di = self._new_di(qty_a=1.0)
        self.assertTrue(di.name.startswith("DI/IAT/"))

    # ------------------------------------------------------------------
    # 2. Multiple instructions trace back to the same SO
    # ------------------------------------------------------------------
    def test_multiple_rounds_trace_to_so(self):
        first = self._new_di(qty_a=8.0)
        first.requested_delivery_date = fields.Date.today()
        first.action_submit()
        second = self._new_di(qty_a=2.0)
        second.requested_delivery_date = fields.Date.today()
        second.action_submit()
        self.assertEqual(first.sale_order_id, second.sale_order_id)
        self.assertEqual(
            first.line_ids.qty_prev_instructed + second.line_ids.qty_prev_instructed,
            8.0,
        )
        self.assertIn("in_progress", self.so.od19_delivery_summary_state)
        self.assertEqual(self.so.od19_delivery_instruction_count, 2)

    # ------------------------------------------------------------------
    # 3. Over-remaining is blocked with a clear message
    # ------------------------------------------------------------------
    def test_block_over_remaining(self):
        first = self._new_di(qty_a=8.0)
        first.requested_delivery_date = fields.Date.today()
        first.action_submit()
        second = self._new_di(qty_a=5.0)
        second.requested_delivery_date = fields.Date.today()
        with self.assertRaises(UserError):
            second.action_submit()

    def test_remaining_to_instruct_on_so_line(self):
        line = self._so_line(self.product_a)
        self.assertEqual(line.od19_remaining_to_instruct, 10.0)
        di = self._new_di(qty_a=4.0)
        di.requested_delivery_date = fields.Date.today()
        di.action_submit()
        # od19_instructed_qty is a non-stored compute aggregated from another
        # model, so the ORM cannot invalidate the cached value automatically.
        line.invalidate_recordset(
            ["od19_instructed_qty", "od19_remaining_to_instruct"]
        )
        self.assertEqual(line.od19_instructed_qty, 4.0)
        self.assertEqual(line.od19_remaining_to_instruct, 6.0)

    # ------------------------------------------------------------------
    # 4 & 5. Submit validation
    # ------------------------------------------------------------------
    def test_submit_requires_delivery_date(self):
        di = self._new_di(qty_a=2.0)
        with self.assertRaises(UserError):
            di.action_submit()

    def test_submit_requires_active_line(self):
        di = self._new_di(qty_a=0.0)
        di.requested_delivery_date = fields.Date.today()
        with self.assertRaises(UserError):
            di.action_submit()

    # ------------------------------------------------------------------
    # 6. Draft-only origin
    # ------------------------------------------------------------------
    def test_draft_sale_order_rejected(self):
        draft = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product_a.id,
                            "product_uom_qty": 1.0,
                            "price_unit": 10.0,
                            "product_uom_id": self.uom.id,
                        }
                    )
                ],
            }
        )
        with self.assertRaises(ValidationError):
            self.env["od19.delivery.instruction"].create(
                {"sale_order_id": draft.id}
            )

    # ------------------------------------------------------------------
    # 7. Lock the quantity after submit (control §10.3)
    # ------------------------------------------------------------------
    def test_qty_locked_after_submit(self):
        di = self._new_di(qty_a=2.0)
        di.requested_delivery_date = fields.Date.today()
        di.action_submit()
        self.assertEqual(di.state, "submitted")
        with self.assertRaises(UserError):
            di.line_ids.write({"qty_instructed": 3.0})
        with self.assertRaises(UserError):
            di.write({"requested_delivery_date": False})

    # ------------------------------------------------------------------
    # 8. Hold / cancel requires a reason and records it
    # ------------------------------------------------------------------
    def test_hold_requires_reason_and_records(self):
        di = self._new_di(qty_a=2.0)
        di.requested_delivery_date = fields.Date.today()
        di.action_submit()
        with self.assertRaises(UserError):
            di._od19_do_hold("")
        wizard = self.env["od19.delivery.instruction.reason"].create(
            {
                "instruction_id": di.id,
                "action_type": "hold",
                "reason": "Waiting for customer confirmation",
            }
        )
        wizard.action_apply()
        self.assertEqual(di.state, "on_hold")
        self.assertEqual(di.hold_reason, "Waiting for customer confirmation")

        di.action_resume()
        self.assertEqual(di.state, "received")

    def test_cancel_records_reason(self):
        di = self._new_di(qty_a=2.0)
        wizard = self.env["od19.delivery.instruction.reason"].create(
            {
                "instruction_id": di.id,
                "action_type": "cancel",
                "reason": "Customer cancelled the line",
            }
        )
        wizard.action_apply()
        self.assertEqual(di.state, "cancelled")
        self.assertEqual(di.cancel_reason, "Customer cancelled the line")

    # ------------------------------------------------------------------
    # 9. Revise creates a linked draft copy
    # ------------------------------------------------------------------
    def test_revise_links_previous(self):
        di = self._new_di(qty_a=2.0)
        di.requested_delivery_date = fields.Date.today()
        di.action_submit()
        action = di.action_revise()
        new = self.env["od19.delivery.instruction"].browse(action["res_id"])
        self.assertEqual(new.previous_instruction_id, di)
        self.assertEqual(new.state, "draft")
        self.assertIn(new, di.next_instruction_ids)

    # ------------------------------------------------------------------
    # 10. Applying the instruction directs the transfer quantity
    # ------------------------------------------------------------------
    def test_apply_to_transfers_sets_move_qty(self):
        di = self._new_di(qty_a=4.0)
        di.requested_delivery_date = fields.Date.today()
        di.action_submit()
        di.action_start()
        self.assertEqual(di.state, "in_progress")
        move = self.env["stock.move"].search(
            [
                ("sale_line_id", "=", self._so_line(self.product_a).id),
                ("picking_code", "=", "outgoing"),
                ("state", "not in", ("done", "cancel")),
            ],
            limit=1,
        )
        self.assertTrue(move)
        self.assertAlmostEqual(move.product_uom_qty, 4.0)
        self.assertEqual(move.picking_id.od19_instruction_id, di)

    # ------------------------------------------------------------------
    # 11. Reset to draft only while not executed
    # ------------------------------------------------------------------
    def test_reset_to_draft(self):
        di = self._new_di(qty_a=2.0)
        di._od19_do_cancel("mistake")
        di.action_reset_draft()
        self.assertEqual(di.state, "draft")
        self.assertFalse(di.cancel_reason)

    # ------------------------------------------------------------------
    # 12. Smart button: progress quantities
    # ------------------------------------------------------------------
    def test_delivery_progress_qty(self):
        self.assertEqual(self.so.od19_delivery_ordered_qty, 15.0)
        self.assertEqual(self.so.od19_delivery_done_qty, 0.0)

    # ------------------------------------------------------------------
    # 13. Smart button: dispatches to create when nothing instructed yet
    # ------------------------------------------------------------------
    def test_smart_action_creates_when_no_instruction(self):
        self.assertEqual(self.so.od19_delivery_instruction_count, 0)
        action = self.so.action_od19_delivery_smart()
        self.assertEqual(action["res_model"], "od19.delivery.instruction")
        self.assertTrue(action.get("res_id"))
        di = self.env["od19.delivery.instruction"].browse(action["res_id"])
        self.assertEqual(di.sale_order_id, self.so)

    # ------------------------------------------------------------------
    # 14. Smart button: dispatches to the list once an instruction exists
    # ------------------------------------------------------------------
    def test_smart_action_views_when_instruction_exists(self):
        self._new_di(qty_a=3.0)
        action = self.so.action_od19_delivery_smart()
        self.assertEqual(action["res_model"], "od19.delivery.instruction")
        self.assertEqual(action["view_mode"], "list,form")
        self.assertFalse(action.get("res_id"))
        self.assertEqual(action["domain"], [("sale_order_id", "=", self.so.id)])
