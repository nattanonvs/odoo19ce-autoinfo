# -*- coding: utf-8 -*-
"""ขอบเขตการค้นหาข้อมูล (Search Scope Registry) ของแถบแอป

การค้นหาจะจำกัดเฉพาะ "ข้อมูลที่อยู่ในเมนูปัจจุบัน" เท่านั้น — ผู้ดูแลระบบเป็น
ผู้กำหนดว่าแอป/เมนูใด ค้นหาโมเดลใดได้บ้าง พร้อมฟิลด์ที่ใช้ค้น และจำนวนผลลัพธ์
สูงสุดต่อประเภท เพื่อคุมภาระของระบบไม่ให้หนักเกินไป
"""

from odoo import api, fields, models

# ความยาวคำค้นขั้นต่ำ ก่อนยิงคำขอ (กันโหลดหนักจากการพิมพ์ทีละตัว)
MIN_TERM_LEN = 2

# ไอคอนสำรองต่อประเภทข้อมูล (แสดงผลฝั่ง client — ที่นี่เก็บเป็น metadata)
DEFAULT_LINE_COLOR = "#3b5bdb"


class Od19TaskbarSearchScope(models.Model):
    _name = "od19.taskbar.search.scope"
    _description = "ขอบเขตการค้นหาข้อมูลบนแถบแอป"
    _order = "sequence, id"

    name = fields.Char(string="ชื่อขอบเขต", required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    app_xmlid = fields.Char(
        string="xmlid ของแอป",
        help="xmlid ของเมนูระดับแอป (เช่น sale.sale_menu_root) ที่จะเข้าขอบเขตนี้โดยอัตโนมัติ "
        "เว้นว่าง = ขอบเขตสำรองเมื่อไม่พบตัวที่ตรงกับแอปปัจจุบัน",
    )
    color = fields.Char(default="#9e2424", string="สี")
    line_ids = fields.One2many(
        "od19.taskbar.search.scope.line", "scope_id", string="ประเภทข้อมูล"
    )

    # ------------------------------------------------------------ detection

    @api.model
    def _od19_match_scope(self, app_xmlid=None, app_name=None):
        """หาขอบเขตที่ตรงกับแอปปัจจุบัน (xmlid ก่อน แล้วค่อยเทียบชื่อ)"""
        scopes = self.search([])
        if app_xmlid:
            matched = scopes.filtered(lambda s: s.app_xmlid == app_xmlid)[:1]
            if matched:
                return matched
        if app_name:
            name = app_name.strip().lower()
            matched = scopes.filtered(lambda s: (s.name or "").strip().lower() == name)[:1]
            if matched:
                return matched
        generic = scopes.filtered(lambda s: not s.app_xmlid)[:1]
        return generic or scopes[:1]

    # ------------------------------------------------------------ public API

    @api.model
    def od19_get_scopes(self, app_xmlid=None, app_name=None):
        """คืนรายการขอบเขตทั้งหมด + ระบุตัวที่ตรงกับแอปปัจจุบัน (ค่าเริ่มต้น)"""
        scopes = self.search([])
        matched = self._od19_match_scope(app_xmlid, app_name)
        default_id = matched.id or False
        return {
            "scopes": [
                {"id": s.id, "name": s.name, "is_default": s.id == default_id}
                for s in scopes
            ],
            "default_id": default_id,
        }

    @api.model
    def od19_search(self, term, scope_id=None, app_xmlid=None, app_name=None):
        """ค้นหาข้อมูลในขอบเขตเดียว — คืนผลลัพธ์จัดกลุ่มตามประเภทข้อมูล"""
        term = (term or "").strip()
        if scope_id:
            scope = self.browse(scope_id).exists()
        else:
            scope = self._od19_match_scope(app_xmlid, app_name)
        if not scope or len(term) < MIN_TERM_LEN:
            return {"scope_id": scope.id if scope else False, "groups": [], "total": 0}
        groups = []
        total = 0
        for line in scope.line_ids:
            items = line._od19_search(term)
            if not items:
                continue
            groups.append(
                {
                    "key": line.id,
                    "label": line.label,
                    "color": line.color or DEFAULT_LINE_COLOR,
                    "items": items,
                }
            )
            total += len(items)
        return {"scope_id": scope.id, "groups": groups, "total": total}


class Od19TaskbarSearchScopeLine(models.Model):
    _name = "od19.taskbar.search.scope.line"
    _description = "ประเภทข้อมูลที่ค้นได้ในขอบเขตหนึ่งๆ"
    _order = "sequence, id"

    scope_id = fields.Many2one(
        "od19.taskbar.search.scope", required=True, ondelete="cascade", index=True
    )
    sequence = fields.Integer(default=10)
    label = fields.Char(string="ชื่อประเภทข้อมูล", required=True, translate=True)
    model_id = fields.Many2one(
        "ir.model", string="โมเดล", required=True, ondelete="cascade"
    )
    model_name = fields.Char(
        related="model_id.model", store=True, string="ชื่อโมเดล"
    )
    search_fields = fields.Char(
        string="ฟิลด์ที่ใช้ค้น",
        default="name",
        help="ชื่อฟิลด์ที่ใช้ค้น คั่นด้วยจุลภาค เช่น name,ref,default_code",
    )
    display_field = fields.Char(
        string="ฟิลด์ที่ใช้แสดง",
        help="ฟิลด์ที่ใช้เป็นชื่อหลักในผลลัพธ์ (เว้นว่าง = ใช้ display_name)",
    )
    meta_field = fields.Char(
        string="ฟิลด์ข้อมูลรอง",
        help="ฟิลด์ที่ใช้แสดงกำกับใต้ชื่อ (เช่น partner_id,city,state)",
    )
    color = fields.Char(default=DEFAULT_LINE_COLOR, string="สี")
    limit = fields.Integer(default=5, string="จำนวนผลลัพธ์สูงสุด")

    def _od19_search(self, term):
        """ค้นหาในโมเดลของบรรทัดนี้ โดยเคารพ ACL/record rule ของผู้ใช้ปัจจุบัน"""
        self.ensure_one()
        model_name = self.model_name
        if not model_name or model_name not in self.env:
            return []
        Model = self.env[model_name]
        search_fields = [
            f.strip() for f in (self.search_fields or "name").split(",") if f.strip()
        ]
        valid_fields = [f for f in search_fields if f in Model._fields]
        if not valid_fields:
            return []
        domain = []
        for index, field_name in enumerate(valid_fields):
            if index:
                domain.insert(0, "|")
            domain.append((field_name, "ilike", term))
        try:
            records = Model.search(domain, limit=max(1, self.limit or 5))
        except Exception:  # noqa: BLE001 — บางโมเดลอาจบล็อกการค้นหาด้วยสิทธิ์
            return []
        return [self._od19_serialize(rec) for rec in records]

    def _od19_serialize(self, rec):
        name = rec.display_name
        if self.display_field and self.display_field in rec._fields:
            value = rec[self.display_field]
            if value:
                name = value if isinstance(value, str) else value.display_name
        meta = ""
        if self.meta_field and self.meta_field in rec._fields:
            value = rec[self.meta_field]
            if value:
                meta = value if isinstance(value, str) else value.display_name
        return {
            "id": rec.id,
            "model": rec._name,
            "name": name,
            "meta": meta,
        }
