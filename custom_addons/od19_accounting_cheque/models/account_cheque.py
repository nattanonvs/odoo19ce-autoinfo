# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

from odoo.addons.od19_accounting_date_formula.models.od19_date_formula import (
    OD19_DATE_FORMULA_HELP,
)


class AccountCheque(models.Model):
    _name = "account.cheque"
    _description = "Cheque"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "od19.validation.mixin",
        "od19.date.formula.mixin",
    ]
    _order = "due_date desc, id desc"

    name = fields.Char(
        string="Cheque Number",
        required=True,
        tracking=True,
    )
    cheque_type = fields.Selection(
        [
            ("customer", "Customer Cheque (Received)"),
            ("supplier", "Supplier Cheque (Issued)"),
        ],
        string="Type",
        required=True,
        default="customer",
        tracking=True,
    )
    cheque_book_id = fields.Many2one(
        "account.cheque.book",
        string="Cheque Book",
        ondelete="cascade",
    )
    journal_id = fields.Many2one(
        "account.journal",
        string="Bank Account",
        ondelete="restrict",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        required=True,
        tracking=True,
    )
    bank_id = fields.Many2one(
        "res.bank",
        string="Bank",
        tracking=True,
    )
    bank_branch = fields.Char(string="Bank Branch")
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
    cheque_date = fields.Date(
        string="Cheque Date",
        required=True,
        tracking=True,
    )
    due_date = fields.Date(
        string="Due Date",
        required=True,
        tracking=True,
    )
    clear_date = fields.Date(string="Clearing Date")
    od19_clear_formula = fields.Char(
        string="Clearing Date Formula",
        help=OD19_DATE_FORMULA_HELP,
    )
    pay_to = fields.Char(string="Pay To")
    memo = fields.Char(string="Memo")
    ac_payee = fields.Boolean("A/C Payee", default=False)
    state = fields.Selection(
        [
            ("available", "Available"),
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("to_pay", "To Pay"),
            ("deposited", "Deposited"),
            ("cleared", "Cleared"),
            ("paid", "Paid"),
            ("bounced", "Bounced"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        copy=False,
    )
    payment_id = fields.Many2one(
        "account.payment",
        string="Payment",
        readonly=True,
        copy=False,
        help="Receipt payment created for this customer cheque.",
    )
    deposit_payment_id = fields.Many2one(
        "account.payment",
        string="Deposit Payment",
        readonly=True,
        copy=False,
        help="Deposit payment created when the cheque was deposited into the bank.",
    )
    received_move_id = fields.Many2one(
        "account.move",
        string="Received Journal Entry",
        readonly=True,
        ondelete="cascade",
        copy=False,
        help="Customer cheque received entry (Dr Cheque Received / Cr AR).",
    )
    deposited_move_id = fields.Many2one(
        "account.move",
        string="Deposit Journal Entry",
        readonly=True,
        ondelete="cascade",
        copy=False,
        help="Customer cheque deposit entry (Dr Bank / Cr Cheque Received).",
    )
    issue_move_id = fields.Many2one(
        "account.move",
        string="Issue Journal Entry",
        readonly=True,
        ondelete="cascade",
        copy=False,
        help="Supplier cheque issued entry (Dr AP / Cr Cheque Issued).",
    )
    paid_move_id = fields.Many2one(
        "account.move",
        string="Paid Journal Entry",
        readonly=True,
        ondelete="cascade",
        copy=False,
        help="Supplier cheque paid entry (Dr Cheque Issued / Cr Bank).",
    )
    paid_date = fields.Date(string="Paid Date", readonly=True)
    note = fields.Text(string="Notes")

    def _get_cheque_received_account_id(self):
        self.ensure_one()
        acc = self.company_id.cheque_received_account_id
        if not acc:
            raise UserError(_(
                "Cannot post this cheque because the Cheque Received Account "
                "is not set. Go to Settings \u203a Cheque Management \u203a "
                "Cheque Received Account, then select the account and try "
                "again."
            ))
        return acc.id

    def _get_cheque_paid_account_id(self):
        self.ensure_one()
        acc = self.company_id.cheque_paid_account_id
        if not acc:
            raise UserError(_(
                "Cannot post this cheque because the Cheque Paid Account is "
                "not set. Go to Settings \u203a Cheque Management \u203a "
                "Cheque Paid Account, then select the account and try again."
            ))
        return acc.id

    def _get_bank_account_id(self):
        self.ensure_one()
        if not self.journal_id or not self.journal_id.default_account_id:
            raise UserError(_(
                "Cannot post this cheque because the Bank Account is not "
                "set. Go to Cheque Details \u203a Bank Account, then select a "
                "bank journal that has a default account and try again."
            ))
        return self.journal_id.default_account_id.id

    def _create_cheque_move(self, debit_account_id, credit_account_id, ref, date=None):
        """Create and post a journal entry for the cheque.

        :param debit_account_id: account to debit
        :param credit_account_id: account to credit
        :param ref: journal entry reference
        :param date: entry date (defaults to cheque date)
        :return: created account.move
        """
        self.ensure_one()
        move_date = date or self.cheque_date
        company_currency = self.company_id.currency_id
        amount_balance = self.currency_id._convert(
            self.amount, company_currency, self.company_id, move_date
        )
        move_vals = {
            "date": move_date,
            "ref": ref,
            "company_id": self.company_id.id,
            "journal_id": self.journal_id.id,
            "line_ids": [
                (0, 0, {
                    "name": _("Cheque #%s") % self.name,
                    "account_id": debit_account_id,
                    "partner_id": self.partner_id.id,
                    "currency_id": self.currency_id.id,
                    "amount_currency": self.amount,
                    "debit": amount_balance if amount_balance > 0 else 0.0,
                    "credit": -amount_balance if amount_balance < 0 else 0.0,
                    "date_maturity": move_date,
                }),
                (0, 0, {
                    "name": _("Cheque #%s") % self.name,
                    "account_id": credit_account_id,
                    "partner_id": self.partner_id.id,
                    "currency_id": self.currency_id.id,
                    "amount_currency": -self.amount,
                    "debit": -amount_balance if amount_balance < 0 else 0.0,
                    "credit": amount_balance if amount_balance > 0 else 0.0,
                    "date_maturity": move_date,
                }),
            ],
        }
        move = self.env["account.move"].create(move_vals)
        move.action_post()
        return move

    def _reverse_cheque_move(self, move_id_field, date=None):
        """Reverse a previously created cheque journal entry and clear the link."""
        self.ensure_one()
        move = getattr(self, move_id_field)
        if move:
            move._reverse_moves(default_values_list=[{
                "date": date or fields.Date.context_today(self),
                "ref": _("Reversal: %s") % (move.ref or ""),
            }])
            self.write({move_id_field: False})

    def _reverse_cheque_moves(self, *move_id_fields, date=None):
        """Reverse several cheque journal entries in one call.

        Used by the bounce / cancel / reset flows so every GL entry that was
        created during the cheque lifecycle is reversed, leaving no orphan
        balance on the Cheque Received / Cheque Issued accounts.
        """
        self.ensure_one()
        for move_id_field in move_id_fields:
            self._reverse_cheque_move(move_id_field, date=date)

    @api.constrains("amount")
    def _check_amount(self):
        for cheque in self:
            if cheque.amount < 0:
                raise ValidationError(_(
                    "Cannot save this cheque because Amount cannot be "
                    "negative. Go to Cheque Details \u203a Amount, then enter a "
                    "positive amount and try again."
                ))
            # A blank cheque recycled back into the book (state 'available')
            # legitimately has a zero amount; any other state must be > 0.
            if cheque.amount == 0 and cheque.state != "available":
                raise ValidationError(_(
                    "Cannot save this cheque because Amount must be greater "
                    "than zero. Go to Cheque Details \u203a Amount, then enter "
                    "an amount greater than zero and try again."
                ))

    @api.constrains("cheque_date", "due_date")
    def _check_dates(self):
        for cheque in self:
            if cheque.cheque_date and cheque.due_date:
                if cheque.due_date < cheque.cheque_date:
                    raise ValidationError(_(
                        "Cannot save this cheque because Due Date is before "
                        "the Cheque Date. Go to Cheque Details \u203a Due Date, "
                        "then set a date on or after the cheque date and try "
                        "again."
                    ))

    @api.onchange("cheque_date", "od19_due_formula", "od19_clear_formula")
    def _onchange_od19_date_formula(self):
        """Pre-fill the cheque dates from the editable formulas.

        The due date follows ``od19_due_formula`` relative to the cheque date;
        when no formula is set it is pre-filled with the cheque date itself so
        the accountant has a sensible starting point. The clearing date follows
        ``od19_clear_formula`` (also relative to the cheque date).
        """
        for cheque in self:
            due = cheque._od19_formula_date(cheque.cheque_date)
            if due:
                cheque.due_date = due
            elif cheque.cheque_date and not cheque.due_date:
                cheque.due_date = cheque.cheque_date
            clear = cheque._od19_formula_date_for(
                cheque.od19_clear_formula, cheque.cheque_date
            )
            if clear:
                cheque.clear_date = clear

    @api.constrains("od19_clear_formula")
    def _check_od19_clear_formula(self):
        for cheque in self:
            cheque._od19_validate_formula(cheque.od19_clear_formula)

    @api.constrains("name", "cheque_book_id")
    def _check_unique_cheque_no(self):
        for cheque in self:
            if cheque.cheque_book_id:
                duplicate = self.search(
                    [
                        ("name", "=", cheque.name),
                        ("cheque_book_id", "=", cheque.cheque_book_id.id),
                        ("id", "!=", cheque.id),
                    ],
                    limit=1,
                )
                if duplicate:
                    raise ValidationError(_(
                        "Cannot save this cheque because Cheque Number "
                        "%(name)s is already used in this book. Go to Cheque "
                        "Details \u203a Cheque Number, then enter a number that "
                        "is not used yet and try again."
                    ) % {"name": cheque.name})

    def _od19_state_label(self):
        """Human label of the current status, for actionable messages."""
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state)

    def _od19_confirm_required(self):
        """Fields that must be set before a cheque can be confirmed.

        Implements the OD19 Validation & Feedback Standard §6 / matrix rows
        15-17: draft -> confirmed needs the payee (``partner_id`` for a
        received cheque, ``pay_to`` for an issued one), the amount and the
        dates, and the bank the cheque is drawn on / received into. The
        message answers *What is wrong? / Where? / What should the user do?*.
        """
        self.ensure_one()
        fields_required = ["partner_id", "amount", "cheque_date", "due_date"]
        section_map = {name: _("Cheque Details") for name in fields_required}
        fix_map = {
            "partner_id": _("select the payer / payee partner"),
            "amount": _("enter the cheque amount"),
            "cheque_date": _("enter the cheque date"),
            "due_date": _("enter the due date"),
        }
        if self.cheque_type == "supplier":
            # An issued cheque must name the payee and the issuing bank.
            fields_required += ["pay_to", "bank_id"]
            section_map["pay_to"] = _("Cheque Details")
            section_map["bank_id"] = _("Cheque Details")
            fix_map["pay_to"] = _("enter the payee name printed on the cheque")
            fix_map["bank_id"] = _("select the issuing bank")
        else:
            # A received cheque is posted through the bank account selected
            # here, so that account must be set before confirming.
            fields_required += ["journal_id"]
            section_map["journal_id"] = _("Cheque Details")
            fix_map["journal_id"] = _(
                "select the bank account the cheque is received into")
        return fields_required, section_map, fix_map

    def action_confirm(self):
        for cheque in self:
            if cheque.state not in ("available", "draft"):
                raise UserError(_(
                    "Cannot confirm this cheque because it is %(state)s. Only "
                    "available or draft cheques can be confirmed."
                ) % {"state": cheque._od19_state_label()})
            fields_required, section_map, fix_map = cheque._od19_confirm_required()
            cheque._od19_require(
                fields_required,
                _("confirm this cheque"),
                section_map=section_map,
                fix_map=fix_map,
            )
            if cheque.cheque_type == "customer":
                # Customer cheque received:
                # Debit  Cheque Received
                # Credit Accounts Receivable (partner)
                move = cheque._create_cheque_move(
                    cheque._get_cheque_received_account_id(),
                    cheque.partner_id.property_account_receivable_id.id
                    or cheque._get_bank_account_id(),
                    _("Customer Cheque Received: %s") % cheque.name,
                )
                cheque.write({"state": "confirmed", "received_move_id": move.id})
            else:
                cheque.state = "confirmed"

    def action_to_pay(self):
        for cheque in self:
            if cheque.state == "confirmed" and cheque.cheque_type == "supplier":
                # The issued entry is posted through the bank journal, so that
                # journal must be set before moving the cheque to "To Pay".
                cheque._od19_require(
                    ["journal_id"], _("move this cheque to 'To Pay'")
                )
                # Supplier cheque issued:
                # Debit  Accounts Payable (partner)
                # Credit Cheque Issued
                move = cheque._create_cheque_move(
                    cheque.partner_id.property_account_payable_id.id
                    or cheque._get_cheque_paid_account_id(),
                    cheque._get_cheque_paid_account_id(),
                    _("Supplier Cheque Issued: %s") % cheque.name,
                )
                cheque.write({"state": "to_pay", "issue_move_id": move.id})
            elif cheque.state == "confirmed":
                cheque.state = "to_pay"

    def action_register_payment(self):
        """Receive a customer cheque through an ``account.payment`` receipt.

        This is the entry point from the cheque form. The same result can be
        achieved from an invoice with the "Register Payment" wizard by picking
        the "Cheque (Received)" payment method.
        """
        self.ensure_one()
        if self.cheque_type != "customer":
            raise UserError(_(
                "Cannot register this cheque as a receipt because it is an "
                "issued (supplier) cheque. Go to Cheque Details \u203a Type, "
                "then set the Type to 'Customer Cheque (Received)' and try "
                "again."
            ))
        self._od19_require(
            ["journal_id"], _("register this cheque as a receipt")
        )
        journal = self.journal_id
        method_line = self._get_cheque_payment_method_line(journal)
        payment = self.env["account.payment"].create({
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner_id.id,
            "journal_id": journal.id,
            "amount": self.amount,
            "currency_id": self.currency_id.id,
            "date": self.cheque_date,
            "memo": _("Cheque #%s") % self.name,
            "cheque_id": self.id,
            "payment_method_line_id": method_line.id,
        })
        # action_post keeps the cheque in sync (payment_id / received_move_id /
        # state) through the account.payment override.
        payment.action_post()
        return True

    def _get_cheque_payment_method_line(self, journal):
        """Return the "Cheque (Received)" method line of ``journal``.

        The method line is created on the fly for journals created after the
        module was installed (only pre-existing journals get it automatically).
        """
        self.ensure_one()
        method = self.env.ref(
            "od19_accounting_cheque.payment_method_od19_cheque",
            raise_if_not_found=False,
        )
        if not method:
            raise UserError(_(
                "Cannot register this cheque as a receipt because the "
                "'Cheque (Received)' payment method is missing. Go to "
                "Accounting \u203a Configuration \u203a Payment Methods, then "
                "make sure the 'Cheque (Received)' method exists and try "
                "again."
            ))
        method_line = journal.inbound_payment_method_line_ids.filtered(
            lambda line: line.payment_method_id == method
        )[:1]
        if not method_line:
            method_line = self.env["account.payment.method.line"].create({
                "name": method.name,
                "payment_method_id": method.id,
                "journal_id": journal.id,
            })
        return method_line

    def _deposit_through_payment(self):
        """Deposit a received customer cheque through an ``account.payment``.

        Creates an inbound payment that debits the bank account and credits the
        "Cheque Received" account (Dr Bank / Cr Cheque Received) and reconciles
        the two "Cheque Received" lines so the temporary account is cleared.
        """
        self.ensure_one()
        company = self.company_id
        cheque_received_account = company.cheque_received_account_id
        if not cheque_received_account:
            raise UserError(_(
                "Cannot deposit this cheque because the Cheque Received "
                "Account is not set. Go to Settings \u203a Cheque Management "
                "\u203a Cheque Received Account, then select the account and "
                "try again."
            ))
        journal = self.journal_id or self.payment_id.journal_id
        if not journal or not journal.default_account_id:
            raise UserError(_(
                "Cannot deposit this cheque because no bank journal with a "
                "default account is set. Go to Cheque Details \u203a Bank "
                "Account, then select a bank journal that has a default "
                "account and try again."
            ))
        deposit_date = self.due_date or self.cheque_date or fields.Date.context_today(self)
        payment = self.env["account.payment"].create({
            "payment_type": "inbound",
            "partner_type": "customer",
            "partner_id": self.partner_id.id,
            "journal_id": journal.id,
            "amount": self.amount,
            "currency_id": self.currency_id.id,
            "date": deposit_date,
            "memo": _("Cheque Deposit #%s") % self.name,
            "od19_is_cheque_deposit": True,
        })
        payment.action_post()
        payment.move_id._od19_reconcile_account_lines(
            cheque_received_account.id, self.partner_id.id
        )
        self.write({
            "state": "deposited",
            "deposited_move_id": payment.move_id.id,
            "deposit_payment_id": payment.id,
            "clear_date": deposit_date,
        })

    def action_deposit(self):
        for cheque in self:
            if cheque.cheque_type != "customer" or cheque.state not in ("confirmed", "to_pay"):
                continue
            if cheque.payment_id:
                # Cheque received through a payment: deposit it through a
                # second payment so the whole lifecycle stays in account.payment.
                cheque._deposit_through_payment()
            else:
                # Legacy flow: manual journal entry, kept for cheques that were
                # not received through a payment.
                move = cheque._create_cheque_move(
                    cheque._get_bank_account_id(),
                    cheque._get_cheque_received_account_id(),
                    _("Customer Cheque Deposited: %s") % cheque.name,
                    date=cheque.due_date or cheque.cheque_date,
                )
                cheque.write({"state": "deposited", "deposited_move_id": move.id})

    def action_clear(self):
        for cheque in self:
            if cheque.state == "deposited":
                cheque.state = "cleared"

    def action_paid(self):
        for cheque in self:
            if cheque.state in ("to_pay", "deposited", "cleared"):
                if cheque.cheque_type == "supplier" and cheque.state in ("to_pay", "deposited"):
                    # Supplier cheque paid:
                    # Debit  Cheque Issued
                    # Credit Bank
                    move = cheque._create_cheque_move(
                        cheque._get_cheque_paid_account_id(),
                        cheque._get_bank_account_id(),
                        _("Supplier Cheque Paid: %s") % cheque.name,
                        date=cheque.due_date or cheque.cheque_date,
                    )
                    cheque.write({
                        "state": "paid",
                        "paid_date": fields.Date.context_today(self),
                        "paid_move_id": move.id,
                    })
                else:
                    cheque.write({
                        "state": "paid",
                        "paid_date": fields.Date.context_today(self),
                    })

    def action_bounce(self):
        for cheque in self:
            if cheque.state in ("confirmed", "deposited", "cleared"):
                # Reverse every entry created so far (receive + deposit) so the
                # customer is debited again and the Cheque Received account is
                # fully cleared.
                cheque._reverse_cheque_moves(
                    "deposited_move_id", "received_move_id"
                )
                cheque.state = "bounced"

    def action_cancel(self):
        for cheque in self:
            if cheque.state in ("cleared", "paid", "cancelled"):
                continue
            # Reverse any created entries (received, deposited, issued, paid).
            cheque._reverse_cheque_moves(
                "deposited_move_id",
                "received_move_id",
                "issue_move_id",
                "paid_move_id",
            )
            cheque.state = "cancelled"

    def action_draft(self):
        for cheque in self:
            if cheque.state == "cancelled":
                cheque.state = "draft"

    def action_reconcile(self):
        """ตัดบัญชีลูกหนี้/เจ้าหนี้ของเช็คกับใบแจ้งหนี้เดิม (reconcile)."""
        for cheque in self:
            if cheque.cheque_type == "customer":
                move = cheque.received_move_id
                account = cheque.partner_id.property_account_receivable_id
            else:
                move = cheque.issue_move_id
                account = cheque.partner_id.property_account_payable_id
            if not move or not account:
                continue
            move._od19_reconcile_account_lines(account.id, cheque.partner_id.id)
        return True

    def action_back_to_available(self):
        for cheque in self:
            if cheque.state in ("confirmed", "cancelled") and cheque.cheque_book_id:
                # A confirmed cheque already created GL entries; reverse them
                # before clearing the cheque so no orphan balance is left.
                cheque._reverse_cheque_moves(
                    "deposited_move_id",
                    "received_move_id",
                    "issue_move_id",
                    "paid_move_id",
                )
                cheque.write({
                    "state": "available",
                    "cheque_date": False,
                    "due_date": False,
                    "pay_to": False,
                    "amount": 0.0,
                    "partner_id": self.company_id.partner_id.id,
                })

    def action_print_cheque(self):
        self.ensure_one()
        return self.env.ref(
            "od19_accounting_cheque.action_report_cheque_print"
        ).report_action(self.ids)
