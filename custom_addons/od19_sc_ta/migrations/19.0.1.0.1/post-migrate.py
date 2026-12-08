# -*- coding: utf-8 -*-
"""Backfill ``domain`` ของเมนู Equipment Register ให้ทะเบียนฝั่งบริการไม่ปนกับ
สินทรัพย์ถาวรของบริษัท.

เทมเพลตถูกประกาศด้วย ``noupdate="1"`` จึงไม่ถูกเขียนทับจาก XML ตอน ``-u``
migration นี้จึงเซ็ตค่า ``domain`` ให้โหนดเดิม (ถ้ายังว่าง) แล้วสั่ง ``action_apply``
ใหม่เพื่อให้ materialize action ได้ค่า domain เดียวกัน

fresh install ไม่ต้องทำอะไร — XML ตั้งค่า domain มาให้แล้ว (version เป็น falsy)
"""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

TEMPLATE_XMLID = "od19_sc_ta.template_ta_01"
EQUIPMENT_NODE_XMLID = "od19_sc_ta.menu_ta_equipment"
SERVICE_DOMAIN = "[('od19_asset_class', '!=', 'company')]"


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    node = env.ref(EQUIPMENT_NODE_XMLID, raise_if_not_found=False)
    if node and not node.domain:
        node.domain = SERVICE_DOMAIN

    template = env.ref(TEMPLATE_XMLID, raise_if_not_found=False)
    if template:
        template.action_apply()
        _logger.info("od19_sc_ta: re-applied template '%s' with service domain.", template.name)
