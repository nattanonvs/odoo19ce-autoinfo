{
    "name": "OD19 Web Navigation (Back / Forward)",
    "version": "19.0.1.2.0",
    "summary": "Back / Forward history buttons next to the Home Menu in the Odoo 19 backend NavBar (Liquid Glass style), with Alt+← / Alt+→ shortcuts",
    "author": "The Auto-Info Co., Ltd.",
    "website": "https://www.auto-info.co.th",
    "license": "LGPL-3",
    "category": "Productivity",
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "od19_web_navigation/static/src/js/od19_nav_history.js",
            "od19_web_navigation/static/src/js/od19_nav_buttons.js",
            "od19_web_navigation/static/src/xml/od19_nav_buttons.xml",
            "od19_web_navigation/static/src/css/od19_nav_buttons.css",
        ],
    },
    "icon": "/od19_web_navigation/static/description/icon.svg",
    "installable": True,
    "application": False,
    "auto_install": False,
}
