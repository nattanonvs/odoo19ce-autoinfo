# -*- coding: utf-8 -*-
"""Seed ขอบเขตการค้นหาเริ่มต้นให้ DB ที่ติดตั้งโมดูลไปแล้ว.

``post_init_hook`` ทำงานเฉพาะตอน *ติดตั้งใหม่* (fresh install) เท่านั้น ไม่ถูก
เรียกตอน ``-u`` (upgrade) DB ที่ติดตั้งโมดูลด้วยเวอร์ชันก่อนหน้าจึงยังไม่มี
ขอบเขตการค้นหา — migration นี้จึงเรียก seed ตัวเดียวกับ post_init_hook เพื่อให้
ได้ขอบเขตเริ่มต้นเท่ากันทั้งการติดตั้งใหม่และการอัปเดต (idempotent)

fresh install (version เป็น falsy) ไม่ต้องทำอะไร — ``post_init_hook`` จัดการแล้ว
"""

from odoo import SUPERUSER_ID, api

from odoo.addons.od19_app_taskbar.hooks import seed_default_scopes


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    seed_default_scopes(env)
