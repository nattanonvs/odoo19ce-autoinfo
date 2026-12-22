from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class AccountAdvance(models.Model):
    _name = "account.advance"
    _description = "Advance Payment"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "date desc, id desc"

    name = fields.Char(
        string="Number",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    advance_type = fields.Selection(
        [
            ("customer", "Customer Advance"),
            ("supplier", "Supplier Advance"),
        ],
        string="Type",
        required=True,
        default="customer",
        tracking=True,
    )
    od19_advance_kind = fields.Selection(
        [
            ("deposit", "Deposit (Taxable)"),
            ("security", "Security Deposit (Refundable)"),
            ("prepayment", "Prepayment"),
        ],
        string="Advance Kind",
        required=True,
        default="prepayment",
        tracking=True,
        help="Deposit: money received/paid as a deposit, subject to VAT at "
        "the time of receipt (Revenue Code s.79).\n"
        "Security: refundable guarantee, not subject to VAT.\n"
        "Prepayment: plain advance with no immediate VAT impact.",
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        required=True,
        tracking=True,
    )
    amount = fields.Monetary(
        string="Amount",
        currency_field="currency_id",
        required=True,
        tracking=True,
    )
    used_amount = fields.Monetary(
        string="Used Amount",
        currency_field="currency_id",
        compute="_compute_used_amount",
        store=True,
    )
    remaining_amount = fields.Monetary(
        string="Remaining Amount",
        currency_field="currency_id",
        compute="_compute_remaining_amount",
        store=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    date = fields.Date(
        string="Date",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
            ("reconciled", "Reconciled"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        copy=False,
    )
    move_id = fields.Many2one(
        "account.move",
        string="Journal Entry",
        readonly=True,
        copy=False,
    )
    advance_account_id = fields.Many2one(
        "account.account",
        string="Advance Account",
        required=True,
    )
    journal_id = fields.Many2one(
        "account.journal",
        string="Journal",
    )
    note = fields.Text(string="Notes")
    od19_tax_id = fields.Many2one(
        "account.tax",
        string="VAT",
        check_company=True,
        help="VAT applied when the kind is a taxable deposit (deposit).",
    )
    od19_tax_amount = fields.Monetary(
        string="VAT Amount",
        currency_field="currency_id",
        compute="_compute_od19_tax_totals",
        store=True,
    )
    od19_total_amount = fields.Monetary(
        string="Total (incl. VAT)",
        currency_field="currency_id",
        compute="_compute_od19_tax_totals",
        store=True,
    )
    od19_wht_tax_id = fields.Many2one(
        "account.withholding.tax",
        string="WHT",
        check_company=True,
        help="Withholding tax deducted when an advance is paid to a supplier "
        "(e.g. services).\n"
        "TODO(accounting): issuing the 50 tavi certificate is not automated "
        "yet; the treatment must be confirmed with accounting.",
    )
    od19_wht_amount = fields.Monetary(
        string="WHT Amount",
        currency_field="currency_id",
        compute="_compute_od19_tax_totals",
        store=True,
    )

    @api.depends(
        "amount",
        "advance_type",
        "od19_advance_kind",
        "od19_tax_id",
        "od19_tax_id.amount",
        "od19_wht_tax_id",
        "od19_wht_tax_id.amount",
    )
    def _compute_od19_tax_totals(self):
        for advance in self:
            vat = 0.0
            if advance.od19_advance_kind == "deposit" and advance.od19_tax_id:
                vat = advance.od19_tax_id.amount / 100.0 * advance.amount
            advance.od19_tax_amount = vat
            advance.od19_total_amount = advance.amount + vat
            wht = 0.0
            if advance.advance_type == "supplier" and advance.od19_wht_tax_id:
                # TODO(accounting): PIT (is_pit) advances use progressive rates
                # instead of a flat percentage - confirm the business case.
                wht = advance.od19_wht_tax_id.amount / 100.0 * advance.amount
            advance.od19_wht_amount = wht

    @api.depends("amount", "used_amount")
    def _compute_remaining_amount(self):
        for advance in self:
            advance.remaining_amount = advance.amount - advance.used_amount

    @api.depends("move_id.line_ids.amount_residual")
    def _compute_used_amount(self):
        for advance in self:
            used = 0.0
            if advance.move_id:
                advance_lines = advance.move_id.line_ids.filtered(
                    lambda l: l.account_id == advance.advance_account_id
                )
                for line in advance_lines:
                    used += abs(line.amount_residual)
                advance.used_amount = advance.amount - used if advance.amount else 0.0
            else:
                advance.used_amount = 0.0

    @api.constrains("amount")
    def _check_amount(self):
        for advance in self:
            if advance.amount <= 0:
                raise ValidationError(
                    _(
                        "Cannot save this advance because the Amount is "
                        "%(amount)s. Go to Advance Details \u203a Amount, set "
                        "an amount greater than zero, then save again.",
                        amount=advance.amount,
                    )
                )

    def _od19_state_label(self):
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state)

    def _od19_post_required(self):
        """Fields that must be set before posting, with Where / How-to-fix.

        Relies on the shared ``od19.validation.mixin`` so the blocked action
        answers *What is wrong? Where? What should the user do?* (OD19
        Validation & Feedback Standard, \u00a78).
        """
        self.ensure_one()
        return (
            ["partner_id", "journal_id"],
            {
                "partner_id": _("Advance Details"),
                "journal_id": _("Accounting"),
            },
            {
                "partner_id": _("select the customer or supplier of this advance"),
                "journal_id": _(
                    "select the journal used to pay or receive the advance"
                ),
            },
        )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = self.env["ir.sequence"].next_by_code(
                    "account.advance"
                ) or _("New")
        return super().create(vals_list)

    def action_post(self):
        for advance in self:
            if advance.state != "draft":
                continue
            fields_required, section_map, fix_map = advance._od19_post_required()
            advance._od19_require(
                fields_required,
                _("post this advance"),
                section_map=section_map,
                fix_map=fix_map,
            )
            move_vals = advance._prepare_move_vals()
            move = self.env["account.move"].create(move_vals)
            move.action_post()
            advance.move_id = move
            advance.state = "posted"

    def action_reconcile(self):
        """ตัดบัญชีเงินล่วงหน้ากับรายการคู่ที่เกี่ยวข้อง (reconcile)."""
        for advance in self:
            if advance.state != "posted":
                raise UserError(
                    _(
                        "Cannot reconcile this advance because it is in the "
                        "'%(state)s' state. Go to the advance, it must be in "
                        "the 'Posted' state, then click \"Reconcile\" again.",
                        state=advance._od19_state_label(),
                    )
                )
            if not advance.move_id:
                raise UserError(
                    _(
                        "Cannot reconcile this advance because it has no "
                        "journal entry yet. Go to the advance, click \"Post\" "
                        "to generate the journal entry, then click "
                        "\"Reconcile\" again."
                    )
                )
            advance.move_id._od19_reconcile_account_lines(
                advance.advance_account_id.id, advance.partner_id.id
            )
            advance.invalidate_recordset(["used_amount", "remaining_amount"])
            if advance.currency_id.is_zero(advance.remaining_amount):
                advance.state = "reconciled"
        return True

    def action_cancel(self):
        for advance in self:
            if advance.state not in ("posted", "reconciled"):
                raise UserError(
                    _(
                        "Cannot cancel this advance because it is in the "
                        "'%(state)s' state. Go to the advance, it must be in "
                        "the 'Posted' or 'Reconciled' state, then click "
                        "\"Cancel\" again.",
                        state=advance._od19_state_label(),
                    )
                )
            if advance.move_id:
                advance.move_id.with_context(od19_skip_reason=True).button_cancel()
            advance.state = "cancel"

    def action_draft(self):
        for advance in self:
            if advance.state != "cancel":
                raise UserError(
                    _(
                        "Cannot reset this advance to draft because it is in "
                        "the '%(state)s' state. Go to the advance, it must be "
                        "in the 'Cancelled' state, then click \"Reset to "
                        "Draft\" again.",
                        state=advance._od19_state_label(),
                    )
                )
            if advance.move_id:
                advance.move_id.button_draft()
                advance.move_id.unlink()
            advance.state = "draft"

    def _get_vat_account(self):
        """Return the account where the VAT of ``od19_tax_id`` is posted."""
        self.ensure_one()
        if not self.od19_tax_id:
            return self.env["account.account"]
        repartition = self.od19_tax_id.invoice_repartition_line_ids.filtered(
            lambda line: line.repartition_type == "tax"
        )
        return repartition[:1]._get_aml_target_tax_account()

    def _prepare_move_vals(self):
        self.ensure_one()
        is_customer = self.advance_type == "customer"
        is_supplier = not is_customer
        cash_account = self.journal_id.default_account_id
        advance_account = self.advance_account_id
        # For a supplier advance the cash paid is reduced by the WHT withheld.
        cash_amount = self.od19_total_amount - self.od19_wht_amount

        line_ids = [
            (
                0,
                0,
                {
                    "account_id": advance_account.id,
                    "partner_id": self.partner_id.id,
                    "debit": self.amount if is_supplier else 0.0,
                    "credit": self.amount if is_customer else 0.0,
                    "name": self.name,
                },
            ),
            (
                0,
                0,
                {
                    "account_id": cash_account.id,
                    "partner_id": self.partner_id.id,
                    "debit": cash_amount if is_customer else 0.0,
                    "credit": cash_amount if is_supplier else 0.0,
                    "name": self.name,
                },
            ),
        ]

        if self.od19_tax_amount:
            vat_account = self._get_vat_account()
            if not vat_account:
                raise UserError(
                    _(
                        "Cannot post this advance because the VAT '%(tax)s' has "
                        "no tax account. Go to Accounting \u203a Configuration "
                        "\u203a Taxes, set an account on this VAT, then try again."
                    )
                    % {"tax": self.od19_tax_id.display_name}
                )
            line_ids.append(
                (
                    0,
                    0,
                    {
                        "account_id": vat_account.id,
                        "partner_id": self.partner_id.id,
                        "debit": self.od19_tax_amount if is_supplier else 0.0,
                        "credit": 0.0 if is_supplier else self.od19_tax_amount,
                        "name": self.name,
                    },
                )
            )

        if self.od19_wht_amount and self.od19_wht_tax_id:
            line_ids.append(
                (
                    0,
                    0,
                    {
                        "account_id": self.od19_wht_tax_id.account_id.id,
                        "partner_id": self.partner_id.id,
                        "debit": 0.0,
                        "credit": self.od19_wht_amount,
                        "name": self.name,
                    },
                )
            )

        return {
            "date": self.date,
            "journal_id": self.journal_id.id,
            "ref": self.name,
            "line_ids": line_ids,
        }
