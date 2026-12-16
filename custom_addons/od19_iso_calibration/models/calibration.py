# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


EQUIPMENT_STATUS = [
    ("active", "ใช้งาน"),
    ("calibrated", "สอบเทียบแล้ว"),
    ("due", "ใกล้หมดอายุ"),
    ("overdue", "หมดอายุ"),
    ("out_of_service", "พักใช้งาน"),
    ("decommissioned", "เลิกใช้"),
]

CALIBRATION_STATUS = [
    ("draft", "ร่าง"),
    ("scheduled", "ตารางสอบเทียบ"),
    ("in_progress", "กำลังสอบเทียบ"),
    ("passed", "ผ่าน"),
    ("failed", "ไม่ผ่าน"),
    ("cancelled", "ยกเลิก"),
]

CALIBRATION_TYPE = [
    ("internal", "ภายใน"),
    ("external", "ภายนอก"),
    ("self", "สอบเทียบเอง"),
]

ACCURACY_RESULT = [
    ("within_tolerance", "อยู่ในเกณฑ์"),
    ("out_of_tolerance", "ออกนอกเกณฑ์"),
    ("adjusted", "ปรับแล้ว"),
]


class IsoCalibrationEquipment(models.Model):
    """เครื่องมือวัดและอุปกรณ์ตรวจสอบ (Monitoring & Measuring Equipment)
    ISO 9001 clause 7.1.5, ISO 14001 clause 7.1"""

    _name = "od19.iso.calibration.equipment"
    _description = "ISO Calibration Equipment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(string="Tool Name", required=True, tracking=True)
    code = fields.Char(string="Tool Code", required=True, tracking=True)
    serial_no = fields.Char(string="Serial Number", tracking=True)
    manufacturer = fields.Char(string="Brand/Manufacturer", tracking=True)
    model = fields.Char(string="Model", tracking=True)
    category = fields.Selection(
        [
            ("dimensional", "เครื่องมือวัดขนาด"),
            ("temperature", "อุณหภูมิ"),
            ("pressure", "ความดัน"),
            ("electrical", "ไฟฟ้า"),
            ("weight", "น้ำหนัก"),
            ("flow", "การไหล"),
            ("environmental", "สิ่งแวดล้อม"),
            ("other", "อื่นๆ"),
        ],
        string="Type", required=True, tracking=True,
    )
    location = fields.Char(string="Usage Location", tracking=True)
    department_id = fields.Many2one("hr.department", string="Department", tracking=True)
    owner_id = fields.Many2one("hr.employee", string="Responsible", tracking=True)
    accuracy_range = fields.Char(string="Accuracy Range", tracking=True)
    resolution = fields.Char(string="Resolution", tracking=True)
    traceability = fields.Char(string="Compliance Monitoring", tracking=True)

    # Calibration schedule
    calibration_interval = fields.Integer(string="Calibration Interval (days)", default=365, tracking=True)
    last_calibration_date = fields.Date(string="Last Calibration", tracking=True)
    next_calibration_date = fields.Date(
        string="Next", compute="_compute_next_calibration", store=True, tracking=True,
    )
    calibration_status = fields.Selection(
        EQUIPMENT_STATUS, string="Status", compute="_compute_calibration_status",
        store=True, default="active", tracking=True,
    )
    is_overdue = fields.Boolean(
        string="Expired", compute="_compute_calibration_status", store=True,
        help="Equipment Calibration Expired",
    )
    reminder_sent = fields.Boolean(
        string="Reminder Sent", default=False, copy=False,
        help="This notification has already been sent",
    )

    # Equipment state
    state = fields.Selection(
        [("active", "ใช้งาน"), ("out_of_service", "พักใช้"), ("decommissioned", "เลิกใช้")],
        string="Usage Status", default="active", required=True, tracking=True,
    )

    calibration_ids = fields.One2many(
        "od19.iso.calibration.record", "equipment_id", string="Calibration History",
    )
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")
    note = fields.Text(string="Note")

    @api.depends("last_calibration_date", "calibration_interval")
    def _compute_next_calibration(self):
        for rec in self:
            if rec.last_calibration_date and rec.calibration_interval:
                rec.next_calibration_date = fields.Date.add(
                    rec.last_calibration_date, days=rec.calibration_interval
                )
            else:
                rec.next_calibration_date = False

    @api.depends("next_calibration_date", "state")
    def _compute_calibration_status(self):
        today = fields.Date.today()
        for rec in self:
            if rec.state != "active":
                rec.calibration_status = "out_of_service" if rec.state == "out_of_service" else "decommissioned"
                rec.is_overdue = False
                continue
            if not rec.next_calibration_date:
                rec.calibration_status = "due"
                rec.is_overdue = False
            elif rec.next_calibration_date < today:
                rec.calibration_status = "overdue"
                rec.is_overdue = True
            elif (rec.next_calibration_date - today).days <= 30:
                rec.calibration_status = "due"
                rec.is_overdue = False
            else:
                rec.calibration_status = "calibrated"
                rec.is_overdue = False

    def action_out_of_service(self):
        self.write({"state": "out_of_service"})

    def action_decommission(self):
        self.write({"state": "decommissioned"})

    def action_reactivate(self):
        self.write({"state": "active"})

    # ------------------------------------------------------------------
    # Cron: due reminders and overdue flagging
    # ------------------------------------------------------------------
    def _get_responsible_user(self):
        """Return the res.users linked to the equipment owner (hr.employee)."""
        self.ensure_one()
        owner = self.owner_id
        if owner and owner.user_id:
            return owner.user_id
        # Fall back to the department manager's user, then the current user.
        if self.department_id and self.department_id.manager_id:
            return self.department_id.manager_id.user_id
        return self.env.user

    def _create_calibration_activity(self, activity_type_xmlid, summary, note):
        """Create a mail.activity on the equipment for the responsible user."""
        self.ensure_one()
        activity_type = self.env.ref(
            activity_type_xmlid, raise_if_not_found=False
        )
        user = self._get_responsible_user()
        if not user:
            return False
        vals = {
            "activity_type_id": activity_type.id if activity_type else False,
            "summary": summary,
            "note": note,
            "user_id": user.id,
            "res_model_id": self.env["ir.model"]._get_id(
                "od19.iso.calibration.equipment"
            ),
            "res_id": self.id,
            "date_deadline": fields.Date.today(),
        }
        return self.env["mail.activity"].sudo().create(vals)

    @api.model
    def _cron_calibration_due_reminder(self, days=7):
        """Daily cron: remind about calibrations due within `days` and
        flag overdue equipment.
        """
        today = fields.Date.today()
        due_limit = fields.Date.add(today, days=days)

        # Equipment due within `days` (not yet overdue).
        due_equipment = self.search(
            [
                ("state", "=", "active"),
                ("next_calibration_date", ">=", today),
                ("next_calibration_date", "<=", due_limit),
                ("reminder_sent", "=", False),
            ]
        )
        for equipment in due_equipment:
            days_left = (equipment.next_calibration_date - today).days
            note = _(
                "Equipment '%(name)s' (code %(code)s) must be calibrated within "
                "%(days)s day(s) (due date: %(due)s)"
            ) % {
                "name": equipment.name,
                "code": equipment.code,
                "days": days_left,
                "due": equipment.next_calibration_date,
            }
            equipment._create_calibration_activity(
                "mail.mail_activity_data_todo",
                _("Calibration due soon: %s") % equipment.name,
                note,
            )
            equipment.reminder_sent = True
            equipment.message_post(body=note)

        # Overdue equipment: next_calibration_date < today.
        overdue_equipment = self.search(
            [
                ("state", "=", "active"),
                ("next_calibration_date", "<", today),
            ]
        )
        for equipment in overdue_equipment:
            overdue_days = (today - equipment.next_calibration_date).days
            note = _(
                "Equipment '%(name)s' (code %(code)s) calibration is overdue by "
                "%(days)s day(s) (due date: %(due)s)"
            ) % {
                "name": equipment.name,
                "code": equipment.code,
                "days": overdue_days,
                "due": equipment.next_calibration_date,
            }
            # Only create one activity per overdue cycle.
            existing = self.env["mail.activity"].search(
                [
                    ("res_model", "=", "od19.iso.calibration.equipment"),
                    ("res_id", "=", equipment.id),
                    ("summary", "like", "Calibration overdue"),
                ],
                limit=1,
            )
            if not existing:
                equipment._create_calibration_activity(
                    "mail.mail_activity_data_warning",
                    _("Calibration overdue: %s") % equipment.name,
                    note,
                )
            equipment.message_post(body=note)

        return True


