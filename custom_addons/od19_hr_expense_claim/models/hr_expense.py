# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrExpense(models.Model):
    _inherit = "hr.expense"

    od19_claim_id = fields.Many2one(
        "od19.expense.claim",
        string="Expense Claim",
        copy=False,
        index="btree_not_null",
        ondelete="cascade",
        help="Expense Claim this line belongs to",
    )
    od19_hr_advance_id = fields.Many2one(
        "od19.expense.claim",
        string="Cleared Against Advance",
        copy=False,
        index="btree_not_null",
        help="Advance/petty cash voucher this expense was cleared against",
    )

    # ------------------------------------------------------------------
    # Toll / ค่าผ่านทาง (แถวในแท็บ "ค่าผ่านทาง" ของหน้า /odoo/expenses)
    # ------------------------------------------------------------------
    # A toll row is a regular ``hr.expense`` line flagged with
    # ``od19_is_toll`` so it keeps flowing through the normal posting path
    # (the header totals and the journal entries stay consistent). Each row
    # captures one expressway toll segment claimed against the receipts on
    # hand; the net amount is the number of receipts times the amount per
    # receipt.
    od19_is_toll = fields.Boolean(
        string="Toll",
        tracking=True,
        help="Mark when this line is a toll fee (expressway/motorway) claimed with the receipt in hand",
    )
    od19_toll_segment_from = fields.Char(string="From")
    od19_toll_segment_to = fields.Char(string="To")
    od19_toll_receipt_no = fields.Char(string="Receipt No")
    od19_toll_receipt_count = fields.Integer(
        string="Receipts", default=1,
    )
    od19_toll_unit_amount = fields.Monetary(
        string="Amount/Receipt",
        currency_field="currency_id",
    )
    od19_toll_net_amount = fields.Monetary(
        string="Net Amount",
        currency_field="currency_id",
        compute="_compute_od19_toll_net_amount", store=True,
        help="Net amount = number of documents x toll fee per document",
    )

    @api.depends("od19_is_toll", "od19_toll_receipt_count",
                 "od19_toll_unit_amount")
    def _compute_od19_toll_net_amount(self):
        for expense in self:
            expense.od19_toll_net_amount = (
                (expense.od19_toll_receipt_count or 0)
                * (expense.od19_toll_unit_amount or 0)
            )

    def _od19_apply_toll_amount(self):
        """Keep quantity / total / description aligned for a toll row."""
        for expense in self:
            if not expense.od19_is_toll:
                continue
            count = expense.od19_toll_receipt_count or 1
            net = ((expense.od19_toll_receipt_count or 0)
                   * (expense.od19_toll_unit_amount or 0))
            vals = {}
            if expense.quantity != count:
                vals["quantity"] = count
            if expense.total_amount != net:
                vals["total_amount"] = net
            if not expense.name:
                label = "ค่าผ่านทาง"
                if (expense.od19_toll_segment_from
                        or expense.od19_toll_segment_to):
                    label = "%s: %s → %s" % (
                        label,
                        expense.od19_toll_segment_from or "",
                        expense.od19_toll_segment_to or "",
                    )
                vals["name"] = label
            if vals:
                expense.with_context(od19_skip_toll_sync=True).write(vals)

    @api.onchange("od19_is_toll", "od19_toll_receipt_count",
                  "od19_toll_unit_amount", "od19_toll_segment_from",
                  "od19_toll_segment_to")
    def _onchange_od19_toll(self):
        self._od19_apply_toll_amount()

    @api.model_create_multi
    def create(self, vals_list):
        expenses = super().create(vals_list)
        expenses.filtered("od19_is_toll")._od19_apply_toll_amount()
        return expenses

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get("od19_skip_toll_sync"):
            self.filtered("od19_is_toll")._od19_apply_toll_amount()
        return res
