# -*- coding: utf-8 -*-
"""§W PHASE 4 — Labor lines for a Maintenance Request.

Labor = ช่าง × ชั่วโมง × อัตรา (technician × hours × rate) — เก็บเป็น *บรรทัด*
เพราะงานหนึ่งอาจมีหลายช่าง/หลายช่วงเวลา · ``cost`` คำนวณจาก hours × rate เสมอ
ไม่กรอกทับด้วยมือ (ต่างจากอะไหล่ที่ ``actual_cost`` ปรับได้)

อัตราค่าแรงเริ่มต้นดึงจาก ``res.users`` ไม่ hard-code — ใช้ ``employee`` ไม่ได้
เพราะโมดูล ``maintenance`` ขึ้นกับ ``mail`` เท่านั้น (ไม่มี ``hr``)
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MaintenanceRequestLabor(models.Model):
    _name = "maintenance.request.labor"
    _description = "Maintenance Request Labor"
    _order = "maintenance_request_id, id"
    _check_company_auto = True

    maintenance_request_id = fields.Many2one(
        "maintenance.request",
        string="Maintenance Request",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="maintenance_request_id.company_id",
        store=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="maintenance_request_id.currency_id",
    )
    date = fields.Date(string="Date", default=fields.Date.context_today)
    technician_id = fields.Many2one("res.users", string="Technician")
    description = fields.Char(string="Description")
    hours = fields.Float(string="Hours", digits="Product Unit of Measure", default=0.0)
    hourly_rate = fields.Monetary(string="Hourly Rate", currency_field="currency_id")
    cost = fields.Monetary(
        string="Labor Cost",
        currency_field="currency_id",
        compute="_compute_cost",
        store=True,
        help="= ชั่วโมง × อัตราค่าแรง (คำนวณอัตโนมัติ)",
    )

    @api.depends("hours", "hourly_rate")
    def _compute_cost(self):
        for line in self:
            line.cost = line.hours * line.hourly_rate

    @api.constrains("hours", "hourly_rate")
    def _check_non_negative(self):
        for line in self:
            if line.hours < 0 or line.hourly_rate < 0:
                raise ValidationError(
                    _("Labor hours and rate cannot be negative.")
                )
