# -*- coding: utf-8 -*-
"""Backfill ``od19_asset_class`` ให้ข้อมูลเดิมที่ติดตั้งโมดูลด้วยเวอร์ชันก่อนหน้า.

``post_init_hook`` ทำงานเฉพาะตอน *ติดตั้ง* (fresh install) เท่านั้น ไม่ถูกเรียก
ตอน ``-u`` (upgrade) DB ที่ติดตั้งโมดูลไปแล้วด้วยเวอร์ชันก่อน (ซึ่ง backfill
ไม่สำเร็จ) จึงต้องใช้ migration นี้

fresh install ไม่ต้องทำอะไร — ``post_init_hook`` จัดการแล้ว (version เป็น falsy)
"""

import logging

from odoo.addons.od19_asset_registry.hooks import backfill_company_assets

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    backfill_company_assets(cr)
