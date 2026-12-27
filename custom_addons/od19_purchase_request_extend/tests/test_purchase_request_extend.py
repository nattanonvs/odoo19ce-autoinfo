from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase, new_test_user


class TestPurchaseRequestExtend(TransactionCase):
    """Tests for the Thai purchase request extension."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]
        cls.Product = cls.env["product.product"]

    def _create_request(self, **overrides):
        vals = {}
        vals.update(overrides)
        return self.Request.create(vals)

    # ------------------------------------------------------------------
    # Defaults & computes
    # ------------------------------------------------------------------
    def test_default_priority_is_normal(self):
        request = self._create_request()
        self.assertEqual(request.od19_priority, "normal")

    def test_budget_year_default_is_buddhist_era(self):
        request = self._create_request()
        expected = str(fields.Date.context_today(self.env.user).year + 543)
        self.assertEqual(request.od19_budget_year, expected)

    def test_justification_required_false_for_normal(self):
        request = self._create_request(od19_priority="normal")
        self.assertFalse(request.od19_justification_required)

    def test_justification_required_true_for_urgent(self):
        request = self._create_request(od19_priority="urgent")
        self.assertTrue(request.od19_justification_required)

    def test_justification_required_true_for_emergency(self):
        request = self._create_request(od19_priority="emergency")
        self.assertTrue(request.od19_justification_required)

    def test_request_reason_can_be_stored(self):
        request = self._create_request(
            od19_priority="urgent",
            od19_request_reason="Machine breakdown",
        )
        self.assertEqual(request.od19_request_reason, "Machine breakdown")

    # ------------------------------------------------------------------
    # department_id (canonical field merged from former
    # od19_requested_department_id)
    # ------------------------------------------------------------------
    def _create_user_with_department(self, login, department):
        user = self.env["res.users"].create({"name": login, "login": login})
        self.env["hr.employee"].create(
            {
                "name": login,
                "user_id": user.id,
                "department_id": department.id,
            }
        )
        return user

    def test_department_is_editable(self):
        request = self._create_request()
        department = self.env["hr.department"].create({"name": "Manual Dept C6"})
        request.department_id = department
        self.assertEqual(request.department_id, department)

    def test_department_computed_from_requested_by(self):
        department = self.env["hr.department"].create({"name": "Test PR Dept"})
        user = self._create_user_with_department("pr_requester_c6", department)
        request = self._create_request()
        request.requested_by = user
        self.assertEqual(request.department_id, department)

    def test_default_get_department_from_user_employee(self):
        department = self.env["hr.department"].create({"name": "Default Dept C6"})
        user = self._create_user_with_department("default_dept_user_c6", department)
        defaults = self.Request.with_user(user).default_get(["department_id"])
        self.assertEqual(defaults.get("department_id"), department.id)

    # ------------------------------------------------------------------
    # button_to_approve guard
    # ------------------------------------------------------------------
    def test_button_to_approve_urgent_without_reason_raises(self):
        request = self._create_request(od19_priority="urgent")
        with self.assertRaises(UserError):
            request.button_to_approve()
        self.assertEqual(request.state, "draft")

    def test_button_to_approve_emergency_without_reason_raises(self):
        request = self._create_request(od19_priority="emergency")
        with self.assertRaises(UserError):
            request.button_to_approve()
        self.assertEqual(request.state, "draft")


@tagged("post_install", "-at_install")
class TestPurchaseRequestGate(TransactionCase):
    """Server-side gate on the submit-for-approval transition (P4 Tier-2).

    Tagged ``post_install`` on purpose: ``setUpClass`` creates a
    ``project.project`` whose ``od19_project_type`` field is NOT NULL and is
    owned by ``od19_project_document_sequence``, a module that loads *after*
    this one. Running at ``at_install`` time the owning module's Python is not
    imported yet, the field is unregistered, its default is not applied and the
    insert violates the not-null constraint. Running after the whole registry
    is loaded avoids that load-order artifact.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]
        cls.Line = cls.env["purchase.request.line"]
        cls.Product = cls.env["product.product"]
        cls.project = cls.env["project.project"].create({"name": "PR Gate Project"})
        cls.supplier = cls.env["res.partner"].create({"name": "PR Gate Vendor"})
        cls.product = cls.Product.create(
            {"name": "PR Gate Product", "type": "consu"}
        )
        # A preferred vendor so `supplier_id` computes on the PR line. This
        # satisfies the vendor + price gate added by od19_purchase_wizards and
        # lets these tests exercise the project gate in isolation.
        cls.env["product.supplierinfo"].create(
            {
                "partner_id": cls.supplier.id,
                "product_tmpl_id": cls.product.product_tmpl_id.id,
                "price": 25.0,
            }
        )

    def _create_requester(self, department):
        user = self.env["res.users"].create(
            {"name": "PR Gate User", "login": "pr_gate_user"}
        )
        self.env["hr.employee"].create(
            {
                "name": "PR Gate User",
                "user_id": user.id,
                "department_id": department.id,
            }
        )
        return user

    def _add_line(self, request):
        vals = {
            "request_id": request.id,
            "product_id": self.product.id,
            "product_qty": 1.0,
            "product_uom_id": self.product.uom_id.id,
        }
        if "od19_price_unit" in self.Line._fields:
            vals["od19_price_unit"] = 25.0
        return self.Line.create(vals)

    def test_submit_blocked_without_department(self):
        request = self.Request.create({})
        with self.assertRaises(UserError) as ctx:
            request.button_to_approve()
        self.assertEqual(request.state, "draft")
        self.assertIn("Requesting Department", str(ctx.exception))

    def test_submit_blocked_without_project(self):
        department = self.env["hr.department"].create({"name": "No Project Dept"})
        user = self._create_requester(department)
        request = self.Request.create({"requested_by": user.id})
        self._add_line(request)
        with self.assertRaises(UserError) as ctx:
            request.button_to_approve()
        self.assertEqual(request.state, "draft")
        self.assertIn("Project", str(ctx.exception))

    def test_submit_allowed_when_complete(self):
        department = self.env["hr.department"].create({"name": "PR Gate Dept"})
        user = self._create_requester(department)
        request = self.Request.create(
            {"requested_by": user.id, "od19_project_id": self.project.id}
        )
        self._add_line(request)
        request.button_to_approve()
        self.assertEqual(request.state, "to_approve")

    def test_submit_gate_is_server_side(self):
        request = self.Request.create({})
        with self.assertRaises(UserError):
            request.sudo().button_to_approve()
        self.assertEqual(request.state, "draft")

    # ------------------------------------------------------------------
    # Project on lines (inherit from the request, override per line)
    # ------------------------------------------------------------------
    def test_line_inherits_request_project(self):
        request = self.Request.create({"od19_project_id": self.project.id})
        line = self._add_line(request)
        self.assertEqual(line.od19_project_id, self.project)

    def test_line_project_can_be_overridden(self):
        other = self.env["project.project"].create({"name": "PR Line Project"})
        request = self.Request.create({"od19_project_id": self.project.id})
        line = self._add_line(request)
        line.od19_project_id = other
        self.assertEqual(line.od19_project_id, other)


