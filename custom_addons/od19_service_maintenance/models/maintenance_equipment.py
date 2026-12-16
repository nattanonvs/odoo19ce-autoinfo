# -*- coding: utf-8 -*-
"""§N Service History & smart buttons on Equipment.

Service History ต้อง *อ้างอิง* Maintenance Request เดิม ไม่คัดลอกข้อมูลบริการ
ซ้ำเป็นชุดใหม่ — เปิดบรรทัดประวัติแล้วไปที่ใบงานต้นทางเสมอ
"""
from odoo import api, fields, models, _
from datetime import timedelta


class MaintenanceEquipment(models.Model):
    _inherit = "maintenance.equipment"

    svc_helpdesk_count = fields.Integer(
        string="Helpdesk Count",
        compute="_compute_svc_counts",
    )
    svc_history_count = fields.Integer(
        string="Service History Count",
        compute="_compute_svc_counts",
    )
    svc_part_count = fields.Integer(
        string="Parts Used Count",
        compute="_compute_svc_counts",
    )

    # ------------------------------------------------------------------
    # §AK PHASE 4 — Reliability indicators
    # ------------------------------------------------------------------
    svc_currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
    )
    svc_failure_count = fields.Integer(
        string="Failures",
        compute="_compute_svc_reliability",
        help="จำนวนงานซ่อม (corrective) ที่ไม่ถูกยกเลิกของอุปกรณ์นี้",
    )
    svc_failure_count_90d = fields.Integer(
        string="Failures (90d)",
        compute="_compute_svc_reliability",
        help="จำนวนงานซ่อม (corrective) ใน 90 วันล่าสุด — ยิ่งสูงยิ่งความเชื่อถือได้ต่ำ",
    )
    svc_total_cost = fields.Monetary(
        string="Total Service Cost",
        currency_field="svc_currency_id",
        compute="_compute_svc_reliability",
        help="รวมต้นทุนบริการ (อะไหล่+แรงงาน+เดินทาง+ภายนอก) ของอุปกรณ์นี้",
    )

    @api.depends("maintenance_ids")
    def _compute_svc_counts(self):
        Request = self.env["maintenance.request"]
        Part = self.env["maintenance.request.part"]
        Ticket = self.env["helpdesk.ticket"]
        for equipment in self:
            equipment.svc_helpdesk_count = Ticket.search_count(
                [("equipment_id", "=", equipment.id)]
            )
            equipment.svc_history_count = Request.search_count(
                [("equipment_id", "=", equipment.id), ("service_state", "=", "completed")]
            )
            equipment.svc_part_count = Part.search_count(
                [("maintenance_request_id.equipment_id", "=", equipment.id)]
            )

    def _compute_svc_reliability(self):
        Request = self.env["maintenance.request"]
        today = fields.Date.context_today(self)
        since = today - timedelta(days=90)
        for equipment in self:
            domain = [
                ("equipment_id", "=", equipment.id),
                ("service_type", "=", "corrective"),
                ("service_state", "!=", "cancelled"),
            ]
            equipment.svc_failure_count = Request.search_count(domain)
            equipment.svc_failure_count_90d = Request.search_count(
                domain + [("create_date", ">=", since)]
            )
            equipment.svc_total_cost = sum(
                Request.search(domain).mapped("total_service_cost")
            )

    def action_view_service_helpdesk(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Helpdesk Tickets"),
            "res_model": "helpdesk.ticket",
            "view_mode": "list,form",
            "domain": [("equipment_id", "=", self.id)],
            "context": {"default_equipment_id": self.id, "default_site_id": self.site_id.id},
        }

    def action_view_service_history(self):
        """§N ประวัติบริการ = Maintenance Request ที่ปิดงานแล้วของอุปกรณ์นี้."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Service History"),
            "res_model": "maintenance.request",
            "view_mode": "list,form",
            "domain": [("equipment_id", "=", self.id), ("service_state", "=", "completed")],
            "context": {"default_equipment_id": self.id},
        }

    def action_view_service_open_maintenance(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Open Maintenance"),
            "res_model": "maintenance.request",
            "view_mode": "list,form",
            "domain": [
                ("equipment_id", "=", self.id),
                ("service_state", "not in", ["completed", "verified", "cancelled"]),
            ],
            "context": {"default_equipment_id": self.id},
        }

    def action_view_service_parts(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Parts Used"),
            "res_model": "maintenance.request.part",
            "view_mode": "list,form",
            "domain": [("maintenance_request_id.equipment_id", "=", self.id)],
        }
