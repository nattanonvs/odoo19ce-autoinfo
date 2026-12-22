# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged, TransactionCase


@tagged("od19_accounting_analytic_require")
class TestAnalyticRequire(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company

        # In Odoo 19 ``account.account`` has no ``company_id``: accounts are
        # shared between companies through ``company_ids``.  Reuse the accounts
        # coming from the installed chart template instead of creating new
        # ones.
        account_domain = cls.env["account.account"]._check_company_domain(cls.company)
        AccountAccount = cls.env["account.account"]
        cls.expense_account = AccountAccount.search(
            [*account_domain, ("account_type", "=", "expense")], limit=1
        )
        cls.cash_account = AccountAccount.search(
            [*account_domain, ("account_type", "=", "asset_cash")], limit=1
        )

        cls.journal = cls.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", cls.company.id)],
            limit=1,
        )
        analytic_plan = cls.env["account.analytic.plan"].search([], limit=1)
        cls.analytic_account = cls.env["account.analytic.account"].create({
            "name": "Analytic Require Test",
            "plan_id": analytic_plan.id,
        })

    def _create_move(self, with_analytic=False):
        analytic_distribution = (
            {str(self.analytic_account.id): 100.0} if with_analytic else False
        )
        return self.env["account.move"].create({
            "journal_id": self.journal.id,
            "company_id": self.company.id,
            "line_ids": [
                (0, 0, {
                    "name": "Test expense",
                    "account_id": self.expense_account.id,
                    "debit": 100,
                    "credit": 0,
                    "analytic_distribution": analytic_distribution,
                }),
                (0, 0, {
                    "name": "Test cash",
                    "account_id": self.cash_account.id,
                    "debit": 0,
                    "credit": 100,
                }),
            ],
        })

    def test_no_requirement_allows_posting(self):
        self.company.write({"od19_analytic_required_account_ids": [(6, 0, [])]})
        move = self._create_move(with_analytic=False)
        move.action_post()
        self.assertEqual(move.state, "posted")

    def test_requirement_blocks_without_analytic(self):
        self.company.write({
            "od19_analytic_required_account_ids": [(6, 0, self.expense_account.ids)],
        })
        move = self._create_move(with_analytic=False)
        with self.assertRaises(UserError) as error:
            move.action_post()
        message = str(error.exception)
        self.assertIn("is missing", message)
        self.assertIn("Go to", message)
        self.assertIn("Journal Items", message)

    def test_requirement_allows_with_analytic(self):
        self.company.write({
            "od19_analytic_required_account_ids": [(6, 0, self.expense_account.ids)],
        })
        move = self._create_move(with_analytic=True)
        move.action_post()
        self.assertEqual(move.state, "posted")

    def test_journal_requirement_blocks_without_analytic(self):
        self.company.write({
            "od19_analytic_required_account_ids": [(6, 0, [])],
            "od19_analytic_require_journal_ids": [(6, 0, self.journal.ids)],
        })
        move = self._create_move(with_analytic=False)
        with self.assertRaises(UserError) as error:
            move.action_post()
        self.assertIn("Journal Items", str(error.exception))

    def test_message_aggregates_all_missing_lines(self):
        self.company.write({
            "od19_analytic_required_account_ids": [(6, 0, self.expense_account.ids)],
        })
        move = self.env["account.move"].create({
            "journal_id": self.journal.id,
            "company_id": self.company.id,
            "line_ids": [
                (0, 0, {
                    "name": "Expense A",
                    "account_id": self.expense_account.id,
                    "debit": 60,
                    "credit": 0,
                }),
                (0, 0, {
                    "name": "Expense B",
                    "account_id": self.expense_account.id,
                    "debit": 40,
                    "credit": 0,
                }),
                (0, 0, {
                    "name": "Cash",
                    "account_id": self.cash_account.id,
                    "debit": 0,
                    "credit": 100,
                }),
            ],
        })
        with self.assertRaises(UserError) as error:
            move.action_post()
        message = str(error.exception)
        self.assertIn("2 journal items", message)
        self.assertIn("\u2022", message)

    def test_analytic_clears_the_block(self):
        self.company.write({
            "od19_analytic_required_account_ids": [(6, 0, self.expense_account.ids)],
        })
        move = self._create_move(with_analytic=False)
        with self.assertRaises(UserError):
            move.action_post()
        move.line_ids.filtered(
            lambda line: line.account_id == self.expense_account
        ).write({
            "analytic_distribution": {str(self.analytic_account.id): 100.0},
        })
        move.action_post()
        self.assertEqual(move.state, "posted")
