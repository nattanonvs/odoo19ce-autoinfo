# -*- coding: utf-8 -*-
"""เก็บกวาดของตกค้างจาก "Service Designer" ที่โผล่ซ้ำใน app switcher.

ก่อนการ refactor เมนู Service Center (commit 7fe5cb3c4 / bd86f1710) เทมเพลตแต่
ละแผนกมีโหนดเมนูชื่อ "Service Designer" ระดับบนสุด (ไม่มี parent) แล้วถูก
materialize เป็น ``ir.ui.menu`` รากจริง พร้อม ``ir.actions.client`` คู่กัน เพราะ
ตอนนั้นตัว materializer ตั้ง ``parent_id = self.parent_id.ir_menu_id.id or False``
→ โหนดบนสุดกลายเป็นราก จึงโผล่เป็น "แอป" ซ้ำใน app switcher หนึ่งอันต่อเทมเพลต

ภายหลังโหนดถูกย้ายไปเกาะเมนูกลาง "Service Center" และถูกลบออกจาก XML ด้วย
``<delete>`` แต่การลบนั้นลบแค่ record ของโหนด (``od19.sc.menu.node``) ตัว
``ir.ui.menu`` และ ``ir.actions.client`` ที่สร้างไว้แล้วไม่ถูกลบ —

* ``ir.ui.menu`` : ``ir_menu_id`` เป็น ``ondelete="set null"`` → เมนูรากค้าง
* ``ir.actions.client`` : เก็บ id ไว้ใน ``ir_action_id`` (char) ไม่ใช่ FK → action ค้าง

migration นี้ลบเฉพาะของที่ "ไม่มีเจ้าของอ้างอิงถึง" เท่านั้น จึงไม่แตะเมนูกลาง
"Designer" และ action ปัจจุบันที่ยังใช้งานจริง
"""

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

ORPHAN_MENU_NAME = "Service Designer"
DESIGNER_CLIENT_TAG = "od19_sc.designer"


def migrate(cr, version):
    # fresh install ไม่มีของตกค้าง — ข้ามได้
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    _remove_orphan_menus(env)
    _remove_orphan_actions(env)


def _remove_orphan_menus(env):
    """ลบเมนูรากชื่อ "Service Designer" ที่ไม่มีโหนดอ้างอิงและไม่มีเมนูลูก."""
    menus = env["ir.ui.menu"].with_context(lang="en_US")
    orphans = menus.search([
        ("name", "=", ORPHAN_MENU_NAME),
        ("parent_id", "=", False),
    ])
    if not orphans:
        return

    # เมนูที่โหนดตั้งค่ายังอ้างอิงอยู่ = ยังใช้งานจริง ห้ามลบ
    nodes = env["od19.sc.menu.node"].search([("ir_menu_id", "in", orphans.ids)])
    referenced = set(nodes.mapped("ir_menu_id").ids)

    to_remove = orphans.filtered(
        lambda menu: menu.id not in referenced and not menu.child_id
    )
    if not to_remove:
        _logger.info(
            "od19_sc_core: no orphan '%s' root menu to remove "
            "(all %s candidate(s) still referenced)", ORPHAN_MENU_NAME, len(orphans),
        )
        return

    _logger.info(
        "od19_sc_core: removing %s orphan '%s' root menu(s): %s",
        len(to_remove), ORPHAN_MENU_NAME, to_remove.ids,
    )
    to_remove.unlink()


def _remove_orphan_actions(env):
    """ลบ ir.actions.client ชื่อ "Service Designer" ที่ไม่มีใครอ้างอิงถึง."""
    actions = env["ir.actions.client"].with_context(lang="en_US").search([
        ("name", "=", ORPHAN_MENU_NAME),
        ("tag", "=", DESIGNER_CLIENT_TAG),
    ])
    if not actions:
        return

    # อ้างอิงจากโหนดตั้งค่า (เก็บเป็น string "model,id")
    used_by_node = set()
    for ref in env["od19.sc.menu.node"].search([]).mapped("ir_action_id"):
        if ref and ref.startswith("ir.actions.client,"):
            used_by_node.add(int(ref.split(",", 1)[1]))

    # อ้างอิงจากเมนูจริง (ir.ui.menu.action เป็น Reference — เก็บเฉพาะ client action)
    used_by_menu = set()
    for found in env["ir.ui.menu"].search([("action", "!=", False)]):
        if found.action and found.action._name == "ir.actions.client":
            used_by_menu.add(found.action.id)

    # action ที่ประกาศใน XML (มี xmlid) ไม่ใช่ของเอนจิน — ห้ามแตะ
    xml_ids = set(env["ir.model.data"].search([
        ("model", "=", "ir.actions.client"),
        ("res_id", "in", actions.ids),
    ]).mapped("res_id"))

    to_remove = actions.filtered(
        lambda action: action.id not in used_by_node
        and action.id not in used_by_menu
        and action.id not in xml_ids
    )
    if not to_remove:
        _logger.info(
            "od19_sc_core: no orphan '%s' client action to remove "
            "(all %s candidate(s) still referenced)", ORPHAN_MENU_NAME, len(actions),
        )
        return

    _logger.info(
        "od19_sc_core: removing %s orphan '%s' client action(s): %s",
        len(to_remove), ORPHAN_MENU_NAME, to_remove.ids,
    )
    to_remove.unlink()
