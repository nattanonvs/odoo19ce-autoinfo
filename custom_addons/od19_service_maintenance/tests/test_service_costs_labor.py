# -*- coding: utf-8 -*-
"""§AP PHASE 4 test scenarios — labor, service cost rollup & reliability.

Covers the spec scenarios delivered by the cost/labor phase (§V/§W/§AK):

    TEST 30  Labor line cost = hours x hourly rate (computed, never hand-typed)
    TEST 31  Cost rollup on the request (labor lines/hours, parts & labor cost)
    TEST 32  Total service cost = parts + labor + travel + external
    TEST 33  Negative labor hours / rate are refused
    TEST 34  Recurring failure flag compares against *other* requests of the
             same equipment + root cause (cancelled requests excluded)
    TEST 35  Equipment reliability indicators (failures, failures-90d, total cost)
    TEST 36  Labor lines are isolated per company (multi-company rule)

Every number here is the consequence of a real compute — the module never lets
``cost`` be written by hand, so the assertions double as a guard against
regressions in the rollup.
"""
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestServiceCostsLabor(TransactionCase):
    """PHASE 4 — labor lines, cost rollup and reliability indicators."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["maintenance.request"]
        cls.Part = cls.env["maintenance.request.part"]
        cls.Labor = cls.env["maintenance.request.labor"]
        cls.RootCauseMaster = cls.env["service.root.cause"]
        cls.Team = cls.env["maintenance.team"].create({"name": "Costs Team"})

        cls.Customer = cls.env["res.partner"].create(
            {"name": "Costs Customer", "is_company": True}
        )
        cls.Site = cls.env["service.site"].create(
            {"name": "Costs Site", "customer_id": cls.Customer.id}
        )
        cls.Equipment = cls.env["maintenance.equipment"].create(
            {
                "name": "Costs Equipment",
                "site_id": cls.Site.id,
                "customer_id": cls.Customer.id,
            }
        )
        cls.Product = cls.env["product.product"].create(
            {
                "name": "Costs Part",
                "type": "consu",
                "is_storable": True,
                "standard_price": 12.0,
            }
        )
        cls.Technician = cls.env["res.users"].create(
            {
                "name": "Labor Technician",
                "login": "od19_svc_labor_tech",
                "group_ids": [(6, 0, [cls.env.ref("base.group_user").id])],
            }
        )
        cls.RootCause = cls.RootCauseMaster.create({"name": "Loose Coupling"})

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _make_request(self, **vals):
        base = {
            "name": "Costs Request",
            "maintenance_team_id": self.Team.id,
            "customer_id": self.Customer.id,
            "site_id": self.Site.id,
            "equipment_id": self.Equipment.id,
        }
        base.update(vals)
        return self.Request.create(base)

    def _make_labor(self, req, **vals):
        base = {
            "maintenance_request_id": req.id,
            "technician_id": self.Technician.id,
            "hours": 2.0,
            "hourly_rate": 50.0,
        }
        base.update(vals)
        return self.Labor.create(base)

    def _make_part(self, req, **vals):
        base = {
            "maintenance_request_id": req.id,
            "product_id": self.Product.id,
            "unit_cost": 12.0,
        }
        base.update(vals)
        return self.Part.create(base)

    # ------------------------------------------------------------------
    # TEST 30 — labor cost is computed, not entered
    # ------------------------------------------------------------------
    def test_30_labor_cost_is_hours_times_rate(self):
        req = self._make_request(name="Labor cost")
        labor = self._make_labor(req, hours=3.5, hourly_rate=40.0)
        self.assertEqual(labor.cost, 140.0)
        self.assertEqual(req.labor_ids, labor)
        self.assertEqual(req.labor_count, 1)
        self.assertEqual(req.labor_hours, 3.5)
        self.assertEqual(req.labor_cost, 140.0)

    # ------------------------------------------------------------------
    # TEST 31 — cost rollup aggregates parts and labor
    # ------------------------------------------------------------------
    def test_31_cost_rollup_aggregates_parts_and_labor(self):
        req = self._make_request(name="Rollup")
        self._make_labor(req, hours=2.0, hourly_rate=100.0)
        self._make_labor(
            req, technician_id=self.env.user.id, hours=1.0, hourly_rate=60.0
        )
        self._make_part(req, unit_cost=12.0, used_qty=5.0)  # actual_cost = 60

        self.assertEqual(req.labor_count, 2)
        self.assertEqual(req.labor_hours, 3.0)
        self.assertEqual(req.labor_cost, 260.0)
        self.assertEqual(req.parts_cost, 60.0)
        self.assertEqual(req.total_service_cost, 320.0)

    # ------------------------------------------------------------------
    # TEST 32 — total cost adds manual travel / external cost
    # ------------------------------------------------------------------
    def test_32_total_includes_travel_and_external(self):
        req = self._make_request(name="Travel")
        self._make_labor(req, hours=1.0, hourly_rate=100.0)
        self._make_part(req, unit_cost=10.0, used_qty=2.0)  # actual_cost = 20
        req.write({"travel_cost": 75.0, "external_cost": 30.0})
        self.assertEqual(req.total_service_cost, 225.0)

    # ------------------------------------------------------------------
    # TEST 33 — negative labor values are refused
    # ------------------------------------------------------------------
    def test_33_negative_labor_is_refused(self):
        req = self._make_request(name="Negative")
        with self.assertRaises(ValidationError):
            self._make_labor(req, hours=-1.0, hourly_rate=50.0)
        with self.assertRaises(ValidationError):
            self._make_labor(req, hours=1.0, hourly_rate=-5.0)

    # ------------------------------------------------------------------
    # TEST 34 — recurring failure compares *other* requests
    # ------------------------------------------------------------------
    def test_34a_single_request_is_not_recurring(self):
        only = self._make_request(name="Only failure", root_cause_id=self.RootCause.id)
        self.assertFalse(only.is_recurring_failure)

    def test_34_recurring_failure_flag(self):
        # Create both siblings *before* reading the flag so the (non-stored)
        # compute sees the final set — mirrors what the form does on open.
        first = self._make_request(name="First failure", root_cause_id=self.RootCause.id)
        second = self._make_request(
            name="Second failure", root_cause_id=self.RootCause.id
        )
        # A sibling with the same equipment + root cause exists for both.
        self.assertTrue(second.is_recurring_failure)
        self.assertTrue(first.is_recurring_failure)

    def test_34b_cancelled_request_does_not_count_as_recurrence(self):
        first = self._make_request(name="Cancelled one", root_cause_id=self.RootCause.id)
        first.service_state = "cancelled"
        second = self._make_request(name="Only live one", root_cause_id=self.RootCause.id)
        # The only sibling is cancelled -> not a recurrence.
        self.assertFalse(second.is_recurring_failure)

    # ------------------------------------------------------------------
    # TEST 35 — equipment reliability indicators
    # ------------------------------------------------------------------
    def test_35_equipment_reliability_indicators(self):
        req = self._make_request(name="Corrective 1")  # default corrective
        self._make_labor(req, hours=2.0, hourly_rate=50.0)  # 100 labor
        self._make_part(req, unit_cost=10.0, used_qty=3.0)  # 30 parts

        self.assertEqual(self.Equipment.svc_failure_count, 1)
        self.assertEqual(self.Equipment.svc_failure_count_90d, 1)
        self.assertEqual(self.Equipment.svc_total_cost, 130.0)

    def test_35b_cancelled_request_excluded_from_reliability(self):
        cancelled = self._make_request(name="Cancelled failure")
        cancelled.service_state = "cancelled"
        self.assertEqual(self.Equipment.svc_failure_count, 0)
        self.assertEqual(self.Equipment.svc_total_cost, 0.0)

    # ------------------------------------------------------------------
    # TEST 36 — labor lines are isolated per company
    # ------------------------------------------------------------------
    def test_36_labor_is_company_isolated(self):
        req = self._make_request(name="Isolation")
        labor = self._make_labor(req, hours=1.0, hourly_rate=10.0)
        self.assertEqual(labor.company_id, self.env.company)

        # Record rules are bypassed for the superuser, so assert via a real user
        # whose allowed companies are limited to a second company.
        company_b = self.env["res.company"].create({"name": "Service Co B"})
        group_user = self.env.ref("base.group_user")
        group_manager = self.env.ref("od19_service_site.group_service_manager")
        user_b = self.env["res.users"].create(
            {
                "name": "Company B Manager",
                "login": "od19_svc_company_b",
                "company_id": company_b.id,
                "company_ids": [(6, 0, [company_b.id])],
                "group_ids": [(6, 0, [group_user.id, group_manager.id])],
            }
        )
        visible = self.env["maintenance.request.labor"].with_user(user_b).search([])
        self.assertNotIn(labor, visible)
