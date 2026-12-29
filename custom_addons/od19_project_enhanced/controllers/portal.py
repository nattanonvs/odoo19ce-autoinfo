# -*- coding: utf-8 -*-
"""พอร์ทัลโปรเจกต์ — กรองรายการโปรเจกต์ตามขอบเขตที่ผู้ใช้ควรเห็น

override ``ProjectCustomerPortal._prepare_project_domain()`` ให้หน้า
``/my/projects`` แสดงเฉพาะโปรเจกต์ที่ผู้ใช้พอร์ทัลเข้าถึงได้จริง คือ

* โปรเจกต์ที่ผู้ใช้ **ได้รับเชิญ** (เป็นผู้ติดตาม ``message_partner_ids`` หรือ
  ถูกเพิ่มเป็น collaborator ``collaborator_ids``), หรือ
* โปรเจกต์ที่ **เกี่ยวข้องกับบริษัทของบัญชีที่ล็อกอิน** (โปรเจกต์ที่ลูกค้า
  ``partner_id`` อยู่ใต้ commercial partner เดียวกัน), หรือ
* สำหรับผู้ใช้ที่เป็นพนักงาน: โปรเจกต์ที่อยู่ **ภายใต้แผนกเดียวกัน**
  (``project.od19_department_id``)

ข้อยกเว้น: ผู้ใช้กลุ่ม ``group_od19_department_all`` (บัญชี / คลัง / ผู้บริหาร /
ผู้ดูแลระบบ) **เห็นทุกโปรเจกต์เสมอ** สอดคล้องกับขอบเขตข้อมูลของ Layer 1

โดเมนนี้ถูก AND กับ record rules ของ core อยู่แล้ว จึงไม่ลดทอนความปลอดภัย
"""

from odoo.fields import Domain
from odoo.http import request

from odoo.addons.project.controllers.portal import ProjectCustomerPortal


class ProjectPortalDomain(ProjectCustomerPortal):

    def _prepare_project_domain(self):
        domain = super()._prepare_project_domain()
        user = request.env.user

        # กลุ่มเห็นทุกแผนก (บัญชี / คลัง / ผู้บริหาร / ผู้ดูแลระบบ): ไม่จำกัดโปรเจกต์
        if user.has_group("od19_security_roles.group_od19_department_all"):
            return domain

        partner = user.partner_id
        commercial = user.commercial_partner_id
        or_parts = [
            # ได้รับเชิญให้เข้าร่วมโปรเจกต์ (ผู้ติดตาม หรือ collaborator)
            [("message_partner_ids", "in", partner.ids)],
            [("collaborator_ids.partner_id", "in", partner.ids)],
        ]
        # โปรเจกต์ของบริษัทบัญชีที่ล็อกอิน (commercial partner + ผู้ติดต่อย่อย)
        if commercial:
            or_parts.append([("partner_id", "child_of", commercial.id)])
        # พนักงาน: โปรเจกต์ภายใต้แผนกเดียวกัน
        if user.od19_department_id:
            or_parts.append(
                [("od19_department_id", "=", user.od19_department_id.id)]
            )

        return Domain.AND([domain, Domain.OR(or_parts)])

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "project_count" in counters:
            Project = request.env["project.project"]
            values["project_count"] = (
                Project.search_count(self._prepare_project_domain())
                if Project.has_access("read") else 0
            )
        return values
