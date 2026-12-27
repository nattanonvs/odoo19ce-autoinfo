# -*- coding: utf-8 -*-
"""Bridge: เชื่อมไซต์ TA (od19.ta.plant) กับ Site master กลาง (service.site).

เป็นฟิลด์ *เพิ่ม* เท่านั้น — ไม่ลบ/เปลี่ยนชื่อของเดิมใน ``od19_ta_asset``
และไม่บังคับกรอก เพื่อให้ข้อมูลเดิมทำงานได้ตามปกติ
"""
from odoo import fields, models


class Od19TaPlant(models.Model):
    _inherit = "od19.ta.plant"

    service_site_id = fields.Many2one(
        "service.site",
        string="Service Site",
        index=True,
        help="เชื่อมไซต์ TA กับ Site master กลาง (Service Core) — ทางเลือกเสริม "
        "สำหรับทำให้ Customer/Site/Project สอดคล้องกันทั้งระบบ",
    )
