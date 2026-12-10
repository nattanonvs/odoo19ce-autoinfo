# -*- coding: utf-8 -*-
{
    "name": "OD19 Service Center — Template 02 (SD)",
    "author": "OD19",
    "version": "19.0.1.0.1",
    "category": "Services/Service Center",
    "summary": "เทมเพลต 02 (แผนก SD): SD Service Desk & Ticket Resolution Monitoring — "
    "เมนู · ฟิลด์ · ธีม · สูตรคุณภาพการแก้ไข · การเชื่อมต่อ สำหรับ Service Center",
    "description": """
OD19 Service Center — Template 02 (SD)
======================================

Designed Template ชุดที่สองของแพลตฟอร์ม AutoInfo Service Center (ASC)
ตามข้อเสนอ ``docs/superpowers/specs/2026-11-26-od19-service-center-configurable-platform-proposal.md``

* **Department:** SD
* **Designed Template:** 02 (code ``SD-02``)
* **Design Header Name:** SD Service Desk & Ticket Resolution Monitoring

เทมเพลตนี้เป็น *ข้อมูล* ทั้งหมด (od19.sc.template + 5 มิติ) — ไม่แก้ Odoo core
ติดตั้งแล้ว apply อัตโนมัติผ่าน ``post_init_hook`` ให้กลายเป็นของจริง
(``ir.ui.menu`` · ``ir.model.fields`` · ``ir.asset`` · ``ir.cron``) และยัง
แก้ไข/ออกแบบต่อได้จากหน้าจอ Designer ของ ``od19_sc_designer``

พิสูจน์แนวคิด "แผนกใหม่ = ออกแบบผ่านหน้าจอ": เทมเพลต 02 ใช้โครงเดียวกับ
เทมเพลต 01 แต่เปลี่ยนปลายทางเป็น ``helpdesk.ticket`` (OCA) โดยไม่ต้องเขียนโค้ดใหม่

มิติทั้ง 5
---------
* **เมนู** — งานบริการ · ทีม · หมวดหมู่ · การติดตามการแก้ไข · ลูกค้า · Service Designer
* **ฟิลด์** — SLA · ระดับการยกระดับ · สาเหตุราก · คะแนนการแก้ไข · ป้ายงาน · โซนดูแลทีม
* **ดีไซน์** — Liquid Glass (design tokens) + header แบรนด์ (โทน teal)
* **สูตร** — คะแนนการแก้ไขปัญหา · ป้ายงานบริการ (Scheduled)
* **การเชื่อมต่อ** — push snapshot งานไปยังระบบเดิม (API) + webhook ขาเข้า
""",
    "depends": [
        "od19_sc_core",
        "helpdesk_mgmt",
    ],
    "data": [
        "data/od19_sc_sd_template.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "icon": "/od19_sc_sd/static/description/icon.svg",
}
