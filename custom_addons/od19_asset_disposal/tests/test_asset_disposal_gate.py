# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAssetDisposalGate(AccountTestInvoicingCommon):
    """Server-side gate that prevents disposing an asset without a reason
    and reports the current state when disposal is not allowed."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.asset_model = cls.env["account.asset"]
        cls.asset_account = cls.company_data["default_account_assets"]
        cls.profile = cls.env["account.asset.profile"].create(
            {
                "name": "IT Equipment - 3 Years",
                "account_asset_id": cls.asset_account.id,
                "account_depreciation_id": cls.asset_account.id,
                "account_expense_depreciation_id": cls.company_data[
                    "default_account_expense"
                ].id,
                "account_residual_value_id": cls.company_data[
                    "default_account_expense"
                ].id,
                "journal_id": cls.company_data["default_journal_misc"].id,
                "method_time": "year",
                "method_number": 3,
                "method_period": "year",
                "open_asset": True,
            }
        )
        cls.asset_account.asset_profile_id = cls.profile.id

    def _create_open_asset(self):
        bill = (
            self.env["account.move"]
            .with_context(check_move_validity=False)
            .create(
                {
                    "move_type": "in_invoice",
                    "invoice_date": fields.Date.context_today(self.env.user),
                    "partner_id": self.partner_a.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "Laptop",
                                "quantity": 1.0,
                                "price_unit": 1000.0,
                                "account_id": self.asset_account.id,
                            }
                        )
                    ],
                }
            )
        )
        bill.action_post()
        asset = self.asset_model.search([])
        self.assertEqual(len(asset), 1)
        return asset

    def test_dispose_without_reason_is_blocked(self):
        """Disposing without a reason must be blocked with an actionable msg."""
        asset = self._create_open_asset()
        asset.od19_disposal_reason = False
        with self.assertRaises(UserError) as cm:
            asset.action_dispose()
        message = str(cm.exception)
        self.assertIn("Go to", message)
        self.assertIn("Disposal Reason", message)
        self.assertIn("enter the reason for disposing this asset", message)
        self.assertEqual(asset.state, "open")
        self.assertFalse(asset.od19_disposal_move_id)

    def test_dispose_with_reason_succeeds(self):
        """Disposing with a reason records the disposal and the journal entry."""
        asset = self._create_open_asset()
        asset.od19_disposal_reason = "End of useful life"
        asset.action_dispose()
        self.assertEqual(asset.state, "disposed")
        self.assertTrue(asset.od19_disposal_move_id)

    def test_dispose_wrong_state_reports_current_state(self):
        """Disposing an asset in a non-disposable state must report the
        current state in the message."""
        asset = self.asset_model.create(
            {
                "name": "Standalone",
                "profile_id": self.profile.id,
                "purchase_value": 1000.0,
                "date_start": fields.Date.context_today(self.env.user),
            }
        )
        asset.od19_disposal_reason = "n/a"
        asset.state = "draft"
        label = dict(asset._fields["state"].selection).get(asset.state, asset.state)
        with self.assertRaises(UserError) as cm:
            asset.action_dispose()
        message = str(cm.exception)
        self.assertIn("Cannot dispose this asset", message)
        self.assertIn(label, message)
