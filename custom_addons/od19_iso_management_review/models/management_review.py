# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


MR_STATUS = [
    ("draft", "ร่าง"),
    ("planned", "วางแผนแล้ว"),
    ("in_progress", "กำลังประชุม"),
    ("reviewed", "ทบทวนแล้ว"),
    ("closed", "ปิด"),
    ("cancel", "ยกเลิก"),
]

INPUT_TOPIC = [
    ("policy", "ความเหมาะสมของนโยบาย"),
    ("objectives", "เป้าหมายและตัวชี้วัด"),
    ("audit", "ผลการตรวจสอบภายในและภายนอก"),
    ("nc", "ไม่สอดคล้องและการดำเนินการแก้ไข"),
    ("customer", "ความพึงพอใจและข้อร้องเรียนลูกค้า"),
    ("process", "ประสิทธิภาพกระบวนการ"),
    ("risk", "ความเสี่ยงและโอกาส"),
    ("resource", "ทรัพยากรและความเพียงพอ"),
    ("external", "ปัญหาภายนอก (กฎหมาย, เทคโนโลยี, ตลาด)"),
    ("improvement", "โอกาสการปรับปรุง"),
    ("other", "อื่นๆ"),
]

DECISION_TYPE = [
    ("improvement", "การปรับปรุง"),
    ("resource", "ทรัพยากร"),
    ("policy", "นโยบาย"),
    ("objective", "เป้าหมาย"),
    ("process", "กระบวนการ"),
    ("other", "อื่นๆ"),
]


