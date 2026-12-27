# -*- coding: utf-8 -*-
{
    "name": "OD19 Service Center — Template 04 (HR)",
    "author": "OD19",
    "version": "19.0.1.0.1",
    "category": "Services/Service Center",
    "summary": "เทมเพลต 04 (แผนก HR): HR Service Desk & Workforce Analytics — "
    "เมนู · ฟิลด์ · ธีม · สูตรคะแนนพนักงาน · การเชื่อมต่อ สำหรับ Service Center",
    "description": """
OD19 Service Center — Template 04 (HR)
======================================

Designed Template ชุดที่สี่ของแพลตฟอร์ม AutoInfo Service Center (ASC)
ตามข้อเสนอ ``docs/superpowers/specs/2026-11-26-od19-service-center-configurable-platform-proposal.md``

* **Department:** HR
* **Designed Template:** 04 (code ``HR-04``)
* **Design Header Name:** HR Service Desk & Workforce Analytics

เทมเพลตนี้เป็น *ข้อมูล* ทั้งหมด (od19.sc.template + 5 มิติ) — ไม่แก้ Odoo core
ติดตั้งแล้ว apply อัตโนมัติผ่าน ``post_init_hook`` ให้กลายเป็นของจริง
(``ir.ui.menu`` · ``ir.model.fields`` · ``ir.asset`` · ``ir.cron``) และยัง
แก้ไข/ออกแบบต่อได้จากหน้าจอ Designer ของ ``od19_sc_designer``

พิสูจน์แนวคิด "แผนกใหม่ = ออกแบบผ่านหน้าจอ": เทมเพลต 04 ใช้โครงเดียวกับ
เทมเพลต 01/02/03 แต่เปลี่ยนปลายทางเป็นโมเดลมาตรฐาน Odoo ``hr.employee`` /
``hr.department`` (โมดูล HR ขององค์กร) โดยไม่ต้องเขียนโค้ดใหม่

มิติทั้ง 5
---------
* **เมนู** — พนักงาน · แผนก · ตำแหน่งงาน · พนักงานทั้งหมด · การวิเคราะห์กำลังคน · Service Designer
* **ฟิลด์** — คะแนนพนักงาน · ขั้นตอน onboarding · สิทธิ์รับตรา · วันทบทวนถัดไป ·
  ป้ายพนักงาน · ศูนย์ต้นทุน · เป้าอัตรากำลัง
* **ดีไซน์** — Liquid Glass (design tokens) + header แบรนด์ (โทน emerald)
* **สูตร** — คะแนนพนักงาน · ป้ายพนักงาน (Scheduled)
* **การเชื่อมต่อ** — push snapshot พนักงานไปยังระบบเดิม (API) + webhook ขาเข้า
""",
    "depends": [
        "od19_sc_core",
        "hr",
    ],
    "data": [
        "data/od19_sc_hr_template.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "icon": "/od19_sc_hr/static/description/icon.svg",
}
