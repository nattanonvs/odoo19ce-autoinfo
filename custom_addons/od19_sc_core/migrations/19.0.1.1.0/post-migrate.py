# -*- coding: utf-8 -*-
"""Migration 19.0.1.1.0 — กั้นเมนู Service Center ตามแผนก.

ไฟล์เทมเพลต ``od19.sc.template`` ของโมดูล od19_sc_* เป็น ``noupdate="1"``
จึงไม่ถูกเขียนทับจาก XML เมื่อ ``-u`` — migration นี้จึงเซ็ต ``menu_group_ids``
ให้เทมเพลตเดิม (ตามรหัส/ชื่อแผนก) แล้ว materialize เมนูชั้นแผนกใหม่ เพื่อให้
``ir.ui.menu.group_ids`` ของเมนูชั้นแผนกอัปเดตตาม
"""
from odoo import SUPERUSER_ID, api

# แผนก (ตัวพิมพ์ใหญ่) → กลุ่มสิทธิ SC ที่เห็นเมนูทั้งแผนก
_DEPT_MENU_GROUPS = {
    "TA": ["od19_sc_core.group_od19_sc_ta"],
    "SD": ["od19_sc_core.group_od19_sc_sd"],
    "ISO": [
        "od19_sc_core.group_od19_sc_iso_user",
        "od19_sc_core.group_od19_sc_iso_manager",
    ],
    "HR": ["od19_sc_core.group_od19_sc_fin_acc"],
    "FINANCE": ["od19_sc_core.group_od19_sc_fin_acc"],
}


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    template_model = env["od19.sc.template"]
    for template in template_model.search([]):
        xmlids = _DEPT_MENU_GROUPS.get((template.department or "").strip().upper())
        if not xmlids:
            continue
        group_ids = []
        for xmlid in xmlids:
            group = env.ref(xmlid, raise_if_not_found=False)
            if group:
                group_ids.append(group.id)
        if not group_ids:
            continue
        template.menu_group_ids = [(6, 0, group_ids)]
        # เขียน group_ids ลงเมนูชั้นแผนกเดิมทันที (idempotent)
        template._department_parent()