class IsoManagementReview(models.Model):
    """การทบทวนระบบจัดการโดยผู้บริหาร (Management Review)
    ISO 9001 clause 9.3, ISO 14001 clause 9.3"""

    _name = "od19.iso.management.review"
    _description = "ISO Management Review"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date desc"

    name = fields.Char(
        string="Number", required=True, tracking=True,
        default=lambda self: self.env["ir.sequence"].next_by_code("od19.iso.mr") or "/",
    )
    title = fields.Char(string="Review Topic", required=True, tracking=True)
    state = fields.Selection(
        MR_STATUS, string="Status", default="draft", required=True, tracking=True, copy=False,
    )
    standard_ids = fields.Many2many("od19.iso.standard", string="ISO Standard", tracking=True)
    date = fields.Date(string="Review Date", required=True, tracking=True)
    location = fields.Char(string="Location", tracking=True)
    chairman_id = fields.Many2one(
        "res.users", string="Meeting Chair", required=True, tracking=True,
    )
    attendee_ids = fields.Many2many(
        "res.users", string="Meeting Attendee", tracking=True,
    )

    # Inputs to review (ISO 9001 9.3.2)
    input_ids = fields.One2many(
        "od19.iso.mr.input", "review_id", string="Review Input",
    )
    audit_ids = fields.Many2many(
        "od19.iso.audit", string="Related Audit", tracking=True,
    )
    nc_ids = fields.Many2many(
        "od19.iso.nonconformity", string="Related Nonconformity", tracking=True,
    )

    # Review output (ISO 9001 9.3.3)
    output_summary = fields.Text(string="Review Result Summary", tracking=True)
    decision_ids = fields.One2many(
        "od19.iso.mr.decision", "review_id", string="Decision and Action",
    )
    minutes = fields.Text(string="Meeting Minutes", tracking=True)
    follow_up_date = fields.Date(string="Follow-up Date", tracking=True)
    close_date = fields.Date(string="Close Date", tracking=True)
    attachment_ids = fields.Many2many("ir.attachment", string="Attachment")

    def _od19_gate_specs(self):
        """Required data per workflow stage with Where / How-to-fix.

        Server-side gate spec for the Management Review workflow (OD19
        Validation & Feedback Standard §8, Tier-2). Each entry answers *What
        is wrong?* (the missing field), *Where?* (the form section) and *What
        should the user do?* (the fix), so a blocked stage change is
        actionable instead of a generic error.
        """
        return {
            "planned": (
                ["attendee_ids"],
                {"attendee_ids": _("Meeting")},
                {"attendee_ids": _("invite at least one attendee")},
            ),
            "in_progress": (
                ["input_ids"],
                {"input_ids": _("Inputs")},
                {"input_ids": _("add at least one item to review (ISO 9001 §9.3.2)")},
            ),
            "reviewed": (
                ["output_summary", "decision_ids"],
                {
                    "output_summary": _("Review Outputs"),
                    "decision_ids": _("Review Outputs"),
                },
                {
                    "output_summary": _("write the review summary"),
                    "decision_ids": _("record at least one decision (ISO 9001 §9.3.3)"),
                },
            ),
            "closed": (
                ["minutes"],
                {"minutes": _("Minutes")},
                {"minutes": _("attach the meeting minutes")},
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
        for review in self:
            review._od19_gate("planned", _("plan this management review"))
        self.write({"state": "planned"})

    def action_start(self):
        for review in self:
            review._od19_gate("in_progress", _("start this management review"))
        self.write({"state": "in_progress"})

    def action_reviewed(self):
        for review in self:
            review._od19_gate("reviewed", _("mark this management review as reviewed"))
        self.write({"state": "reviewed"})

    def action_close(self):
        for review in self:
            review._od19_gate("closed", _("close this management review"))
        self.write({"state": "closed", "close_date": fields.Date.today()})

    def action_cancel(self):
        self.write({"state": "cancel"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})


class IsoMrInput(models.Model):
    """ข้อมูลนำเข้าสู่การทบทวน (Inputs to Management Review)"""

    _name = "od19.iso.mr.input"
    _description = "ISO Management Review Input"
    _order = "review_id, sequence, id"

    sequence = fields.Integer(string="Sequence", default=10)
    review_id = fields.Many2one(
        "od19.iso.management.review", string="Review", required=True, ondelete="cascade",
    )
    topic = fields.Selection(INPUT_TOPIC, string="Subject", required=True)
    topic_other = fields.Char(string="Other Topics")
    summary = fields.Text(string="Summary", required=True)
    responsible_id = fields.Many2one("res.users", string="Presenter")
    conclusion = fields.Text(string="Suggestion")

    def name_get(self):
        result = []
        for rec in self:
            topic_label = dict(INPUT_TOPIC).get(rec.topic, rec.topic)
            name = f"{topic_label}"
            if rec.topic == "other" and rec.topic_other:
                name = rec.topic_other
            result.append((rec.id, name))
        return result


class IsoMrDecision(models.Model):
    """การตัดสินใจและการดำเนินการจากการทบทวน (Outputs of Management Review)"""

    _name = "od19.iso.mr.decision"
    _description = "ISO Management Review Decision"
    _order = "review_id, sequence, id"

    sequence = fields.Integer(string="Sequence", default=10)
    review_id = fields.Many2one(
        "od19.iso.management.review", string="Review", required=True, ondelete="cascade",
    )
    decision_type = fields.Selection(DECISION_TYPE, string="Decision Type", required=True)
    decision = fields.Text(string="Decision", required=True)
    action = fields.Text(string="Required Action")
    responsible_id = fields.Many2one("res.users", string="Responsible")
    due_date = fields.Date(string="Due Date")
    status = fields.Selection(
        [("open", "เปิด"), ("in_progress", "กำลังดำเนินการ"), ("done", "เสร็จสิ้น"), ("closed", "ปิด")],
        string="Status", default="open",
    )
    close_date = fields.Date(string="Close Date")
    note = fields.Text(string="Note")

    def action_in_progress(self):
        self.write({"status": "in_progress"})

    def action_done(self):
        self.write({"status": "done"})

    def action_close(self):
        self.write({"status": "closed", "close_date": fields.Date.today()})
