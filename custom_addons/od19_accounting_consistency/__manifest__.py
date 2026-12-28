# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    "name": "OD19 Accounting Consistency",
    "version": "19.0.1.0.0",
    "summary": "Guard the arithmetic of journals: line sums against the "
    "document totals, and the paid amount against the invoice residual "
    "(minus withholding tax)",
    "author": "OD19",
    "category": "Accounting",
    "depends": ["account", "od19_validation"],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "auto_install": False,
}
