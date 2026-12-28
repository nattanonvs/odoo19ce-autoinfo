# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import models


class IrUiView(models.Model):
    _inherit = "ir.ui.view"

    def _get_view_fields(self, view_type, models):
        """ให้ metadata ของ **ทุกฟิลด์** ในโมเดลถูกส่งมาพร้อม list view

        List column manager ต้องรู้จักฟิลด์ทั้งหมดของโมเดลเพื่อให้ผู้ใช้เลือกเป็น
        คอลัมน์ได้ (ไม่จำกัดเฉพาะฟิลด์ที่ประกาศใน XML ของ view) — รูปแบบเดียวกับที่
        search view ของ core ทำอยู่แล้ว (`models[self._name] = list(self._fields.keys())`)

        ผลลัพธ์ถูก cache ด้วย `ormcache(cache='templates')` จึงเป็นต้นทุนครั้งเดียวต่อ
        (view, lang) และไม่ผูกกับผู้ใช้
        """
        models = super()._get_view_fields(view_type, models)
        if view_type == "list":
            for model_name, model_fields in models.items():
                try:
                    model = self.env[model_name]
                except KeyError:
                    continue
                model_fields |= set(model._fields)
        return models
