# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestCancelReasonActionable(AccountTestInvoicingCommon):
    """Actionable guards: cancel-reason wizard + BOT URL button."""

    def _draft_move(self, **extra):
        return self.env["account.move"].create(
            dict(
                {
                    "journal_id": self.company_data["default_journal_misc"].id,
                    "line_ids": [
                        (
                            0,
                            0,
                            {
                                "name": "test",
                                "account_id": self.company_data[
                                    "default_account_expense"
                                ].id,
                                "debit": 10.0,
                            },
                        ),
                        (
                            0,
                            0,
                            {
                                "name": "test",
                                "account_id": self.company_data[
                                    "default_account_revenue"
                                ].id,
                                "credit": 10.0,
                            },
                        ),
                    ],
                },
                **extra,
            )
        )

    def test_cancel_requires_selection(self):
        wizard = self.env["od19.account.move.cancel.reason"].create(
            {"reason": "duplicate entry"}
        )
        with self.assertRaises(UserError) as error:
            wizard.action_confirm()
        message = str(error.exception)
        self.assertIn("no journal entries are selected", message)
        self.assertIn("Go to", message)

    def test_cancel_requires_reason_text(self):
        move = self._draft_move()
        wizard = self.env["od19.account.move.cancel.reason"].create(
            {"reason": "   ", "move_ids": [(6, 0, [move.id])]}
        )
        with self.assertRaises(UserError) as error:
            wizard.action_confirm()
        message = str(error.exception)
        self.assertIn("cancel reason is empty", message)
        self.assertIn("Go to", message)

    def test_bot_url_action_requires_url(self):
        move = self._draft_move()
        move.company_id.od19_bot_url = False
        with self.assertRaises(UserError) as error:
            move.action_open_bot_url()
        message = str(error.exception)
        self.assertIn("BOT", message)
        self.assertIn("Go to", message)
