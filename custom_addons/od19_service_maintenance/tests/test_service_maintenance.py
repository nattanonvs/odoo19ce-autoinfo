# -*- coding: utf-8 -*-
"""§AP PHASE 1 test scenarios — Helpdesk -> Maintenance service workflow.

Module ``od19_service_maintenance`` only *adds* service behavior on top of the
standard ``helpdesk.ticket`` / ``maintenance.request`` / ``maintenance.equipment``.
The tests below exercise this module's own additions against the spec §AP list.

Covered (PHASE 1 subset):
    TEST 1  Customer filters Sites
    TEST 2  Site determines the Project
    TEST 3  Equipment list filtered to the selected Site
    TEST 4  Create Maintenance Request from Helpdesk
    TEST 5  One Helpdesk Ticket -> multiple Maintenance Requests
    TEST 6  Service requiring no spare parts
    TEST 9  Completion blocked when Issued != Used + Returned
    TEST 13 Failed Test returns Maintenance to rework
    TEST 14 Passed Test but unreconciled Parts cannot Complete
    TEST 15 Completed Maintenance does not prematurely close the Helpdesk ticket
    TEST 16 Equipment Service History displays the original Maintenance Requests
    TEST 18 Parent/Child equipment recursion is rejected
    TEST 19 Cross-customer Site/Equipment combination is rejected
    TEST 20 Cancel/Reopen remain auditable (manager-only, reason required)

Deliberately *out of scope* here (PHASE 2/3 — Inventory & Purchase):
    TEST 7, 8, 10, 11, 12, 17 (stock moves, procurement, serialized traceability,
    stock-button authorization). This module records part *requirements* only and
    never moves stock, so those scenarios need the Inventory/Purchase phases.
"""
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError, ValidationError


