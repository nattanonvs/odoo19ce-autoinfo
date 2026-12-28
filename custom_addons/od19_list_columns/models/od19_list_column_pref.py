# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import api, fields, models

# จำนวนคอลัมน์พิเศษสูงสุดต่อผู้ใช้/มุมมอง (กันการเปิดทุกคอลัมน์จนระบบช้า)
MAX_COLUMNS = 40


class Od19ListColumnPref(models.Model):
    _name = "od19.list.column.pref"
    _description = "OD19 List Column Preference"
    _rec_name = "res_model"
    _order = "res_model, id"

    user_id = fields.Many2one(
        "res.users",
        string="ผู้ใช้",
        required=True,
        index=True,
        ondelete="cascade",
        default=lambda self: self.env.user,
    )
    res_model = fields.Char(string="โมเดล", required=True, index=True)
    view_id = fields.Integer(
        string="View ID",
        default=0,
        index=True,
        help="รหัสของ ir.ui.view ที่ผู้ใช้เลือกคอลัมน์ไว้, 0 = ไม่ผูกกับ view ใดโดยเฉพาะ",
    )
    column_names = fields.Text(
        string="คอลัมน์",
        help="รายชื่อคอลัมน์ (ชื่อฟิลด์) คั่นด้วยเครื่องหมายจุลภาค ตามลำดับที่ผู้ใช้เลือก",
    )

    _od19_user_model_view_uniq = models.Constraint(
        "UNIQUE(user_id, res_model, view_id)",
        "มีค่าเริ่มต้นคอลัมน์ของมุมมองนี้อยู่แล้วสำหรับผู้ใช้นี้",
    )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @api.model
    def _od19_normalize(self, column_names):
        """ตัดช่องว่าง ซ้ำ และจำกัดจำนวน"""
        result = []
        for name in column_names or []:
            name = (name or "").strip()
            if name and name not in result:
                result.append(name)
        return result[:MAX_COLUMNS]

    def _od19_columns(self):
        self.ensure_one()
        return [name for name in (self.column_names or "").split(",") if name]

    # ------------------------------------------------------------------
    # API สำหรับ web client
    # ------------------------------------------------------------------
    @api.model
    def set_columns(self, res_model, view_id, column_names):
        """บันทึก/ลบค่าเริ่มต้นคอลัมน์ของผู้ใช้ปัจจุบันสำหรับ (model, view) หนึ่ง ๆ"""
        names = self._od19_normalize(column_names)
        view_id = int(view_id or 0)
        Pref = self.sudo()
        domain = [
            ("user_id", "=", self.env.user.id),
            ("res_model", "=", res_model),
            ("view_id", "=", view_id),
        ]
        pref = Pref.search(domain, limit=1)
        if not names:
            pref.unlink()
            return []
        if pref:
            pref.column_names = ",".join(names)
        else:
            Pref.create(
                {
                    "user_id": self.env.user.id,
                    "res_model": res_model,
                    "view_id": view_id,
                    "column_names": ",".join(names),
                }
            )
        return names

    @api.model
    def _get_client_config(self):
        """ค่าเริ่มต้นที่ฝังใน session_info ให้ web client ใช้ตอน bootstrap"""
        prefs = {}
        records = self.sudo().search([("user_id", "=", self.env.user.id)])
        for rec in records:
            prefs[f"{rec.res_model}|{rec.view_id or 0}"] = rec._od19_columns()
        return {
            "prefs": prefs,
            "max_columns": MAX_COLUMNS,
        }
