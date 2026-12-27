# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    "name": "OD19 Reference Guard",
    "version": "19.0.1.0.0",
    "summary": "Central registry + validation for reference fields across forms "
    "(format and uniqueness, per company or global)",
    "author": "OD19",
    "category": "Technical",
    "depends": ["base", "od19_validation"],
    "data": [
        "security/ir.model.access.csv",
        "data/od19_reference_rule_data.xml",
        "views/od19_reference_rule_views.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "auto_install": False,
}
