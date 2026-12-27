# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import Command, _, api, fields, models
from odoo.tools import formatLang


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    od19_prepare_payment = fields.Boolean(
        string="Prepare payment",
        help="Create the payment as a draft so it can be prepared and "
        "approved before posting and settling the invoice.",
    )
    od19_payment_term_id = fields.Many2one(
        comodel_name="account.payment.term",
        string="Payment Term",
        compute="_compute_od19_payment_term_id",
        store=True,
        readonly=False,
        precompute=True,
        domain="[('od19_term_type', 'in', "
        "['payable', 'both'] if payment_type == 'outbound' "
        "else ['receivable', 'both'])]",
        help="Payment term carried over to the created payment. Terms are "
        "filtered by side: payable terms for outgoing payments (vendors) and "
        "receivable terms for incoming payments (customers).",
    )
    od19_payment_term_preview = fields.Html(
        string="Installments",
        compute="_compute_od19_payment_term_preview",
    )

    @api.depends("partner_id", "payment_type")
    def _compute_od19_payment_term_id(self):
        for wizard in self:
            partner = wizard.partner_id
            if wizard.payment_type == "outbound":
                wizard.od19_payment_term_id = partner.property_supplier_payment_term_id
            else:
                wizard.od19_payment_term_id = partner.property_payment_term_id

    @api.depends("od19_payment_term_id", "amount", "currency_id", "payment_date")
    def _compute_od19_payment_term_preview(self):
        for wizard in self:
            term = wizard.od19_payment_term_id
            if not term or not term.line_ids or not wizard.amount:
                wizard.od19_payment_term_preview = ""
                continue
            currency = wizard.currency_id
            terms = term._compute_terms(
                date_ref=wizard.payment_date or fields.Date.context_today(wizard),
                currency=currency,
                company=wizard.company_id,
                tax_amount=0.0,
                tax_amount_currency=0.0,
                untaxed_amount=wizard.amount,
                untaxed_amount_currency=wizard.amount,
                sign=1,
            )
            preview = ""
            for index, info in enumerate(term._get_amount_by_date(terms).values()):
                preview += "<div>" + _(
                    "%(count)s# installment of %(amount)s due on %(date)s",
                    count=index + 1,
                    amount=formatLang(self.env, info["amount"], currency_obj=currency),
                    date=info["date"],
                ) + "</div>"
            wizard.od19_payment_term_preview = preview

    def _create_payment_vals_from_wizard(self, batch_result):
        vals = super()._create_payment_vals_from_wizard(batch_result)
        vals["od19_payment_term_id"] = self.od19_payment_term_id.id
        return vals

    def _post_payments(self, to_process, edit_mode=False):
        if self.od19_prepare_payment:
            self._od19_stage_prepared_payments(to_process)
            return
        return super()._post_payments(to_process, edit_mode=edit_mode)

    def _reconcile_payments(self, to_process, edit_mode=False):
        if self.od19_prepare_payment:
            return
        return super()._reconcile_payments(to_process, edit_mode=edit_mode)

    def _od19_stage_prepared_payments(self, to_process):
        """Keep the created payments in draft and remember what to settle.

        The standard flow posts and reconciles immediately. When the payment is
        staged instead, the source document lines are stored on the payment so
        that ``action_post()`` can reconcile them once the payment is posted.
        """
        for vals in to_process:
            payment = vals.get("payment")
            if not payment:
                continue
            lines = vals.get("to_reconcile")
            if lines:
                payment.od19_pending_reconcile_line_ids = [Command.set(lines.ids)]
            # ``account.payment.create()`` already builds the journal entry and
            # flags the payment as ``in_process``, even though that entry is
            # still unposted. The prepare step is materialised by the plain
            # ``draft`` state, so put it back: nothing hits the ledger before the
            # payment is posted.
            if payment.state != "draft":
                payment.state = "draft"
