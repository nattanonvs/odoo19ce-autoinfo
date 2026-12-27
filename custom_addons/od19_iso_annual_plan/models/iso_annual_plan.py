# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .iso_plan_activity_type import FREQUENCY


PLAN_STATE = [
    ("draft", "ร่าง"),
    ("approved", "อนุมัติแล้ว"),
    ("closed", "ปิด"),
]

# Month columns for the yearly matrix (January .. December).
MONTH_SELECTION = [
    ("01", "ม.ค."),
    ("02", "ก.พ."),
    ("03", "มี.ค."),
    ("04", "เม.ย."),
    ("05", "พ.ค."),
    ("06", "มิ.ย."),
    ("07", "ก.ค."),
    ("08", "ส.ค."),
    ("09", "ก.ย."),
    ("10", "ต.ค."),
    ("11", "พ.ย."),
    ("12", "ธ.ค."),
]

MONTH_THAI = dict(MONTH_SELECTION)

# Status shown inside each month cell of the matrix.
MONTH_STATUS = [
    ("planned", "วางแผน"),
    ("in_progress", "กำลังทำ"),
    ("done", "เสร็จ"),
    ("overdue", "เลยกำหนด"),
]


class IsoAnnualPlan(models.Model):
    """แผนงาน ISO ประจำปี (Annual ISO Plan).

    Groups the ISO activities planned for a given year and drives the
    due-date reminders.
    """

    _name = "od19.iso.annual.plan"
    _description = "ISO Annual Plan"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "year desc, name"

    name = fields.Char(string="Plan Name", required=True, tracking=True)
    year = fields.Integer(
        string="Year",
        required=True,
        default=lambda self: fields.Date.today().year,
        tracking=True,
    )
    state = fields.Selection(
        PLAN_STATE,
        string="Status",
        default="draft",
        required=True,
        tracking=True,
        copy=False,
    )
    company_id = fields.Many2one(
        "res.company", string="Company", default=lambda self: self.env.company
    )
    responsible_id = fields.Many2one(
        "res.users",
        string="Plan Owner",
        default=lambda self: self.env.user,
        tracking=True,
    )
    standard_ids = fields.Many2many(
        "od19.iso.standard", string="ISO Standard", tracking=True
    )
    reminder_days = fields.Char(
        string="Advance Notice (days)",
        default="30,15,7",
        help="Number of advance-notice days, comma-separated, e.g. 30,15,7 (notifies when each threshold is approaching)",
    )
    line_ids = fields.One2many(
        "od19.iso.annual.plan.line", "plan_id", string="Planned Activity"
    )
    schedule_ids = fields.One2many(
        "od19.iso.annual.plan.schedule",
        "plan_id",
        string="Monthly Schedule",
    )
    line_count = fields.Integer(
        string="Number of Activities", compute="_compute_counts"
    )
    schedule_count = fields.Integer(
        string="Number of Schedules", compute="_compute_counts"
    )
    note = fields.Text(string="Note")

    @api.depends("line_ids", "line_ids.schedule_ids")
    def _compute_counts(self):
        for plan in self:
            plan.line_count = len(plan.line_ids)
            plan.schedule_count = sum(
                len(line.schedule_ids) for line in plan.line_ids
            )

    @api.constrains("year")
    def _check_year(self):
        for plan in self:
            if plan.year < 2000 or plan.year > 2100:
                raise ValidationError(_(
                    "Cannot save this annual plan because Year %(year)s is out "
                    "of range. Go to Annual Plan \u203a Year, then enter a year "
                    "between 2000 and 2100 and try again.",
                    year=plan.year,
                ))

    @api.constrains("reminder_days")
    def _check_reminder_days(self):
        for plan in self:
            if plan.reminder_days and not plan._get_reminder_thresholds():
                raise ValidationError(_(
                    "Cannot save this annual plan because Advance Notice "
                    "'%(days)s' is not a valid format. Go to Annual Plan \u203a "
                    "Advance Notice (days), then enter comma-separated numbers "
                    "(e.g. 30,15,7) and try again.",
                    days=plan.reminder_days,
                ))

    def _get_reminder_thresholds(self):
        """Return the configured reminder lead times (days), largest first."""
        self.ensure_one()
        values = []
        for token in (self.reminder_days or "").replace(";", ",").split(","):
            token = token.strip()
            if token.isdigit():
                values.append(int(token))
        return sorted(set(values), reverse=True)

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "approve": (
                ["line_ids"],
                {"line_ids": _("Plan Activities")},
                {"line_ids": _("add at least one activity to the plan")},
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

    def action_approve(self):
        for plan in self:
            plan._od19_gate("approve", _("approve this annual plan"))
        self.write({"state": "approved"})

    def action_close(self):
        self.write({"state": "closed"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    def action_open_matrix(self):
        """Open the 12-month matrix filtered on this plan."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("ISO annual plan matrix"),
            "res_model": "od19.iso.annual.plan.line",
            "view_mode": "list,form",
            "domain": [("plan_id", "=", self.id)],
            "context": {"default_plan_id": self.id},
        }


class IsoAnnualPlanLine(models.Model):
    """กิจกรรมหนึ่งรายการในแผนงาน ISO (a row of the yearly matrix)."""

    _name = "od19.iso.annual.plan.line"
    _description = "ISO Annual Plan Activity"
    _order = "sequence, id"

    plan_id = fields.Many2one(
        "od19.iso.annual.plan",
        string="Plan",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(string="Sequence", default=10)
    activity_type_id = fields.Many2one(
        "od19.iso.plan.activity.type",
        string="Activity Type",
        required=True,
    )
    name = fields.Char(string="Activity", required=True)
    responsible_id = fields.Many2one("res.users", string="Responsible")
    department_id = fields.Many2one("hr.department", string="Department")
    frequency = fields.Selection(
        FREQUENCY, string="Frequency", default="annual"
    )
    year = fields.Integer(
        string="Year", related="plan_id.year", store=True
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="plan_id.company_id",
        store=True,
    )
    schedule_ids = fields.One2many(
        "od19.iso.annual.plan.schedule", "line_id", string="Monthly Schedule"
    )
    note = fields.Text(string="Note")

    # 12 month columns of the yearly matrix (read-only overview).
    month_01 = fields.Selection(MONTH_STATUS, string="Jan", compute="_compute_month_status")
    month_02 = fields.Selection(MONTH_STATUS, string="Feb", compute="_compute_month_status")
    month_03 = fields.Selection(MONTH_STATUS, string="Mar", compute="_compute_month_status")
    month_04 = fields.Selection(MONTH_STATUS, string="Apr.", compute="_compute_month_status")
    month_05 = fields.Selection(MONTH_STATUS, string="May", compute="_compute_month_status")
    month_06 = fields.Selection(MONTH_STATUS, string="Jun", compute="_compute_month_status")
    month_07 = fields.Selection(MONTH_STATUS, string="Jul", compute="_compute_month_status")
    month_08 = fields.Selection(MONTH_STATUS, string="Aug.", compute="_compute_month_status")
    month_09 = fields.Selection(MONTH_STATUS, string="Sep", compute="_compute_month_status")
    month_10 = fields.Selection(MONTH_STATUS, string="Oct", compute="_compute_month_status")
    month_11 = fields.Selection(MONTH_STATUS, string="Nov", compute="_compute_month_status")
    month_12 = fields.Selection(MONTH_STATUS, string="Dec", compute="_compute_month_status")

    @api.onchange("activity_type_id")
    def _onchange_activity_type_id(self):
        for line in self:
            if not line.activity_type_id:
                continue
            if not line.name:
                line.name = line.activity_type_id.name
            if line.activity_type_id.default_frequency:
                line.frequency = line.activity_type_id.default_frequency

    @api.depends(
        "schedule_ids.status",
        "schedule_ids.month",
        "schedule_ids.planned_date",
    )
    def _compute_month_status(self):
        """Aggregate the monthly schedules into the 12 matrix columns."""
        priority = {"overdue": 3, "in_progress": 2, "planned": 1, "done": 0}
        today = fields.Date.today()
        for line in self:
            best = {}
            result = {}
            for sched in line.schedule_ids:
                status = sched._get_display_status(today)
                rank = priority.get(status, -1)
                if rank > best.get(sched.month, -2):
                    best[sched.month] = rank
                    result[sched.month] = status
            for month, _label in MONTH_SELECTION:
                setattr(line, "month_%s" % month, result.get(month, False))
