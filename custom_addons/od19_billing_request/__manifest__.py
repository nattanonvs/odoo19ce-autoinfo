# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

{
    "name": "OD19 Billing Request (คำขอเปิดบิลกลาง)",
    "version": "19.0.1.8.0",
    "category": "Accounting",
    "summary": "Unified AR/AP billing request from IN/OUT/SO/PO",
    "author": "TRAE",
    "license": "LGPL-3",
    "depends": [
        "sale_management",
        "purchase",
        "stock",
        "account",
        "hr",
        "od19_sales_billing_evidence",
        "od19_document_pull",
        "od19_validation",
    ],
    "data": [
        "security/od19_billing_request_security.xml",
        "security/ir.model.access.csv",
        "data/od19_billing_request_data.xml",
        "views/hr_department_views.xml",
        "views/billing_request_views.xml",
        "views/stock_picking_views.xml",
        "views/sale_order_views.xml",
        "views/purchase_order_views.xml",
        "views/product_views.xml",
        "views/billing_request_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "od19_billing_request/static/src/js/od19_billing_button.js",
            "od19_billing_request/static/src/xml/od19_billing_button.xml",
            "od19_billing_request/static/src/scss/od19_billing_button.scss",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
    "icon": "/od19_billing_request/static/description/icon.svg",
}
