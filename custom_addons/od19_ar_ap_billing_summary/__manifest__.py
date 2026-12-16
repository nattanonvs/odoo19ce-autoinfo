{
    "name": "OD19 AR / AP Billing Summary",
    "version": "19.0.1.2.0",
    "author": "TRAE",
    "summary": "Compare billable sale and purchase amounts in one place",
    "depends": [
        "sale_management",
        "purchase",
        "account",
        "od19_dashboard",
        # Provides sale.order.od19_project_id and (transitively) the project
        # department / job number / project type used by the summary view.
        "od19_sales_project_context",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/report_ar_ap_billing_summary_views.xml",
        "views/ar_ap_billing_summary_wizard_views.xml",
        "data/ar_ap_billing_summary_dashboard_data.xml",
    ],
    "installable": True,
    "license": "LGPL-3",
}
