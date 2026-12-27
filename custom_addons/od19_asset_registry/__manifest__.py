# -*- coding: utf-8 -*-
{
    "name": "OD19 Asset Registry (ทะเบียนชั้นความเป็นเจ้าของสินทรัพย์)",
    "author": "OD19",
    "version": "19.0.1.0.2",
    "category": "Services/Maintenance",
    "summary": "ชั้นความเป็นเจ้าของบน maintenance.equipment — กันอุปกรณ์บริการ/ของลูกค้า "
    "ไปปนกับสินทรัพย์ถาวรของบริษัท (account.asset)",
    "description": """
OD19 Asset Registry (ทะเบียนชั้นความเป็นเจ้าของสินทรัพย์)
========================================================

โมดูล *ฐานกลาง* ที่ติดป้าย "ชั้นความเป็นเจ้าของ" (Asset Class) ให้ทุกรายการใน
``maintenance.equipment`` เพื่อกำหนดขอบเขตว่าอะไร "เชื่อมบัญชีได้" และอะไร
ห้ามเชื่อม:

* ``company`` — ทรัพย์สินของบริษัท (เชื่อม ``account.asset`` ได้)
* ``customer`` — อุปกรณ์ของลูกค้า/ในความดูแล (ห้ามเชื่อม ``account.asset``)
* ``third_party`` — ของผู้ขาย/บุคคลที่สาม (ห้ามเชื่อม ``account.asset``)

ใช้เป็น *ฐาน* ให้ทั้งฝั่งบริการ (ทะเบียนอุปกรณ์ ATG / Service Center) และฝั่งบัญชี
(``od19_asset_loan``) ใช้อ้างอิงร่วมกัน — ไม่ต้องพึ่งพากันข้ามโดเมน

.. note:: ไม่แตะ Odoo core และไม่แตะ ``third_party/oca/``
    ไม่มีการสร้าง record rule แบบ global บน ``maintenance.equipment``
    (จะไปซ่อนอุปกรณ์ของบริษัทจากพนักงาน maintenance) — การแยกมุมมองทำผ่าน
    domain ของ action/view แทน
    """,
    "depends": [
        "maintenance",
        "mail",
    ],
    "data": [
        "views/maintenance_equipment_views.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "icon": "/od19_asset_registry/static/description/icon.svg",
}
