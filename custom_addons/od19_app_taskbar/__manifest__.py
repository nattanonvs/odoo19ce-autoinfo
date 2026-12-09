# -*- coding: utf-8 -*-
{
    "name": "OD19 App Taskbar (แถบแอปแบบ Taskbar)",
    "version": "19.0.1.0.2",
    "summary": "แถบไอคอนแอปด้านล่างจอ สไตล์ Taskbar ของ Windows — "
    "ผู้ใช้เลือกได้เองว่าจะปักหมุดแอปใดไว้บนแถบ",
    "description": """
OD19 App Taskbar
================

แถบไอคอนแอปแบบ *Taskbar ของ Windows* ที่ตรึงไว้ด้านล่างของ Web Client:

* แสดงไอคอนแอปที่ผู้ใช้ **ปักหมุด** ไว้ (คลิกเดียวเปิดแอปได้ทันที)
* ปุ่ม **"แอปทั้งหมด"** เปิดหน้าต่างเลือก/ค้นหาแอป เพื่อปักหมุดหรือถอดหมุด
* คลิกขวาที่ไอคอน = ถอดหมุดอย่างรวดเร็ว
* ซ่อน/แสดงแถบได้ และจดจำสถานะไว้ในเบราว์เซอร์
* รายการที่ปักหมุดเก็บ **แยกตามผู้ใช้** (``res.users.od19_taskbar_apps``)

ไม่แตะ Odoo core — ทำงานผ่าน OWL component + registry ``main_components``
""",
    "author": "OD19",
    "category": "Productivity",
    "license": "LGPL-3",
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "od19_app_taskbar/static/src/js/od19_app_taskbar.js",
            "od19_app_taskbar/static/src/xml/od19_app_taskbar.xml",
            "od19_app_taskbar/static/src/css/od19_app_taskbar.css",
        ],
    },
    "icon": "/od19_app_taskbar/static/description/icon.svg",
    "installable": True,
    "application": False,
    "auto_install": False,
}
