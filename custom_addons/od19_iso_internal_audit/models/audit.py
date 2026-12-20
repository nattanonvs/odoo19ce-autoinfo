# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


AUDIT_STATUS = [
    ("draft", "ร่าง"),
    ("planned", "วางแผนแล้ว"),
    ("in_progress", "กำลังดำเนินการ"),
    ("report", "รายงานผล"),
    ("follow_up", "ติดตามผล"),
    ("closed", "ปิดการตรวจสอบ"),
    ("cancel", "ยกเลิก"),
]

AUDIT_TYPE = [
    ("system", "ระบบ (System)"),
    ("process", "กระบวนการ (Process)"),
    ("product", "ผลิตภัณฑ์ (Product)"),
    ("compliance", "การปฏิบัติตาม (Compliance)"),
]

FINDING_SEVERITY = [
    ("minor", "ไม่สอดคล้องรอง (Minor NC)"),
    ("major", "ไม่สอดคล้องหลัก (Major NC)"),
    ("observation", "ข้อสังเกต (Observation)"),
    ("ofi", "โอกาสปรับปรุง (OFI)"),
]

FINDING_STATUS = [
    ("open", "เปิด"),
    ("in_progress", "กำลังแก้ไข"),
    ("verified", "ตรวจสอบแล้ว"),
    ("closed", "ปิด"),
]


class IsoAuditProgram(models.Model):
    """แผนการตรวจสอบประจำปี (Annual Audit Programme) - ISO 9001 clause 9.2"""

    _name = "od19.iso.audit.program"
    _description = "ISO Audit Programme"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "name desc"

    name = fields.Char(string="Audit Plan Name", required=True, tracking=True)
    year = fields.Integer(string="Year", required=True, default=fields.Date.today().year, tracking=True)
    standard_ids = fields.Many2many(
        "od19.iso.standard", string="ISO Standard", tracking=True,
    )
    scope = fields.Text(string="Audit Scope", tracking=True)
    state = fields.Selection(
        [("draft", "ร่าง"), ("approved", "อนุมัติแล้ว"), ("closed", "ปิด")],
        string="Status", default="draft", required=True, tracking=True,
    )
    audit_ids = fields.One2many(
        "od19.iso.audit", "program_id", string="Review",
    )
    company_id = fields.Many2one(
        "res.company", string="Company", default=lambda self: self.env.company,
    )
    note = fields.Text(string="Note")

    def action_approve(self):
        for program in self:
            program._od19_require(
                ["scope"],
                _("approve this audit programme"),
                section_map={"scope": _("Audit Programme")},
                fix_map={"scope": _("define the scope of the audit programme")},
            )
        self.write({"state": "approved"})

    def action_close(self):
        self.write({"state": "closed"})

    @api.constrains("year")
    def _check_year(self):
        for rec in self:
            if rec.year < 2000 or rec.year > 2100:
                raise ValidationError(_(
                    "Cannot save this audit programme because Year %(year)s is "
                    "out of range. Go to Audit Programme \u203a Year, then enter "
                    "a year between 2000 and 2100 and try again.",
                    year=rec.year,
                ))


