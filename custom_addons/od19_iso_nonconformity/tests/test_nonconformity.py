# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestIsoNonconformity(TransactionCase):
    """Tests for ISO nonconformity and CAPA records."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.NC = cls.env["od19.iso.nonconformity"]
        cls.Action = cls.env["od19.iso.nc.action"]
        cls.dept = cls.env["hr.department"].create({"name": "Production"})

    def _create_nc(self, **overrides):
        vals = {
            "title": "Nonconformity on line 1",
            "severity": "minor",
            "source": "process",
            "category": "quality",
            "description": "Dimension out of tolerance",
            "department_id": self.dept.id,
        }
        vals.update(overrides)
        return self.NC.create(vals)

    def _fill_root_cause(self, nc):
        nc.root_cause_method = "5why"
        nc.root_cause = "Operator skipped the gauge check"

    def _fill_action(self, nc):
        nc.corrective_action = "Retrain operators and add a poka-yoke gauge"
        nc.responsible_id = self.env.user.id
        nc.due_date = fields.Date.add(fields.Date.today(), days=7)

    def _fill_verification(self, nc):
        nc.verification_date = fields.Date.today()
        nc.verified_by_id = self.env.user.id
        nc.verification_result = "Effectiveness confirmed on next 3 batches"

    def test_nc_defaults(self):
        nc = self._create_nc()
        self.assertEqual(nc.state, "draft")
        self.assertTrue(nc.name)
        self.assertNotEqual(nc.name, "/")
        self.assertFalse(nc.effective)

    def test_nc_state_flow(self):
        nc = self._create_nc()

        nc.action_open()
        self.assertEqual(nc.state, "open")

        nc.action_analysis()
        self.assertEqual(nc.state, "analysis")

        self._fill_root_cause(nc)
        nc.action_action()
        self.assertEqual(nc.state, "action")

        self._fill_action(nc)
        nc.action_verification()
        self.assertEqual(nc.state, "verification")

        nc.action_reset_to_draft()
        self.assertEqual(nc.state, "draft")

        nc.action_cancel()
        self.assertEqual(nc.state, "cancel")

    def test_nc_date_constraint(self):
        with self.assertRaises(ValidationError):
            self._create_nc(
                due_date="2026-01-01",
                action_date="2026-02-01",
            )

    def test_action_blocked_without_root_cause(self):
        """Gate: cannot move to corrective action without root cause."""
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        with self.assertRaises(UserError):
            nc.action_action()
        self.assertEqual(nc.state, "analysis")

    def test_verification_blocked_without_action(self):
        """Gate: cannot send to verification without the corrective action."""
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        with self.assertRaises(UserError):
            nc.action_verification()
        self.assertEqual(nc.state, "action")

    def test_close_without_verification_data_raises(self):
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        self._fill_action(nc)
        nc.action_verification()
        with self.assertRaises(UserError):
            nc.action_close()
        self.assertEqual(nc.state, "verification")

    def test_close_bypass_via_orm_is_blocked(self):
        """T12: calling the action straight through the ORM (bypassing the
        form) must be blocked by the server-side gate, not just the UI."""
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        self._fill_action(nc)
        nc.action_verification()
        # verified_by_id / verification_result / verification_date still empty
        with self.assertRaises(UserError):
            nc.action_close()
        self.assertNotEqual(nc.state, "closed")

    def test_close_with_verification_data_succeeds(self):
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        self._fill_action(nc)
        nc.action_verification()
        self._fill_verification(nc)
        nc.action_close()
        self.assertEqual(nc.state, "closed")
        self.assertTrue(nc.close_date)
        self.assertEqual(nc.closed_by_id, self.env.user)

    def _nc_activities(self, nc):
        return self.env["mail.activity"].search([
            ("res_model", "=", "od19.iso.nonconformity"),
            ("res_id", "=", nc.id),
        ])

    def test_cron_due_reminder_creates_activity(self):
        nc = self._create_nc(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        nc.action_open()
        self.NC._cron_nc_due_reminder()
        self.assertTrue(self._nc_activities(nc))

    def test_cron_overdue_reminder_creates_activity(self):
        nc = self._create_nc(
            due_date=fields.Date.add(fields.Date.today(), days=-1)
        )
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        self.NC._cron_nc_due_reminder()
        self.assertTrue(self._nc_activities(nc))

    def test_cron_reminder_is_idempotent(self):
        nc = self._create_nc(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        nc.action_open()
        self.NC._cron_nc_due_reminder()
        count = len(self._nc_activities(nc))
        self.NC._cron_nc_due_reminder()
        self.assertEqual(len(self._nc_activities(nc)), count)

    def test_cron_ignores_closed_nc(self):
        nc = self._create_nc(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        nc.action_analysis()
        self._fill_root_cause(nc)
        nc.action_action()
        self._fill_action(nc)
        nc.action_verification()
        self._fill_verification(nc)
        nc.action_close()
        self.NC._cron_nc_due_reminder()
        self.assertFalse(self._nc_activities(nc))


class TestIsoNcAction(TransactionCase):
    """Tests for CAPA action plan items."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.NC = cls.env["od19.iso.nonconformity"]
        cls.Action = cls.env["od19.iso.nc.action"]
        cls.nc = cls.NC.create(
            {
                "title": "NC with actions",
                "severity": "major",
                "source": "internal_audit",
                "category": "process",
                "description": "Process deviation",
            }
        )

    def test_action_defaults(self):
        action = self.Action.create(
            {
                "nc_id": self.nc.id,
                "action": "Retrain operators",
            }
        )
        self.assertEqual(action.action_type, "corrective")
        self.assertEqual(action.status, "pending")
        self.assertIn(action, self.nc.action_plan_ids)

    def test_action_status_flow(self):
        action = self.Action.create(
            {
                "nc_id": self.nc.id,
                "action": "Revise work instruction",
                "action_type": "preventive",
            }
        )

        action.action_in_progress()
        self.assertEqual(action.status, "in_progress")

        action.action_done()
        self.assertEqual(action.status, "done")
        self.assertTrue(action.done_date)


class TestIsoNonconformityActionableFeedback(TransactionCase):
    """P5: validation messages must be actionable (What / Where / fix)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.NC = cls.env["od19.iso.nonconformity"]

    def _create_nc(self, **overrides):
        vals = {
            "title": "NC for feedback",
            "severity": "minor",
            "source": "process",
            "category": "quality",
            "description": "Dimension out of tolerance",
        }
        vals.update(overrides)
        return self.NC.create(vals)

    def _assert_actionable(self, message, *needles):
        for needle in needles:
            self.assertIn(needle, message)
        self.assertIn("try again", message)

    def test_processing_date_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self._create_nc(
                due_date="2026-01-01",
                action_date="2026-02-01",
            )
        self._assert_actionable(str(ctx.exception), "Nonconformity", "Processing Date")

    def test_verification_date_message_is_actionable(self):
        nc = self._create_nc()
        nc.action_open()
        nc.action_analysis()
        nc.root_cause_method = "5why"
        nc.root_cause = "Operator skipped the gauge check"
        nc.action_action()
        nc.corrective_action = "Retrain operators"
        nc.responsible_id = self.env.user.id
        nc.due_date = fields.Date.add(fields.Date.today(), days=7)
        nc.action_verification()
        # Bypass the action_close gate by writing the state straight through
        # the ORM: the ValidationError must still guard the missing date.
        with self.assertRaises(ValidationError) as ctx:
            nc.write({"state": "closed"})
        self._assert_actionable(str(ctx.exception), "Nonconformity", "Audit Date")
