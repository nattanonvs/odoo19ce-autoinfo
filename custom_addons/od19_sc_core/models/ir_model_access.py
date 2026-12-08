# -*- coding: utf-8 -*-
"""ต่อ ir.model.access (แบบ inherit) ให้เก็บร่องรอยว่า ACL แถวนี้ถูกสร้างจาก
แถว 'สิทธิ' ใดใน Service Designer.

เหตุผล: ทำให้ materialize/ล้าง ACL ได้อย่าง idempotent และให้ ACL หายไปเอง
เมื่อแถวสิทธิถูกลบ (ondelete cascade) — ไม่แตะโค้ด core
"""
from odoo import fields, models


class IrModelAccess(models.Model):
    _inherit = "ir.model.access"

    od19_sc_right_rule_id = fields.Many2one(
        "od19.sc.right.rule",
        string="Service Designer Right Rule",
        ondelete="cascade",
        index=True,
        copy=False,
        help="แถว 'สิทธิ' ใน Service Designer ที่สร้าง ACL นี้ (เว้นว่าง = ACL ปกติ)",
    )
