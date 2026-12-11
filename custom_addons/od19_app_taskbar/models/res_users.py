from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    od19_taskbar_apps = fields.Text(
        string="Taskbar Apps",
        help="รายการแอปที่ผู้ใช้ปักหมุดไว้บนแถบแอป (เก็บเป็น JSON array ของ xmlid)",
    )

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ["od19_taskbar_apps"]

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ["od19_taskbar_apps"]
