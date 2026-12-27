from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseRequest(models.Model):
    _inherit = ["purchase.request", "od19.validation.mixin"]

    od19_request_reason = fields.Text(
        string="Request Reason",
        tracking=True,
    )
    od19_priority = fields.Selection(
        [
            ("normal", "ปกติ / Normal"),
            ("urgent", "ด่วน / Urgent"),
            ("emergency", "ด่วนพิเศษ / Emergency"),
        ],
        string="Priority",
        default="normal",
        required=True,
        tracking=True,
    )
    department_id = fields.Many2one(
        comodel_name="hr.department",
        string="Requesting Department",
        compute="_compute_department_id",
        store=True,
        readonly=False,
        index=True,
        tracking=True,
    )
    od19_budget_year = fields.Char(
        string="Budget Year",
        default=lambda self: str(fields.Date.context_today(self).year + 543),
        tracking=True,
    )
    od19_issue_id = fields.Many2one(
        comodel_name="helpdesk.ticket",
        string="Source Issue",
        ondelete="set null",
        tracking=True,
    )
    od19_project_id = fields.Many2one(
        comodel_name="project.project",
        string="Project",
        index=True,
        tracking=True,
        help="Project this purchase request belongs to. Lines inherit this "
        "project unless overridden.",
    )
    od19_justification_required = fields.Boolean(
        string="Reason is required",
        compute="_compute_od19_justification_required",
    )
    od19_has_shortfall = fields.Boolean(
        string="Has Shortfall",
        compute="_compute_od19_shortfall",
        help="Set when at least one line was ordered for less than requested.",
    )
    od19_shortfall_value = fields.Monetary(
        string="Shortfall Value",
        currency_field="currency_id",
        compute="_compute_od19_shortfall",
    )
    od19_shortfall_pct = fields.Float(
        string="Shortfall (%)",
        compute="_compute_od19_shortfall",
    )
    od19_shortfall_reason = fields.Text(
        string="Shortfall Reason",
        tracking=True,
        help="Why the request is closed although some quantity was not ordered. "
        "Required when closing a request that has a shortfall.",
    )
    od19_closed_shortfall = fields.Boolean(
        string="Closed with Shortfall",
        tracking=True,
        copy=False,
    )
    # Widen the approver selection to include Sales Approvers in addition to
    # Purchase Request Managers (OCA restricts it to managers only).
    assigned_to = fields.Many2one(
        comodel_name="res.users",
        string="Approver",
        tracking=True,
        index=True,
        domain=lambda self: [("group_ids", "in", self._od19_approver_group_ids())],
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if not res.get("department_id"):
            employee = self.env["hr.employee"].sudo().search(
                [("user_id", "=", self.env.uid)], limit=1
            )
            if employee.department_id:
                res["department_id"] = employee.department_id.id
        return res

    @api.depends("od19_priority")
    def _compute_od19_justification_required(self):
        for rec in self:
            rec.od19_justification_required = rec.od19_priority in (
                "urgent",
                "emergency",
            )

    @api.depends("requested_by")
    def _compute_department_id(self):
        for rec in self:
            if rec.requested_by and rec.requested_by.employee_id:
                rec.department_id = rec.requested_by.employee_id.department_id
            else:
                rec.department_id = False

    @api.depends(
        "line_ids.od19_qty_shortfall",
        "line_ids.od19_shortfall_value",
        "estimated_cost",
    )
    def _compute_od19_shortfall(self):
        for rec in self:
            value = sum(rec.line_ids.mapped("od19_shortfall_value"))
            qty = sum(rec.line_ids.mapped("od19_qty_shortfall"))
            rec.od19_has_shortfall = qty > 0.0
            rec.od19_shortfall_value = value
            rec.od19_shortfall_pct = (
                value / rec.estimated_cost * 100.0 if rec.estimated_cost else 0.0
            )

    def _od19_shortfall_authorized(self):
        """Whether the current user may close a shortfall request on their own.

        A close is allowed without the manager group when the shortfall stays
        within the company tolerance, measured either in percentage of the
        request value or as an absolute amount. The two limits act as an OR:
        meeting either one is enough.
        """
        self.ensure_one()
        if self.env.user.has_group(
            "purchase_request.group_purchase_request_manager"
        ):
            return True
        company = self.company_id
        if (
            company.od19_pr_shortfall_tol_pct
            and self.od19_shortfall_pct <= company.od19_pr_shortfall_tol_pct
        ):
            return True
        return bool(
            company.od19_pr_shortfall_tol_amount
            and self.od19_shortfall_value <= company.od19_pr_shortfall_tol_amount
        )

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    @api.model
    def _od19_approver_group_ids(self):
        """Return ids of the groups whose members may be selected as approver."""
        refs = (
            "purchase_request.group_purchase_request_manager",
            "od19_purchase_request_extend.group_purchase_request_sales_approver",
        )
        groups = [self.env.ref(xmlid, raise_if_not_found=False) for xmlid in refs]
        return [group.id for group in groups if group]

    def _od19_gate_specs(self):
        return {
            "submit": (
                ["requested_by", "department_id", "od19_project_id"],
                {
                    "requested_by": _("Requester"),
                    "department_id": _("Requesting Department"),
                    "od19_project_id": _("Project"),
                },
                {
                    "requested_by": _("select the requester"),
                    "department_id": _("select the requesting department"),
                    "od19_project_id": _("select the project"),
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

    def button_to_approve(self):
        for rec in self:
            if (
                rec.od19_priority in ("urgent", "emergency")
                and not rec.od19_request_reason
            ):
                raise UserError(
                    _(
                        "Please specify the Request Reason for requests "
                        "marked Urgent or Emergency"
                    )
                )
            rec._od19_gate(
                "submit", _("submit this purchase request for approval")
            )
        result = super().button_to_approve()
        self._od19_notify_approver()
        return result

    def button_approved(self):
        result = super().button_approved()
        self._od19_notify_requester("approved")
        return result

    def button_rejected(self):
        result = super().button_rejected()
        self._od19_notify_requester("rejected")
        return result

    def button_done(self):
        """Close the request, keeping the "shortfall authority" explicit.

        A request may be closed while some quantity was never ordered, but the
        decision stays with a human: a reason is always required, and a
        shortfall beyond the company tolerance needs a Purchase Request
        Manager. Closing stays a deliberate action (never triggered by the
        ordered quantity alone).
        """
        for rec in self:
            if not rec.od19_has_shortfall:
                continue
            if not rec.od19_shortfall_reason:
                raise UserError(
                    _(
                        "Please set the Shortfall Reason before closing %(name)s: "
                        "it still has %(qty)s unit(s) not ordered.",
                        name=rec.name,
                        qty=sum(rec.line_ids.mapped("od19_qty_shortfall")),
                    )
                )
            if not rec._od19_shortfall_authorized():
                raise UserError(
                    _(
                        "The shortfall on %(name)s (%(pct).2f%% / %(value).2f) is "
                        "above the allowed tolerance. A Purchase Request Manager "
                        "must close it.",
                        name=rec.name,
                        pct=rec.od19_shortfall_pct,
                        value=rec.od19_shortfall_value,
                    )
                )
        result = super().button_done()
        self.filtered("od19_has_shortfall").write({"od19_closed_shortfall": True})
        return result

    def _od19_notify_approver(self):
        """Notify the assigned approver via multi-channel notification."""
        for rec in self:
            approver = rec.assigned_to
            if not approver or not approver.partner_id:
                continue
            message = _(
                "Purchase request pending approval: %s\n"
                "Requested by: %s\n"
                "Priority: %s\n"
                "Estimated: %s %s"
            ) % (
                rec.name,
                rec.requested_by.name,
                rec.od19_priority,
                rec.currency_id.symbol if rec.currency_id else "",
                rec.estimated_cost,
            )
            self.env["notification.service"].notify(
                partners=approver.partner_id,
                message=message,
                event="purchase_request_approval",
                subject=_(
                    "Purchase Request for Approval: %s"
                )
                % rec.name,
            )

    def _od19_notify_requester(self, decision):
        """Notify the requester about the approval decision."""
        for rec in self:
            requester = rec.requested_by
            if not requester or not requester.partner_id:
                continue
            if decision == "approved":
                subject = _("Approved: %s") % rec.name
                message = _(
                    "Your purchase request %s has been approved"
                ) % rec.name
            else:
                subject = _("Rejected: %s") % rec.name
                message = _("Your purchase request %s has been rejected") % rec.name
            self.env["notification.service"].notify(
                partners=requester.partner_id,
                message=message,
                event="purchase_request_decision",
                subject=subject,
            )
