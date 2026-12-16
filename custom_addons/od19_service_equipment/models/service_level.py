# -*- coding: utf-8 -*-
"""Service level (SLA) master.

มาสเตอร์ระดับบริการ (SLA) — ใช้กำหนดเวลา respond/resolve มาตรฐานของงานบริการ
ผูกกับอุปกรณ์ (``maintenance.equipment.service_level_id``) และใบงานซ่อมในเฟสถัดไป
ไม่มีโมดูลมาตรฐานที่ตรงโดเมนนี้ จึงสร้างใหม่ แต่เก็บง่าย ๆ เพื่อไม่ให้ผูกกับบริษัท
(ใช้ร่วมกันได้ทุกบริษัท)
"""
from odoo import fields, models


class ServiceLevel(models.Model):
    _name = "service.level"
    _description = "Service Level"
    _order = "name"

    name = fields.Char(string="Service Level", required=True, translate=True)
    code = fields.Char(string="Code", required=True)
    response_time_hours = fields.Float(
        string="Response Time (hours)",
        help="เวลาตอบสนองสูงสุดที่ตกลงไว้ (ชั่วโมง)",
    )
    resolution_time_hours = fields.Float(
        string="Resolution Time (hours)",
        help="เวลาแก้ไขให้แล้วเสร็จสูงสุดที่ตกลงไว้ (ชั่วโมง)",
    )
    description = fields.Text(string="Description")
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint(
        "unique(code)",
        "Service level code must be unique!",
    )
