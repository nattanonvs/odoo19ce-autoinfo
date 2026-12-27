{
    "name": "OD19 Sales - Customer Reference Date",
    "author": "OD19",
    "version": "19.0.1.2.0",
    "category": "Sales",
    "summary": "Record the date of the customer reference (purchase order "
               "confirmation number) and print it beside the reference on "
               "quotations, sale orders, delivery slips and invoices.",
    "depends": [
        "sale",
        "sale_stock",
        "account",
    ],
    "data": [
        "views/sale_order_views.xml",
        "views/account_move_views.xml",
        "report/sale_order_report_inherit.xml",
        "report/stock_delivery_report_inherit.xml",
        "report/account_invoice_report_inherit.xml",
    ],
    "installable": True,
    "license": "LGPL-3",
}