@tagged("post_install", "-at_install")
class TestPurchaseRequestShortfall(TransactionCase):
    """Shortfall handling: closing a request while some qty was not ordered.

    A purchase request may be closed although a quantity was never ordered.
    The ordered quantity never closes the request on its own; the decision
    stays with a human, and a shortfall beyond the company tolerance needs a
    Purchase Request Manager (server-side gate in ``button_done``).

    Tagged ``post_install`` on purpose: these tests create
    ``purchase.order.line`` records whose ``od19_procurement_purpose`` field is
    NOT NULL and is owned by ``od19_purchase_procurement_core``, a module that
    loads *after* this one. Running at ``at_install`` time the owning module's
    Python is not imported yet, the field is unregistered, its default is not
    applied and the insert violates the not-null constraint. Running after the
    whole registry is loaded avoids that load-order artifact.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]
        cls.Line = cls.env["purchase.request.line"]
        cls.PurchaseOrder = cls.env["purchase.order"]
        cls.PurchaseOrderLine = cls.env["purchase.order.line"]
        cls.department = cls.env["hr.department"].create(
            {"name": "Shortfall Dept"}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "Shortfall Product", "type": "consu", "purchase_ok": True}
        )
        cls.supplier = cls.env["res.partner"].create(
            {"name": "Shortfall Supplier", "is_company": True, "supplier_rank": 1}
        )
        cls.regular = new_test_user(
            cls.env,
            login="od19_pr_shortfall_user",
            name="Shortfall User",
            groups="base.group_user,"
            "purchase_request.group_purchase_request_user",
        )
        cls.manager = new_test_user(
            cls.env,
            login="od19_pr_shortfall_manager",
            name="Shortfall Manager",
            groups="base.group_user,"
            "purchase_request.group_purchase_request_user,"
            "purchase_request.group_purchase_request_manager",
        )
        for user in (cls.regular, cls.manager):
            cls.env["hr.employee"].create(
                {
                    "name": user.name,
                    "user_id": user.id,
                    "department_id": cls.department.id,
                }
            )

    def _make_request(self, requested_qty, ordered_qty, unit_cost=100.0):
        """Build a request whose line was ordered for ``ordered_qty`` units."""
        request = self.Request.create({"requested_by": self.regular.id})
        line = self.Line.create(
            {
                "request_id": request.id,
                "product_id": self.product.id,
                "product_uom_id": self.product.uom_id.id,
                "product_qty": requested_qty,
                "estimated_cost": unit_cost,
            }
        )
        if ordered_qty:
            po = self.PurchaseOrder.create({"partner_id": self.supplier.id})
            po_line = self.PurchaseOrderLine.create(
                {
                    "order_id": po.id,
                    "product_id": self.product.id,
                    "product_uom_id": self.product.uom_id.id,
                    "name": self.product.name,
                    "product_qty": ordered_qty,
                    "price_unit": 10.0,
                    "date_planned": fields.Datetime.now(),
                }
            )
            line.write({"purchase_lines": [(6, 0, po_line.ids)]})
        self.env.invalidate_all()
        request.write({"state": "in_progress"})
        return request, line

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    def test_line_shortfall_compute(self):
        _request, line = self._make_request(10.0, 6.0, unit_cost=1000.0)
        self.assertAlmostEqual(line.od19_qty_shortfall, 4.0, places=2)
        self.assertAlmostEqual(line.od19_shortfall_value, 400.0, places=2)

    def test_line_shortfall_zero_when_fully_ordered(self):
        _request, line = self._make_request(10.0, 10.0, unit_cost=1000.0)
        self.assertAlmostEqual(line.od19_qty_shortfall, 0.0, places=2)
        self.assertAlmostEqual(line.od19_shortfall_value, 0.0, places=2)

    def test_request_shortfall_compute(self):
        request, _line = self._make_request(10.0, 6.0, unit_cost=1000.0)
        self.assertTrue(request.od19_has_shortfall)
        self.assertAlmostEqual(request.od19_shortfall_value, 400.0, places=2)
        self.assertAlmostEqual(request.od19_shortfall_pct, 40.0, places=2)

    def test_request_has_no_shortfall_when_fully_ordered(self):
        request, _line = self._make_request(10.0, 10.0, unit_cost=1000.0)
        self.assertFalse(request.od19_has_shortfall)
        self.assertAlmostEqual(request.od19_shortfall_pct, 0.0, places=2)

    # ------------------------------------------------------------------
    # button_done gate
    # ------------------------------------------------------------------
    def test_done_without_shortfall_needs_no_reason(self):
        request, _line = self._make_request(10.0, 10.0, unit_cost=1000.0)
        request.button_done()
        self.assertEqual(request.state, "done")
        self.assertFalse(request.od19_closed_shortfall)

    def test_done_with_shortfall_requires_reason(self):
        request, _line = self._make_request(100.0, 98.0, unit_cost=1000.0)
        with self.assertRaises(UserError) as ctx:
            request.with_user(self.regular).button_done()
        self.assertEqual(request.state, "in_progress")
        self.assertIn("Shortfall Reason", str(ctx.exception))

    def test_done_over_tolerance_blocked_for_non_manager(self):
        request, _line = self._make_request(10.0, 6.0, unit_cost=1000.0)
        request.od19_shortfall_reason = "Supplier could not deliver"
        with self.assertRaises(UserError) as ctx:
            request.with_user(self.regular).button_done()
        self.assertEqual(request.state, "in_progress")
        self.assertIn("Manager", str(ctx.exception))

    def test_done_within_tolerance_allowed_for_non_manager(self):
        request, _line = self._make_request(100.0, 98.0, unit_cost=1000.0)
        request.od19_shortfall_reason = "Small remainder dropped"
        request.with_user(self.regular).button_done()
        self.assertEqual(request.state, "done")
        self.assertTrue(request.od19_closed_shortfall)

    def test_done_over_tolerance_allowed_for_manager(self):
        request, _line = self._make_request(10.0, 6.0, unit_cost=1000.0)
        request.od19_shortfall_reason = "Budget cut, order reduced"
        request.with_user(self.manager).button_done()
        self.assertEqual(request.state, "done")
        self.assertTrue(request.od19_closed_shortfall)

    def test_amount_ceiling_allows_close_over_pct(self):
        # A large percentage but a small absolute value stays within the
        # amount ceiling, so the operator may close it on their own (OR rule).
        self.env.company.od19_pr_shortfall_tol_pct = 5.0
        self.env.company.od19_pr_shortfall_tol_amount = 1000.0
        request, _line = self._make_request(10.0, 6.0, unit_cost=1000.0)
        request.od19_shortfall_reason = "Within the amount ceiling"
        request.with_user(self.regular).button_done()
        self.assertEqual(request.state, "done")
        self.assertTrue(request.od19_closed_shortfall)


class TestPurchaseRequestApproverConfig(TransactionCase):
    """Sales Approver group and the widened assigned_to domain."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["purchase.request"]

    def test_sales_approver_group_exists(self):
        group = self.env.ref(
            "od19_purchase_request_extend.group_purchase_request_sales_approver",
            raise_if_not_found=False,
        )
        self.assertTrue(group, "The Sales Approver group must exist")

    def test_approver_group_ids_cover_manager_and_sales(self):
        group_ids = self.Request._od19_approver_group_ids()
        self.assertIn(
            self.env.ref("purchase_request.group_purchase_request_manager").id,
            group_ids,
        )
        self.assertIn(
            self.env.ref(
                "od19_purchase_request_extend.group_purchase_request_sales_approver"
            ).id,
            group_ids,
        )
