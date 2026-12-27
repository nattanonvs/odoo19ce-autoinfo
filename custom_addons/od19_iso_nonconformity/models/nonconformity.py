# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


NC_STATUS = [
    ("draft", "ร่าง"),
    ("open", "เปิด"),
    ("analysis", "วิเคราะห์สาเหตุ"),
    ("action", "ดำเนินการแก้ไข"),
    ("verification", "ตรวจสอบผล"),
    ("closed", "ปิด"),
    ("cancel", "ยกเลิก"),
]

NC_SEVERITY = [
    ("minor", "รอง (Minor)"),
    ("major", "หลัก (Major)"),
    ("critical", "ร้ายแรง (Critical)"),
]

NC_SOURCE = [
    ("internal_audit", "การตรวจสอบภายใน"),
    ("external_audit", "การตรวจสอบภายนอก"),
    ("customer_complaint", "ร้องเรียนลูกค้า"),
    ("process", "กระบวนการผลิต"),
    ("incoming", "การตรวจสอบวัสดุเข้า"),
    ("final", "การตรวจสอบสินค้าสำเร็จรูป"),
    ("management_review", "การทบทวนระบบจัดการ"),
    ("other", "อื่นๆ"),
]

NC_CATEGORY = [
    ("quality", "คุณภาพ"),
    ("environment", "สิ่งแวดล้อม"),
    ("safety", "ความปลอดภัย"),
    ("document", "เอกสาร"),
    ("process", "กระบวนการ"),
    ("equipment", "อุปกรณ์"),
    ("personnel", "บุคลากร"),
    ("supplier", "ผู้ผลิต"),
    ("other", "อื่นๆ"),
]


