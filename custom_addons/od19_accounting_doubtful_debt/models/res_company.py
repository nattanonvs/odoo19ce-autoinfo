from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    od19_doubtful_debt_expense_account_id = fields.Many2one(
        "account.account",
        string="Doubtful Debt Expense Account",
        domain="[('account_type', '=', 'expense')]",
        help="Doubtful Debt Expense Account (debit)",
    )
    od19_doubtful_debt_allowance_account_id = fields.Many2one(
        "account.account",
        string="Doubtful Debt Allowance Account",
        domain="[('account_type', 'in', ('asset_current', 'asset_non_current'))]",
        help="Doubtful Debt Allowance Account (credit) - receivables valuation account",
    )
    od19_doubtful_debt_journal_id = fields.Many2one(
        "account.journal",
        string="Doubtful Debt Journal",
        domain="[('type', '=', 'general')]",
        help="General journal used to record the allowance and write-off",
    )
    od19_doubtful_debt_aging_line_ids = fields.One2many(
        "od19.doubtful.debt.aging.line",
        "company_id",
        string="Doubtful Debt Aging Buckets",
    )
