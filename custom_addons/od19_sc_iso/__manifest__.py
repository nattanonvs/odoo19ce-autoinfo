# -*- coding: utf-8 -*-
{
    "name": "OD19 Service Center — Template 03 (ISO)",
    "author": "OD19",
    "version": "19.0.1.0.1",
    "category": "Services/Service Center",
    "summary": "เทมเพลต 03 (แผนก ISO): ISO Document Control & Compliance Monitoring — "
    "เมนู · ฟิลด์ · ธีม · สูตรคะแนนการตรวจทาน · การเชื่อมต่อ สำหรับ Service Center",
    "description": """
OD19 Service Center — Template 03 (ISO)
=======================================

Designed Template ชุดที่สามของแพลตฟอร์ม AutoInfo Service Center (ASC)
ตามข้อเสนอ ``docs/superpowers/specs/2026-11-26-od19-service-center-configurable-platform-proposal.md``

* **Department:** ISO
* **Designed Template:** 03 (code ``ISO-03``)
* **Design Header Name:** ISO Document Control & Compliance Monitoring

เทมเพลตนี้เป็น *ข้อมูล* ทั้งหมด (od19.sc.template + 5 มิติ) — ไม่แก้ Odoo core
ติดตั้งแล้ว apply อัตโนมัติผ่าน ``post_init_hook`` ให้กลายเป็นของจริง
(``ir.ui.menu`` · ``ir.model.fields`` · ``ir.asset`` · ``ir.cron``) และยัง
แก้ไข/ออกแบบต่อได้จากหน้าจอ Designer ของ ``od19_sc_designer``

พิสูจน์แนวคิด "แผนกใหม่ = ออกแบบผ่านหน้าจอ": เทมเพลต 03 ใช้โครงเดียวกับ
เทมเพลต 01/02 แต่เปลี่ยนปลายทางเป็น ``od19.iso.document`` (โมดูล ISO Document
Control ขององค์กร) โดยไม่ต้องเขียนโค้ดใหม่

มิติทั้ง 5
---------
* **เมนู** — เอกสารควบคุม · หมวดหมู่ · มาตรฐาน ISO · เอกสารทั้งหมด · แผนก · Service Designer
* **ฟิลด์** — คะแนนการตรวจทาน · ระดับความเสี่ยง · ธง Compliance · วันตรวจประเมินถัดไป ·
  ป้ายเอกสาร · โซนผู้รับผิดชอบ · รอบการตรวจทาน
* **ดีไซน์** — Liquid Glass (design tokens) + header แบรนด์ (โทน indigo)
* **สูตร** — คะแนนการตรวจทานเอกสาร · ป้ายเอกสารควบคุม (Scheduled)
* **การเชื่อมต่อ** — push snapshot เอกสารไปยังระบบเดิม (API) + webhook ขาเข้า
""",
    "depends": [
        "od19_sc_core",
        "od19_iso_document_control",
    ],
    "data": [
        "data/od19_sc_iso_template.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "icon": "/od19_sc_iso/static/description/icon.svg",
}
