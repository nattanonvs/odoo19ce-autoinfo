# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    "name": "OD19 Partner Deduplication",
    "version": "19.0.1.0.0",
    "summary": "Prevent duplicate customers/vendors with Thai Tax-ID identity "
    "keys, live warnings, an override trail and a merge helper",
    "author": "OD19",
    "category": "Contacts",
    "depends": ["base", "od19_validation", "od19_partner_thai_fields"],
    "data": [
        "views/res_partner_views.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "auto_install": False,
}
