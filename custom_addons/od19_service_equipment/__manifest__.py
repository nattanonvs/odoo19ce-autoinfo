# -*- coding: utf-8 -*-
{
    "name": "OD19 Service — Equipment Master (Service Core)",
    "author": "OD19",
    "version": "19.0.1.0.0",
    "category": "Services/Service Center",
    "summary": "ขยาย maintenance.equipment ให้เป็น Equipment Master ของงานบริการ "
    "(ประเภท/สถานะ/กรรมสิทธิ์/ลูกค้า-สถานที่-โปรเจกต์/ลำดับชั้น/ข้อมูลเทคนิค/ประกัน-สัญญา)",
    "description": """
OD19 Service — Equipment Master (Service Core)
==============================================

ชั้นขยาย *อุปกรณ์* ของงานบริการ (PHASE 1 · SERVICE CORE) — ทุกอย่างเป็น
การเพิ่ม (additive) บน ``maintenance.equipment`` (core) โดยใช้ของเดิมให้ครบก่อน

* **ประเภท/สถานะ** — ใช้ ``od19_asset_class`` (od19_asset_registry:
  company/customer/third_party) เป็นชั้นจำแนกอุปกรณ์ ไม่สร้างซ้ำ ·
  ``equipment_status`` (draft..disposed) แยกจาก stage ของใบงานซ่อม
* **กรรมสิทธิ์** — ``ownership_type`` + ``owner_partner_id`` +
  ``acquisition_type`` + ``lease_reference`` + วันที่เริ่ม/สิ้นสุดความเป็นเจ้าของ
* **ลูกค้า/สถานที่/โปรเจกต์** — ``customer_id`` / ``site_id`` (service.site) /
  ``project_id`` / ``end_user_id`` ฯลฯ บังคับความสอดคล้อง Customer↔Site↔Project
  ที่ระดับ Python (ไม่พึ่ง UI)
* **ภายในบริษัท** — ``department_id`` / ``employee_id`` /
  ``internal_location_id`` (service.site) / ``custodian_id`` /
  ``asset_id`` (ใช้ฟิลด์ที่มีอยู่แล้วใน ``od19_asset_loan``)
* **ลำดับชั้น** — ``parent_equipment_id`` / ``child_equipment_ids``
  พร้อมกัน cycle/self-parent/ต่าง Site ที่ระดับ Python
* **ข้อมูลเทคนิค** — IP/MAC/firmware/protocol/criticality ฯลฯ
* **ประกัน/สัญญา** — ``warranty_start_date`` + ใช้ ``warranty_date`` (core) เป็น
  วันหมดอายุ + ``warranty_status`` (คำนวณ) และ ``service_contract_id`` →
  ``contract.contract`` (เฉพาะที่เป็นสัญญาบริการ ``is_service_contract``)
* **มาสเตอร์ใหม่** ``service.level`` (SLA: response/resolution)

.. note:: ไม่แก้ Odoo core · ใช้ ``_inherit`` เท่านั้น · ไม่เปลี่ยนชื่อ/ลบของเดิม ·
    ไม่เพิ่ม record rule global บน ``maintenance.equipment`` (จะซ่อนอุปกรณ์บริษัท) ·
    เมนู TA ที่มีอยู่ยังคงเดิม — ที่นี่เพิ่มเฉพาะ *ทางลัด* ใต้ Service Center
""",
    "depends": [
        "od19_sc_core",
        "od19_service_site",
        "od19_service_contract",
        "od19_asset_registry",
        "od19_asset_loan",
        "od19_ta_asset",
        "maintenance",
        "mail",
        "project",
        "product",
        "hr",
        "analytic",
    ],
    "data": [
        "data/sequence.xml",
        "security/ir.model.access.csv",
        "views/maintenance_equipment_views.xml",
        "views/od19_ta_plant_views.xml",
        "views/service_equipment_menus.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "icon": "/od19_service_equipment/static/description/icon.svg",
}
