# -*- coding: utf-8 -*-
{
    "name": "OD19 TA Portal (พอร์ทัลลูกค้า ATG)",
    "author": "OD19",
    "version": "19.0.1.0.0",
    "category": "Services/After-Sales",
    "summary": "พอร์ทัลลูกค้าสำหรับทะเบียน ATG — ลูกค้าเห็นไซต์/ถัง/อุปกรณ์ของตน "
    "รายงาน ATG coverage สร้างคำขอ service และดูประวัติ/export",
    "description": """
OD19 TA Portal (พอร์ทัลลูกค้า ATG)
==================================

ต่อยอดจาก ``od19_ta_asset`` (ทะเบียน) และ ``od19_ta_service`` (งานบริการ)
เพื่อเปิดให้ **ลูกค้า (portal user)** เข้าถึงข้อมูลของตัวเองได้โดยไม่ต้องมีสิทธิ์หลังบ้าน:

* ``/my/assets`` — ไซต์ (Plant) ของลูกค้า + ถัง + อุปกรณ์ ATG (read-only)
* ``/my/assets/<plant>`` — รายละเอียดไซต์ + ประวัติงานบริการย้อนหลัง
* ``/my/assets/coverage`` — รายงาน ATG coverage ต่อไซต์
* ``/my/assets/<plant>/request`` — สร้างคำขอ service (``helpdesk.ticket``)
* ``/my/assets/export`` — export ทะเบียนอุปกรณ์ / ประวัติงาน (CSV)

.. note:: ไม่แตะ Odoo core และไม่แตะ ``third_party/oca/``
    ลูกค้าเห็นได้เฉพาะข้อมูลของบริษัทตนเอง (ผูก ``res.partner``) ผ่าน record rules
    และ owner domain ในทุก query ของคอนโทรลเลอร์
    """,
    "depends": [
        "od19_ta_asset",
        "od19_ta_service",
        "portal",
    ],
    "data": [
        "security/od19_ta_portal_security.xml",
        "security/ir.model.access.csv",
        "views/portal_templates.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "icon": "/od19_ta_portal/static/description/icon.svg",
}