class IsoAudit(models.Model):
    """การตรวจสอบภายใน (Internal Audit) - ISO 9001 clause 9.2"""

    _name = "od19.iso.audit"
    _description = "ISO Internal Audit"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date_planned desc"

    name = fields.Char(
        string="Review Number", required=True, tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("od19.iso.audit") or "/",
    )
    title = fields.Char(string="Audit Topic", required=True, tracking=True)
    program_id = fields.Many2one(
        "od19.iso.audit.program", string="Audit Plan", ondelete="restrict", tracking=True,
    )
    standard_ids = fields.Many2many(
        "od19.iso.standard", string="ISO Standard", tracking=True,
    )
    audit_type = fields.Selection(AUDIT_TYPE, string="Audit Type", required=True, tracking=True)
    state = fields.Selection(
        AUDIT_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )
    date_planned = fields.Date(string="Planned Date", required=True, tracking=True)
    date_start = fields.Date(string="Start Date", tracking=True)
    date_end = fields.Date(string="End Date", tracking=True)
    lead_auditor_id = fields.Many2one(
        "res.users", string="Lead Auditor", required=True, tracking=True,
    )
    auditor_ids = fields.Many2many(
        "res.users", string="Auditor", tracking=True,
    )
    auditee_department_id = fields.Many2one(
        "hr.department", string="Audited Department", required=True, tracking=True,
    )
    process_audited = fields.Char(string="Audited Process", tracking=True)
    iso_clauses = fields.Char(string="Audited ISO Clause", tracking=True)
    scope = fields.Text(string="Scope", tracking=True)
    criteria = fields.Text(string="Audit Criteria", tracking=True)
    finding_ids = fields.One2many(
        "od19.iso.audit.finding", "audit_id", string="Audit Findings",
    )
    summary = fields.Text(string="Audit Result Summary")
    conclusion = fields.Selection(
        [("conforming", "สอดคล้อง"), ("nonconforming", "ไม่สอดคล้อง"), ("partial", "สอดคล้องบางส่วน")],
        string="Summary", tracking=True,
    )
    report_date = fields.Date(string="Report Date", tracking=True)
    follow_up_date = fields.Date(string="Follow-up Date", tracking=True)
    close_date = fields.Date(string="Audit Close Date", tracking=True)
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")

    def _od19_gate_specs(self):
        """Required data per audit stage, with Where / How-to-fix (Tier-2)."""
        return {
            "in_progress": (
                ["scope", "criteria"],
                {
                    "scope": _("Scope & Criteria"),
                    "criteria": _("Scope & Criteria"),
                },
                {
                    "scope": _("define the audit scope"),
                    "criteria": _("state the audit criteria"),
                },
            ),
            "report": (
                ["summary"],
                {"summary": _("Conclusion")},
                {"summary": _("summarise the audit result")},
            ),
            "closed": (
                ["conclusion"],
                {"conclusion": _("Conclusion")},
                {"conclusion": _("select the audit conclusion")},
            ),
        }

    def _od19_gate(self, stage, action_label):
        """Block the stage change while any required field is missing."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map,
        )

    def action_plan(self):
        self.write({"state": "planned"})

    def action_start(self):
        for audit in self:
            audit._od19_gate("in_progress", _("start this audit"))
        self.write({"state": "in_progress", "date_start": fields.Date.today()})

    def action_report(self):
        for audit in self:
            audit._od19_gate("report", _("mark this audit as reported"))
        self.write({"state": "report", "report_date": fields.Date.today()})

    def action_follow_up(self):
        self.write({"state": "follow_up", "follow_up_date": fields.Date.today()})

    def action_close(self):
        for audit in self:
            audit._od19_gate("closed", _("close this audit"))
        self.write({"state": "closed", "close_date": fields.Date.today()})

    def action_cancel(self):
        self.write({"state": "cancel"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        for rec in self:
            if rec.date_start and rec.date_end and rec.date_start > rec.date_end:
                raise ValidationError(_(
                    "Cannot save this audit because Start Date %(start)s is "
                    "after End Date %(end)s. Go to Internal Audit \u203a Start "
                    "Date, then set it on or before the End Date and try again.",
                    start=rec.date_start,
                    end=rec.date_end,
                ))

    # ------------------------------------------------------------------
    # Cron: planned audit reminders
    # ------------------------------------------------------------------
    def _has_open_activity(self, summary):
        """True when an activity with the same summary already exists."""
        self.ensure_one()
        return bool(
            self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", self._name),
                    ("res_id", "=", self.id),
                    ("summary", "=", summary),
                ]
            )
        )

    def _create_reminder_activity(self, activity_type_xmlid, summary, note):
        """Create a mail.activity for the lead auditor."""
        self.ensure_one()
        activity_type = self.env.ref(activity_type_xmlid, raise_if_not_found=False)
        user = self.lead_auditor_id or self.env.user
        if not user:
            return False
        return self.env["mail.activity"].sudo().create(
            {
                "activity_type_id": activity_type.id if activity_type else False,
                "summary": summary,
                "note": note,
                "user_id": user.id,
                "res_model_id": self.env["ir.model"]._get_id("od19.iso.audit"),
                "res_id": self.id,
                "date_deadline": fields.Date.today(),
            }
        )

    @api.model
    def _cron_audit_planned_reminder(self, days=7):
        """Daily cron: remind the lead auditor about audits planned within
        `days` that have not started yet.
        """
        today = fields.Date.today()
        due_limit = fields.Date.add(today, days=days)
        audits = self.search(
            [
                ("state", "in", ["draft", "planned"]),
                ("date_planned", ">=", today),
                ("date_planned", "<=", due_limit),
            ]
        )
        for audit in audits:
            summary = _("Internal audit due soon: %s") % audit.name
            if audit._has_open_activity(summary):
                continue
            days_left = (audit.date_planned - today).days
            note = _(
                "Audit '%(title)s' (No. %(name)s) will start within "
                "%(days)s day(s) (planned date: %(due)s). Department: %(dept)s"
            ) % {
                "title": audit.title,
                "name": audit.name,
                "days": days_left,
                "due": audit.date_planned,
                "dept": audit.auditee_department_id.name,
            }
            audit._create_reminder_activity(
                "mail.mail_activity_data_todo", summary, note
            )
            audit.message_post(body=note)


class IsoAuditFinding(models.Model):
    """ผลการตรวจสอบ / ข้อสังเกต (Audit Findings)"""

    _name = "od19.iso.audit.finding"
    _description = "ISO Audit Finding"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "audit_id, id"

    name = fields.Char(string="Subject", required=True, tracking=True)
    audit_id = fields.Many2one(
        "od19.iso.audit", string="Review", required=True, ondelete="cascade", tracking=True,
    )
    severity = fields.Selection(FINDING_SEVERITY, string="Level", required=True, tracking=True)
    status = fields.Selection(
        FINDING_STATUS, string="Status", default="open", required=True, tracking=True,
    )
    iso_clause = fields.Char(string="ISO Clause", tracking=True)
    requirement = fields.Text(string="Requirement", tracking=True)
    evidence = fields.Text(string="Evidence", tracking=True)
    description = fields.Text(string="Details", tracking=True)
    correct_action = fields.Text(string="Corrective Action")
    root_cause = fields.Text(string="Root Cause")
    responsible_id = fields.Many2one("res.users", string="Responsible", tracking=True)
    due_date = fields.Date(string="Due Date", tracking=True)
    verification_date = fields.Date(string="Audit Date", tracking=True)
    close_date = fields.Date(string="Close Date", tracking=True)

    def _od19_gate_specs(self):
        """Required data per finding stage, with Where / How-to-fix (Tier-2)."""
        return {
            "in_progress": (
                ["responsible_id", "due_date"],
                {
                    "responsible_id": _("Finding"),
                    "due_date": _("Finding"),
                },
                {
                    "responsible_id": _("assign the person accountable"),
                    "due_date": _("set the corrective action due date"),
                },
            ),
            "verified": (
                ["correct_action"],
                {"correct_action": _("Corrective Action")},
                {"correct_action": _("describe the corrective action taken")},
            ),
            "closed": (
                ["verification_date"],
                {"verification_date": _("Verification")},
                {"verification_date": _("verify the corrective action before closing")},
            ),
        }

    def _od19_gate(self, stage, action_label):
        """Block the stage change while any required field is missing."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map,
        )

    def action_in_progress(self):
        for finding in self:
            finding._od19_gate("in_progress", _("start correcting this finding"))
        self.write({"status": "in_progress"})

    def action_verify(self):
        for finding in self:
            finding._od19_gate("verified", _("verify this finding"))
        self.write({"status": "verified", "verification_date": fields.Date.today()})

    def action_close(self):
        for finding in self:
            finding._od19_gate("closed", _("close this finding"))
        self.write({"status": "closed", "close_date": fields.Date.today()})

    def action_open(self):
        self.write({"status": "open"})

    # ------------------------------------------------------------------
    # Cron: audit finding due reminders
    # ------------------------------------------------------------------
    def _get_reminder_user(self):
        """User to be notified about the finding corrective action."""
        self.ensure_one()
        return self.responsible_id or self.audit_id.lead_auditor_id or self.env.user

    def _has_open_activity(self, summary):
        """True when an activity with the same summary already exists."""
        self.ensure_one()
        return bool(
            self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", self._name),
                    ("res_id", "=", self.id),
                    ("summary", "=", summary),
                ]
            )
        )

    def _create_reminder_activity(self, activity_type_xmlid, summary, note):
        """Create a mail.activity for the finding owner."""
        self.ensure_one()
        activity_type = self.env.ref(activity_type_xmlid, raise_if_not_found=False)
        user = self._get_reminder_user()
        if not user:
            return False
        return self.env["mail.activity"].sudo().create(
            {
                "activity_type_id": activity_type.id if activity_type else False,
                "summary": summary,
                "note": note,
                "user_id": user.id,
                "res_model_id": self.env["ir.model"]._get_id(
                    "od19.iso.audit.finding"
                ),
                "res_id": self.id,
                "date_deadline": fields.Date.today(),
            }
        )

    @api.model
    def _cron_finding_due_reminder(self, days=7):
        """Daily cron: remind the owner about findings due within `days`
        and findings whose corrective action is overdue.
        """
        today = fields.Date.today()
        due_limit = fields.Date.add(today, days=days)
        open_status = ["open", "in_progress"]

        # Findings due within `days`.
        due_findings = self.search(
            [
                ("status", "in", open_status),
                ("due_date", ">=", today),
                ("due_date", "<=", due_limit),
            ]
        )
        for finding in due_findings:
            summary = _("Audit finding due soon: %s") % finding.name
            if finding._has_open_activity(summary):
                continue
            days_left = (finding.due_date - today).days
            note = _(
                "Finding '%(title)s' (Audit %(audit)s) must be resolved "
                "within %(days)s day(s) (due date: %(due)s)"
            ) % {
                "title": finding.name,
                "audit": finding.audit_id.name,
                "days": days_left,
                "due": finding.due_date,
            }
            finding._create_reminder_activity(
                "mail.mail_activity_data_todo", summary, note
            )
            finding.message_post(body=note)

        # Findings overdue.
        overdue_findings = self.search(
            [
                ("status", "in", open_status),
                ("due_date", "<", today),
            ]
        )
        for finding in overdue_findings:
            summary = _("Audit finding overdue: %s") % finding.name
            if finding._has_open_activity(summary):
                continue
            overdue_days = (today - finding.due_date).days
            note = _(
                "Finding '%(title)s' (Audit %(audit)s) is %(days)s day(s) "
                "overdue (due date: %(due)s)"
            ) % {
                "title": finding.name,
                "audit": finding.audit_id.name,
                "days": overdue_days,
                "due": finding.due_date,
            }
            finding._create_reminder_activity(
                "mail.mail_activity_data_warning", summary, note
            )
            finding.message_post(body=note)