@tagged("post_install", "-at_install")
class TestServiceMaintenanceFlow(TransactionCase):
    """Helpdesk -> Maintenance service workflow (module-owned behavior)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["maintenance.request"]
        cls.Ticket = cls.env["helpdesk.ticket"]
        cls.Equipment = cls.env["maintenance.equipment"]
        cls.Site = cls.env["service.site"]
        cls.Part = cls.env["maintenance.request.part"]
        cls.RootCauseMaster = cls.env["service.root.cause"]

        # maintenance.team is required on the request and has no default data.
        cls.Team = cls.env["maintenance.team"].create({"name": "Service Team"})

        Partner = cls.env["res.partner"]
        cls.CustomerA = Partner.create({"name": "Customer A", "is_company": True})
        cls.CustomerB = Partner.create({"name": "Customer B", "is_company": True})

        cls.ProjectA = cls.env["project.project"].create(
            {"name": "Project A", "partner_id": cls.CustomerA.id}
        )
        # Customer A owns two sites (TEST 1: one customer -> many sites).
        cls.SiteA1 = cls.Site.create(
            {
                "name": "Site A1",
                "customer_id": cls.CustomerA.id,
                "project_id": cls.ProjectA.id,
            }
        )
        cls.SiteA2 = cls.Site.create(
            {"name": "Site A2", "customer_id": cls.CustomerA.id}
        )
        cls.SiteB = cls.Site.create(
            {"name": "Site B", "customer_id": cls.CustomerB.id}
        )

        cls.EquipA = cls.Equipment.create(
            {
                "name": "Equip A",
                "site_id": cls.SiteA1.id,
                "customer_id": cls.CustomerA.id,
                "criticality": "high",
            }
        )
        cls.EquipA2 = cls.Equipment.create(
            {
                "name": "Equip A2",
                "site_id": cls.SiteA2.id,
                "customer_id": cls.CustomerA.id,
            }
        )
        cls.EquipB = cls.Equipment.create(
            {
                "name": "Equip B",
                "site_id": cls.SiteB.id,
                "customer_id": cls.CustomerB.id,
            }
        )

        cls.Product = cls.env["product.product"].create({"name": "Compressor Part"})
        cls.RootCause = cls.RootCauseMaster.create({"name": "Worn Bearing"})

        group_user = cls.env.ref("base.group_user")
        group_manager = cls.env.ref("od19_service_site.group_service_manager")
        cls.user_manager = cls.env["res.users"].create(
            {
                "name": "Service Manager",
                "login": "od19_svc_manager",
                "group_ids": [(6, 0, [group_user.id, group_manager.id])],
            }
        )
        cls.user_plain = cls.env["res.users"].create(
            {
                "name": "Service Support",
                "login": "od19_svc_support",
                "group_ids": [(6, 0, [group_user.id])],
            }
        )

    # ------------------------------------------------------------------
    # Fixtures / helpers
    # ------------------------------------------------------------------
    def _make_request(self, **vals):
        """Create a service request in a consistent Customer/Site/Project state."""
        base = {
            "name": "Service Request",
            "maintenance_team_id": self.Team.id,
            "customer_id": self.CustomerA.id,
            "site_id": self.SiteA1.id,
            "equipment_id": self.EquipA.id,
            "project_id": self.ProjectA.id,
            "user_id": self.user_manager.id,
        }
        base.update(vals)
        return self.Request.create(base)

    def _advance_to_tested(self, req):
        """new -> assigned -> diagnosis -> ready -> in_progress -> testing (pass)."""
        req.write(
            {
                "diagnosis": "Diagnosed bearing wear",
                "root_cause_id": self.RootCause.id,
                "corrective_action": "Replace bearing",
                "user_id": self.user_manager.id,
            }
        )
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_no_parts_required()
        req.action_start_service()
        req.action_send_to_testing()
        req.action_pass_test()
        return req

    # ------------------------------------------------------------------
    # TEST 1 — Customer filters Sites
    # ------------------------------------------------------------------
    def test_01_customer_filters_sites(self):
        # The predicate behind the Site domain: only this customer's sites.
        sites = self.Site.search([("customer_id", "=", self.CustomerA.id)])
        self.assertIn(self.SiteA1, sites)
        self.assertIn(self.SiteA2, sites)
        self.assertNotIn(self.SiteB, sites)

        # Onchange: switching the customer drops a Site/Equipment of another
        # customer instead of silently keeping an invalid combination.
        ticket = self.Ticket.new(
            {
                "name": "Ticket",
                "description": "<p>x</p>",
                "partner_id": self.CustomerB.id,
            }
        )
        ticket.site_id = self.SiteA1
        ticket.equipment_id = self.EquipA
        ticket._onchange_partner_id_service()
        self.assertFalse(ticket.site_id)
        self.assertFalse(ticket.equipment_id)

        # Server-side guard (UI invisibility is not security): the constraint
        # rejects a cross-customer Site outright.
        with self.assertRaises(ValidationError):
            self.Ticket.create(
                {
                    "name": "Bad site",
                    "description": "<p>x</p>",
                    "partner_id": self.CustomerA.id,
                    "site_id": self.SiteB.id,
                }
            )

    # ------------------------------------------------------------------
    # TEST 2 — Selecting Site determines the correct Project
    # ------------------------------------------------------------------
    def test_02_site_determines_project(self):
        if "project_id" not in self.Ticket._fields:
            self.skipTest("helpdesk project integration not installed")
        ticket = self.Ticket.new(
            {
                "name": "Ticket",
                "description": "<p>x</p>",
                "partner_id": self.CustomerA.id,
            }
        )
        ticket.site_id = self.SiteA1
        ticket._onchange_site_id_service()
        self.assertEqual(ticket.project_id, self.ProjectA)

    # ------------------------------------------------------------------
    # TEST 3 — Equipment filtered to the selected Site
    # ------------------------------------------------------------------
    def test_03_equipment_filtered_to_site(self):
        # On the request: changing the Site drops equipment from another site.
        req = self.Request.new(
            {"name": "R", "site_id": self.SiteA1.id, "equipment_id": self.EquipA.id}
        )
        req.site_id = self.SiteA2
        req._onchange_site_id_service()
        self.assertFalse(req.equipment_id)

        # On the ticket: same guard.
        ticket = self.Ticket.new(
            {
                "name": "T",
                "description": "<p>x</p>",
                "site_id": self.SiteA1.id,
                "equipment_id": self.EquipA.id,
            }
        )
        ticket.site_id = self.SiteA2
        ticket._onchange_site_id_service()
        self.assertFalse(ticket.equipment_id)

        # Server-side guard: equipment of another site cannot be attached.
        with self.assertRaises(ValidationError):
            self._make_request(site_id=self.SiteA2.id, equipment_id=self.EquipA.id)

    # ------------------------------------------------------------------
    # TEST 4 — Create Maintenance Request from Helpdesk
    # ------------------------------------------------------------------
    def test_04_create_maintenance_from_helpdesk(self):
        ticket = self.Ticket.create(
            {
                "name": "Pump down",
                "description": "<p>pump not running</p>",
                "partner_id": self.CustomerA.id,
                "site_id": self.SiteA1.id,
                "equipment_id": self.EquipA.id,
            }
        )
        self.assertFalse(ticket.maintenance_required)

        action = ticket.action_create_service_maintenance()
        self.assertTrue(ticket.maintenance_required)
        self.assertEqual(action["res_model"], "maintenance.request")
        self.assertEqual(action["view_mode"], "form")
        ctx = action["context"]
        self.assertEqual(ctx["default_helpdesk_ticket_id"], ticket.id)
        self.assertEqual(ctx["default_customer_id"], self.CustomerA.id)
        self.assertEqual(ctx["default_site_id"], self.SiteA1.id)
        self.assertEqual(ctx["default_equipment_id"], self.EquipA.id)
        self.assertEqual(ctx["default_maintenance_type"], "corrective")

        # A request created from that context is linked back to the ticket.
        req = self._make_request(name=ticket.name, helpdesk_ticket_id=ticket.id)
        self.assertEqual(req.helpdesk_ticket_id, ticket)
        self.assertEqual(req.customer_id, self.CustomerA)
        self.assertEqual(req.site_id, self.SiteA1)

    # ------------------------------------------------------------------
    # TEST 5 — One Helpdesk Ticket -> multiple Maintenance Requests
    # ------------------------------------------------------------------
    def test_05_one_ticket_many_requests(self):
        ticket = self.Ticket.create(
            {
                "name": "Multi",
                "description": "<p>x</p>",
                "partner_id": self.CustomerA.id,
                "site_id": self.SiteA1.id,
                "equipment_id": self.EquipA.id,
            }
        )
        r1 = self._make_request(name="R1", helpdesk_ticket_id=ticket.id)
        r2 = self._make_request(name="R2", helpdesk_ticket_id=ticket.id)
        self.assertEqual(ticket.maintenance_count, 2)

        action = ticket.action_view_service_maintenance()
        self.assertEqual(action["domain"], [("helpdesk_ticket_id", "=", ticket.id)])
        found = self.Request.search(action["domain"])
        self.assertIn(r1, found)
        self.assertIn(r2, found)

    # ------------------------------------------------------------------
    # TEST 6 — Service requiring no spare parts
    # ------------------------------------------------------------------
    def test_06_service_without_parts_completes(self):
        req = self._make_request(name="No parts")
        self.assertFalse(req.part_ids)
        self._advance_to_tested(req)
        # With no part lines, reconciliation is vacuously satisfied.
        self.assertTrue(req.parts_reconciled)
        req.action_complete_service()
        self.assertEqual(req.service_state, "completed")
        self.assertTrue(req.completion_date)
        # completion_date and core close_date stay in sync (user decision).
        self.assertEqual(req.close_date, req.completion_date)

    # ------------------------------------------------------------------
    # TEST 9 — Completion blocked when Issued != Used + Returned
    # ------------------------------------------------------------------
    def test_09_issued_not_accounted_blocks_completion(self):
        req = self._make_request(name="Parts")
        part = self.Part.create(
            {
                "maintenance_request_id": req.id,
                "product_id": self.Product.id,
                "requested_qty": 2.0,
                "issued_qty": 2.0,
                "used_qty": 1.0,
                "returned_qty": 0.0,
            }
        )
        self.assertTrue(part.is_ready)
        self.assertFalse(part.is_reconciled)
        self.assertFalse(req.parts_reconciled)

        req.write(
            {
                "diagnosis": "d",
                "root_cause_id": self.RootCause.id,
                "corrective_action": "c",
            }
        )
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_request_parts()
        self.assertEqual(req.service_state, "waiting_parts")
        req.action_parts_ready()
        req.action_start_service()
        req.action_send_to_testing()
        req.action_pass_test()

        with self.assertRaises(UserError):
            req.action_complete_service()

        # Account for the issued unit (return the unused one) -> completion ok.
        part.returned_qty = 1.0
        self.assertTrue(req.parts_reconciled)
        req.action_complete_service()
        self.assertEqual(req.service_state, "completed")

    # ------------------------------------------------------------------
    # TEST 13 — Failed Test returns Maintenance to rework
    # ------------------------------------------------------------------
    def test_13_failed_test_returns_to_rework(self):
        req = self._make_request(name="Fail")
        self._advance_to_tested(req)
        self.assertEqual(req.service_state, "testing")

        req.action_fail_test()
        self.assertEqual(req.test_result, "fail")
        self.assertEqual(req.service_state, "in_progress")
        # It can be sent to testing again after rework.
        req.action_send_to_testing()
        self.assertEqual(req.service_state, "testing")

    # ------------------------------------------------------------------
    # TEST 14 — Passed Test but unreconciled Parts cannot Complete
    # ------------------------------------------------------------------
    def test_14_passed_test_unreconciled_parts_cannot_complete(self):
        req = self._make_request(name="Parts 2")
        self.Part.create(
            {
                "maintenance_request_id": req.id,
                "product_id": self.Product.id,
                "requested_qty": 1.0,
                "issued_qty": 1.0,
                "used_qty": 0.0,
                "returned_qty": 0.0,
            }
        )
        req.write(
            {
                "diagnosis": "d",
                "root_cause_id": self.RootCause.id,
                "corrective_action": "c",
            }
        )
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_request_parts()
        req.action_parts_ready()
        req.action_start_service()
        req.action_send_to_testing()
        req.action_pass_test()

        self.assertEqual(req.test_result, "pass")
        self.assertEqual(req.service_state, "testing")
        self.assertFalse(req.parts_reconciled)
        with self.assertRaises(UserError):
            req.action_complete_service()

    # ------------------------------------------------------------------
    # TEST 15 — Completed Maintenance does not prematurely close Helpdesk
    # ------------------------------------------------------------------
    def test_15_completed_maintenance_does_not_close_ticket(self):
        ticket = self.Ticket.create(
            {
                "name": "Close check",
                "description": "<p>x</p>",
                "partner_id": self.CustomerA.id,
                "site_id": self.SiteA1.id,
                "equipment_id": self.EquipA.id,
            }
        )
        stage_before = ticket.stage_id
        req = self._make_request(name="Close check", helpdesk_ticket_id=ticket.id)
        self._advance_to_tested(req)
        req.action_complete_service()
        self.assertEqual(req.service_state, "completed")

        ticket.invalidate_recordset()
        # Closing the service request must not move the customer ticket.
        self.assertEqual(ticket.stage_id, stage_before)
        self.assertFalse(ticket.closed)

    # ------------------------------------------------------------------
    # TEST 16 — Equipment Service History shows the original requests
    # ------------------------------------------------------------------
    def test_16_equipment_history_lists_original_requests(self):
        req = self._make_request(name="History")
        self._advance_to_tested(req)
        req.action_complete_service()

        action = self.EquipA.action_view_service_history()
        self.assertEqual(
            action["domain"],
            [("equipment_id", "=", self.EquipA.id), ("service_state", "=", "completed")],
        )
        history = self.Request.search(action["domain"])
        self.assertIn(req, history)
        # History references the original record — not a duplicated copy.
        self.assertEqual(history.filtered(lambda r: r.name == "History"), req)
        self.assertGreaterEqual(self.EquipA.svc_history_count, 1)

    # ------------------------------------------------------------------
    # TEST 18 — Parent/Child equipment recursion is rejected
    # ------------------------------------------------------------------
    def test_18_equipment_recursion_rejected(self):
        e1 = self.Equipment.create({"name": "E1", "site_id": self.SiteA1.id})
        e2 = self.Equipment.create(
            {"name": "E2", "site_id": self.SiteA1.id, "parent_equipment_id": e1.id}
        )
        # Making e1 a child of its own descendant forms a cycle -> rejected.
        with self.assertRaises(ValidationError):
            e1.parent_equipment_id = e2.id

    # ------------------------------------------------------------------
    # TEST 19 — Cross-customer Site/Equipment combination is rejected
    # ------------------------------------------------------------------
    def test_19_cross_customer_combination_rejected(self):
        # Ticket: Site of a different customer.
        with self.assertRaises(ValidationError):
            self.Ticket.create(
                {
                    "name": "X",
                    "description": "<p>x</p>",
                    "partner_id": self.CustomerA.id,
                    "site_id": self.SiteB.id,
                }
            )
        # Ticket: Equipment of a different customer/site.
        with self.assertRaises(ValidationError):
            self.Ticket.create(
                {
                    "name": "Y",
                    "description": "<p>x</p>",
                    "partner_id": self.CustomerA.id,
                    "site_id": self.SiteA1.id,
                    "equipment_id": self.EquipB.id,
                }
            )
        # Request: Site of a different customer than the request customer.
        with self.assertRaises(ValidationError):
            self._make_request(
                customer_id=self.CustomerA.id,
                site_id=self.SiteB.id,
                equipment_id=False,
                project_id=False,
            )

    # ------------------------------------------------------------------
    # TEST 20 — Cancel/Reopen remain auditable
    # ------------------------------------------------------------------
    def test_20_cancel_reopen_auditable(self):
        req = self._make_request(name="Audit")

        # Not a manager -> refused.
        with self.assertRaises(UserError):
            req.with_user(self.user_plain).action_cancel_service()

        # Manager must record a reason.
        with self.assertRaises(UserError):
            req.with_user(self.user_manager).action_cancel_service()

        req.cancel_reason = "Customer withdrew the request"
        req.with_user(self.user_manager).action_cancel_service()
        self.assertEqual(req.service_state, "cancelled")
        self.assertEqual(req.cancel_reason, "Customer withdrew the request")

        # Reopen is manager-only and also requires a reason.
        with self.assertRaises(UserError):
            req.with_user(self.user_manager).action_reopen_service()

        req.reopen_reason = "Wrong diagnosis"
        req.with_user(self.user_manager).action_reopen_service()
        self.assertEqual(req.service_state, "assigned")
        self.assertEqual(req.reopen_reason, "Wrong diagnosis")
        self.assertFalse(req.completion_date)

    # ------------------------------------------------------------------
    # §Y/§AA — workflow transitions are enforced server-side
    # ------------------------------------------------------------------
    def test_workflow_transitions_enforced(self):
        req = self._make_request(name="Transitions")
        # Cannot start service before it is ready.
        with self.assertRaises(UserError):
            req.action_start_service()
        # Cannot jump straight to testing.
        with self.assertRaises(UserError):
            req.action_send_to_testing()

        req.action_assign_technician()
        self.assertEqual(req.service_state, "assigned")
        # Cannot assign twice.
        with self.assertRaises(UserError):
            req.action_assign_technician()

        req.action_start_diagnosis()
        # Testing requires diagnosis / root cause / corrective action.
        req.action_no_parts_required()
        req.action_start_service()
        with self.assertRaises(UserError):
            req.action_send_to_testing()

    # ------------------------------------------------------------------
    # §AJ — actionable gates (What / Where / What-to-do), server-side
    # ------------------------------------------------------------------
    def test_send_to_testing_gate_lists_missing_fields(self):
        req = self._make_request(name="Gate testing")
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_no_parts_required()
        req.action_start_service()
        self.assertEqual(req.service_state, "in_progress")

        with self.assertRaises(UserError) as cm:
            req.action_send_to_testing()
        message = str(cm.exception)
        # What is wrong? -> missing fields are named.
        self.assertIn("Diagnosis is missing.", message)
        self.assertIn("Root Cause is missing.", message)
        self.assertIn("Corrective Action is missing.", message)
        # Where + what to do? -> section / field path and the fix.
        self.assertIn("go to Maintenance Request \u203a Diagnosis", message)
        # The gate is server-side: the request has not moved.
        self.assertEqual(req.service_state, "in_progress")

    def test_request_parts_gate_blocks_without_lines(self):
        req = self._make_request(name="Gate parts")
        req.action_assign_technician()
        req.action_start_diagnosis()

        with self.assertRaises(UserError) as cm:
            req.action_request_parts()
        message = str(cm.exception)
        self.assertIn("Parts is missing.", message)
        self.assertIn("Go to Maintenance Request \u203a Parts", message)
        self.assertEqual(req.service_state, "diagnosis")

    def test_complete_requires_passed_test(self):
        req = self._make_request(
            name="Gate complete",
            diagnosis="d",
            root_cause_id=self.RootCause.id,
            corrective_action="c",
        )
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_no_parts_required()
        req.action_start_service()
        req.action_send_to_testing()
        self.assertEqual(req.service_state, "testing")
        self.assertEqual(req.test_result, "pending")

        with self.assertRaises(UserError) as cm:
            req.action_complete_service()
        self.assertIn(
            "Go to Maintenance Request \u203a Testing", str(cm.exception)
        )
        self.assertEqual(req.service_state, "testing")

    # ------------------------------------------------------------------
    # §O — parts accounting helpers behave as documented
    # ------------------------------------------------------------------
    def test_parts_flags_and_cost(self):
        req = self._make_request(name="Flags")
        part = self.Part.create(
            {
                "maintenance_request_id": req.id,
                "product_id": self.Product.id,
                "requested_qty": 3.0,
                "issued_qty": 2.0,
                "used_qty": 1.0,
                "returned_qty": 0.0,
                "unit_cost": 100.0,
            }
        )
        # Not fully issued yet.
        self.assertFalse(part.is_ready)
        self.assertFalse(part.is_reconciled)
        # Actual cost follows *used* qty, not issued qty.
        self.assertEqual(part.actual_cost, 100.0)

        part.issued_qty = 3.0
        self.assertTrue(part.is_ready)

        with self.assertRaises(ValidationError):
            part.used_qty = -1.0


@tagged("post_install", "-at_install")
class TestServiceMaintenanceDepartmentScope(TransactionCase):
    """Department-based record rules on maintenance.request / maintenance.equipment.

    Reuses the central OD19 pattern (see od19_internal_issue): the *scope* rule
    (``group_od19_department_scope`` = "Department Only") limits read/write/unlink
    to the user's own department plus records that carry no department; the *all*
    rule (``group_od19_department_all``) is OR-ed with it and therefore wins for
    all-department roles (Administrator implies this group).
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["maintenance.request"]
        cls.Equipment = cls.env["maintenance.equipment"]
        cls.Team = cls.env["maintenance.team"].create({"name": "Scope Team"})

        cls.dept_x = cls.env["hr.department"].create({"name": "Scope Dept X (test)"})
        cls.dept_y = cls.env["hr.department"].create({"name": "Scope Dept Y (test)"})

        cls.group_user = cls.env.ref("base.group_user")
        cls.group_scope = cls.env.ref("od19_security_roles.group_od19_department_scope")
        cls.group_all = cls.env.ref("od19_security_roles.group_od19_department_all")

        cls.user_x = cls._scoped_user("Scope X", "od19_svc_scope_x", cls.dept_x)
        cls.user_y = cls._scoped_user("Scope Y", "od19_svc_scope_y", cls.dept_y)
        cls.user_all = cls._scoped_user(
            "Scope All", "od19_svc_scope_all", False, all_departments=True
        )

        cls.req_x = cls.Request.create(
            {
                "name": "Req X",
                "maintenance_team_id": cls.Team.id,
                "department_id": cls.dept_x.id,
            }
        )
        cls.req_y = cls.Request.create(
            {
                "name": "Req Y",
                "maintenance_team_id": cls.Team.id,
                "department_id": cls.dept_y.id,
            }
        )
        cls.req_none = cls.Request.create(
            {"name": "Req None", "maintenance_team_id": cls.Team.id}
        )

        cls.equip_x = cls.Equipment.create(
            {"name": "Equip X", "department_id": cls.dept_x.id}
        )
        cls.equip_y = cls.Equipment.create(
            {"name": "Equip Y", "department_id": cls.dept_y.id}
        )
        cls.equip_none = cls.Equipment.create({"name": "Equip None"})

    @classmethod
    def _scoped_user(cls, name, login, department, all_departments=False):
        group = cls.group_all if all_departments else cls.group_scope
        user = cls.env["res.users"].create(
            {
                "name": name,
                "login": login,
                "group_ids": [(6, 0, [cls.group_user.id, group.id])],
            }
        )
        if department:
            # od19_security_roles mirrors the department from hr.employee on
            # create and would clear it here; set it explicitly for the fixture.
            user.with_context(od19_skip_department_sync=True).write(
                {"od19_department_id": department.id}
            )
        return user

    # ------------------------------------------------------------------
    # maintenance.request — visibility by department
    # ------------------------------------------------------------------
    def test_request_scope_sees_own_and_unassigned(self):
        visible = self.Request.with_user(self.user_x).search(
            [("name", "in", ["Req X", "Req Y", "Req None"])]
        )
        self.assertIn(self.req_x, visible)
        self.assertIn(self.req_none, visible)
        self.assertNotIn(self.req_y, visible)

    def test_request_scope_mutually_isolated(self):
        visible = self.Request.with_user(self.user_y).search(
            [("name", "in", ["Req X", "Req Y"])]
        )
        self.assertIn(self.req_y, visible)
        self.assertNotIn(self.req_x, visible)

    def test_request_all_group_sees_every_department(self):
        visible = self.Request.with_user(self.user_all).search(
            [("name", "in", ["Req X", "Req Y", "Req None"])]
        )
        self.assertEqual(visible, self.req_x | self.req_y | self.req_none)

    # ------------------------------------------------------------------
    # maintenance.equipment — visibility by department
    # ------------------------------------------------------------------
    def test_equipment_scope_sees_own_and_unassigned(self):
        visible = self.Equipment.with_user(self.user_x).search(
            [("name", "in", ["Equip X", "Equip Y", "Equip None"])]
        )
        self.assertIn(self.equip_x, visible)
        self.assertIn(self.equip_none, visible)
        self.assertNotIn(self.equip_y, visible)

    def test_equipment_all_group_sees_every_department(self):
        visible = self.Equipment.with_user(self.user_all).search(
            [("name", "in", ["Equip X", "Equip Y", "Equip None"])]
        )
        self.assertEqual(visible, self.equip_x | self.equip_y | self.equip_none)

    # ------------------------------------------------------------------
    # Default department chain: equipment -> reporter -> technician
    # ------------------------------------------------------------------
    def test_department_defaults_from_equipment(self):
        req = self.Request.create(
            {
                "name": "From equipment",
                "maintenance_team_id": self.Team.id,
                "equipment_id": self.equip_x.id,
            }
        )
        self.assertEqual(req.department_id, self.dept_x)

    def test_department_defaults_from_owner_then_technician(self):
        req_owner = self.Request.create(
            {
                "name": "From owner",
                "maintenance_team_id": self.Team.id,
                "owner_user_id": self.user_x.id,
            }
        )
        self.assertEqual(req_owner.department_id, self.dept_x)

        req_tech = self.Request.create(
            {
                "name": "From technician",
                "maintenance_team_id": self.Team.id,
                "user_id": self.user_y.id,
            }
        )
        self.assertEqual(req_tech.department_id, self.dept_y)

    def test_department_is_editable(self):
        req = self.Request.create(
            {
                "name": "Editable",
                "maintenance_team_id": self.Team.id,
                "department_id": self.dept_x.id,
            }
        )
        req.department_id = self.dept_y
        self.assertEqual(req.department_id, self.dept_y)
