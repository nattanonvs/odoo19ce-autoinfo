# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    od19_field_hints_enabled = fields.Boolean(
        string="ข้อความแนะนำในช่องกรอก",
        config_parameter="od19_field_hints.enabled",
        default=True,
        help="แสดงข้อความตัวอย่าง/คำแนะนำ/คำเตือนสีเทาในช่องที่ยังว่างอยู่ "
        "เป็นเพียงข้อความแสดงผล ไม่ถูกบันทึกเป็นข้อมูลจริง "
        "(ต้องรีเฟรชหน้าเว็บหลังเปลี่ยนค่า)",
    )
    od19_field_hints_apply_core = fields.Boolean(
        string="ใช้กับโมดูลมาตรฐาน (Core/OCA) ด้วย",
        config_parameter="od19_field_hints.apply_core",
        default=False,
        help="ถ้าปิด จะแสดงเฉพาะโมดูล od19_* ของเรา",
    )
    od19_field_hints_required_ux = fields.Boolean(
        string="เน้นช่องที่ต้องกรอก (Required)",
        config_parameter="od19_field_hints.required_ux",
        default=True,
        help="เพิ่มสัญญาณภาพให้ช่องที่ต้องกรอก: ป้าย 'บังคับ' ใต้ชื่อช่อง "
        "(แดงเมื่อยังว่าง จางลงเมื่อกรอกแล้ว), เส้นใต้สีแบรนด์เมื่อยังว่าง, "
        "ตัวเลขจำนวนช่องว่างบนแท็บ และ dialog เตือนตอนบันทึก ระบุช่องที่ยังว่าง "
        "(ต้องรีเฟรชหน้าเว็บหลังเปลี่ยนค่า)",
    )
    od19_field_hints_example_hints = fields.Boolean(
        string="แสดงตัวอย่างข้อมูลใต้ช่อง",
        config_parameter="od19_field_hints.example_hints",
        default=False,
        help="แสดงข้อความตัวอย่างใต้ช่องกรอก เฉพาะฟิลด์ที่กำหนด hint เอง (override) เท่านั้น "
        "(ต้องรีเฟรชหน้าเว็บหลังเปลี่ยนค่า)",
    )

    def set_values(self):
        super().set_values()
        # `ir.config_parameter.set_param(key, False)` ลบ parameter ทิ้ง และ
        # `_get_client_config` จะอ่านค่า default "True" เมื่อ parameter หายไป
        # จึงต้องเก็บค่าเป็นสตริง "True"/"False" เพื่อให้การปิดสวิตช์ติดจริง
        params = self.env["ir.config_parameter"].sudo()
        params.set_param(
            "od19_field_hints.enabled",
            "True" if self.od19_field_hints_enabled else "False",
        )
        params.set_param(
            "od19_field_hints.required_ux",
            "True" if self.od19_field_hints_required_ux else "False",
        )
        params.set_param(
            "od19_field_hints.example_hints",
            "True" if self.od19_field_hints_example_hints else "False",
        )
