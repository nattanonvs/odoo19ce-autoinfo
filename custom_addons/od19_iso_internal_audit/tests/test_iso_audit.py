# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestIsoAuditProgram(TransactionCase):
    """Tests for the annual ISO audit programme."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Program = cls.env["od19.iso.audit.program"]

    def _create_program(self, **overrides):
        vals = {"name": "Annual Audit Programme", "year": 2026}
        vals.update(overrides)
        return self.Program.create(vals)

    def test_create_program_defaults(self):
        program = self._create_program()
        self.assertEqual(program.state, "draft")
        self.assertEqual(program.year, 2026)
        self.assertEqual(program.company_id, self.env.company)

    def test_year_constraint_too_low(self):
        with self.assertRaises(ValidationError):
            self._create_program(year=1999)

    def test_year_constraint_too_high(self):
        with self.assertRaises(ValidationError):
            self._create_program(year=2101)

    def test_program_state_transitions(self):
        program = self._create_program(scope="All ISO management system processes")
        program.action_approve()
        self.assertEqual(program.state, "approved")
        program.action_close()
        self.assertEqual(program.state, "closed")

    def test_program_approve_blocked_without_scope(self):
        """Gate: a programme cannot be approved without a defined scope."""
        program = self._create_program()
        with self.assertRaises(UserError):
            program.action_approve()
        self.assertEqual(program.state, "draft")

    def test_program_approve_bypass_via_orm_is_blocked(self):
        """T12: approving straight through the ORM is blocked server-side."""
        program = self._create_program()
        with self.assertRaises(UserError):
            program.action_approve()
        self.assertNotEqual(program.state, "approved")


class TestIsoAudit(TransactionCase):
    """Tests for internal audit records."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Audit = cls.env["od19.iso.audit"]
        cls.Finding = cls.env["od19.iso.audit.finding"]
        cls.dept = cls.env["hr.department"].create({"name": "Production"})

    def _create_audit(self, **overrides):
        vals = {
            "title": "Internal Audit Q1",
            "audit_type": "process",
            "date_planned": fields.Date.today(),
            "lead_auditor_id": self.env.user.id,
            "auditee_department_id": self.dept.id,
        }
        vals.update(overrides)
        return self.Audit.create(vals)

    def _fill_scope_criteria(self, audit):
        audit.scope = "Manufacturing process"
        audit.criteria = "ISO 9001:2015 clause 8.5"

    def test_audit_name_auto_sequence(self):
        audit = self._create_audit()
        self.assertTrue(audit.name)
        self.assertNotEqual(audit.name, "/")

    def test_audit_default_state_draft(self):
        audit = self._create_audit()
        self.assertEqual(audit.state, "draft")

    def test_audit_state_flow(self):
        audit = self._create_audit()

        audit.action_plan()
        self.assertEqual(audit.state, "planned")

        self._fill_scope_criteria(audit)
        audit.action_start()
        self.assertEqual(audit.state, "in_progress")
        self.assertTrue(audit.date_start)

        audit.summary = "Audit performed; no major findings"
        audit.action_report()
        self.assertEqual(audit.state, "report")
        self.assertTrue(audit.report_date)

        audit.action_follow_up()
        self.assertEqual(audit.state, "follow_up")
        self.assertTrue(audit.follow_up_date)

        audit.conclusion = "conforming"
        audit.action_close()
        self.assertEqual(audit.state, "closed")
        self.assertTrue(audit.close_date)

        audit.action_reset_to_draft()
        self.assertEqual(audit.state, "draft")

        audit.action_cancel()
        self.assertEqual(audit.state, "cancel")

    def test_audit_start_blocked_without_scope_criteria(self):
        """Gate: an audit cannot start without scope and criteria."""
        audit = self._create_audit()
        audit.action_plan()
        with self.assertRaises(UserError):
            audit.action_start()
        self.assertEqual(audit.state, "planned")

    def test_audit_close_blocked_without_conclusion(self):
        """Gate: an audit cannot close without a recorded conclusion."""
        audit = self._create_audit()
        audit.action_plan()
        self._fill_scope_criteria(audit)
        audit.action_start()
        audit.summary = "Audit performed"
        audit.action_report()
        with self.assertRaises(UserError):
            audit.action_close()
        self.assertEqual(audit.state, "report")

    def test_audit_start_bypass_via_orm_is_blocked(self):
        """T12: calling action_start straight through the ORM is blocked."""
        audit = self._create_audit()
        audit.action_plan()
        with self.assertRaises(UserError):
            audit.action_start()
        self.assertNotEqual(audit.state, "in_progress")

    def test_audit_date_constraint(self):
        with self.assertRaises(ValidationError):
            self._create_audit(
                date_start="2026-02-01",
                date_end="2026-01-01",
            )

    def test_audit_program_link(self):
        program = self.env["od19.iso.audit.program"].create(
            {"name": "Programme", "year": 2026}
        )
        audit = self._create_audit(program_id=program.id)
        self.assertEqual(audit.program_id, program)
        self.assertIn(audit, program.audit_ids)

    def _audit_activities(self, audit):
        return self.env["mail.activity"].search([
            ("res_model", "=", "od19.iso.audit"),
            ("res_id", "=", audit.id),
        ])

    def test_cron_planned_reminder_creates_activity(self):
        audit = self._create_audit(
            date_planned=fields.Date.add(fields.Date.today(), days=3)
        )
        self.env["od19.iso.audit"]._cron_audit_planned_reminder()
        self.assertTrue(self._audit_activities(audit))

    def test_cron_planned_reminder_is_idempotent(self):
        audit = self._create_audit(
            date_planned=fields.Date.add(fields.Date.today(), days=3)
        )
        Audit = self.env["od19.iso.audit"]
        Audit._cron_audit_planned_reminder()
        count = len(self._audit_activities(audit))
        Audit._cron_audit_planned_reminder()
        self.assertEqual(len(self._audit_activities(audit)), count)

    def test_cron_planned_reminder_ignores_started_audit(self):
        audit = self._create_audit(
            date_planned=fields.Date.add(fields.Date.today(), days=3)
        )
        self._fill_scope_criteria(audit)
        audit.action_start()
        self.env["od19.iso.audit"]._cron_audit_planned_reminder()
        self.assertFalse(self._audit_activities(audit))


