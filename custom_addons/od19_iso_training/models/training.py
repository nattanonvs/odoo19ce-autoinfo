# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


COURSE_STATUS = [
    ("draft", "ร่าง"),
    ("planned", "วางแผนแล้ว"),
    ("in_progress", "กำลังจัดฝึก"),
    ("completed", "จบหลักสูตร"),
    ("cancelled", "ยกเลิก"),
]

COMPETENCE_LEVEL = [
    ("1", "1 - เริ่มต้น"),
    ("2", "2 - พื้นฐาน"),
    ("3", "3 - ปานกลาง"),
    ("4", "4 - สูง"),
    ("5", "5 - เชี่ยวชาญ"),
]


class IsoTrainingCourse(models.Model):
    """หลักสูตรการฝึกอบรม (Training Course)
    ISO 9001 clause 7.2, ISO 14001 clause 7.2"""

    _name = "od19.iso.training.course"
    _description = "ISO Training Course"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date desc"

    name = fields.Char(string="Course Name", required=True, tracking=True)
    code = fields.Char(string="Course Code", tracking=True)
    description = fields.Text(string="Details", tracking=True)
    course_type = fields.Selection(
        [
            ("internal", "ภายในองค์กร"),
            ("external", "ภายนอกองค์กร"),
            ("online", "ออนไลน์"),
            ("on_job", "งานจริง (On-the-job)"),
        ],
        string="Training Type", required=True, default="internal", tracking=True,
    )
    iso_clause = fields.Char(string="ISO Clause", tracking=True)
    standard_ids = fields.Many2many("od19.iso.standard", string="ISO Standard", tracking=True)
    trainer_id = fields.Many2one("res.partner", string="Instructor", tracking=True)
    trainer_internal_id = fields.Many2one("hr.employee", string="Instructor (Internal)", tracking=True)
    date = fields.Date(string="Date Prepared", required=True, tracking=True)
    duration = fields.Float(string="Duration (hrs.)", tracking=True)
    location = fields.Char(string="Location", tracking=True)
    max_participants = fields.Integer(string="Maximum Number of Attendees", default=0, tracking=True)
    state = fields.Selection(
        COURSE_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )

    participant_ids = fields.One2many(
        "od19.iso.training.participant", "course_id", string="Attendee",
    )
    competency_ids = fields.Many2many(
        "od19.iso.competence", string="Developed Competency", tracking=True,
    )

    materials = fields.Text(string="Teaching Materials", tracking=True)
    evaluation_method = fields.Text(string="Evaluation Method", tracking=True)
    conclusion = fields.Text(string="Summary", tracking=True)
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "complete": (
                ["participant_ids"],
                {"participant_ids": _("Participants")},
                {"participant_ids": _("add at least one participant")},
            ),
        }

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    def action_plan(self):
        self.write({"state": "planned"})

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_complete(self):
        for course in self:
            course._od19_gate("complete", _("mark this course as completed"))
        self.write({"state": "completed"})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    @api.constrains("max_participants")
    def _check_max_participants(self):
        for rec in self:
            if rec.max_participants < 0:
                raise ValidationError(_(
                    "Cannot save this training course because Maximum Number of "
                    "Attendees is %(count)s. Go to Training Course \u203a "
                    "Maximum Number of Attendees, then enter 0 or more and try "
                    "again.",
                    count=rec.max_participants,
                ))


class IsoTrainingParticipant(models.Model):
    """ผู้เข้าร่วมการฝึกอบรม"""

    _name = "od19.iso.training.participant"
    _description = "ISO Training Participant"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "course_id, id"

    course_id = fields.Many2one(
        "od19.iso.training.course", string="Course", required=True, ondelete="cascade", tracking=True,
    )
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True, tracking=True)
    department_id = fields.Many2one(
        "hr.department", string="Department", related="employee_id.department_id", store=True,
    )
    attended = fields.Boolean(string="Join", default=True, tracking=True)
    attendance_date = fields.Date(string="Join Date", tracking=True)
    pre_test_score = fields.Float(string="Pre-training Score", tracking=True)
    post_test_score = fields.Float(string="Post-Training Score", tracking=True)
    passed = fields.Boolean(string="Assessment Passed", tracking=True)
    competence_level_before = fields.Selection(COMPETENCE_LEVEL, string="Pre-Training Level", tracking=True)
    competence_level_after = fields.Selection(COMPETENCE_LEVEL, string="Post-Training Level", tracking=True)
    certificate_issued = fields.Boolean(string="Issue Certificate", default=False, tracking=True)
    certificate_date = fields.Date(string="Certificate Issue Date", tracking=True)
    certificate_no = fields.Char(string="Certificate Number", tracking=True)
    note = fields.Text(string="Note", tracking=True)


