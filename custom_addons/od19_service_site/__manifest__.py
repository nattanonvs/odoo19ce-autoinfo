# -*- coding: utf-8 -*-
{
    "name": "OD19 Service — Site & Root Cause (Service Core)",
    "author": "OD19",
    "version": "19.0.1.0.0",
    "category": "Services/Service Center",
    "summary": "Site master (Customer -> Site -> Project) และ Root Cause master "
    "สำหรับงานบริการ — ส่วนฐานของ Service Core",
    "description": """
OD19 Service — Site & Root Cause (Service Core)
===============================================

ส่วนฐาน (PHASE 1 · SERVICE CORE) ของ workflow บริการแบบครบวงจร
(Customer -> Site -> Project -> Equipment -> Maintenance)

* ``service.site``        — โมเดลต้นทางของสถานที่ (1 Site = 1 Project, 1 Customer : N Site)
* ``service.root.cause``  — root cause แบบมีลำดับชั้น (ใช้วิเคราะห์ Recurring Failure)

.. note:: ไม่แก้ Odoo core · ใช้การสืบทอด (inherit) เท่านั้น · ฟิลด์ทั้งหมดเป็น
    การเพิ่ม (additive) ไม่มีการเปลี่ยนชื่อ/ลบของเดิม · เมนูเกาะใต้รากเดียว
    ``od19_sc_core.menu_od19_sc_root`` (Service Center)
""",
    "depends": [
        "od19_sc_core",
        "mail",
        "project",
    ],
    "data": [
        "data/sequence.xml",
        "security/od19_service_security.xml",
        "security/ir.model.access.csv",
        "security/od19_service_record_rules.xml",
        "views/service_site_views.xml",
        "views/service_root_cause_views.xml",
        "views/service_menus.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "icon": "/od19_service_site/static/description/icon.svg",
}