class TestIsoAuditFinding(TransactionCase):
    """Tests for audit findings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Audit = cls.env["od19.iso.audit"]
        cls.Finding = cls.env["od19.iso.audit.finding"]
        cls.dept = cls.env["hr.department"].create({"name": "Quality"})
        cls.audit = cls.Audit.create(
            {
                "title": "Audit for findings",
                "audit_type": "system",
                "date_planned": fields.Date.today(),
                "lead_auditor_id": cls.env.user.id,
                "auditee_department_id": cls.dept.id,
            }
        )

    def _create_finding(self, **overrides):
        vals = {
            "name": "Major finding",
            "audit_id": self.audit.id,
            "severity": "major",
        }
        vals.update(overrides)
        return self.Finding.create(vals)

    def _fill_finding_for_progress(self, finding):
        finding.responsible_id = self.env.user.id
        finding.due_date = fields.Date.add(fields.Date.today(), days=7)

    def test_finding_defaults(self):
        finding = self._create_finding()
        self.assertEqual(finding.status, "open")

    def test_finding_status_flow(self):
        finding = self._create_finding()

        self._fill_finding_for_progress(finding)
        finding.action_in_progress()
        self.assertEqual(finding.status, "in_progress")

        finding.correct_action = "Rework the batch and re-inspect"
        finding.action_verify()
        self.assertEqual(finding.status, "verified")
        self.assertTrue(finding.verification_date)

        finding.action_close()
        self.assertEqual(finding.status, "closed")
        self.assertTrue(finding.close_date)

        finding.action_open()
        self.assertEqual(finding.status, "open")

    def test_finding_progress_blocked_without_owner(self):
        """Gate: correcting a finding needs an owner and a due date."""
        finding = self._create_finding()
        with self.assertRaises(UserError):
            finding.action_in_progress()
        self.assertEqual(finding.status, "open")

    def test_finding_verify_blocked_without_corrective_action(self):
        """Gate: a finding cannot be verified without a corrective action."""
        finding = self._create_finding()
        self._fill_finding_for_progress(finding)
        finding.action_in_progress()
        with self.assertRaises(UserError):
            finding.action_verify()
        self.assertEqual(finding.status, "in_progress")

    def test_finding_close_bypass_via_orm_is_blocked(self):
        """T12: closing straight from open (ORM) is blocked server-side."""
        finding = self._create_finding()
        with self.assertRaises(UserError):
            finding.action_close()
        self.assertNotEqual(finding.status, "closed")

    def test_finding_linked_to_audit(self):
        finding = self._create_finding()
        self.assertIn(finding, self.audit.finding_ids)

    def _finding_activities(self, finding):
        return self.env["mail.activity"].search([
            ("res_model", "=", "od19.iso.audit.finding"),
            ("res_id", "=", finding.id),
        ])

    def test_cron_finding_due_reminder_creates_activity(self):
        finding = self._create_finding(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        self.env["od19.iso.audit.finding"]._cron_finding_due_reminder()
        self.assertTrue(self._finding_activities(finding))

    def test_cron_finding_overdue_reminder_creates_activity(self):
        finding = self._create_finding(
            due_date=fields.Date.add(fields.Date.today(), days=-2)
        )
        self.env["od19.iso.audit.finding"]._cron_finding_due_reminder()
        self.assertTrue(self._finding_activities(finding))

    def test_cron_finding_reminder_is_idempotent(self):
        finding = self._create_finding(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        Finding = self.env["od19.iso.audit.finding"]
        Finding._cron_finding_due_reminder()
        count = len(self._finding_activities(finding))
        Finding._cron_finding_due_reminder()
        self.assertEqual(len(self._finding_activities(finding)), count)

    def test_cron_finding_reminder_ignores_closed(self):
        finding = self._create_finding(
            due_date=fields.Date.add(fields.Date.today(), days=3)
        )
        self._fill_finding_for_progress(finding)
        finding.action_in_progress()
        finding.correct_action = "Rework the batch"
        finding.action_verify()
        finding.action_close()
        self.env["od19.iso.audit.finding"]._cron_finding_due_reminder()
        self.assertFalse(self._finding_activities(finding))


class TestIsoAuditActionableFeedback(TransactionCase):
    """P5: validation messages must be actionable (What / Where / fix)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dept = cls.env["hr.department"].create({"name": "Actionable Dept"})

    def _assert_actionable(self, message, *needles):
        for needle in needles:
            self.assertIn(needle, message)
        self.assertIn("try again", message)

    def test_program_year_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self.env["od19.iso.audit.program"].create(
                {"name": "Bad Programme", "year": 1999}
            )
        self._assert_actionable(str(ctx.exception), "Audit Programme", "Year")

    def test_audit_date_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self.env["od19.iso.audit"].create({
                "title": "Bad Audit",
                "audit_type": "process",
                "date_planned": fields.Date.today(),
                "lead_auditor_id": self.env.user.id,
                "auditee_department_id": self.dept.id,
                "date_start": "2026-02-01",
                "date_end": "2026-01-01",
            })
        self._assert_actionable(str(ctx.exception), "Internal Audit", "Start Date")
