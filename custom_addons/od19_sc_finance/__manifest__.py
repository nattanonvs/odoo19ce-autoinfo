# -*- coding: utf-8 -*-
{
    "name": "OD19 Service Center — Template 05 (Finance)",
    "author": "OD19",
    "version": "19.0.1.0.1",
    "category": "Services/Service Center",
    "summary": "เทมเพลต 05 (แผนกการเงิน/บัญชี): Finance Service Desk & Accounting Analytics — "
    "เมนู · ฟิลด์ · ธีม · สูตรติดตามเอกสาร · การเชื่อมต่อ สำหรับ Service Center",
    "description": """
OD19 Service Center — Template 05 (Finance)
===========================================

Designed Template ชุดที่ห้าของแพลตฟอร์ม AutoInfo Service Center (ASC)
ตามข้อเสนอ ``docs/superpowers/specs/2026-11-26-od19-service-center-configurable-platform-proposal.md``

* **Department:** Finance
* **Designed Template:** 05 (code ``FIN-05``)
* **Design Header Name:** Finance Service Desk & Accounting Analytics

เทมเพลตนี้เป็น *ข้อมูล* ทั้งหมด (od19.sc.template + 5 มิติ) — ไม่แก้ Odoo core
ติดตั้งแล้ว apply อัตโนมัติผ่าน ``post_init_hook`` ให้กลายเป็นของจริง
(``ir.ui.menu`` · ``ir.model.fields`` · ``ir.asset`` · ``ir.cron``) และยัง
แก้ไข/ออกแบบต่อได้จากหน้าจอ Designer ของ ``od19_sc_designer``

พิสูจน์แนวคิด "แผนกใหม่ = ออกแบบผ่านหน้าจอ": เทมเพลต 05 ใช้โครงเดียวกับ
เทมเพลต 01/02/03/04 แต่เปลี่ยนปลายทางเป็นโมเดลบัญชีมาตรฐาน Odoo
``account.move`` / ``account.journal`` (โมดูล Account ขององค์กร)
โดยไม่ต้องเขียนโค้ดใหม่

มิติทั้ง 5
---------
* **เมนู** — ใบแจ้งหนี้ลูกค้า · ใบวางบิลผู้ขาย · สมุดรายวัน · รายการบัญชีทั้งหมด ·
  การวิเคราะห์การชำระ · Service Designer
* **ฟิลด์** — คะแนนบริการการเงิน · ขั้นตอนอนุมัติ · สถานะกระทบยอด · วันทบทวนถัดไป ·
  ป้ายเอกสาร · ศูนย์ต้นทุน · เป้างบประมาณ
* **ดีไซน์** — Liquid Glass (design tokens) + header แบรนด์ (โทน indigo)
* **สูตร** — คะแนนบริการการเงิน · ป้ายเอกสาร (Scheduled)
* **การเชื่อมต่อ** — push snapshot ใบแจ้งหนี้ไปยังระบบเดิม (API) + webhook ขาเข้า
""",
    "depends": [
        "od19_sc_core",
        "account",
    ],
    "data": [
        "data/od19_sc_finance_template.xml",
    ],
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": False,
    "license": "LGPL-3",
    "icon": "/od19_sc_finance/static/description/icon.svg",
}
