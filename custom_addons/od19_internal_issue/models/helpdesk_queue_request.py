from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .internal_issue_common import QUEUE_REQUEST_STATE


class HelpdeskQueueRequest(models.Model):
    _name = "helpdesk.queue.request"
    _description = "Internal Issue Queue Jump Request"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "create_date desc"

    name = fields.Char(string="Request Number", readonly=True, default="ใหม่")
    ticket_id = fields.Many2one(
        comodel_name="helpdesk.ticket",
        string="Issue",
        required=True,
        ondelete="cascade",
    )
    requested_by = fields.Many2one(
        comodel_name="res.users",
        string="Requester",
        default=lambda self: self.env.user,
        required=True,
    )
    reason = fields.Text(string="Queue Jump Request Reason", required=True)
    state = fields.Selection(
        QUEUE_REQUEST_STATE, string="Status", default="draft", tracking=True
    )
    approver_reporter_head_id = fields.Many2one(
        comodel_name="res.users",
        string="Reporter Department Head",
        compute="_compute_approvers",
        store=True,
        readonly=False,
        help="Default from the department head of the requester's home department; if none, use the queue-owning team leader",
    )
    approver_team_head_id = fields.Many2one(
        comodel_name="res.users",
        string="Queue Owner Team Lead",
        compute="_compute_approvers",
        store=True,
        readonly=False,
        help="Default from the Team Leader of the queue-owning team",
    )
    reporter_head_approved = fields.Boolean(string="Department Head Approval")
    team_head_approved = fields.Boolean(string="Team Leader Approval")
    insert_before_id = fields.Many2one(
        comodel_name="helpdesk.ticket",
        string="Insert Before Issue",
        help="The approver selects the insert position in the queue",
    )
    deadline = fields.Datetime(string="Expires On")
    decision_note = fields.Text(string="Decision Record")

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends(
        "ticket_id",
        "ticket_id.team_id",
        "ticket_id.reported_by_id",
        "requested_by",
    )
    def _compute_approvers(self):
        for rec in self:
            team_head = rec.ticket_id.team_id.user_id
            reporter = rec.ticket_id.reported_by_id or rec.requested_by
            department = reporter.od19_department_id
            reporter_head = department.manager_id.user_id if department else False
            rec.approver_team_head_id = team_head
            # Edge case: ผู้แจ้งไม่มีแผนก/หัวหน้าแผนก -> ใช้หัวหน้าทีมเจ้าของคิวชั้นแรก
            rec.approver_reporter_head_id = reporter_head or team_head

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Document checks enforced before a queue-jump request is submitted.

        A request whose approvers cannot be resolved would sit forever in a
        "waiting" state, so both approval layers are required up front. The
        messages answer What / Where / What-to-do.
        """
        section = _("Queue Jump Request")
        fields_required = [
            "ticket_id",
            "requested_by",
            "reason",
            "approver_reporter_head_id",
            "approver_team_head_id",
        ]
        section_map = {field_name: section for field_name in fields_required}
        fix_map = {
            "ticket_id": _("select the issue to jump"),
            "requested_by": _("select the requester"),
            "reason": _("describe why the issue must jump the queue"),
            "approver_reporter_head_id": _(
                "select the reporter's department-head approver"
            ),
            "approver_team_head_id": _("select the queue owner team-lead approver"),
        }
        return {"submit": (fields_required, section_map, fix_map)}

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _check_approval_right(self, *approvers):
        """ยืนยันว่าผู้ใช้ปัจจุบันเป็นผู้อนุมัติที่กำหนด หรือเป็นผู้จัดการ Helpdesk.

        superuser (``env.su``) ผ่านเสมอ เพื่อไม่ให้กระทบสคริปต์ระบบ/การทดสอบ
        """
        self.ensure_one()
        if self.env.su:
            return
        if any(approver and self.env.user == approver for approver in approvers):
            return
        if self.env.user.has_group("helpdesk_mgmt.group_helpdesk_manager"):
            return
        raise AccessError(
            _(
                "Only the designated approvers (or a Helpdesk Manager) "
                "can approve/reject a queue-jump request"
            )
        )

    def action_submit(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(
                    _(
                        "Cannot submit this queue-jump request because it is in "
                        "'%(state)s' status. Only draft requests can be submitted."
                    )
                    % {"state": rec.state}
                )
            rec._od19_gate("submit", _("submit this queue-jump request"))
            if not rec.deadline:
                hours = float(
                    self.env["ir.config_parameter"]
                    .sudo()
                    .get_param("od19_internal_issue.jump_window_hours", 24)
                )
                rec.deadline = fields.Datetime.now() + timedelta(hours=hours)
            rec.state = "waiting_reporter_head"
            rec.ticket_id.consent_state = "jump_requested"
            rec._notify_approvers()

    def action_approve_reporter_head(self):
        for rec in self:
            if rec.state != "waiting_reporter_head":
                raise UserError(
                    _(
                        "Cannot approve this queue-jump request at the "
                        "department-head step because it is in '%(state)s' status. "
                        "Only requests waiting for department-head approval can be "
                        "approved here."
                    )
                    % {"state": rec.state}
                )
            rec._check_approval_right(rec.approver_reporter_head_id)
            rec.reporter_head_approved = True
            rec.state = "waiting_team_head"
            rec._notify_approvers()

    def action_approve_team_head(self):
        for rec in self:
            if rec.state != "waiting_team_head":
                raise UserError(
                    _(
                        "Cannot approve this queue-jump request at the team-lead "
                        "step because it is in '%(state)s' status. Only requests "
                        "waiting for team-lead approval can be approved here."
                    )
                    % {"state": rec.state}
                )
            rec._check_approval_right(rec.approver_team_head_id)
            rec.team_head_approved = True
            rec.state = "approved"
            rec._apply_insertion()
            rec._notify_outcome()

    def action_reject(self):
        for rec in self:
            if rec.state not in (
                "draft",
                "waiting_reporter_head",
                "waiting_team_head",
            ):
                raise UserError(
                    _(
                        "Cannot reject this queue-jump request because it is in "
                        "'%(state)s' status. Only draft requests or requests still "
                        "awaiting approval can be rejected."
                    )
                    % {"state": rec.state}
                )
            if not self.env.su and self.env.user != rec.requested_by:
                rec._check_approval_right(
                    rec.approver_reporter_head_id,
                    rec.approver_team_head_id,
                )
            rec.state = "rejected"
            rec.ticket_id.consent_state = "accepted"
            rec._notify_outcome()

    @api.constrains("insert_before_id")
    def _check_insert_before(self):
        for rec in self:
            if not rec.insert_before_id or not rec.ticket_id:
                continue
            if rec.insert_before_id == rec.ticket_id:
                raise ValidationError(_("A ticket cannot be inserted before itself"))
            if (
                rec.ticket_id.team_id
                and rec.insert_before_id.team_id
                and rec.ticket_id.team_id != rec.insert_before_id.team_id
            ):
                raise ValidationError(
                    _("The insertion position must be in the same team queue as the ticket being jumped")
                )

    def _apply_insertion(self):
        self.ensure_one()
        ticket = self.ticket_id
        if not ticket:
            return
        if self.insert_before_id:
            # clamp ไม่ให้ค่าติดลบสะสมเมื่อแทรกซ้ำหลายครั้ง
            ticket.queue_sequence = max(self.insert_before_id.queue_sequence - 1, 0)
        else:
            ticket.queue_sequence = 0
        ticket.is_priority_inserted = True
        ticket.insert_before_id = self.insert_before_id
        ticket.message_post(
            body=_("Queue-jump request %(name)s is fully approved — inserted before '%(before)s'")
            % {
                "name": self.name,
                "before": self.insert_before_id.name or "หัวคิว",
            }
        )

    # ------------------------------------------------------------------
    # Cron
    # ------------------------------------------------------------------
    @api.model
    def _cron_expire_stale_requests(self):
        now = fields.Datetime.now()
        stale = self.search(
            [
                ("state", "in", ("waiting_reporter_head", "waiting_team_head")),
                ("deadline", "!=", False),
                ("deadline", "<", now),
            ]
        )
        for rec in stale:
            rec.state = "expired"
            if rec.ticket_id:
                rec.ticket_id.consent_state = "accepted"
            rec._notify_outcome()

    # ------------------------------------------------------------------
    # Notifications
    # ------------------------------------------------------------------
    def _notify_approvers(self):
        self.ensure_one()
        partners = self.env["res.partner"]
        for user in (self.approver_reporter_head_id, self.approver_team_head_id):
            if user:
                partners |= user.partner_id
        if partners:
            self.env["notification.service"].notify(
                partners,
                _("Queue-jump request for ticket %(number)s is awaiting approval")
                % {"number": self.ticket_id.number or ""},
                event="issue_updated",
                subject=_("Queue-jump request awaiting approval"),
            )

    def _notify_outcome(self):
        self.ensure_one()
        if not self.requested_by:
            return
        self.env["notification.service"].notify(
            self.requested_by.partner_id,
            _("Queue-jump request for ticket %(number)s: %(state)s")
            % {
                "number": self.ticket_id.number or "",
                "state": dict(QUEUE_REQUEST_STATE).get(self.state, self.state),
            },
            event="issue_updated",
            subject=_("Queue-jump result"),
        )
