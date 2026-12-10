from datetime import timedelta

from odoo import _, api, fields, models

from .internal_issue_common import (
    CONSENT_SELECTION,
    IMPACT_SELECTION,
    ISSUE_STREAM_SELECTION,
    PRIORITY_LABEL,
    URGENCY_SELECTION,
    VISIBILITY_SELECTION,
    score_to_priority,
)


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    # --- การจัดประเภท (ผู้แจ้งเลือก) ---
    issue_stream = fields.Selection(
        ISSUE_STREAM_SELECTION,
        string="Issue Type",
        default="unsure",
        required=True,
        tracking=True,
        index=True,
        help="Main category selected by the reporter; used to route the issue to the correct team",
    )

    # --- Fair priority: Impact x Urgency ---
    impact = fields.Selection(
        IMPACT_SELECTION,
        string="Impact",
        default="I1",
        required=True,
        tracking=True,
    )
    urgency = fields.Selection(
        URGENCY_SELECTION,
        string="Urgency",
        default="U1",
        required=True,
        tracking=True,
    )
    priority = fields.Selection(
        compute="_compute_priority",
        store=True,
        readonly=False,
        # ปิด default ที่สืบทอดมาจาก OCA ("1") เพื่อให้ compute ทำงานตอน create
        # (default ที่สืบทอดมาจะถูก protect กันไม่ให้ compute เขียนทับ ทำให้ค่าเป็น "1" เสมอ)
        default=None,
        tracking=True,
        help="Auto-calculated from Impact x Urgency (manager can adjust, with audit)",
    )
    emergency = fields.Boolean(
        string="Urgent",
        default=False,
        tracking=True,
        index=True,
        help="Notify all channels immediately, but inserting into the queue still requires queue jump approval",
    )

    # --- ความเป็นส่วนตัว ---
    visibility = fields.Selection(
        VISIBILITY_SELECTION,
        string="Visibility",
        default="public",
        required=True,
        tracking=True,
        index=True,
    )
    visibility_department_id = fields.Many2one(
        comodel_name="hr.department",
        string="Visible Departments",
        tracking=True,
        index=True,
    )
    reported_by_id = fields.Many2one(
        comodel_name="res.users",
        string="Reporter",
        default=lambda self: self.env.user,
        tracking=True,
        index=True,
    )

    # --- คิว ---
    queue_sequence = fields.Integer(
        string="Queue Sequence",
        default=10,
        copy=False,
        index=True,
        help="Used as the FIFO tie-breaker within the same priority (lower value = earlier)",
    )
    queue_position = fields.Integer(
        compute="_compute_queue_position",
        string="Queue Position",
    )
    queue_ahead_count = fields.Integer(
        compute="_compute_queue_position",
        string="Previous Job",
    )
    is_priority_inserted = fields.Boolean(
        string="Queue Inserted",
        default=False,
        copy=False,
        tracking=True,
    )
    insert_before_id = fields.Many2one(
        comodel_name="helpdesk.ticket",
        string="Insert Before Issue",
        copy=False,
    )

    # --- การยินยอม / หน้าต่างขอแซงคิว ---
    consent_state = fields.Selection(
        CONSENT_SELECTION,
        string="Consent Status",
        default="accepted",
        tracking=True,
        help="Default = automatically consent to enter the queue",
    )
    jump_window_deadline = fields.Datetime(
        string="Queue Jump Request Open Until",
        copy=False,
        help="After this time, the 'Queue Jump Request' button is disabled",
    )

    # --- Handoff -> Knowledge Base (Phase 2) ---
    kb_converted = fields.Boolean(string="Converted to KB", default=False, copy=False)
    kb_article_ref = fields.Char(string="KB Article Reference", copy=False)

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("impact", "urgency")
    def _compute_priority(self):
        for rec in self:
            rec.priority = score_to_priority(rec.impact, rec.urgency)

    @api.depends(
        "team_id",
        "priority",
        "queue_sequence",
        "stage_id",
        "stage_id.closed",
    )
    def _compute_queue_position(self):
        # คิดคิวต่อทีม: จัดกลุ่ม record ตามทีมแล้ว search ทีมละครั้ง (ลด N+1)
        by_team = {}
        for rec in self:
            rec.queue_position = 0
            rec.queue_ahead_count = 0
            if rec.team_id and rec.id:
                by_team.setdefault(rec.team_id.id, self.browse())
                by_team[rec.team_id.id] |= rec
        for team_id, records in by_team.items():
            tickets = self.search(
                [
                    ("team_id", "=", team_id),
                    ("stage_id.closed", "=", False),
                ],
                order="priority desc, queue_sequence asc, id asc",
            )
            ids = tickets.ids
            for rec in records:
                if rec.id in ids:
                    position = ids.index(rec.id) + 1
                    rec.queue_position = position
                    rec.queue_ahead_count = position - 1

    # ------------------------------------------------------------------
    # Create / helper
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._apply_routing(vals)
        records = super().create(vals_list)
        for rec in records:
            rec._set_jump_window()
            rec._notify_created()
        return records

    def _set_jump_window(self):
        self.ensure_one()
        if self.jump_window_deadline:
            return
        hours = float(
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("od19_internal_issue.jump_window_hours", 24)
        )
        self.jump_window_deadline = fields.Datetime.now() + timedelta(hours=hours)

    def action_request_jump(self):
        """เปิดคำขอแซงคิว (ถูกเรียกจากปุ่มบนฟอร์ม)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "helpdesk.queue.request",
            "view_mode": "form",
            "target": "current",
            "context": {"default_ticket_id": self.id},
        }

    def _apply_routing(self, vals):
        """เติม team_id/category_id/issue_stream อัตโนมัติจาก issue_stream + routing rules.

        ลำดับ:
        1) ผู้ส่งตั้ง team_id เอง -> เคารพ
        2) issue_stream -> ทีมที่ผูก stream นั้น
        3) 'unsure' -> ทีม Triage
        4) helpdesk.routing.rule (keyword) ที่ match -> ทีมของกฎชนะการ assign
           จาก stream/triage (เพราะเป็นเงื่อนไขเฉพาะเจาะจงกว่า) + เสริม category
        """
        if vals.get("team_id"):
            return vals

        Team = self.env["helpdesk.ticket.team"]
        stream = vals.get("issue_stream") or "unsure"

        team = Team.browse()
        if stream == "unsure":
            team = Team.search([("is_triage_team", "=", True)], limit=1)
        else:
            team = Team.search([("issue_stream", "=", stream)], limit=1)

        # keyword rules: กฎที่ match กำหนดทีมปลายทางได้ (ชนะค่า stream/triage)
        text = "%s %s" % (vals.get("name") or "", vals.get("description") or "")
        rule = self.env["helpdesk.routing.rule"]._match_text(text, stream)
        if rule:
            if rule.team_id:
                team = rule.team_id
            if not vals.get("category_id") and rule.category_id:
                vals["category_id"] = rule.category_id.id

        if team:
            vals["team_id"] = team.id
        return vals

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    def _get_notification_partners(self):
        self.ensure_one()
        partners = self.env["res.partner"]
        if self.user_id:
            partners |= self.user_id.partner_id
        if self.reported_by_id:
            partners |= self.reported_by_id.partner_id
        if self.partner_id:
            partners |= self.partner_id
        return partners

    def _get_escalation_partners(self):
        """หัวหน้าทีมเจ้าของเรื่อง + หัวหน้าทีม Triage (สำหรับเหตุฉุกเฉิน)."""
        self.ensure_one()
        partners = self.env["res.partner"]
        if self.team_id.user_id:
            partners |= self.team_id.user_id.partner_id
        triage = self.env["helpdesk.ticket.team"].search(
            [("is_triage_team", "=", True)], limit=1
        )
        if triage.user_id:
            partners |= triage.user_id.partner_id
        return partners

    def _notify_created(self):
        self.ensure_one()
        partners = self._get_notification_partners()
        if self.emergency:
            partners |= self._get_escalation_partners()
        if not partners:
            return
        subject = (
            _("Urgent ticket: %s") % self.name
            if self.emergency
            else _("New ticket created: %s") % self.name
        )
        self.env["notification.service"].notify(
            partners,
            _("Ticket %(number)s has been created") % {"number": self.number},
            event="issue_updated",
            subject=subject,
        )

    def _notify_assigned(self):
        self.ensure_one()
        partners = self._get_notification_partners()
        if not partners:
            return
        self.env["notification.service"].notify(
            partners,
            _("Ticket %(number)s has been assigned: %(title)s")
            % {"number": self.number, "title": self.name},
            event="issue_assigned",
            subject=_("New ticket assigned"),
        )

    def _notify_stage_changed(self):
        self.ensure_one()
        partners = self._get_notification_partners()
        if not partners:
            return
        self.env["notification.service"].notify(
            partners,
            _("Ticket %(number)s changed to stage %(stage)s")
            % {"number": self.number, "stage": self.stage_id.name or ""},
            event="issue_updated",
            subject=_("Ticket stage updated"),
        )

    def write(self, vals):
        old_assignees = {}
        if "user_id" in vals:
            old_assignees = {rec.id: rec.user_id.id for rec in self}
        res = super().write(vals)
        # แจ้งผู้รับผิดชอบเฉพาะเมื่อผู้รับผิดชอบเปลี่ยนจริง (กัน notify ซ้ำ)
        if "user_id" in vals and vals["user_id"]:
            for record in self:
                if old_assignees.get(record.id) != record.user_id.id:
                    record._notify_assigned()
        if "stage_id" in vals:
            for record in self:
                record._notify_stage_changed()
        # audit: ครอบทั้งการตั้ง priority ตรง ๆ และการ recompute จาก impact/urgency
        if "priority" in vals or "impact" in vals or "urgency" in vals:
            for record in self:
                record.message_post(
                    body=_("Priority changed to %s") % record._priority_label()
                )
        return res

    # ------------------------------------------------------------------
    # Display helper
    # ------------------------------------------------------------------
    def _priority_label(self):
        self.ensure_one()
        return PRIORITY_LABEL.get(self.priority, self.priority or "-")
