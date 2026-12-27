# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

{
    "name": "OD19 Document Pull",
    "version": "19.0.1.5.0",
    "author": "OD19",
    "category": "Accounting",
    "summary": "Central mechanism to pull source document lines into a "
    "destination form, with lineage-based removal and confirmation.",
    "license": "LGPL-3",
    "depends": [
        "account",
        "sale_management",
        "purchase",
        "purchase_stock",
        "purchase_request",
        "od19_purchase_wizards",
        # Layer 4 audit reads the order-vs-invoiced figures from the AR / AP
        # billing summary to flag documents that were billed above their value.
        "od19_ar_ap_billing_summary",
    ],
    "data": [
        "security/ir.model.access.csv",
        "wizards/od19_document_pull_wizard_views.xml",
        "wizards/od19_picking_assign_source_views.xml",
        "views/account_move_views.xml",
        "views/purchase_order_views.xml",
        "views/stock_picking_views.xml",
        "views/od19_lineage_audit_views.xml",
        "report/grni_report_views.xml",
    ],
    "installable": True,
    "application": False,
    "icon": "/od19_document_pull/static/description/icon.svg",
}
