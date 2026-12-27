# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

{
    "name": "OD19 Field Hints",
    "version": "19.0.1.6.0",
    "author": "OD19",
    "category": "Productivity",
    "summary": "ข้อความตัวอย่าง/คำแนะนำ/คำเตือนสีเทาในช่องกรอก และสัญญาณภาพเน้นช่องที่ต้องกรอกของ Odoo 19",
    "license": "LGPL-3",
    "depends": ["base_setup", "web"],
    "data": [
        "views/res_config_settings_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "od19_field_hints/static/src/scss/od19_field_hints.scss",
            "od19_field_hints/static/src/js/od19_field_hints.js",
            "od19_field_hints/static/src/js/required_ux.js",
            "od19_field_hints/static/src/xml/required_ux.xml",
            "od19_field_hints/static/src/js/readiness_indicator.js",
            "od19_field_hints/static/src/xml/readiness_indicator.xml",
        ],
    },
    "icon": "/od19_field_hints/static/description/icon.svg",
    "installable": True,
    "application": False,
    "auto_install": False,
}
