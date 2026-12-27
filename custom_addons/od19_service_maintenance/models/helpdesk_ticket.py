# -*- coding: utf-8 -*-
"""Helpdesk -> Service integration (§J).

Helpdesk = เคสของลูกค้า/ผู้ใช้ปลายทาง · Maintenance = งานช่าง/อุปกรณ์

ไฟล์นี้ *ต่อยอด* ``helpdesk.ticket`` เท่านั้น (ไม่แก้ core/OCA) และ **ไม่ประกาศซ้ำ**
ฟิลด์ที่มีอยู่แล้ว (service_type / resolution / product_id / project_id) ตามกฎ
guardrail — ถ้าจำเป็นต้องอ้าง จะอ้างแบบมีเงื่อนไข
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    # ------------------------------------------------------------------
    # §J บริบทบริการ (Customer = partner_id ที่มีอยู่แล้วใน OCA)
    # ------------------------------------------------------------------
    site_id = fields.Many2one(
        "service.site",
        string="Site",
        tracking=True,
        index=True,
        domain="[('customer_id', '=', partner_id)]",
        help="สถานที่ให้บริการของลูกค้ารายนี้ (กรองตาม Customer ที่เลือก)",
    )
    equipment_id = fields.Many2one(
        "maintenance.equipment",
        string="Equipment",
        tracking=True,
        index=True,
        domain="[('site_id', '=', site_id)]",
        help="อุปกรณ์ที่เกี่ยวข้อง — ต้องอยู่ Site เดียวกับที่เลือก",
    )
    # Note: project_id มีอยู่แล้ว (OCA helpdesk_mgmt_project) — ห้ามประกาศซ้ำ
    #       ระบบจะ derive Project จาก Site ผ่าน onchange ด้านล่าง

    technical_classification = fields.Selection(
        selection=[
            ("user_issue", "User Issue"),
            ("software", "Software"),
            ("configuration", "Configuration"),
            ("network", "Network"),
            ("equipment", "Equipment"),
            ("installation", "Installation"),
            ("preventive", "Preventive"),
            ("inspection", "Inspection"),
            ("unknown", "Unknown"),
        ],
        string="Technical Classification",
        tracking=True,
        help="จำแนกเชิงเทคนิคเพื่อแยก 'ปัญหาไอที/ซอฟต์แวร์' ออกจาก 'ปัญหาอุปกรณ์'",
    )
    maintenance_required = fields.Boolean(
        string="Maintenance Required",
        tracking=True,
        help="ติ๊กเมื่อเคสนี้ต้องสร้างใบงานซ่อม (Maintenance Request)",
    )

    maintenance_request_ids = fields.One2many(
        "maintenance.request",
        "helpdesk_ticket_id",
        string="Maintenance Requests",
        copy=False,
    )
    maintenance_count = fields.Integer(
        string="Maintenance Count",
        compute="_compute_maintenance_count",
    )

    verification_status = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("verified", "Verified"),
            ("rejected", "Rejected"),
        ],
        string="Verification",
        default="pending",
        tracking=True,
        help="ผลการตรวจรับฝั่งลูกค้าหลังงานซ่อมเสร็จ — ไม่ปิด Ticket อัตโนมัติ",
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("maintenance_request_ids")
    def _compute_maintenance_count(self):
        for ticket in self:
            ticket.maintenance_count = len(ticket.maintenance_request_ids)

    # ------------------------------------------------------------------
    # Constraints (§AJ #3, #4)
    # ------------------------------------------------------------------
    @api.constrains("partner_id", "site_id", "equipment_id")
    def _check_service_context(self):
        for ticket in self:
            if ticket.site_id and ticket.partner_id and ticket.site_id.customer_id != ticket.partner_id:
                raise ValidationError(
                    _("The selected Site belongs to a different customer than the ticket customer.")
                )
            if ticket.equipment_id:
                if ticket.site_id and ticket.equipment_id.site_id != ticket.site_id:
                    raise ValidationError(
                        _("The selected Equipment must belong to the selected Site.")
                    )
                if (
                    ticket.partner_id
                    and ticket.equipment_id.customer_id
                    and ticket.equipment_id.customer_id != ticket.partner_id
                ):
                    raise ValidationError(
                        _("The selected Equipment belongs to a different customer than the ticket customer.")
                    )

    # ------------------------------------------------------------------
    # Onchange cascade (§J): Customer -> Site -> Project -> Equipment
    # ------------------------------------------------------------------
    @api.onchange("partner_id")
    def _onchange_partner_id_service(self):
        for ticket in self:
            if ticket.partner_id:
                if ticket.site_id and ticket.site_id.customer_id != ticket.partner_id:
                    ticket.site_id = False
                if (
                    ticket.equipment_id
                    and ticket.equipment_id.customer_id
                    and ticket.equipment_id.customer_id != ticket.partner_id
                ):
                    ticket.equipment_id = False
            else:
                ticket.site_id = False
                ticket.equipment_id = False

    @api.onchange("site_id")
    def _onchange_site_id_service(self):
        for ticket in self:
            # Project derives from Site (เขียนค่าลงฟิลด์ project_id ที่มีอยู่ — ไม่ประกาศซ้ำ)
            if "project_id" in ticket._fields and ticket.site_id and ticket.site_id.project_id:
                ticket.project_id = ticket.site_id.project_id
            if ticket.equipment_id and ticket.equipment_id.site_id != ticket.site_id:
                ticket.equipment_id = False

    # ------------------------------------------------------------------
    # §K Create Maintenance
    # ------------------------------------------------------------------
    def action_create_service_maintenance(self):
        """เปิดฟอร์มสร้าง Maintenance Request ใหม่ที่ผูกกับ Ticket นี้.

        ใช้ฟอร์ม (ยังไม่บันทึก) เพื่อรองรับ 1 Ticket -> N Maintenance Request
        และลดการสร้างซ้ำโดยไม่ตั้งใจ (ผู้ใช้ต้องกดบันทึกเอง)
        """
        self.ensure_one()
        self.maintenance_required = True
        ctx = {
            "default_helpdesk_ticket_id": self.id,
            "default_name": self.name,
            "default_description": self.description,
            "default_customer_id": self.partner_id.id,
            "default_site_id": self.site_id.id,
            "default_project_id": self.project_id.id if "project_id" in self._fields else False,
            "default_equipment_id": self.equipment_id.id,
            "default_priority": self.priority,
            "default_company_id": self.company_id.id,
            "default_maintenance_type": "corrective",
        }
        return {
            "type": "ir.actions.act_window",
            "name": _("Create Maintenance Request"),
            "res_model": "maintenance.request",
            "view_mode": "form",
            "target": "current",
            "context": ctx,
        }

    def action_view_service_maintenance(self):
        """Smart button: เปิดรายการ Maintenance Request ของ Ticket นี้."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Maintenance Requests"),
            "res_model": "maintenance.request",
            "view_mode": "list,form",
            "domain": [("helpdesk_ticket_id", "=", self.id)],
            "context": {"default_helpdesk_ticket_id": self.id},
        }

    def action_view_service_equipment(self):
        """§AE Smart button: เปิดอุปกรณ์ที่ผูกกับ Ticket นี้."""
        self.ensure_one()
        if not self.equipment_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Equipment"),
            "res_model": "maintenance.equipment",
            "view_mode": "form",
            "res_id": self.equipment_id.id,
        }

    def action_view_service_history(self):
        """§AE/§N Service History = Maintenance Request ที่ปิดงานแล้วของอุปกรณ์นี้."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Service History"),
            "res_model": "maintenance.request",
            "view_mode": "list,form",
            "domain": [
                ("equipment_id", "=", self.equipment_id.id),
                ("service_state", "=", "completed"),
            ],
            "context": {"default_equipment_id": self.equipment_id.id},
        }