class IsoNonconformity(models.Model):
    """ไม่สอดคล้องและการดำเนินการแก้ไข (Nonconformity & CAPA)
    ISO 9001 clause 10.2, ISO 14001 clause 10.2"""

    _name = "od19.iso.nonconformity"
    _description = "ISO Nonconformity / CAPA"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "create_date desc"

    name = fields.Char(
        string="Number", required=True, tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("od19.iso.nc") or "/",
    )
    title = fields.Char(string="Subject", required=True, tracking=True)
    state = fields.Selection(
        NC_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )
    severity = fields.Selection(NC_SEVERITY, string="Level", required=True, tracking=True)
    source = fields.Selection(NC_SOURCE, string="Source", required=True, tracking=True)
    category = fields.Selection(NC_CATEGORY, string="Type", required=True, tracking=True)
    standard_ids = fields.Many2many("od19.iso.standard", string="ISO Standard", tracking=True)
    iso_clause = fields.Char(string="ISO Clause", tracking=True)
    department_id = fields.Many2one(
        "hr.department", string="Related Department", tracking=True,
    )
    related_audit_id = fields.Many2one(
        "od19.iso.audit", string="Related Audit", tracking=True,
    )
    partner_id = fields.Many2one("res.partner", string="Customer/Manufacturer", tracking=True)

    # Description
    description = fields.Text(string="Nonconformity Details", required=True, tracking=True)
    immediate_action = fields.Text(string="Immediate Action (Correction)", tracking=True)
    containment_action = fields.Text(string="Containment Action", tracking=True)

    # Root cause analysis
    root_cause_method = fields.Selection(
        [("5why", "5 Whys"), ("fishbone", "Fishbone / Ishikawa"), ("fmea", "FMEA"), ("other", "อื่นๆ")],
        string="Root Cause Analysis Method", tracking=True,
    )
    root_cause = fields.Text(string="Root Cause", tracking=True)

    # Corrective action
    corrective_action = fields.Text(string="Corrective Action", tracking=True)
    preventive_action = fields.Text(string="Preventive Action", tracking=True)
    responsible_id = fields.Many2one("res.users", string="Responsible", tracking=True)
    due_date = fields.Date(string="Due Date", tracking=True)
    action_date = fields.Date(string="Processing Date", tracking=True)

    # Verification
    verification_method = fields.Text(string="Verification Method", tracking=True)
    verification_result = fields.Text(string="Audit Finding", tracking=True)
    verification_date = fields.Date(string="Audit Date", tracking=True)
    verified_by_id = fields.Many2one("res.users", string="Auditor", tracking=True)

    # Closure
    effective = fields.Boolean(string="Effective", tracking=True)
    close_date = fields.Date(string="Close Date", tracking=True)
    closed_by_id = fields.Many2one("res.users", string="Closer", tracking=True)

    # Attachments
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")

    action_plan_ids = fields.One2many(
        "od19.iso.nc.action", "nc_id", string="Action Plan",
    )

    def _od19_gate_specs(self):
        """Required data per workflow stage with Where / How-to-fix.

        Server-side gate spec for the CAPA workflow (OD19 Validation &
        Feedback Standard §8, Tier-2). Each entry answers *What is wrong?*
        (the missing field), *Where?* (the form section) and *What should the
        user do?* (the fix), so a blocked action is actionable instead of a
        generic error.
        """
        return {
            "action": (
                ["root_cause_method", "root_cause"],
                {
                    "root_cause_method": _("Root Cause Analysis"),
                    "root_cause": _("Root Cause Analysis"),
                },
                {
                    "root_cause_method": _("choose the analysis method used"),
                    "root_cause": _("record the actual root cause"),
                },
            ),
            "verification": (
                ["corrective_action", "responsible_id", "due_date"],
                {
                    "corrective_action": _("Actions"),
                    "responsible_id": _("Actions"),
                    "due_date": _("Nonconformity"),
                },
                {
                    "corrective_action": _("describe the corrective action taken"),
                    "responsible_id": _("assign the person accountable for the action"),
                    "due_date": _("set the action due date"),
                },
            ),
            "closed": (
                ["verification_date", "verified_by_id", "verification_result"],
                {
                    "verification_date": _("Verification & Closure"),
                    "verified_by_id": _("Verification & Closure"),
                    "verification_result": _("Verification & Closure"),
                },
                {
                    "verification_date": _("record the verification date"),
                    "verified_by_id": _("select who verified the corrective action"),
                    "verification_result": _("write the verification result"),
                },
            ),
        }

    def _od19_gate(self, stage, action_label):
        """Block the stage change while any required field is missing."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map,
        )

    def action_open(self):
        self.write({"state": "open"})

    def action_analysis(self):
        self.write({"state": "analysis"})

    def action_action(self):
        for nc in self:
            nc._od19_gate(
                "action", _("move this nonconformity to corrective action")
            )
        self.write({"state": "action"})

    def action_verification(self):
        for nc in self:
            nc._od19_gate(
                "verification", _("send this nonconformity to verification")
            )
        self.write({"state": "verification"})

    def action_close(self):
        for nc in self:
            nc._od19_gate("closed", _("close this nonconformity"))
        self.write({
            "state": "closed",
            "close_date": fields.Date.today(),
            "closed_by_id": self.env.user.id,
        })

    def action_cancel(self):
        self.write({"state": "cancel"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    @api.constrains("due_date", "action_date")
    def _check_dates(self):
        for rec in self:
            if rec.due_date and rec.action_date and rec.action_date > rec.due_date:
                raise ValidationError(_(
                    "Cannot save this nonconformity because Processing Date "
                    "%(action)s is after Due Date %(due)s. Go to Nonconformity "
                    "\u203a Processing Date, then set it on or before the Due "
                    "Date and try again.",
                    action=rec.action_date,
                    due=rec.due_date,
                ))

    @api.constrains("state", "verification_date")
    def _check_verification(self):
        for rec in self:
            if rec.state == "closed" and not rec.verification_date:
                raise ValidationError(_(
                    "Cannot close this nonconformity because Audit Date is "
                    "missing. Go to Nonconformity \u203a Audit Date, then enter "
                    "the verification date and try again."
                ))

    # ------------------------------------------------------------------
    # Cron: due reminders
    # ------------------------------------------------------------------
    def _get_reminder_user(self):
        """User to be notified about the CAPA due date."""
        self.ensure_one()
        return self.responsible_id or self.env.user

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
        """Create a mail.activity for the responsible user."""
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
                "res_model_id": self.env["ir.model"]._get_id("od19.iso.nonconformity"),
                "res_id": self.id,
                "date_deadline": fields.Date.today(),
            }
        )

    @api.model
    def _cron_nc_due_reminder(self, days=7):
        """Daily cron: remind the owner about CAPA due within `days` and
        nonconformities whose corrective action is overdue.
        """
        today = fields.Date.today()
        due_limit = fields.Date.add(today, days=days)
        open_states = ["open", "analysis", "action", "verification"]

        # CAPA due within `days`.
        due_ncs = self.search(
            [
                ("state", "in", open_states),
                ("due_date", ">=", today),
                ("due_date", "<=", due_limit),
            ]
        )
        for nc in due_ncs:
            summary = _("Nonconformity correction due soon: %s") % nc.name
            if nc._has_open_activity(summary):
                continue
            days_left = (nc.due_date - today).days
            note = _(
                "Nonconformity '%(title)s' (no. %(name)s) must be corrected "
                "within %(days)s day(s) (due date: %(due)s)"
            ) % {
                "title": nc.title,
                "name": nc.name,
                "days": days_left,
                "due": nc.due_date,
            }
            nc._create_reminder_activity(
                "mail.mail_activity_data_todo", summary, note
            )
            nc.message_post(body=note)

        # CAPA overdue.
        overdue_ncs = self.search(
            [
                ("state", "in", open_states),
                ("due_date", "<", today),
            ]
        )
        for nc in overdue_ncs:
            summary = _("Nonconformity correction overdue: %s") % nc.name
            if nc._has_open_activity(summary):
                continue
            overdue_days = (today - nc.due_date).days
            note = _(
                "Nonconformity '%(title)s' (no. %(name)s) is overdue by "
                "%(days)s day(s) (due date: %(due)s)"
            ) % {
                "title": nc.title,
                "name": nc.name,
                "days": overdue_days,
                "due": nc.due_date,
            }
            nc._create_reminder_activity(
                "mail.mail_activity_data_warning", summary, note
            )
            nc.message_post(body=note)


class IsoNcAction(models.Model):
    """รายการการดำเนินการในแผน CAPA"""

    _name = "od19.iso.nc.action"
    _description = "ISO Nonconformity Action Plan Item"
    _order = "sequence, id"

    sequence = fields.Integer(string="Sequence", default=10)
    nc_id = fields.Many2one(
        "od19.iso.nonconformity", string="Nonconformity", required=True, ondelete="cascade",
    )
    action = fields.Char(string="Action", required=True)
    action_type = fields.Selection(
        [("corrective", "แก้ไข"), ("preventive", "ป้องกัน"), ("improvement", "ปรับปรุง")],
        string="Type", required=True, default="corrective",
    )
    responsible_id = fields.Many2one("res.users", string="Responsible")
    due_date = fields.Date(string="Due Date")
    done_date = fields.Date(string="Completion Date")
    status = fields.Selection(
        [("pending", "รอดำเนินการ"), ("in_progress", "กำลังดำเนินการ"), ("done", "เสร็จสิ้น")],
        string="Status", default="pending",
    )
    note = fields.Text(string="Note")

    def action_in_progress(self):
        self.write({"status": "in_progress"})

    def action_done(self):
        self.write({"status": "done", "done_date": fields.Date.today()})
