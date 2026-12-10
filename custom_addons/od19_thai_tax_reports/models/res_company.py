# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import fields, models
from odoo.exceptions import UserError


class ResCompany(models.Model):
    _inherit = "res.company"

    od19_enforce_86_4_validation = fields.Boolean(
        string="Validate full tax invoice items (Section 86/4)",
        default=True,
        help="When enabled, the system verifies that the full-form output tax invoice (sold to a legal entity with a tax identification number) contains all 8 required items under Section 86/4 of the Revenue Code before allowing the document to be posted",
    )

    od19_ewht_enabled = fields.Boolean(
        string="e-Withholding Tax (e-WHT)",
        help="Remit e-Withholding Tax via the bank for this company",
    )
    od19_ewht_mode = fields.Selection(
        [("mock", "Mock (ทดสอบ)"), ("live", "Live (ธนาคาร)")],
        string="e-WHT Submission Channel",
        default="mock",
        required=True,
        help="Mock responds within the system and is the default until the bank's API contract is available; Live sends data to the real endpoint",
    )
    od19_ewht_endpoint = fields.Char(
        string="e-WHT Bank Endpoint",
        help="Base URL of the bank's e-Withholding Tax service",
    )
    od19_ewht_provider_id = fields.Char(
        string="e-WHT Service Provider ID",
        help="Service Provider ID issued by the bank to this company",
    )

    od19_deferred_tax_asset_account_id = fields.Many2one(
        "account.account",
        string="Deferred Tax Asset Account (DTA)",
        domain="[('internal_group', '=', 'asset')]",
        help="Account used to record deferred income tax assets (TAS 12)",
    )
    od19_deferred_tax_liability_account_id = fields.Many2one(
        "account.account",
        string="Deferred Tax Liability Account (DTL)",
        domain="[('internal_group', '=', 'liability')]",
        help="Account used to record deferred income tax liabilities (TAS 12)",
    )
    od19_deferred_tax_expense_account_id = fields.Many2one(
        "account.account",
        string="Deferred Tax Expense Account",
        domain="[('internal_group', '=', 'expense')]",
        help="Account used to record deferred income tax expense/income (TAS 12)",
    )
    od19_deferred_tax_journal_id = fields.Many2one(
        "account.journal",
        string="Deferred tax journal",
        domain="[('type', '=', 'general')]",
        help="Journal used to record deferred income tax entries (leave blank; the system uses the first general journal)",
    )
    od19_deferred_tax_rate = fields.Float(
        string="Deferred Income Tax Rate (%)",
        default=20.0,
        digits=(5, 2),
        help="Corporate income tax rate used to calculate deferred tax (default 20%)",
    )

    def _od19_ewht_check_enabled(self):
        """Raise when this company has not enabled the e-Withholding feature.

        ``od19_ewht_enabled`` is the single switch of the e-WHT submission: it
        guards the creation of submissions and every step of their lifecycle,
        so nothing can be filed for a company that never opted in.
        """
        self.ensure_one()
        if not self.od19_ewht_enabled:
            raise UserError(
                self.env._(
                    "e-Withholding Tax is not enabled for company %s. Enable it "
                    "in the company settings before filing withholding records.",
                    self.display_name,
                )
            )
