# -*- coding: utf-8 -*-
"""กำหนดกลุ่มสิทธิ Service Center ให้ผู้ใช้อัตโนมัติ ตามแผนกของพนักงาน.

แหล่งความจริง: ``hr.employee.department_id`` → ``res.users.od19_department_id``
(mirror จากโมดูล od19_security_roles) แล้วจับคู่ "ชื่อแผนก" ของพนักงาน —
ถ้าแผนกมีแผนกแม่ (``hr.department.parent_id``) จะใช้ชื่อของแผนกแม่เป็นหลัก
(ตามข้อกำหนด "กรองแผนกตามชื่อแผนก parent ใน employee") — เข้ากับกลุ่มสิทธิ SC

โมดูลนี้จัดการเฉพาะกลุ่มใน ``_SC_GROUP_XMLIDS`` เท่านั้น จึงไม่รบกวนกลุ่ม/บทบาทอื่น
"""
import logging

from odoo import Command, api, models

_logger = logging.getLogger(__name__)

# context flag กันเรียกซ้ำเมื่อตัว sync เขียนค่ากลับเข้า res.users
_SKIP_KEY = "od19_skip_sc_group_sync"

# กลุ่มสิทธิ SC ทั้งหมดที่โมดูลนี้เป็นเจ้าของ (จัดการเฉพาะกลุ่มเหล่านี้)
_SC_GROUP_XMLIDS = [
    "od19_sc_core.group_od19_sc_ta",
    "od19_sc_core.group_od19_sc_fin_acc",
    "od19_sc_core.group_od19_sc_iso_user",
    "od19_sc_core.group_od19_sc_iso_manager",
    "od19_sc_core.group_od19_sc_sd",
    "od19_sc_core.group_od19_sc_service",
    "od19_sc_core.group_od19_sc_ba",
    "od19_sc_core.group_od19_sc_ia",
    "od19_sc_core.group_od19_sc_des",
]

# กลุ่มที่เป็น "บทบาท" กำหนดด้วยมือเท่านั้น — ตัว sync จะไม่ถอดออกให้อัตโนมัติ
# (เพื่อไม่ให้สมาชิกที่ได้รับ ISO Manager อยู่แล้วถูกลดขั้นเป็น ISO User)
_SC_MANUAL_XMLIDS = [
    "od19_sc_core.group_od19_sc_iso_manager",
]

# ชื่อแผนก (ตัวพิมพ์ใหญ่ ตัดช่องว่างหัวท้าย) → xmlid ของกลุ่ม SC
_DEPT_GROUP_MAP = {
    "TA": "od19_sc_core.group_od19_sc_ta",
    "TERMINAL AUTOMATION": "od19_sc_core.group_od19_sc_ta",
    "FINANCE": "od19_sc_core.group_od19_sc_fin_acc",
    "FINANCIAL": "od19_sc_core.group_od19_sc_fin_acc",
    "FINANCIAL AND ACCOUNTING": "od19_sc_core.group_od19_sc_fin_acc",
    "ACCOUNTING": "od19_sc_core.group_od19_sc_fin_acc",
    "HR": "od19_sc_core.group_od19_sc_fin_acc",
    "HUMAN RESOURCES": "od19_sc_core.group_od19_sc_fin_acc",
    "ISO": "od19_sc_core.group_od19_sc_iso_user",
    "SD": "od19_sc_core.group_od19_sc_sd",
    "SERVICE DESK": "od19_sc_core.group_od19_sc_sd",
    "SERVICE": "od19_sc_core.group_od19_sc_service",
    "BA": "od19_sc_core.group_od19_sc_ba",
    "IA": "od19_sc_core.group_od19_sc_ia",
    "DES": "od19_sc_core.group_od19_sc_des",
}


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.model
    def _od19_sc_group_map(self):
        """คืน mapping ``{xmlid: group_id}`` ของกลุ่ม SC ที่มีอยู่จริง."""
        result = {}
        for xmlid in _SC_GROUP_XMLIDS:
            group = self.env.ref(xmlid, raise_if_not_found=False)
            if group:
                result[xmlid] = group.id
        return result

    def _od19_sc_target_group_ids(self, group_map):
        """กลุ่มเป้าหมายของผู้ใช้รายนี้ (ตามแผนกของพนักงาน).

        Administrator (``base.group_system``) ได้ทุกกลุ่ม SC
        """
        self.ensure_one()
        if self.has_group("base.group_system"):
            return set(group_map.values())
        dept = self.od19_department_id
        if not dept:
            return set()
        # ใช้ชื่อแผนก parent ถ้ามี ไม่งั้นใช้ชื่อแผนกตัวเอง (มี fallback 2 ชั้น)
        source = dept.parent_id or dept
        xmlid = _DEPT_GROUP_MAP.get((source.name or "").strip().upper())
        if not xmlid and source != dept:
            xmlid = _DEPT_GROUP_MAP.get((dept.name or "").strip().upper())
        group_id = group_map.get(xmlid) if xmlid else None
        return {group_id} if group_id else set()

    def _od19_sync_sc_permission_groups(self):
        """ปรับกลุ่ม SC ของผู้ใช้ให้ตรงกับแผนก (idempotent)."""
        group_map = self._od19_sc_group_map()
        managed = set(group_map.values())
        manual = {group_map[xid] for xid in _SC_MANUAL_XMLIDS if xid in group_map}
        for user in self:
            target = user._od19_sc_target_group_ids(group_map)
            current = set(user.group_ids.ids) & managed
            to_add = target - current
            # อย่าถอดกลุ่มบทบาทที่กำหนดด้วยมือ (เช่น ISO Manager) ออก
            to_remove = (current - target) - manual
            if not to_add and not to_remove:
                continue
            commands = [Command.link(gid) for gid in sorted(to_add)]
            commands += [Command.unlink(gid) for gid in sorted(to_remove)]
            user.with_context(**{_SKIP_KEY: True}).write({"group_ids": commands})

    @api.model
    def _od19_cron_sync_sc_permission_groups(self):
        """cron รายวัน: กวาดกำหนดกลุ่ม SC ให้ผู้ใช้ภายในทุกคนตามแผนก."""
        users = (
            self.with_context(active_test=False)
            .search([("share", "=", False)])
        )
        users._od19_sync_sc_permission_groups()
        _logger.info("od19_sc_core: synced SC permission groups for %s users.", len(users))
