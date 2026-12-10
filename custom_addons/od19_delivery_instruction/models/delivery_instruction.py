# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# Header fields that may only be changed while the instruction is a draft.
_LOCKED_AFTER_DRAFT = {"sale_order_id", "requested_delivery_date", "line_ids"}


class Od19DeliveryInstruction(models.Model):
    _name = "od19.delivery.instruction"
    _description = "OD19 Delivery Instruction"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "instruction_date desc, id desc"

    # ------------------------------------------------------------------
    # Document
    # ------------------------------------------------------------------
    name = fields.Char(
        string="Number", default="/", copy=False, readonly=True, index=True
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("received", "Received"),
            ("in_progress", "In Progress"),
            ("partially_completed", "Partially Completed"),
            ("completed", "Completed"),
            ("on_hold", "On Hold"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
        tracking=True,
    )
    instruction_date = fields.Date(
        string="Instruction Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )
    requested_delivery_date = fields.Date(
        string="Requested Delivery Date", tracking=True
    )
    priority = fields.Selection(
        [("low", "Low"), ("normal", "Normal"), ("high", "High")],
        string="Priority",
        default="normal",
        tracking=True,
    )

    # ------------------------------------------------------------------
    # Origin (Sales Order)
    # ------------------------------------------------------------------
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sales Order",
        required=True,
        ondelete="restrict",
        tracking=True,
        index=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Customer",
        related="sale_order_id.partner_id",
        store=True,
    )
    partner_shipping_id = fields.Many2one(
        "res.partner",
        string="Delivery Address",
        compute="_compute_partner_shipping_id",
        store=True,
        readonly=False,
    )
    company_id = fields.Many2one(
        "res.company", related="sale_order_id.company_id", store=True
    )
    currency_id = fields.Many2one(
        "res.currency", related="sale_order_id.currency_id", store=True
    )
    project_id = fields.Many2one(
        "project.project",
        string="Project",
        related="sale_order_id.od19_project_id",
        store=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        compute="_compute_department_id",
        store=True,
        readonly=False,
        tracking=True,
        index=True,
        help="Owning department, taken from the sales order project (falling "
        "back to the salesperson's department). Drives the department-based "
        "document number (DI/<DEPT>/<YY>/#####).",
    )

    # ------------------------------------------------------------------
    # Responsibility
    # ------------------------------------------------------------------
    salesperson_id = fields.Many2one(
        "res.users",
        string="Salesperson",
        related="sale_order_id.user_id",
        store=True,
    )
    assigned_admin_id = fields.Many2one(
        "res.users", string="Assigned Admin", tracking=True
    )
    received_by_id = fields.Many2one(
        "res.users", string="Received By", readonly=True, copy=False, tracking=True
    )
    received_at = fields.Datetime(
        string="Received At", readonly=True, copy=False
    )

    # ------------------------------------------------------------------
    # Delivery / billing instructions
    # ------------------------------------------------------------------
    delivery_contact = fields.Char(string="Delivery Contact")
    delivery_note = fields.Text(string="Delivery Note")
    billing_note = fields.Text(string="Billing Note")
    remark = fields.Text(string="Remark")

    # ------------------------------------------------------------------
    # Lines / traceability
    # ------------------------------------------------------------------
    line_ids = fields.One2many(
        "od19.delivery.instruction.line",
        "instruction_id",
        string="Lines",
        copy=True,
    )
    previous_instruction_id = fields.Many2one(
        "od19.delivery.instruction",
        string="Previous Instruction",
        readonly=True,
        copy=False,
    )
    next_instruction_ids = fields.One2many(
        "od19.delivery.instruction",
        "previous_instruction_id",
        string="Next Instructions",
        readonly=True,
    )

    picking_ids = fields.Many2many(
        "stock.picking",
        string="Transfers",
        compute="_compute_picking_ids",
    )
    billing_request_ids = fields.Many2many(
        "od19.billing.request",
        "od19_di_billing_rel",
        "instruction_id",
        "request_id",
        string="Billing Requests",
        copy=False,
    )

    cancel_reason = fields.Text(string="Cancellation Reason", readonly=True, copy=False)
    hold_reason = fields.Text(string="Hold Reason", readonly=True, copy=False)

    line_count = fields.Integer(compute="_compute_line_count")
    has_supply_issue = fields.Boolean(compute="_compute_line_count")
    picking_count = fields.Integer(compute="_compute_picking_ids")
    billing_request_count = fields.Integer(compute="_compute_billing_request_count")

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("sale_order_id")
    def _compute_partner_shipping_id(self):
        for rec in self:
            rec.partner_shipping_id = rec.sale_order_id.partner_shipping_id

    @api.depends("sale_order_id")
    def _compute_department_id(self):
        for rec in self:
            rec.department_id = rec._od19_sale_order_department(rec.sale_order_id)

    @api.depends("line_ids.move_id.picking_id")
    def _compute_picking_ids(self):
        for rec in self:
            rec.picking_ids = rec.line_ids.move_id.picking_id
            rec.picking_count = len(rec.picking_ids)

    @api.depends("billing_request_ids")
    def _compute_billing_request_count(self):
        for rec in self:
            rec.billing_request_count = len(rec.billing_request_ids)

    @api.depends("line_ids", "line_ids.od19_supply_short")
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.line_ids)
            rec.has_supply_issue = any(rec.line_ids.mapped("od19_supply_short"))

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "/":
                department = self._od19_department_from_vals(vals)
                sequence = self._od19_get_instruction_sequence(department)
                vals["name"] = (sequence.next_by_id() if sequence else False) or "/"
        return super().create(vals_list)

    def write(self, vals):
        blocked = _LOCKED_AFTER_DRAFT & set(vals)
        if blocked:
            for rec in self:
                if rec.state != "draft":
                    raise UserError(
                        _("Cannot change %(fields)s on Delivery Instruction "
                          "%(name)s because it is no longer in draft. Cancel or "
                          "revise it instead.")
                        % {
                            "fields": ", ".join(sorted(blocked)),
                            "name": rec.name,
                        }
                    )
        return super().write(vals)

    @api.constrains("sale_order_id")
    def _check_sale_order_confirmed(self):
        for rec in self:
            if rec.sale_order_id and rec.sale_order_id.state not in ("sale", "done"):
                raise ValidationError(
                    _("A Delivery Instruction can only be created from a "
                      "confirmed sales order (Quotation must be confirmed "
                      "first).")
                )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @api.model
    def _od19_sale_order_department(self, sale_order):
        """Owning department of a sales order (project first, then salesperson)."""
        department = self.env["hr.department"]
        if not sale_order:
            return department
        project = sale_order.od19_project_id
        if project and project.od19_department_id:
            return project.od19_department_id
        employee = sale_order.user_id.employee_id
        return employee.department_id if employee else department

    @api.model
    def _od19_department_from_vals(self, vals):
        """Resolve the department that should number a new instruction."""
        if vals.get("department_id"):
            return self.env["hr.department"].browse(vals["department_id"]).exists()
        sale_order = self.env["sale.order"]
        if vals.get("sale_order_id"):
            sale_order = self.env["sale.order"].browse(vals["sale_order_id"]).exists()
        return self._od19_sale_order_department(sale_order)

    @api.model
    def _od19_get_instruction_sequence(self, department):
        """Return the sequence that numbers a Delivery Instruction.

        Preference order: the department's configured sequence, then a
        department-code sequence (``DI/<CODE>/%(y)s/``), then the shared
        general sequence (``DI/GEN/%(y)s/``). A department-code sequence is
        created and linked on first use.
        """
        if department and department.od19_di_sequence_id:
            return department.od19_di_sequence_id
        sequence_model = self.env["ir.sequence"].sudo()
        code = "od19.delivery.instruction"
        prefix = "DI/GEN/%(y)s/"
        name = "Delivery Instruction (General)"
        if department and department.code:
            dept_code = department.code.strip().upper()
            code = "od19.delivery.instruction.%s" % dept_code
            prefix = "DI/%s/%%(y)s/" % dept_code
            name = "Delivery Instruction %s" % dept_code
        sequence = sequence_model.search([("code", "=", code)], limit=1)
        if sequence:
            # The general sequence ships in a ``noupdate`` data file, so an
            # already-installed database keeps the old prefix unless we realign
            # it here.
            if sequence.prefix != prefix:
                sequence.write({"prefix": prefix, "name": name})
        else:
            sequence = sequence_model.create(
                {
                    "name": name,
                    "code": code,
                    "prefix": prefix,
                    "padding": 5,
                    "company_id": False,
                }
            )
        if department and not department.od19_di_sequence_id:
            department.sudo().write({"od19_di_sequence_id": sequence.id})
        return sequence

    def _od19_active_lines(self):
        self.ensure_one()
        return self.line_ids.filtered(lambda l: l.qty_instructed > 0)

    def _od19_check_submit(self):
        self.ensure_one()
        required = ["requested_delivery_date"]
        if self.company_id.od19_di_require_assign_admin:
            required.append("assigned_admin_id")
        self._od19_require(
            required,
            _("submit this delivery instruction"),
            section_map={
                "requested_delivery_date": _("Delivery Instruction \u203a Schedule"),
                "assigned_admin_id": _("Delivery Instruction \u203a Responsibility"),
            },
            fix_map={
                "requested_delivery_date": _("set the requested delivery date"),
                "assigned_admin_id": _("assign an admin to fulfill the instruction"),
            },
        )

        active = self._od19_active_lines()
        if not active:
            raise UserError(
                _("Cannot submit this delivery instruction because it has no "
                  "line with an instructed quantity. Add at least one line "
                  "with a quantity greater than zero and try again.")
            )

        over = self.line_ids.filtered(lambda l: l.qty_remaining < -1e-9)
        if over:
            details = "\n".join(
                _("\u2022 %(product)s: remaining %(remaining)s but instructed "
                  "%(instructed)s")
                % {
                    "product": l.product_id.display_name or "?",
                    "remaining": l.ordered_qty - l.qty_prev_instructed,
                    "instructed": l.qty_instructed,
                }
                for l in over
            )
            raise UserError(
                _("Cannot submit this delivery instruction because the "
                  "instructed quantity exceeds the remaining quantity on "
                  "these lines:\n%s") % details
            )

        if self.company_id.od19_di_block_over_stock:
            short = active.filtered(
                lambda l: l.qty_instructed
                > l.od19_supply_on_hand_qty + l.od19_supply_incoming_qty + 1e-9
            )
            if short:
                details = "\n".join(
                    _("\u2022 %(product)s: available %(available)s but "
                      "instructed %(instructed)s")
                    % {
                        "product": l.product_id.display_name or "?",
                        "available": l.od19_supply_on_hand_qty
                        + l.od19_supply_incoming_qty,
                        "instructed": l.qty_instructed,
                    }
                    for l in short
                )
                raise UserError(
                    _("Cannot submit this delivery instruction because the "
                      "instructed quantity exceeds the available supply on "
                      "these lines:\n%s") % details
                )

    def _od19_schedule_admin_activity(self):
        self.ensure_one()
        if not self.assigned_admin_id:
            return
        activity_type = self.env.ref(
            "mail.mail_activity_data_todo", raise_if_not_found=False
        )
        self.activity_schedule(
            activity_type_id=activity_type.id if activity_type else False,
            user_id=self.assigned_admin_id.id,
            summary=_("New Delivery Instruction %(name)s") % {"name": self.name},
            note=self.delivery_note or "",
        )

    def _od19_find_pending_move(self, sale_line):
        """Return a not-yet-done outgoing move for ``sale_line`` (if any)."""
        return self.env["stock.move"].search(
            [
                ("sale_line_id", "=", sale_line.id),
                ("picking_code", "=", "outgoing"),
                ("state", "not in", ("done", "cancel")),
            ],
            limit=1,
        )

    def _od19_link_moves(self):
        """Link each instruction line to the transfer that will execute it."""
        self.ensure_one()
        for line in self.line_ids:
            if not line.sale_line_id:
                continue
            move = self._od19_find_pending_move(line.sale_line_id)
            if move:
                line.move_id = move.id
                if not move.picking_id.od19_instruction_id:
                    move.picking_id.od19_instruction_id = self.id

    def _od19_apply_instruction_qty(self):
        """Direct the linked transfers to deliver the instructed quantities.

        Only *pending* moves (not done, not yet picked) are adjusted; the
        remainder is then produced as a backorder by the native picking flow.
        """
        self.ensure_one()
        for line in self.line_ids:
            move = line.move_id
            if not move or move.state in ("done", "cancel"):
                continue
            if getattr(move, "picked", False):
                continue
            move.product_uom_qty = line.qty_instructed
            if move.picking_id and not move.picking_id.od19_instruction_id:
                move.picking_id.od19_instruction_id = self.id

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def action_submit(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_("Only a draft instruction can be submitted."))
            rec._od19_check_submit()
        self.write({"state": "submitted"})
        for rec in self:
            rec._od19_schedule_admin_activity()
        return True

    def action_receive(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError(
                    _("Only a submitted instruction can be received.")
                )
        self.write(
            {
                "state": "received",
                "received_by_id": self.env.user.id,
                "received_at": fields.Datetime.now(),
            }
        )
        return True

    def action_start(self):
        for rec in self:
            if rec.state not in ("submitted", "received"):
                raise UserError(
                    _("Only a submitted or received instruction can be started.")
                )
            rec._od19_link_moves()
            rec._od19_apply_instruction_qty()
        self.write({"state": "in_progress"})
        return True

    def action_apply_to_transfers(self):
        """Explicitly (re)apply the instructed quantities to the transfers."""
        for rec in self:
            rec._od19_link_moves()
            rec._od19_apply_instruction_qty()
        return True

    def action_complete(self):
        for rec in self:
            if rec.state in ("completed", "cancelled"):
                raise UserError(
                    _("This instruction is already %s.") % rec.state
                )
        self.write({"state": "completed"})
        return True

    def action_hold(self):
        self.ensure_one()
        return self._od19_reason_action("hold")

    def action_cancel(self):
        self.ensure_one()
        return self._od19_reason_action("cancel")

    def _od19_reason_action(self, action_type):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Hold") if action_type == "hold" else _("Cancel"),
            "res_model": "od19.delivery.instruction.reason",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_instruction_id": self.id,
                "default_action_type": action_type,
            },
        }

    def _od19_do_hold(self, reason):
        self.ensure_one()
        if not reason:
            raise UserError(_("A reason is required to hold an instruction."))
        self.write({"state": "on_hold", "hold_reason": reason})
        return True

    def _od19_do_cancel(self, reason):
        self.ensure_one()
        if not reason:
            raise UserError(_("A reason is required to cancel an instruction."))
        self.write({"state": "cancelled", "cancel_reason": reason})
        return True

    def action_resume(self):
        for rec in self:
            if rec.state != "on_hold":
                raise UserError(_("Only a held instruction can be resumed."))
        self.write({"state": "received"})
        return True

    def action_reset_draft(self):
        for rec in self:
            if rec.state not in ("cancelled", "on_hold"):
                raise UserError(
                    _("Only a cancelled or held instruction can be reset to "
                      "draft.")
                )
            if rec.picking_ids.filtered(lambda p: p.state == "done"):
                raise UserError(
                    _("Cannot reset to draft because a transfer has already "
                      "been completed.")
                )
        self.write(
            {"state": "draft", "cancel_reason": False, "hold_reason": False}
        )
        return True

    def action_revise(self):
        """Create a new draft instruction linked to this one (revision)."""
        self.ensure_one()
        new = self.copy(
            {
                "previous_instruction_id": self.id,
                "state": "draft",
                "received_by_id": False,
                "received_at": False,
                "cancel_reason": False,
                "hold_reason": False,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Delivery Instruction"),
            "res_model": "od19.delivery.instruction",
            "res_id": new.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_od19_create_billing_request(self):
        """Open the (existing) billing request form, pre-filled with context."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Billing Request"),
            "res_model": "od19.billing.request",
            "view_mode": "form",
            "target": "current",
            "context": {
                "default_direction": "ar",
                "default_partner_id": self.partner_id.id,
                "default_note": self.billing_note or "",
            },
        }

    def action_od19_view_transfers(self):
        """Open the transfers that execute this instruction."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Transfers"),
            "res_model": "stock.picking",
            "view_mode": "list,form",
            "domain": [("id", "in", self.picking_ids.ids)],
            "context": {"default_od19_instruction_id": self.id},
        }

    def action_od19_view_billing_requests(self):
        """Open the billing requests linked to this instruction."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Billing Requests"),
            "res_model": "od19.billing.request",
            "view_mode": "list,form",
            "domain": [("id", "in", self.billing_request_ids.ids)],
            "context": {"default_note": self.billing_note or ""},
        }
