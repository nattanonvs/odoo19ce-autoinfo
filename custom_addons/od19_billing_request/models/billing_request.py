# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import UserError

# สถานะคำขอที่ยังถือสิทธิ์บนบรรทัดต้นทาง (ใช้กันการดึงซ้ำข้ามคำขอ)
_ACTIVE_REQUEST_STATES = ("draft", "submitted", "invoiced")


class Od19BillingRequest(models.Model):
    _name = "od19.billing.request"
    _description = "OD19 Billing Request"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "od19.document.pull.mixin",
        "od19.validation.mixin",
    ]
    _order = "date_request desc, id desc"

    name = fields.Char(
        string="Number", default="/", copy=False, readonly=True
    )
    direction = fields.Selection(
        [("ar", "Customer"), ("ap", "Vendor")],
        string="Direction",
        required=True,
        default="ar",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("invoiced", "Invoiced"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
        tracking=True,
    )
    date_request = fields.Date(
        string="Request Date",
        default=fields.Date.context_today,
        required=True,
    )
    note = fields.Text(string="Note")

    # --- ผู้แจ้ง ---
    requested_by_id = fields.Many2one(
        "res.users",
        string="Requested By",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
    )
    requested_employee_id = fields.Many2one(
        "hr.employee",
        string="Requested Employee",
        compute="_compute_requester_info",
        store=True,
        readonly=False,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        compute="_compute_requester_info",
        store=True,
        readonly=False,
        index=True,
    )

    # --- ต้นทาง/ปลายทาง ---
    # NOTE: ``fields.Reference`` must NOT be tracked. Odoo's mail tracking
    # cannot render a Reference value (it calls ``convert_to_read`` on the
    # target record), which raised ``NotImplementedError`` when a request was
    # created from a Purchase Order.  The origin is still shown in the form and
    # in the chatter through ``origin_model``/``partner_id`` instead.
    origin_ref = fields.Reference(
        selection="_selection_origin_ref",
        string="Origin",
    )
    origin_model = fields.Char(
        string="Origin Model",
        compute="_compute_origin_model",
        store=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        compute="_compute_origin_info",
        store=True,
        readonly=False,
        tracking=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )
    currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", string="Currency"
    )
    move_type = fields.Selection(
        [("out_invoice", "Customer Invoice"), ("in_invoice", "Vendor Bill")],
        string="Target Document Type",
        compute="_compute_move_type",
    )
    target_move_id = fields.Many2one(
        "account.move",
        string="Target Invoice/Bill",
        readonly=True,
        copy=False,
    )

    # --- นโยบาย AR ---
    ar_billing_mode = fields.Selection(
        [("direct", "Direct"), ("two_step", "Two Step")],
        string="AR Billing Mode",
        compute="_compute_ar_billing_mode",
        store=True,
        readonly=False,
    )

    # --- ต้นฉบับจริง (AP) ---
    original_received = fields.Boolean(
        string="Original Document Received", tracking=True
    )
    original_received_date = fields.Date(string="Original Received Date")
    original_received_by_id = fields.Many2one(
        "res.users", string="Original Received By"
    )

    reject_reason = fields.Text(string="Reject Reason")
    line_ids = fields.One2many(
        "od19.billing.request.line", "request_id", string="Lines"
    )
    evidence_ids = fields.One2many(
        "od19.billing.evidence", "billing_request_id", string="Evidence"
    )
    evidence_ok = fields.Boolean(
        string="Evidence Ready", compute="_compute_evidence_ok"
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.model
    def _selection_origin_ref(self):
        return [
            ("stock.picking", _("Transfer")),
            ("sale.order", _("Sale Order")),
            ("purchase.order", _("Purchase Order")),
        ]

    @api.model
    def _od19_employee_for_user(self, user):
        if not user:
            return self.env["hr.employee"]
        return user.sudo().employee_id

    @api.depends("requested_by_id")
    def _compute_requester_info(self):
        for request in self:
            employee = request._od19_employee_for_user(request.requested_by_id)
            request.requested_employee_id = employee
            # Keep an explicitly chosen department (it also drives the
            # document number); only derive it when still empty.
            if not request.department_id:
                request.department_id = employee.department_id if employee else False

    @api.depends("origin_ref")
    def _compute_origin_model(self):
        # Separate compute from ``partner_id`` (an editable computed field):
        # sharing one method would let Odoo protect this field against
        # recomputation whenever ``partner_id`` is provided in the values.
        for request in self:
            origin = request.origin_ref
            request.origin_model = origin._name if origin else False

    @api.depends("origin_ref")
    def _compute_origin_info(self):
        for request in self:
            origin = request.origin_ref
            if origin and not request.partner_id:
                request.partner_id = getattr(origin, "partner_id", False)

    @api.depends("direction")
    def _compute_move_type(self):
        for request in self:
            request.move_type = (
                "out_invoice" if request.direction == "ar" else "in_invoice"
            )

    @api.depends("direction", "partner_id", "origin_ref", "company_id")
    def _compute_ar_billing_mode(self):
        for request in self:
            mode = False
            origin = request.origin_ref
            if origin and origin._name == "sale.order":
                mode = origin.od19_ar_billing_mode
            if (not mode or mode == "default") and request.partner_id:
                mode = request.partner_id.od19_ar_billing_mode
            if not mode or mode == "default":
                mode = request.company_id.od19_ar_billing_mode_default or "direct"
            request.ar_billing_mode = mode

    @api.depends("evidence_ids.is_verified")
    def _compute_evidence_ok(self):
        for request in self:
            request.evidence_ok = bool(request.evidence_ids.filtered("is_verified"))

    # ------------------------------------------------------------------
    # Sequence
    # ------------------------------------------------------------------
    @api.model
    def _od19_department_code(self, department):
        """Department code used as the document-number segment (``GEN`` if none)."""
        if department and department.code:
            return department.code.strip().upper()
        return "GEN"

    @api.model
    def _od19_billing_request_department(self, vals):
        """Resolve the department that should number a new billing request."""
        if vals.get("department_id"):
            return self.env["hr.department"].browse(vals["department_id"]).exists()
        user = self.env.user
        if vals.get("requested_by_id"):
            user = (
                self.env["res.users"].browse(vals["requested_by_id"]).exists() or user
            )
        employee = self._od19_employee_for_user(user)
        return employee.department_id if employee else self.env["hr.department"]

    @api.model
    def _od19_get_billing_request_sequence(self, direction, department=None):
        """Return (creating on demand) the sequence for the given direction.

        The sequence is scoped to ``department`` so its prefix carries the
        department code (``BRI/<DEPT>/<AR|AP>/``) and every request stays
        traceable to the department that raised it. A sequence created here is
        linked back on the department for reuse; without a department the
        shared ``GEN`` sequence is used.
        """
        direction = direction or "ar"
        sequence_model = self.env["ir.sequence"].sudo()
        if department:
            linked = (
                department.od19_bri_ar_sequence_id
                if direction == "ar"
                else department.od19_bri_ap_sequence_id
            )
            if linked:
                return linked
        dept_code = self._od19_department_code(department)
        code = "od19.billing.request.%s.%s" % (dept_code.lower(), direction)
        prefix = "BRI/%s/%s/" % (dept_code, direction.upper())
        name = "Billing Request %s %s" % (dept_code, direction.upper())
        sequence = sequence_model.search([("code", "=", code)], limit=1)
        if sequence:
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
        if department:
            field_name = (
                "od19_bri_ar_sequence_id"
                if direction == "ar"
                else "od19_bri_ap_sequence_id"
            )
            if not department[field_name]:
                department.sudo().write({field_name: sequence.id})
        return sequence

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "/":
                vals["name"] = self._od19_build_request_name(vals)
        return super().create(vals_list)

    @api.model
    def _od19_build_request_name(self, vals):
        """Return the document number for a new request.

        A request opened from a transfer mirrors the transfer reference so both
        documents stay aligned; every other origin keeps the running sequence.
        """
        direction = vals.get("direction") or "ar"
        department = self._od19_billing_request_department(vals)
        reference = self._od19_origin_transfer_reference(vals.get("origin_ref"))
        if reference:
            name = self._od19_format_transfer_name(
                reference, direction.upper(), self._od19_department_code(department)
            )
            if name:
                return self._od19_unique_name(name)
        return self._od19_get_billing_request_sequence(
            direction, department
        ).next_by_id()

    @api.model
    def _od19_origin_transfer_reference(self, origin_ref):
        """Return the reference name when the origin is a transfer, else False."""
        if not origin_ref:
            return False
        model_name, _, res_id = str(origin_ref).partition(",")
        if model_name != "stock.picking" or not res_id.isdigit():
            return False
        picking = self.env["stock.picking"].sudo().browse(int(res_id)).exists()
        if not picking.name or picking.name == "/":
            return False
        return picking.name

    @api.model
    def _od19_format_transfer_name(self, reference, direction, dept_code):
        """Format a transfer reference as a billing-request number.

        ``WH/IA/OUT/00008`` -> ``BRI/IA/AP/00008``: the department code, the
        direction, then the transfer's own number.
        """
        parts = [part for part in reference.split("/") if part]
        if len(parts) < 2:
            return False
        return "BRI/%s/%s/%s" % (dept_code, direction, parts[-1])

    @api.model
    def _od19_unique_name(self, name):
        """Append -2, -3, ... so a re-opened transfer keeps a distinct number."""
        candidate = name
        suffix = 1
        while self.search_count([("name", "=", candidate)]):
            suffix += 1
            candidate = "%s-%s" % (name, suffix)
        return candidate

    # ------------------------------------------------------------------
    # Document pull contract (od19.document.pull.mixin)
    # ------------------------------------------------------------------
    def _od19_pull_editable_states(self):
        return ("draft",)

    def _od19_pull_source_specs(self):
        self.ensure_one()
        partner_domain = (
            [("partner_id", "=", self.partner_id.id)] if self.partner_id else []
        )
        if self.direction == "ap":
            return [
                {
                    "model": "purchase.order",
                    "label": _("Purchase Order"),
                    "domain": partner_domain + [("state", "in", ("purchase", "done"))],
                },
                {
                    "model": "stock.picking",
                    "label": _("Receipt"),
                    "domain": partner_domain
                    + [("picking_type_code", "=", "incoming"), ("state", "=", "done")],
                },
            ]
        return [
            {
                "model": "sale.order",
                "label": _("Sale Order"),
                "domain": partner_domain + [("state", "=", "sale")],
            },
            {
                "model": "stock.picking",
                "label": _("Delivery"),
                "domain": partner_domain
                + [("picking_type_code", "=", "outgoing"), ("state", "=", "done")],
            },
        ]

    def _od19_pull_taken_ids(self, source):
        """รหัสบรรทัดต้นทางที่ถูกอ้างแล้วโดยคำขอที่ยัง active อยู่.

        นับรวมบรรทัดของคำขอตัวเองด้วย จึงกันการดึงซ้ำทั้งภายในคำขอเดียวและ
        ข้ามคำขอ (cross-request dedup).
        """
        self.ensure_one()
        ids = self._od19_pull_origin_line_ids(source)
        if not ids:
            return set()
        lines = self.env["od19.billing.request.line"].search(
            [
                ("origin_line_model", "=", source._name),
                ("origin_line_id", "in", ids),
                ("request_id.state", "in", _ACTIVE_REQUEST_STATES),
            ]
        )
        return set(lines.mapped("origin_line_id"))

    def _od19_pull_candidate_lines(self, source):
        self.ensure_one()
        taken_ids = self._od19_pull_taken_ids(source)
        if source._name in ("sale.order", "purchase.order"):
            return source.order_line.filtered(
                lambda line: line.product_id
                and line.qty_to_invoice > 0
                and line.id not in taken_ids
            )
        if source._name == "stock.picking":
            return source.move_ids.filtered(
                lambda move: move.product_id
                and move.quantity > 0
                and move.id not in taken_ids
            )
        return self.env["od19.billing.request.line"].browse()

    def _od19_pull_line_info(self, source, line):
        self.ensure_one()
        if source._name in ("sale.order", "purchase.order"):
            return {
                "res_model": line._name,
                "res_id": line.id,
                "source_name": source.display_name,
                "product_id": line.product_id.id,
                "name": line.name,
                "qty_to_pull": line.qty_to_invoice,
                "price_unit": line.price_unit,
                "product_uom_id": line.product_uom_id.id,
            }
        sale_line = line.sale_line_id
        price = sale_line.price_unit if sale_line else (line.price_unit or 0.0)
        return {
            "res_model": line._name,
            "res_id": line.id,
            "source_name": source.display_name,
            "product_id": line.product_id.id,
            "name": line.description_picking or line.product_id.display_name,
            "qty_to_pull": line.quantity,
            "price_unit": price,
            "product_uom_id": line.product_uom.id,
        }

    def _od19_pull_apply(self, source, lines):
        self.ensure_one()
        count = 0
        if not self.origin_ref:
            self.origin_ref = source
        for src_line in lines:
            info = self._od19_pull_line_info(source, src_line)
            vals = {
                "request_id": self.id,
                "product_id": info["product_id"],
                "name": info["name"],
                "quantity": info["qty_to_pull"],
                "price_unit": info["price_unit"],
                "product_uom_id": info["product_uom_id"],
                "origin_line_model": source._name,
                "origin_line_id": src_line.id,
            }
            if source._name == "sale.order":
                vals["sale_line_id"] = src_line.id
            elif source._name == "purchase.order":
                vals["purchase_line_id"] = src_line.id
            else:  # stock.picking
                vals["stock_move_id"] = src_line.id
                if src_line.sale_line_id:
                    vals["sale_line_id"] = src_line.sale_line_id.id
                if src_line.purchase_line_id:
                    vals["purchase_line_id"] = src_line.purchase_line_id.id
            self.env["od19.billing.request.line"].create(vals)
            count += 1
        return count

    def _od19_pull_origin_line_ids(self, source):
        self.ensure_one()
        if source._name in ("sale.order", "purchase.order"):
            return source.order_line.ids
        return source.move_ids.ids

    def _od19_pull_bound_lines(self, source):
        self.ensure_one()
        ids = self._od19_pull_origin_line_ids(source)
        return self.line_ids.filtered(
            lambda line: line.origin_line_model == source._name
            and line.origin_line_id in ids
        )

    def _od19_pull_remove(self, source):
        self.ensure_one()
        lines = self._od19_pull_bound_lines(source)
        count = len(lines)
        lines.unlink()
        return count

    def _od19_pull_bound_sources(self):
        self.ensure_one()
        result = []
        line_models = {
            "sale.order": "sale.order.line",
            "purchase.order": "purchase.order.line",
            "stock.picking": "stock.move",
        }
        for model, line_model in line_models.items():
            model_lines = self.line_ids.filtered(
                lambda line: line.origin_line_model == model
            )
            if not model_lines:
                continue
            records = self.env[line_model].browse(
                model_lines.mapped("origin_line_id")
            )
            if model in ("sale.order", "purchase.order"):
                for order in records.mapped("order_id"):
                    result.append((order, len(self._od19_pull_bound_lines(order))))
            else:
                for picking in records.mapped("picking_id"):
                    result.append((picking, len(self._od19_pull_bound_lines(picking))))
        return result

    def _od19_pull_preview_lines(self, source):
        self.ensure_one()
        return [
            {
                "name": line.name,
                "product_id": line.product_id.id,
                "quantity": line.quantity,
            }
            for line in self._od19_pull_bound_lines(source)
        ]

    # ------------------------------------------------------------------
    # Flow
    # ------------------------------------------------------------------
    def _od19_state_label(self):
        """Human label of the current status, for actionable messages."""
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state)

    def action_submit(self):
        for request in self:
            if request.state != "draft":
                raise UserError(_(
                    "Cannot submit this request because it is %(state)s. "
                    "Only draft requests can be submitted."
                ) % {"state": request._od19_state_label()})
            request._od19_require(
                ["line_ids"],
                _("submit this request"),
                section_map={"line_ids": _("Billing Request")},
                fix_map={"line_ids": _("add at least one billing line")},
            )
            request._od19_check_evidence_before_submit()
            request.state = "submitted"
            request._od19_notify_accounting()
        return True

    def action_reject(self):
        for request in self:
            if request.state != "submitted":
                raise UserError(_(
                    "Cannot reject this request because it is %(state)s. "
                    "Only submitted requests can be rejected."
                ) % {"state": request._od19_state_label()})
            request.state = "rejected"
        return True

    def action_reset_draft(self):
        for request in self:
            if request.state not in ("rejected", "cancelled"):
                raise UserError(_(
                    "Cannot reset this request to draft because it is "
                    "%(state)s. Only rejected or cancelled requests can be "
                    "reset."
                ) % {"state": request._od19_state_label()})
            request.reject_reason = False
            request.state = "draft"
        return True

    def action_cancel(self):
        for request in self:
            if request.state == "invoiced":
                raise UserError(_(
                    "Cannot cancel this request because it is %(state)s. "
                    "Invoiced requests cannot be cancelled."
                ) % {"state": request._od19_state_label()})
            request.state = "cancelled"
        return True

    def _od19_check_evidence_before_submit(self):
        self.ensure_one()
        if self.direction == "ar" and self.company_id.od19_ar_require_evidence:
            if not self.evidence_ok:
                raise UserError(_(
                    "Cannot submit this request because no verified "
                    "supporting document is attached. Go to Evidence \u203a "
                    "Evidence, then verify at least one delivery note, "
                    "customer PO or service report and try again."
                ))
        return True

    def _od19_notify_accounting(self):
        self.ensure_one()
        group = self.env.ref(
            "od19_billing_request.group_od19_billing_accounting", raise_if_not_found=False
        )
        if not group:
            return
        for user in group.user_ids:
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=fields.Date.context_today(self),
                summary=_("Billing Request %s awaiting billing") % self.name,
                note=_(
                    "Billing Request %(name)s (%(direction)s) awaiting billing by the accounting team"
                )
                % {"name": self.name, "direction": self.direction.upper()},
                user_id=user.id,
            )

    # ------------------------------------------------------------------
    # Create target document
    # ------------------------------------------------------------------
    def action_create_invoice(self):
        self.ensure_one()
        # Row-level lock so two concurrent callers on the same request cannot
        # both create an invoice (rule: 1 request = 1 origin = 1 bill).
        self.env.cr.execute(
            "SELECT id FROM od19_billing_request WHERE id = %s FOR UPDATE",
            (self.id,),
        )
        self.invalidate_recordset(["state", "target_move_id"])
        if self.state != "submitted":
            raise UserError(_(
                "Cannot create the document because this request is "
                "%(state)s. Only submitted requests can be billed."
            ) % {"state": self._od19_state_label()})
        if self.target_move_id:
            raise UserError(_(
                "Cannot create the document because this request already has "
                "a target document (%(target)s). Open it instead of creating "
                "a new one."
            ) % {"target": self.target_move_id.display_name})
        self._od19_require(
            ["line_ids", "partner_id"],
            _("create the document"),
            section_map={
                "line_ids": _("Billing Request"),
                "partner_id": _("Billing Request"),
            },
            fix_map={
                "line_ids": _("add at least one billing line"),
                "partner_id": _("select the customer or vendor"),
            },
        )
        self._od19_check_before_create_document()
        move = self._od19_build_move()
        # Link target lines *before* flagging the request as invoiced so a
        # mismatch aborts the transaction instead of leaving a half-linked bill.
        self._od19_link_target_lines(move)
        self.write({"target_move_id": move.id, "state": "invoiced"})
        return move

    def _od19_check_before_create_document(self):
        self.ensure_one()
        if self.direction == "ap":
            if self.company_id.od19_ap_require_original and not self.original_received:
                raise UserError(_(
                    "Cannot create the bill because the original vendor "
                    "document has not been received. Go to AP Original \u203a "
                    "Original Document Received, then tick it and try again."
                ))
            if not self.evidence_ok:
                raise UserError(_(
                    "Cannot create the bill because no verified evidence is "
                    "attached. Go to Evidence \u203a Evidence, then verify the "
                    "vendor tax invoice or invoice and try again."
                ))
        return True

    def _od19_build_move(self):
        self.ensure_one()
        line_commands = []
        for line in self.line_ids.sorted("sequence"):
            vals = {
                "product_id": line.product_id.id,
                "name": line.name or line.product_id.display_name,
                "quantity": line.quantity,
                "price_unit": line.price_unit,
                "discount": line.discount,
            }
            if line.product_uom_id:
                vals["product_uom_id"] = line.product_uom_id.id
            if line.tax_ids:
                vals["tax_ids"] = [(6, 0, line.tax_ids.ids)]
            if line.sale_line_id:
                vals["sale_line_ids"] = [(6, 0, [line.sale_line_id.id])]
            if line.purchase_line_id:
                vals["purchase_line_id"] = line.purchase_line_id.id
            line_commands.append((0, 0, vals))
        move_vals = {
            "move_type": self.move_type,
            "partner_id": self.partner_id.id,
            "company_id": self.company_id.id,
            "currency_id": self.currency_id.id,
            "invoice_date": fields.Date.context_today(self),
            "invoice_origin": self.name,
            "ref": self.name,
            "invoice_line_ids": line_commands,
        }
        return self.env["account.move"].create(move_vals)

    def _od19_link_target_lines(self, move):
        self.ensure_one()
        move_lines = move.invoice_line_ids.sorted(lambda line: line.id)
        request_lines = self.line_ids.sorted("sequence")
        if len(move_lines) != len(request_lines):
            raise UserError(
                _(
                    "Created document has %(move)s line(s) but the request has "
                    "%(request)s line(s); aborting to keep traceability."
                )
                % {"move": len(move_lines), "request": len(request_lines)}
            )
        for request_line, move_line in zip(request_lines, move_lines):
            request_line.target_line_id = move_line
