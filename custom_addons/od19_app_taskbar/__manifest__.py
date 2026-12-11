# -*- coding: utf-8 -*-
{
    "name": "OD19 App Taskbar (แถบแอปแบบ Taskbar)",
    "version": "19.0.1.1.0",
    "summary": "แถบไอคอนแอปด้านล่างจอ สไตล์ Taskbar ของ Windows — "
    "ผู้ใช้เลือกได้เองว่าจะปักหมุดแอปใดไว้บนแถบ พร้อมช่องค้นหาข้อมูลในเมนูปัจจุบัน",
    "description": """
OD19 App Taskbar
================

แถบไอคอนแอปแบบ *Taskbar ของ Windows* ที่ตรึงไว้ด้านล่างของ Web Client:

* แสดงไอคอนแอปที่ผู้ใช้ **ปักหมุด** ไว้ (คลิกเดียวเปิดแอปได้ทันที)
* ปุ่ม **"แอปทั้งหมด"** เปิดหน้าต่างเลือก/ค้นหาแอป เพื่อปักหมุดหรือถอดหมุด
* คลิกขวาที่ไอคอน = ถอดหมุดอย่างรวดเร็ว
* ซ่อน/แสดงแถบได้ และจดจำสถานะไว้ในเบราว์เซอร์
* **ช่องค้นหาข้อมูล** ชิดขวาของแถบ — ค้นเฉพาะข้อมูลในเมนูปัจจุบัน (ไม่ค้นข้ามเมนู)
  * รองรับ 2 รูปแบบ: **ฝังบนแถบ** และ **ปุ่มขยาย**
  * ผลลัพธ์ **จัดกลุ่มตามประเภทข้อมูล** พร้อมป้ายเปลี่ยนขอบเขตการค้นหาได้
  * กำหนดขอบเขตได้เองที่ Settings ▸ Technical ▸ ขอบเขตการค้นหาแถบแอป
* รายการที่ปักหมุดเก็บ **แยกตามผู้ใช้** (``res.users.od19_taskbar_apps``)

ไม่แตะ Odoo core — ทำงานผ่าน OWL component + registry ``main_components``
""",
    "author": "OD19",
    "category": "Productivity",
    "license": "LGPL-3",
    "depends": ["web"],
    "data": [
        "security/ir.model.access.csv",
        "views/od19_taskbar_search_scope_views.xml",
    ],
    "post_init_hook": "post_init_hook",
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