class IsoCompetence(models.Model):
    """ความสามารถ/ทักษะ (Competence)
    ISO 9001 clause 7.2"""

    _name = "od19.iso.competence"
    _description = "ISO Competence / Skill"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(string="Competency/Skill", required=True, tracking=True)
    code = fields.Char(string="Code", tracking=True)
    description = fields.Text(string="Details", tracking=True)
    category = fields.Selection(
        [
            ("technical", "ทักษะทางเทคนิค"),
            ("managerial", "ทักษะการจัดการ"),
            ("quality", "คุณภาพ"),
            ("environment", "สิ่งแวดล้อม"),
            ("safety", "ความปลอดภัย"),
            ("iso", "ISO"),
            ("other", "อื่นๆ"),
        ],
        string="Group", tracking=True,
    )
    iso_clause = fields.Char(string="ISO Clause", tracking=True)
    active = fields.Boolean(string="Active", default=True)
    employee_competence_ids = fields.One2many(
        "od19.iso.employee.competence", "competence_id", string="Employees with this competency",
    )


class IsoEmployeeCompetence(models.Model):
    """ความสามารถของพนักงาน (Employee Competence Matrix)"""

    _name = "od19.iso.employee.competence"
    _description = "ISO Employee Competence"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "employee_id, competence_id"
    _rec_name = "competence_id"

    employee_id = fields.Many2one(
        "hr.employee", string="Employee", required=True, ondelete="cascade", tracking=True,
    )
    department_id = fields.Many2one(
        "hr.department", string="Department", related="employee_id.department_id", store=True,
    )
    competence_id = fields.Many2one(
        "od19.iso.competence", string="Capability", required=True, ondelete="cascade", tracking=True,
    )
    level = fields.Selection(COMPETENCE_LEVEL, string="Level", required=True, default="1", tracking=True)
    valid_from = fields.Date(string="Effective From", tracking=True)
    valid_to = fields.Date(string="Expired", tracking=True)
    source_course_id = fields.Many2one(
        "od19.iso.training.course", string="From Course", tracking=True,
    )
    assessor_id = fields.Many2one("hr.employee", string="Evaluator", tracking=True)
    note = fields.Text(string="Note", tracking=True)

    # ------------------------------------------------------------------
    # Cron: competence expiry reminders
    # ------------------------------------------------------------------
    def _get_reminder_user(self):
        """User to be notified about the competence expiry."""
        self.ensure_one()
        return self.employee_id.user_id or self.env.user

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
        """Create a mail.activity for the employee's user."""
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
                    "od19.iso.employee.competence"
                ),
                "res_id": self.id,
                "date_deadline": fields.Date.today(),
            }
        )

    @api.model
    def _cron_competence_expiry_reminder(self, days=30):
        """Daily cron: remind about employee competences expiring within
        `days` and competences already expired.
        """
        today = fields.Date.today()
        due_limit = fields.Date.add(today, days=days)

        # Competence expiring within `days`.
        due_records = self.search(
            [
                ("valid_to", ">=", today),
                ("valid_to", "<=", due_limit),
            ]
        )
        for rec in due_records:
            summary = _("Competence expiring soon: %(emp)s") % {
                "emp": rec.employee_id.name,
            }
            if rec._has_open_activity(summary):
                continue
            days_left = (rec.valid_to - today).days
            note = _(
                "Competence '%(comp)s' of %(emp)s will expire within "
                "%(days)s day(s) (expiry date: %(due)s)"
            ) % {
                "comp": rec.competence_id.name,
                "emp": rec.employee_id.name,
                "days": days_left,
                "due": rec.valid_to,
            }
            rec._create_reminder_activity(
                "mail.mail_activity_data_todo", summary, note
            )
            rec.message_post(body=note)

        # Competence already expired.
        expired_records = self.search([("valid_to", "<", today)])
        for rec in expired_records:
            summary = _("Competence expired: %(emp)s") % {
                "emp": rec.employee_id.name,
            }
            if rec._has_open_activity(summary):
                continue
            expired_days = (today - rec.valid_to).days
            note = _(
                "Competence '%(comp)s' of %(emp)s has been expired for "
                "%(days)s day(s) (expiry date: %(due)s)"
            ) % {
                "comp": rec.competence_id.name,
                "emp": rec.employee_id.name,
                "days": expired_days,
                "due": rec.valid_to,
            }
            rec._create_reminder_activity(
                "mail.mail_activity_data_warning", summary, note
            )
            rec.message_post(body=note)
