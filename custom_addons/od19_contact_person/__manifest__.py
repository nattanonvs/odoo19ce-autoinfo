{
    "name": "OD19 Contact Person",
    "version": "19.0.1.0.0",
    "author": "TRAE",
    "depends": ["base", "sale", "purchase", "stock", "account", "od19_contacts_partner_roles"],
    "data": [
        "views/sale_order_views.xml",
        "views/purchase_order_views.xml",
        "views/stock_picking_views.xml",
        "views/account_move_views.xml",
    ],
    "installable": True,
    "license": "LGPL-3",
}
