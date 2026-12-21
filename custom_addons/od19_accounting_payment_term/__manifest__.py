# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
{
    "name": "OD19 Accounting - Payment Term Side & Due Formula",
    "version": "19.0.1.0.0",
    "summary": "Split payment terms by side (receivable / payable) and let the "
    "due date be driven by an editable, sandboxed formula",
    "author": "OD19",
    "category": "Accounting/Accounting",
    "license": "LGPL-3",
    "depends": ["account", "od19_accounting_date_formula"],
    "data": [
        "views/account_payment_term_views.xml",
    ],
    "installable": True,
    "application": False,
}