class IsoCalibrationRecord(models.Model):
    """บันทึกการสอบเทียบ (Calibration Record)"""

    _name = "od19.iso.calibration.record"
    _description = "ISO Calibration Record"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date desc"

    name = fields.Char(
        string="Number", required=True, tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("od19.iso.cal") or "/",
    )
    equipment_id = fields.Many2one(
        "od19.iso.calibration.equipment", string="Equipment", required=True, ondelete="restrict", tracking=True,
    )
    date = fields.Date(string="Calibration Date", required=True, tracking=True)
    calibration_type = fields.Selection(CALIBRATION_TYPE, string="Type", required=True, default="external", tracking=True)
    lab_id = fields.Many2one("res.partner", string="Calibration Room", tracking=True)
    technician_id = fields.Many2one("hr.employee", string="Calibration Technician", tracking=True)
    status = fields.Selection(
        CALIBRATION_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )
    accuracy_result = fields.Selection(ACCURACY_RESULT, string="Accuracy Result", tracking=True)
    before_value = fields.Char(string="Value Before Calibration", tracking=True)
    after_value = fields.Char(string="Value After Calibration", tracking=True)
    uncertainty = fields.Char(string="Uncertainty", tracking=True)
    passed = fields.Boolean(string="Calibration Passed", tracking=True)
    certificate_no = fields.Char(string="Certificate No.", tracking=True)
    certificate_date = fields.Date(string="Certificate Date", tracking=True)
    next_due_date = fields.Date(string="Next", tracking=True)
    comment = fields.Text(string="Comment", tracking=True)
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "pass": (
                ["accuracy_result", "certificate_no"],
                {
                    "accuracy_result": _("Accuracy Result"),
                    "certificate_no": _("Certificate Number"),
                },
                {
                    "accuracy_result": _("record the calibration accuracy result"),
                    "certificate_no": _("enter the calibration certificate number"),
                },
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

    def action_schedule(self):
        self.write({"status": "scheduled"})

    def action_start(self):
        self.write({"status": "in_progress"})

    def action_pass(self):
        for record in self:
            record._od19_gate("pass", _("mark this calibration as passed"))
        self.write({"status": "passed", "passed": True})
        if self.equipment_id:
            self.equipment_id.write(
                {"last_calibration_date": self.date, "reminder_sent": False}
            )

    def action_fail(self):
        self.write({"status": "failed", "passed": False})

    def action_cancel(self):
        self.write({"status": "cancelled"})

    def action_reset_to_draft(self):
        self.write({"status": "draft"})
