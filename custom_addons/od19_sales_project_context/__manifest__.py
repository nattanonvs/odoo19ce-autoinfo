{
    "name": "OD19 Sales Project Context",
    "author": "OD19",
    "version": "19.0.1.4.0",
    "depends": [
        "sale_management",
        "sale_project",
        "mail",
        "od19_contacts_partner_roles",
        "od19_project_analytic",
        "od19_project_enhanced",
        # Owns ``project.project.od19_project_type`` (NOT NULL). Without this
        # dependency our tests may run before the field is registered, and any
        # project creation would violate the not-null constraint.
        "od19_project_document_sequence",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/project_context_views.xml",
        "views/sale_order_project_quick_create_views.xml",
        "views/sale_order_views.xml",
        "views/sale_order_pnl_analysis_views.xml",
    ],
    "installable": True,
    "license": "LGPL-3",
    "icon": "/od19_sales_project_context/static/description/icon.svg",
}
