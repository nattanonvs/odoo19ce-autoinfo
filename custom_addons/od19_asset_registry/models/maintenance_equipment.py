# -*- coding: utf-8 -*-
from odoo import fields, models


class MaintenanceEquipment(models.Model):
    """ชั้นความเป็นเจ้าของสินทรัพย์ (Asset Ownership Layer).

    ทั้งระบบใช้ ``maintenance.equipment`` เป็นฐานเดียว แต่แยก "วัตถุประสงค์"
    ของแต่ละรายการด้วย ``od19_asset_class`` เพื่อไม่ให้อุปกรณ์บริการ/ของลูกค้า
    ไปปนกับสินทรัพย์ถาวรของบริษัท (``account.asset``).

    * ``company``     — ทรัพย์สินของบริษัท (เชื่อม ``account.asset`` ได้)
    * ``customer``    — อุปกรณ์ของลูกค้า/ในความดูแล (ห้ามเชื่อม ``account.asset``)
    * ``third_party`` — ของผู้ขาย/บุคคลที่สาม (ห้ามเชื่อม ``account.asset``)

    การกันข้ามชั้น (ห้าม ``asset_id`` บนรายการที่ไม่ใช่ ``company``) ถูกบังคับ
    อยู่ในโมดูล ``od19_asset_loan`` ซึ่งเป็นเจ้าของฟิลด์ ``asset_id``
    """

    _inherit = "maintenance.equipment"

    od19_asset_class = fields.Selection(
        selection=[
            ("company", "Company Asset"),
            ("customer", "Customer Equipment"),
            ("third_party", "Third-Party Equipment"),
        ],
        string="Asset Class",
        required=True,
        default="customer",
        index=True,
        tracking=True,
        help="จำแนกชั้นความเป็นเจ้าของ:\n"
        "- Company Asset = ทรัพย์สินของบริษัท (เชื่อมบัญชีสินทรัพย์ได้)\n"
        "- Customer Equipment = อุปกรณ์ของลูกค้า/ในความดูแล\n"
        "- Third-Party Equipment = ของผู้ขาย/บุคคลที่สาม\n"
        "ค่าเริ่มต้นเป็น Customer Equipment เพื่อความปลอดภัย "
        "(ไม่ถูกตีความเป็นสินทรัพย์ของบริษัทโดยพลการ)",
    )
