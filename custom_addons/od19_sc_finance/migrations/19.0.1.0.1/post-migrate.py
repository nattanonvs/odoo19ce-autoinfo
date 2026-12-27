# -*- coding: utf-8 -*-
"""ย้ายเมนูของเทมเพลต 05 (Finance) ให้กลับไปเกาะเมนูชั้น 'แผนก' ใต้ราก Service Center.

ก่อน commit refactor รวมรากเมนู (7fe5cb3c4b4) เทมเพลตนี้ถูก materialize เป็น
``ir.ui.menu`` รากจริง (``parent_id = NULL``) จึงโผล่เป็น "แอป" แยกใน App Switcher
ต่อมาเอนจินย้ายเมนูงานไปเกาะเมนูชั้น 'แผนก' (``_department_parent``) แต่เทมเพลต
เป็น ``noupdate="1"`` และ ``post_init_hook`` รันเฉพาะตอนติดตั้ง ของเดิมจึงไม่ถูก
materialize ใหม่ตอน ``-u`` — เมนูยังค้างเป็นราก

migration นี้สั่ง ``action_apply`` อีกครั้ง (idempotent) เพื่อย้ายเมนูที่ค้างไปเกาะ
เมนูชั้น 'แผนก' ใต้รากกลาง ผลคือโครง ราก → แผนก → งาน → action

fresh install ไม่ต้องทำอะไร — ``post_init_hook`` materialize ให้ถูกอยู่แล้ว
"""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

TEMPLATE_XMLID = "od19_sc_finance.template_finance_05"


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    template = env.ref(TEMPLATE_XMLID, raise_if_not_found=False)
    if not template:
        _logger.warning("od19_sc_finance: template %s not found; skip menu reparent.", TEMPLATE_XMLID)
        return
    template.action_apply()
    _logger.info(
        "od19_sc_finance: re-applied '%s' to nest its menus under the Service Center root.",
        template.name,
    )
