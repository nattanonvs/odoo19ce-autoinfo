# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class Od19HrAdvance(models.Model):
    """ใบเบิกเงินทดรองจ่ายพนักงาน (Employee cash advance).

    Unlike ``hr.expense`` (a reimbursement of money the employee already
    spent) an advance is money the company gives *before* spending. The
    amount therefore sits on a dedicated employee receivable account until
    it is cleared, and any unused balance has to be returned.
    """

    _name = "od19.hr.advance"
    _description = "Employee Advance"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "tier.validation",
        "od19.validation.mixin",
    ]
    _order = "date desc, id desc"

    # OCA tier validation: submitting an advance always goes through the two
    # tiers defined in data/tier_definition_data.xml (supervisor then
    # accounting) before it can be approved and paid.
    _state_field = "state"
    _state_from = ["draft", "waiting_approval"]
    _state_to = ["approved"]
    _cancel_state = "cancel"
    _tier_validation_manual_config = False

    name = fields.Char(
        string="Number",
        default="/",
        readonly=True,
        copy=False,
        index=True,
    )
    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        tracking=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Employee Contact",
        compute="_compute_partner_id",
        store=True,
        readonly=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        related="employee_id.department_id",
        store=True,
        readonly=True,
    )
    date = fields.Date(
        string="Request Date",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    amount = fields.Monetary(
        string="Amount",
        currency_field="currency_id",
        required=True,
        tracking=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    purpose = fields.Char(string="Purpose", tracking=True)
    advance_account_id = fields.Many2one(
        "account.account",
        string="Employee Advance Account",
        tracking=True,
        help="Employee receivable/advance account used to track the outstanding balance until fully cleared (set by Accounting before payment - optional when creating the document)",
    )
    journal_id = fields.Many2one(
        "account.journal",
        string="Payment Journal",
        domain="[('type', 'in', ('bank', 'cash'))]",
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("waiting_approval", "Waiting Approval"),
            ("approved", "Approved"),
            ("paid", "Paid"),
            ("cleared", "Cleared"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        copy=False,
    )

    payment_id = fields.Many2one(
        "account.payment", string="Payment", readonly=True, copy=False
    )
    payment_date = fields.Date(
        string="Payment Date", readonly=True, copy=False, tracking=True
    )
    clear_move_id = fields.Many2one(
        "account.move", string="Clearing Entry", readonly=True, copy=False
    )
    clear_date = fields.Date(
        string="Clearing Date", readonly=True, copy=False, tracking=True
    )
    cleared_amount = fields.Monetary(
        string="Cleared Amount",
        currency_field="currency_id",
        compute="_compute_cleared_amount",
        store=True,
    )
    remaining_amount = fields.Monetary(
        string="Remaining Amount",
        currency_field="currency_id",
        compute="_compute_remaining_amount",
        store=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    note = fields.Text(string="Notes")

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("employee_id", "employee_id.work_contact_id")
    def _compute_partner_id(self):
        for advance in self:
            employee = advance.employee_id
            advance.partner_id = (
                employee.work_contact_id or employee.user_id.partner_id
            )

    @api.depends(
        "amount",
        "advance_account_id",
        "payment_id.move_id.line_ids.amount_residual",
        "payment_id.move_id.line_ids.account_id",
    )
    def _compute_cleared_amount(self):
        """ยอดที่เคลียร์แล้ว = ยอดเบิก - ยอดคงเหลือในบัญชีลูกหนี้พนักงาน."""
        for advance in self:
            residual = 0.0
            move = advance.payment_id.move_id
            if move and advance.advance_account_id:
                advance_lines = move.line_ids.filtered(
                    lambda line: line.account_id == advance.advance_account_id
                )
                residual = sum(abs(line.amount_residual) for line in advance_lines)
            advance.cleared_amount = (
                advance.amount - residual if advance.amount else 0.0
            )

    @api.depends("amount", "cleared_amount")
    def _compute_remaining_amount(self):
        for advance in self:
            advance.remaining_amount = advance.amount - advance.cleared_amount

    # ------------------------------------------------------------------
    # Constraints / create
    # ------------------------------------------------------------------
    @api.constrains("amount")
    def _check_amount(self):
        for advance in self:
            if advance.amount <= 0:
                raise ValidationError(_(
                    "Cannot save this advance because Amount must be greater "
                    "than zero. Go to Advance Details \u203a Amount, then enter "
                    "an amount greater than zero and try again."
                ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("od19.hr.advance") or "/"
                )
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _od19_state_label(self):
        """Human label of the current status, for actionable messages."""
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state)

    def _od19_confirm_required(self):
        """Fields that must be set before submitting for approval.

        Answers *What is wrong? / Where? / What should the user do?* through
        the shared ``od19.validation.mixin`` (OD19 Validation & Feedback
        Standard §6: draft → submitted needs the employee and a positive
        amount; the receivable account is the accountant's job at pay time).
        """
        self.ensure_one()
        return (
            ["employee_id", "amount"],
            {
                "employee_id": _("Advance Details"),
                "amount": _("Advance Details"),
            },
            {
                "employee_id": _("select the employee requesting the advance"),
                "amount": _("enter an amount greater than zero"),
            },
        )

    def action_confirm(self):
        """ส่งคำขออนุมัติ (ผ่านสายอนุมัติขั้นบันได 2 ชั้น).

        ถ้ายอดต้องอนุมัติ คำขอจะถูกย้ายไปสถานะ ``waiting_approval`` และสร้าง
        คำขออนุมัติ เมื่ออนุมัติครบทุกชั้นแล้วกดยืนยันอีกครั้งจึงจะไปสถานะ
        ``approved`` และพร้อมจ่ายเงิน
        """
        awaiting = self.browse()
        for advance in self:
            if advance.state not in ("draft", "waiting_approval"):
                raise UserError(_(
                    "Cannot submit this advance because it is %(state)s. "
                    "Only draft or waiting-approval advances can be submitted."
                ) % {"state": advance._od19_state_label()})
            fields_required, section_map, fix_map = advance._od19_confirm_required()
            advance._od19_require(
                fields_required,
                _("submit this advance"),
                section_map=section_map,
                fix_map=fix_map,
            )
            # ``need_validation`` เป็น computed แบบไม่เก็บค่า จึงอาจค้างค่าเดิม
            # ที่ cache ไว้ก่อนสร้างคำขออนุมัติ ให้ล้างก่อนตรวจสอบ
            advance.invalidate_recordset(["need_validation"])
            if advance.review_ids:
                if advance.validation_status != "validated":
                    raise UserError(_(
                        "Cannot approve this advance because the tier "
                        "approvals are not complete yet (status: %(status)s). "
                        "Open the approval reviews, then wait for all approvers "
                        "to approve and try again."
                    ) % {"status": advance.validation_status})
            elif advance.need_validation:
                awaiting |= advance
        if awaiting:
            awaiting.write({"state": "waiting_approval"})
            awaiting.request_validation()
        for advance in self - awaiting:
            if advance.state != "approved":
                advance.state = "approved"
        return True

    def _od19_get_payment_journal(self):
        self.ensure_one()
        if self.journal_id:
            return self.journal_id
        Journal = self.env["account.journal"].with_company(self.company_id)
        journal = Journal.search(
            Journal._check_company_domain(self.company_id)
            + [("type", "in", ("bank", "cash"))],
            limit=1,
        )
        if not journal:
            raise UserError(
                _("Please configure a bank or cash journal to pay this advance.")
            )
        return journal

    def _od19_get_payment_method_line(self, journal):
        """เลือก outbound payment method line ที่มีบัญชีค้างจ่ายครบถ้วน.

        ถ้า journal ที่สร้างเองไม่มี ``payment_account_id`` จะผูกบัญชีค้างจ่าย
        ของบริษัทให้อัตโนมัติ มิฉะนั้น Odoo จะสร้างรายการบัญชีไม่ได้
        """
        self.ensure_one()
        lines = journal.outbound_payment_method_line_ids
        if not lines:
            raise UserError(
                _("The journal %s has no outbound payment method configured.")
                % journal.display_name
            )
        method_line = lines.filtered("payment_account_id")[:1] or lines[:1]
        if not method_line.payment_account_id:
            outstanding = (
                self.env["account.chart.template"]
                .with_company(self.company_id)
                .ref(
                    "account_journal_payment_credit_account_id",
                    raise_if_not_found=False,
                )
                or self.company_id.transfer_account_id
            )
            if not outstanding:
                raise UserError(
                    _(
                        "No outstanding payments account is configured for the "
                        "journal %s."
                    )
                    % journal.display_name
                )
            method_line.payment_account_id = outstanding
        return method_line

    def _od19_pay_required(self):
        """Accounting must provide the receivable account and journal first.

        OD19 Validation & Feedback Standard §6: submitted → paid needs the
        employee advance account and the payment journal (right data, right
        stage — accounting owns the ledger, the employee does not).
        """
        self.ensure_one()
        return (
            ["advance_account_id", "journal_id"],
            {
                "advance_account_id": _("Advance Details"),
                "journal_id": _("Advance Details"),
            },
            {
                "advance_account_id": _(
                    "select the employee advance / receivable account"),
                "journal_id": _(
                    "select the bank or cash journal used to pay the advance"),
            },
        )

    def action_pay(self):
        """จ่ายเงินทดรองให้พนักงานด้วย ``account.payment`` จริง.

        เดบิตบัญชีลูกหนี้พนักงาน (``advance_account_id``) เครดิตบัญชีเงินสด/ธนาคาร
        เพื่อให้ยอดคงค้างถูกติดตามจนกว่าจะเคลียร์
        """
        for advance in self:
            if advance.state != "approved":
                raise UserError(_(
                    "Cannot pay this advance because it is %(state)s. Only "
                    "approved advances can be paid — approve it first, then "
                    "try again."
                ) % {"state": advance._od19_state_label()})
            if not advance.partner_id:
                raise UserError(_(
                    "Cannot pay this advance because employee %(name)s has no "
                    "contact. Go to the employee form, then set a Work Contact "
                    "and try again."
                ) % {"name": advance.employee_id.name})
            fields_required, section_map, fix_map = advance._od19_pay_required()
            advance._od19_require(
                fields_required,
                _("pay this advance"),
                section_map=section_map,
                fix_map=fix_map,
            )
            journal = advance._od19_get_payment_journal()
            method_line = advance._od19_get_payment_method_line(journal)
            date = advance.payment_date or fields.Date.context_today(advance)
            payment = self.env["account.payment"].create(
                {
                    "payment_type": "outbound",
                    "partner_type": "supplier",
                    "partner_id": advance.partner_id.id,
                    "amount": advance.amount,
                    "currency_id": advance.currency_id.id,
                    "date": date,
                    "journal_id": journal.id,
                    "payment_method_line_id": method_line.id,
                    "destination_account_id": advance.advance_account_id.id,
                    "memo": advance.name,
                    # เงินทดรองให้พนักงานไม่ใช่การจ่ายชำระเจ้าหนี้ จึงไม่ต้องมี
                    # Vendor Bill ก่อน (ข้ามกติกา AP bill-first)
                    "od19_is_expense_payment": True,
                }
            )
            payment.action_post()
            advance.write(
                {
                    "payment_id": payment.id,
                    "payment_date": date,
                    "journal_id": journal.id,
                    "state": "paid",
                }
            )
            advance.invalidate_recordset(["cleared_amount", "remaining_amount"])
        return True

    def action_open_clear_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Clear Advance"),
            "res_model": "od19.hr.advance.clear",
            "view_mode": "form",
            "target": "new",
            "context": {"default_advance_id": self.id},
        }

    def action_cancel(self):
        for advance in self:
            if advance.state in ("paid", "cleared"):
                raise UserError(_(
                    "Cannot cancel this advance because it is %(state)s. "
                    "Paid or cleared advances cannot be cancelled."
                ) % {"state": advance._od19_state_label()})
            advance.state = "cancel"
        return True

    def action_draft(self):
        for advance in self:
            if advance.state != "cancel":
                raise UserError(_(
                    "Cannot reset this advance to draft because it is "
                    "%(state)s. Only cancelled advances can be reset to draft."
                ) % {"state": advance._od19_state_label()})
            advance.state = "draft"
        return True
