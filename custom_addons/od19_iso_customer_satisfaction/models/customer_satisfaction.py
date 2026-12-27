# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


SURVEY_STATUS = [
    ("draft", "ร่าง"),
    ("sent", "ส่งแล้ว"),
    ("completed", "ตอบกลับแล้ว"),
    ("cancelled", "ยกเลิก"),
]

CSAT_LEVEL = [
    ("1", "1 - ไม่พอใจมาก"),
    ("2", "2 - ไม่พอใจ"),
    ("3", "3 - ปานกลาง"),
    ("4", "4 - พอใจ"),
    ("5", "5 - พอใจมาก"),
]


class IsoCustomerSatisfactionSurvey(models.Model):
    """แบบสอบถามความพึงพอใจลูกค้า (Customer Satisfaction Survey)
    ISO 9001 clause 9.1.2"""

    _name = "od19.iso.customer.satisfaction"
    _description = "ISO Customer Satisfaction Survey"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date desc"

    name = fields.Char(
        string="Number", required=True, tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("od19.iso.csat") or "/",
    )
    partner_id = fields.Many2one(
        "res.partner", string="Customer", required=True, tracking=True,
    )
    contact_person = fields.Char(string="Contact", tracking=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.today, tracking=True)
    period = fields.Char(string="Duration", tracking=True, help="e.g. Q1/2569, 6-month cycle")
    method = fields.Selection(
        [
            ("questionnaire", "แบบสอบถาม"),
            ("interview", "สัมภาษณ์"),
            ("meeting", "ประชุม"),
            ("online", "ออนไลน์"),
            ("other", "อื่นๆ"),
        ],
        string="Method", required=True, default="questionnaire", tracking=True,
    )
    status = fields.Selection(
        SURVEY_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )
    overall_score = fields.Float(
        string="Total Score", compute="_compute_overall_score", store=True, tracking=True,
    )
    overall_csat = fields.Selection(
        CSAT_LEVEL, string="Overall Satisfaction Level", tracking=True,
    )
    would_recommend = fields.Selection(
        [("yes", "ใช่"), ("no", "ไม่"), ("maybe", "อาจจะ")],
        string="Recommend to Others", tracking=True,
    )
    item_ids = fields.One2many(
        "od19.iso.csat.item", "survey_id", string="Assessment Line",
    )
    positive_feedback = fields.Text(string="Positive Feedback", tracking=True)
    improvement = fields.Text(string="Improvement Suggestion", tracking=True)
    complaint = fields.Text(string="Complaint", tracking=True)
    action_taken = fields.Text(string="Action Taken", tracking=True)
    responsible_id = fields.Many2one("res.users", string="Responsible", tracking=True)
    close_date = fields.Date(string="Close Date", tracking=True)

    @api.depends("item_ids.score")
    def _compute_overall_score(self):
        for rec in self:
            items = rec.item_ids.filtered(lambda i: i.max_score > 0)
            if items:
                total_max = sum(items.mapped("max_score"))
                total_score = sum(items.mapped("score"))
                rec.overall_score = (total_score / total_max) * 5 if total_max else 0
            else:
                rec.overall_score = 0

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "complete": (
                ["item_ids"],
                {"item_ids": _("Assessment Items")},
                {"item_ids": _("add at least one assessment item")},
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

    def action_sent(self):
        self.write({"status": "sent"})

    def action_complete(self):
        for survey in self:
            survey._od19_gate("complete", _("mark this survey as completed"))
        self.write({"status": "completed"})

    def action_cancel(self):
        self.write({"status": "cancelled"})

    def action_reset_to_draft(self):
        self.write({"status": "draft"})

    def action_close(self):
        for survey in self:
            survey._od19_gate("complete", _("close this survey"))
        self.write({"status": "completed", "close_date": fields.Date.today()})


class IsoCsatItem(models.Model):
    """รายการประเมินในแบบสอบถาม"""

    _name = "od19.iso.csat.item"
    _description = "ISO Customer Satisfaction Item"
    _order = "sequence, id"

    sequence = fields.Integer(string="Sequence", default=10)
    survey_id = fields.Many2one(
        "od19.iso.customer.satisfaction", string="Questionnaire", required=True, ondelete="cascade",
    )
    name = fields.Char(string="Subject", required=True)
    category = fields.Selection(
        [
            ("quality", "คุณภาพสินค้า"),
            ("delivery", "การจัดส่ง"),
            ("price", "ราคา"),
            ("service", "บริการ"),
            ("communication", "การสื่อสาร"),
            ("support", "การสนับสนุน"),
            ("documentation", "เอกสาร"),
            ("other", "อื่นๆ"),
        ],
        string="Group", required=True, default="quality",
    )
    max_score = fields.Float(string="Max Score", default=5, required=True)
    score = fields.Float(string="Achieved Score", default=0)
    comment = fields.Text(string="Comment")

    @api.constrains("score", "max_score")
    def _check_score(self):
        for rec in self:
            if rec.score < 0 or rec.score > rec.max_score:
                raise ValidationError(_(
                    "Cannot save this satisfaction item because Achieved Score "
                    "%(score)s is outside the range 0-%(max)s. Go to Customer "
                    "Satisfaction \u203a Achieved Score, then enter a value "
                    "between 0 and the Max Score and try again.",
                    score=rec.score,
                    max=rec.max_score,
                ))


class IsoCsatPeriodReport(models.Model):
    """รายงานสรุปความพึงพอใจรายงวด"""

    _name = "od19.iso.csat.period.report"
    _description = "ISO Customer Satisfaction Period Report"
    _order = "period desc"

    name = fields.Char(string="Report Name", required=True)
    period = fields.Char(string="Period", required=True)
    date_from = fields.Date(string="From Date")
    date_to = fields.Date(string="To Date")
    survey_count = fields.Integer(string="Number of Questionnaires", compute="_compute_stats", store=True)
    avg_score = fields.Float(string="Average Score", compute="_compute_stats", store=True)
    summary = fields.Text(string="Summary")
    action_plan = fields.Text(string="Improvement Plan")
    state = fields.Selection(
        [("draft", "ร่าง"), ("done", "เสร็จสิ้น")], string="Status", default="draft",
    )

    survey_ids = fields.Many2many(
        "od19.iso.customer.satisfaction", string="Questionnaire",
        domain="[('date','>=',date_from),('date','<=',date_to)]",
    )

    @api.depends("survey_ids.overall_score")
    def _compute_stats(self):
        for rec in self:
            surveys = rec.survey_ids
            rec.survey_count = len(surveys)
            scores = surveys.mapped("overall_score")
            rec.avg_score = sum(scores) / len(scores) if scores else 0

    def action_done(self):
        self.write({"state": "done"})
