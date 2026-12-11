# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

{
    "name": "OD19 Delivery Instruction (คำสั่งส่งของ)",
    "version": "19.0.1.1.0",
    "category": "Sales",
    "summary": "Sales delivery instruction (คำสั่งส่งของ) linking sale orders to "
               "inventory execution and billing.",
    "author": "TRAE",
    "license": "LGPL-3",
    "depends": [
        "sale_management",
        "stock",
        "sale_stock",
        "od19_sales_project_context",
        "od19_billing_request",
        "od19_validation",
    ],
    "data": [
        "security/od19_delivery_instruction_security.xml",
        "security/ir.model.access.csv",
        "data/od19_delivery_instruction_data.xml",
        "views/hr_department_views.xml",
        "views/delivery_instruction_views.xml",
        "views/delivery_instruction_reason_views.xml",
        "views/sale_order_views.xml",
        "views/stock_picking_views.xml",
        "views/delivery_instruction_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "od19_delivery_instruction/static/src/js/od19_delivery_button.js",
            "od19_delivery_instruction/static/src/xml/od19_delivery_button.xml",
            "od19_delivery_instruction/static/src/scss/od19_delivery_button.scss",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
