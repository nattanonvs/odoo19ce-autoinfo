# -*- coding: utf-8 -*-
"""Rights Engine — แปลง "แถวสิทธิ" (โมเดล × กลุ่ม × ขอบเขต) ให้เป็น ir.model.access จริง.

ผู้ออกแบบกรอกผ่านแท็บ 'สิทธิ' ใน Service Designer: เลือกโมเดล + กลุ่มสิทธิ แล้ว
ติ๊กขอบเขต (อ่าน/แก้ไข/สร้าง/ลบ). เมื่อกด Apply เอนจินจะสร้าง/อัปเดต ACL
(idempotent) — หนึ่ง ACL ต่อหนึ่งกลุ่ม เพื่อให้เพิ่ม/ถอดกลุ่มได้โดยไม่กระทบกลุ่มอื่น

ความปลอดภัย/ขอบเขต
-------------------
* ถ้าไม่เลือกกลุ่ม → ไม่สร้าง ACL (กันการให้สิทธิ์ "ทุกคน" โดยไม่ตั้งใจ)
* กลุ่มที่ถอดออกจากแถวสิทธิ → ACL ของกลุ่มนั้นถูกลบ
* ลบแถวสิทธิ → ACL ลูกถูกลบตาม (ondelete cascade ที่ ir.model.access.od19_sc_right_rule_id)
* ACL เป็นแบบเพิ่ม (additive) ตามธรรมชาติของ Odoo — ไม่ลบ/ทับ ACL ที่อื่น
"""
import logging

from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)

# ฟิลด์ขอบเขต → คอลัมน์ perm_* ของ ir.model.access
_PERM_FIELDS = ("perm_read", "perm_write", "perm_create", "perm_unlink")


class Od19ScRightRule(models.Model):
    _name = "od19.sc.right.rule"
    _description = "Service Center — Rights Rule"
    _order = "template_id, sequence, id"

    template_id = fields.Many2one("od19.sc.template", required=True, ondelete="cascade")
    sequence = fields.Integer(default=10)
    name = fields.Char(help="ป้ายกำกับ เช่น 'TA Engineer — งานซ่อม'")
    model_id = fields.Many2one(
        "ir.model", string="Model", required=True, ondelete="cascade",
        help="โมเดลที่ให้สิทธิ์")
    group_ids = fields.Many2many(
        "res.groups", "od19_sc_right_rule_group_rel", "rule_id", "group_id",
        string="Groups", help="กลุ่มสิทธิที่จะได้รับ (เลือกได้หลายกลุ่ม)")
    perm_read = fields.Boolean(string="Read", default=True)
    perm_write = fields.Boolean(string="Write")
    perm_create = fields.Boolean(string="Create")
    perm_unlink = fields.Boolean(string="Delete")
    active = fields.Boolean(default=True)

    ir_access_ids = fields.One2many(
        "ir.model.access", "od19_sc_right_rule_id", string="Materialized ACLs",
        readonly=True)

    def _acl_name(self, group):
        self.ensure_one()
        label = self.name or self.template_id.department or self.template_id.name or "SC"
        return "SC rights: %s / %s / %s" % (label, self.model_id.model, group.name)

    def _materialize(self):
        self.ensure_one()
        Access = self.env["ir.model.access"]
        existing = {acl.group_id.id: acl for acl in Access.search(
            [("od19_sc_right_rule_id", "=", self.id)])}
        if not self.model_id or not self.group_ids:
            # ไม่มีกลุ่มให้ให้สิทธิ์ → ล้างของเดิม (ไม่สร้าง global ACL ให้ทุกคนโดยไม่ตั้งใจ)
            for acl in existing.values():
                acl.unlink()
            return
        perms = {fname: self[fname] for fname in _PERM_FIELDS}
        for group in self.group_ids:
            acl = existing.pop(group.id, None)
            vals = {
                "name": self._acl_name(group),
                "model_id": self.model_id.id,
                "group_id": group.id,
                "active": True,
            }
            vals.update(perms)
            if acl:
                acl.write(vals)
            else:
                Access.create(dict(vals, od19_sc_right_rule_id=self.id))
        for acl in existing.values():
            acl.unlink()

    @api.model
    def _unmaterialize_rules(self, rules):
        """ลบ ACL ของแถวสิทธิที่ถูกปิด/ถอด (ใช้ตอน apply)."""
        if rules:
            self.env["ir.model.access"].search(
                [("od19_sc_right_rule_id", "in", rules.ids)]).unlink()
