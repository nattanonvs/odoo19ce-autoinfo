# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

# Sequence code used to draw the Thai document number shown on the
# payment voucher / payment receipt, keyed by the Odoo payment direction.
VOUCHER_SEQUENCE_BY_PAYMENT_TYPE = {
    "outbound": "account.voucher.vendor.payment",
    "inbound": "account.voucher.customer.payment",
}

# Inbound receipts draw from a series per document type (K8). When the user
# has not picked a type yet the legacy inbound series (RV) is used so the
# number is never left blank.
RECEIPT_SEQUENCE_BY_DOC_TYPE = {
    "receipt": "account.voucher.receipt",
    "tax_invoice": "account.voucher.tax.invoice",
}

# Move types that a payment can settle and that carry untaxed / VAT totals.
SOURCE_BILL_MOVE_TYPES = ("in_invoice", "in_refund", "out_invoice", "out_refund")

# Prepare -> Approve -> Pay. The number is drawn once at the "prepare" step so
# the voucher printed in draft already carries the final document number.
PREPARE_STATE_SELECTION = [
    ("draft", "Draft"),
    ("prepared", "Prepared"),
    ("approved", "Approved"),
]


class AccountPayment(models.Model):
    _inherit = "account.payment"

    od19_voucher_no = fields.Char(
        string="Voucher No.",
        copy=False,
        readonly=True,
        help="Payment voucher (PV) or payment receipt (RV) number drawn from "
        "ir.sequence.",
    )
    od19_prepare_state = fields.Selection(
        selection=PREPARE_STATE_SELECTION,
        string="Prepare Step",
        default="draft",
        copy=False,
        readonly=True,
        tracking=True,
        help="Prepare step: Draft -> Prepared -> Approved.",
    )
    od19_prepared_by = fields.Many2one(
        comodel_name="res.users",
        string="Prepared by",
        copy=False,
        readonly=True,
        tracking=True,
    )
    od19_prepared_date = fields.Datetime(
        string="Prepared on",
        copy=False,
        readonly=True,
        tracking=True,
    )
    od19_approved_by = fields.Many2one(
        comodel_name="res.users",
        string="Approved by",
        copy=False,
        readonly=True,
        tracking=True,
    )
    od19_approved_date = fields.Datetime(
        string="Approved on",
        copy=False,
        readonly=True,
        tracking=True,
    )
    od19_pending_reconcile_line_ids = fields.Many2many(
        comodel_name="account.move.line",
        relation="od19_payment_pending_reconcile_rel",
        column1="payment_id",
        column2="line_id",
        string="Source lines to settle",
        copy=False,
        readonly=True,
        help="Invoice / bill lines staged when the payment was created in "
        "Prepare mode; they are reconciled automatically on Post.",
    )
    od19_approval_override = fields.Boolean(
        string="Approval Override",
        copy=False,
        readonly=True,
        tracking=True,
        help="Set when an approver overrides the approval step (urgent case) "
        "so the payment can be posted without approval.",
    )
    od19_override_reason = fields.Text(
        string="Override reason",
        copy=False,
        tracking=True,
        help="Mandatory reason that must be entered before using "
        "\"Override\" as an audit trail.",
    )
    od19_override_by = fields.Many2one(
        comodel_name="res.users",
        string="Overridden by",
        copy=False,
        readonly=True,
        tracking=True,
    )

    # ------------------------------------------------------------------
    # Retrospective look-up helpers (register, back-link and reports).
    # Below is derived, never stored, so no ledger data is duplicated on
    # the payment — except ``od19_job_no``, which is kept in a column so
    # the register can search and group payments by Job No.
    # ------------------------------------------------------------------
    od19_source_move_ids = fields.Many2many(
        comodel_name="account.move",
        relation="od19_payment_source_move_rel",
        column1="payment_id",
        column2="move_id",
        string="Source documents",
        compute="_compute_od19_source_move_ids",
        store=True,
        readonly=False,
        precompute=True,
        help="Documents this payment settles — freely selectable per K7/R9 "
        "(the document type is only an initial filter, never rigid). "
        "Defaults to the lines staged at prepare time and the already "
        "reconciled ones; the user may add or remove the partner's documents.",
    )
    od19_payee_display = fields.Char(
        string="Paid to",
        compute="_compute_od19_payee_display",
    )
    od19_direction_label = fields.Char(
        string="Direction",
        compute="_compute_od19_direction_label",
    )
    od19_bill_untaxed_amount = fields.Monetary(
        string="Untaxed",
        currency_field="currency_id",
        compute="_compute_od19_bill_amounts",
    )
    od19_bill_tax_amount = fields.Monetary(
        string="VAT",
        currency_field="currency_id",
        compute="_compute_od19_bill_amounts",
    )
    od19_bill_total_amount = fields.Monetary(
        string="Source total",
        currency_field="currency_id",
        compute="_compute_od19_bill_amounts",
    )
    od19_due_date = fields.Date(
        string="Due date",
        compute="_compute_od19_source_info",
    )
    od19_source_reference = fields.Char(
        string="Source reference",
        compute="_compute_od19_source_info",
    )
    od19_payment_term_id = fields.Many2one(
        comodel_name="account.payment.term",
        string="Payment Term",
        domain="[('od19_term_type', 'in', "
        "['payable', 'both'] if payment_type == 'outbound' "
        "else ['receivable', 'both'])]",
        help="Payment term applied to this voucher. Its due date is derived "
        "from the term's due formula.",
    )
    od19_payment_term_name = fields.Char(
        string="Payment terms",
        compute="_compute_od19_source_info",
    )
    od19_salesperson_id = fields.Many2one(
        comodel_name="res.users",
        string="Salesperson",
        compute="_compute_od19_source_info",
    )
    od19_job_no = fields.Char(
        string="Job No.",
        compute="_compute_od19_job_no",
        store=True,
        help="Job number pulled from the source document via the project analytic account - stored so payment lines can be searched and grouped by job number (empty if the database has no project module)",
    )
    # Cheque details are surfaced through guarded fields so the report does
    # not need a hard dependency on the cheque module.
    od19_cheque_number = fields.Char(
        string="Cheque No.",
        compute="_compute_od19_cheque_info",
    )
    od19_cheque_bank = fields.Char(
        string="Bank",
        compute="_compute_od19_cheque_info",
    )
    od19_cheque_bank_branch = fields.Char(
        string="Branch",
        compute="_compute_od19_cheque_info",
    )
    od19_cheque_date = fields.Date(
        string="Cheque date",
        compute="_compute_od19_cheque_info",
    )

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends(
        "od19_pending_reconcile_line_ids",
        "invoice_ids",
        "reconciled_invoice_ids",
        "reconciled_bill_ids",
    )
    def _compute_od19_source_move_ids(self):
        # The field is a ready-to-edit *default*, not a derivation: it seeds
        # itself from the documents staged at "prepare" time and the ones
        # already reconciled, but never overwrites a selection the clerk made
        # on the "Invoices" tab (K7/R9). This keeps the amounts
        # and the settlement in step with whatever the user actually picked.
        for payment in self:
            if payment.od19_source_move_ids:
                continue
            payment.od19_source_move_ids = (
                payment.od19_pending_reconcile_line_ids.move_id
                | payment.invoice_ids
                | payment.reconciled_invoice_ids
                | payment.reconciled_bill_ids
            )

    @api.depends("od19_payee_id", "partner_id")
    def _compute_od19_payee_display(self):
        for payment in self:
            payee = payment.od19_payee_id or payment.partner_id
            payment.od19_payee_display = payee.display_name or ""

    @api.depends("payment_type")
    def _compute_od19_direction_label(self):
        for payment in self:
            if payment.payment_type == "outbound":
                payment.od19_direction_label = _("Paid to")
            else:
                payment.od19_direction_label = _("Received from")

    @api.depends("od19_source_move_ids")
    def _compute_od19_bill_amounts(self):
        for payment in self:
            bills = payment.od19_source_move_ids.filtered(
                lambda move: move.move_type in SOURCE_BILL_MOVE_TYPES
            )
            payment.od19_bill_untaxed_amount = sum(
                bills.mapped("amount_untaxed")
            )
            payment.od19_bill_tax_amount = sum(bills.mapped("amount_tax"))
            payment.od19_bill_total_amount = sum(bills.mapped("amount_total"))

    @api.depends("od19_source_move_ids", "od19_payment_term_id")
    def _compute_od19_source_info(self):
        for payment in self:
            moves = payment.od19_source_move_ids
            due_dates = [due for due in moves.mapped("invoice_date_due") if due]
            first_move = moves[:1]
            payment.od19_source_reference = first_move.invoice_origin or ""
            term = payment.od19_payment_term_id
            payment.od19_payment_term_name = (
                term.name or first_move.invoice_payment_term_id.name or ""
            )
            payment.od19_due_date = (
                payment._od19_compute_due_date_from_term()
                or (min(due_dates) if due_dates else False)
            )
            payment.od19_salesperson_id = first_move.invoice_user_id or False

    def _od19_compute_due_date_from_term(self):
        """Due date of the last installment of the voucher's payment term.

        Falls back to ``False`` when no term is set, so the caller can keep the
        source document's own due date instead.
        """
        self.ensure_one()
        term = self.od19_payment_term_id
        if not term or not term.line_ids:
            return False
        invoice_dates = [d for d in self.od19_source_move_ids.mapped("invoice_date") if d]
        date_ref = min(invoice_dates) if invoice_dates else fields.Date.context_today(self)
        return term.line_ids[-1]._get_due_date(date_ref)

    @api.depends("od19_source_move_ids")
    def _compute_od19_job_no(self):
        for payment in self:
            payment.od19_job_no = payment._od19_find_job_no()

    def _od19_find_job_no(self):
        """Best-effort Job No. from the analytic account of the source bill.

        ``project.project`` is optional here: the report module must keep
        working on a database where the project modules are not installed.
        """
        self.ensure_one()
        if "project.project" not in self.env:
            return ""
        for line in self.od19_source_move_ids.line_ids:
            analytic_ids = [
                int(key)
                for key in (line.analytic_distribution or {})
                if str(key).isdigit()
            ]
            if not analytic_ids:
                continue
            project = self.env["project.project"].search(
                [("account_id", "in", analytic_ids)], limit=1
            )
            if project.job_no:
                return project.job_no
        return ""

    def _od19_get_source_bills(self):
        """Source invoices/bills only, for the voucher report line table."""
        self.ensure_one()
        return self.od19_source_move_ids.filtered(
            lambda move: move.move_type in SOURCE_BILL_MOVE_TYPES
        )

    def _od19_prepare_state_label(self):
        self.ensure_one()
        return dict(PREPARE_STATE_SELECTION).get(
            self.od19_prepare_state, self.od19_prepare_state or ""
        )

    def _od19_state_label(self):
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state or "")

    def _compute_od19_cheque_info(self):
        """Cheque details, read through ``getattr`` to stay module-agnostic."""
        for payment in self:
            cheque = getattr(payment, "cheque_paid_id", False) or getattr(
                payment, "cheque_id", False
            )
            payment.od19_cheque_number = cheque.name or ""
            payment.od19_cheque_bank = cheque.bank_id.name or ""
            payment.od19_cheque_bank_branch = cheque.bank_branch or ""
            payment.od19_cheque_date = cheque.cheque_date or False

    def _od19_voucher_sequence_code(self):
        self.ensure_one()
        if self.payment_type == "inbound":
            return RECEIPT_SEQUENCE_BY_DOC_TYPE.get(
                self.od19_receipt_doc_type,
                VOUCHER_SEQUENCE_BY_PAYMENT_TYPE["inbound"],
            )
        return VOUCHER_SEQUENCE_BY_PAYMENT_TYPE.get(self.payment_type)

    def _od19_assign_voucher_number(self):
        """Assign the Thai document number once, based on the payment direction."""
        for payment in self:
            if payment.od19_voucher_no:
                continue
            sequence_code = payment._od19_voucher_sequence_code()
            if not sequence_code:
                continue
            number = self.env["ir.sequence"].next_by_code(sequence_code)
            if number:
                payment.od19_voucher_no = number
        return True

    def action_open_add_bill(self):
        """Open the tick-to-select dialog to append extra source documents.

        The "Invoices" tab already lists the partner's documents; this dialog
        gives the clerk a wider list (any partner's open documents) so extra
        bills can be ticked and appended in one go.
        """
        self.ensure_one()
        wizard = self.env["od19.payment.add.bill.wizard"].create(
            {
                "res_model": self._name,
                "res_id": self.id,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Add bills"),
            "res_model": wizard._name,
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_od19_prepare(self):
        """Prepare step: draw the voucher number and record who prepared it.

        The journal entry is still not posted, so nothing hits the ledger yet,
        but the printed voucher already carries its final number.
        """
        for payment in self:
            if payment.state != "draft":
                raise UserError(
                    _(
                        "Cannot prepare this payment because it is in the "
                        "'%(state)s' state. Go to the payment, it must be in "
                        "the 'Draft' state, then click \"Prepare\" again.",
                        state=payment._od19_state_label(),
                    )
                )
            payment._od19_assign_voucher_number()
            payment.write(
                {
                    "od19_prepare_state": "prepared",
                    "od19_prepared_by": self.env.user.id,
                    "od19_prepared_date": fields.Datetime.now(),
                }
            )
        return True

    def _od19_is_payment_approver(self):
        """Whether the current user may approve / override a payment."""
        return self.env.user.has_group(
            "od19_accounting_payment_voucher_reports.group_od19_payment_approver"
        ) or self.env.user.has_group("base.group_system")

    def _od19_can_bypass_sod(self):
        """Administrators may bypass the segregation-of-duties rule."""
        return self.env.user.has_group(
            "od19_accounting_payment_voucher_reports.group_od19_payment_admin"
        ) or self.env.user.has_group("base.group_system")

    def _od19_sod_blocks_approval(self):
        """True when SoD is enforced and the same user prepared and approves."""
        self.ensure_one()
        if not self.company_id.od19_enforce_prepare_sod:
            return False
        if not self.od19_prepared_by or self.od19_prepared_by != self.env.user:
            return False
        return not self._od19_can_bypass_sod()

    def action_od19_approve(self):
        """Approve step: record who approved the payment before it is paid."""
        for payment in self:
            if payment.od19_prepare_state != "prepared":
                raise UserError(
                    _(
                        "Cannot approve this payment because it has not been "
                        "prepared yet (current step: '%(state)s'). Go to the "
                        "payment, click \"Prepare\" first, then click "
                        "\"Approve\" again.",
                        state=payment._od19_prepare_state_label(),
                    )
                )
            if payment._od19_sod_blocks_approval():
                raise UserError(
                    _(
                        "Segregation of Duties: the preparer cannot approve a "
                        "payment they created themselves.\n\n"
                        "Go to the payment and ask another approver to click "
                        "\"Approve\", or have an administrator use \"Override\" "
                        "with a reason, then try again."
                    )
                )
            payment.write(
                {
                    "od19_prepare_state": "approved",
                    "od19_approved_by": self.env.user.id,
                    "od19_approved_date": fields.Datetime.now(),
                }
            )
        return True

    def action_od19_override(self):
        """Emergency bypass of the approval step, with a mandatory reason.

        Only payment approvers (or administrators) may use it. The reason and
        the acting user are persisted so the override is fully auditable.
        """
        if not self._od19_is_payment_approver():
            raise UserError(
                _(
                    "Cannot override the approval because you are not one of "
                    "the payment approvers or administrators. Go to "
                    "Settings \u203a Users, ask an administrator to grant the "
                    "\"Payment Approver\" group, then try \"Override\" again."
                )
            )
        for payment in self:
            reason = (payment.od19_override_reason or "").strip()
            if not reason:
                raise UserError(
                    _(
                        "Cannot override the approval because the override "
                        "reason is empty. Go to the payment, fill in the "
                        "\"Override reason\" field, then click \"Override\" "
                        "again."
                    )
                )
            payment.write(
                {
                    "od19_approval_override": True,
                    "od19_override_by": self.env.user.id,
                }
            )
            payment.message_post(
                body=_(
                    "Payment approval override by %(user)s — "
                    "reason: %(reason)s",
                    user=self.env.user.display_name,
                    reason=reason,
                )
            )
        return True

    def _od19_reconcile_staged_lines(self):
        """Settle the source invoice/bill lines once the payment is posted.

        Two sources feed the settlement:

        * ``od19_pending_reconcile_line_ids`` — lines staged by the "Prepare
          payment" option of the Register Payment wizard. That flow keeps the
          payment in draft, so the standard wizard reconciliation cannot run at
          creation time and is replayed here instead.
        * ``od19_source_move_ids`` — the documents the clerk picked on the
          "Invoices" tab (K7/R9/T9). Their open receivable /
          payable lines are settled too, so a manually chosen set really gets
          paid off, not just displayed.
        """
        helper = self.env["account.move"]._od19_reconcile_move_lines
        for payment in self:
            if not payment.move_id:
                continue
            target_lines = payment.od19_pending_reconcile_line_ids
            if payment.od19_source_move_ids:
                target_lines |= payment.od19_source_move_ids.line_ids
            if not target_lines:
                continue
            domain = [
                ("parent_state", "=", "posted"),
                ("account_type", "in", payment._get_valid_payment_account_types()),
                ("reconciled", "=", False),
            ]
            payment_lines = payment.move_id.line_ids.filtered_domain(domain)
            staged_lines = target_lines.filtered_domain(domain)
            for account in payment_lines.account_id:
                helper(
                    (payment_lines + staged_lines).filtered_domain(
                        [("account_id", "=", account.id), ("reconciled", "=", False)]
                    )
                )
            if staged_lines:
                staged_lines.move_id.matched_payment_ids = [
                    Command.link(payment.id)
                ]
        return True

    def _od19_requires_prepare_approval(self):
        """Return whether this payment must pass the Prepare -> Approve gate.

        Only vendor (outbound / supplier) disbursements are gated. Flows that
        create and post a payment in a single shot (HR expense reimbursement,
        automated / cross-module payments) are exempted here in one allow-list
        so the rule stays auditable instead of being scattered across callers.
        """
        self.ensure_one()
        if self.payment_type != "outbound" or self.partner_type != "supplier":
            return False
        if self.env.context.get("od19_skip_prepare_gate"):
            return False
        if "od19_is_expense_payment" in self._fields and self.od19_is_expense_payment:
            return False
        return True

    def _od19_check_prepare_approval(self):
        """Block posting when the Prepare -> Approve gate is enforced and unmet."""
        for payment in self:
            if not payment.company_id.od19_enforce_prepare_approval:
                continue
            if not payment._od19_requires_prepare_approval():
                continue
            if payment.od19_prepare_state == "approved":
                continue
            if payment.od19_approval_override:
                continue
            raise UserError(
                _(
                    "Cannot post this payment because it has not been "
                    "approved yet.\n\n"
                    "Payment %(name)s (partner: %(partner)s) is in the "
                    "'%(state)s' step.\n\n"
                    "Go to the payment, click \"Prepare\" then \"Approve\", "
                    "then post again \u2014 or use \"Override\" with a reason "
                    "(urgent case).",
                    name=payment.name or payment.display_name,
                    partner=payment.partner_id.display_name or "-",
                    state=payment._od19_prepare_state_label(),
                )
            )

    def action_post(self):
        self._od19_check_prepare_approval()
        res = super().action_post()
        self._od19_assign_voucher_number()
        self._od19_reconcile_staged_lines()
        return res
