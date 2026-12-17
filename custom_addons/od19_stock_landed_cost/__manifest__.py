{
    "name": "OD19 Stock Landed Cost",
    "version": "19.0.1.0.0",
    "summary": "Analytic allocation on landed cost lines and organisation setup",
    "author": "OD19",
    "category": "Inventory/Inventory",
    "license": "LGPL-3",
    "depends": ["stock_landed_costs", "analytic"],
    "data": [
        "views/stock_landed_cost_views.xml",
        "data/od19_stock_landed_cost_data.xml",
    ],
    "installable": True,
    "application": False,
}
