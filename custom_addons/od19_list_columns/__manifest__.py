{
    "name": "OD19 · List Column Manager",
    "version": "19.0.1.0.0",
    "summary": "เพิ่ม/จัดการคอลัมน์ (dynamic columns) ได้ทุก List View และบันทึกค่าต่อผู้ใช้",
    "author": "OD19",
    "category": "Productivity",
    "license": "LGPL-3",
    "depends": ["base_setup", "web"],
    "data": [
        "security/ir.model.access.csv",
    ],
    "assets": {
        "web.assets_backend": [
            "od19_list_columns/static/src/scss/od19_list_columns.scss",
            "od19_list_columns/static/src/js/column_manager.js",
            "od19_list_columns/static/src/xml/column_manager.xml",
            "od19_list_columns/static/src/js/od19_list_columns.js",
        ],
    },
    "icon": "/od19_list_columns/static/description/icon.svg",
    "installable": True,
    "application": False,
    "auto_install": False,
}
