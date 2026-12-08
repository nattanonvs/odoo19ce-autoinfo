# -*- coding: utf-8 -*-
"""§O Spare parts requirement line for a Maintenance Request.

เฟสนี้เป็น *การบันทึกความต้องการอะไหล่* เท่านั้น — **ไม่** ทำ stock move และ
**ไม่** แก้จำนวนคงคลังด้วยมือ (stock.move/stock.picking ยังเป็นแหล่งความจริง
ตาม guardrail) การเบิก/คืนจริงเป็นงานของ PHASE 2 (Inventory)

Issue != Consume: ``issued_qty`` (เบิกให้ช่าง) ต่างจาก ``used_qty`` (ใช้จริง)
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.tools import float_compare

PARTS_SOURCE = [
    ("stock", "Company Stock"),
    ("technician_stock", "Technician Stock"),
    ("site_stock", "Site Stock"),
    ("purchase", "Purchase"),
    ("customer", "Customer"),
    ("warranty", "Warranty"),
]


class MaintenanceRequestPart(models.Model):
    _name = "maintenance.request.part"
    _description = "Maintenance Request Part"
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
    product_id = fields.Many2one(
        "product.product",
        string="Part",
        required=True,
    )
    description = fields.Char(string="Description")
    product_uom_id = fields.Many2one("uom.uom", string="Unit")

    requested_qty = fields.Float(string="Requested", digits="Product Unit of Measure", default=0.0)
    issued_qty = fields.Float(string="Issued", digits="Product Unit of Measure", default=0.0)
    used_qty = fields.Float(string="Used", digits="Product Unit of Measure", default=0.0)
    returned_qty = fields.Float(string="Returned", digits="Product Unit of Measure", default=0.0)

    source_type = fields.Selection(
        PARTS_SOURCE,
        string="Source",
        default="stock",
        required=True,
    )
    stock_location_id = fields.Many2one(
        "stock.location",
        string="Location",
        domain="[('usage', '=', 'internal')]",
        check_company=True,
    )
    lot_id = fields.Many2one(
        "stock.lot",
        string="Lot/Serial",
        domain="[('product_id', '=', product_id)]",
        check_company=True,
    )

    unit_cost = fields.Monetary(string="Unit Cost", currency_field="currency_id")
    actual_cost = fields.Monetary(
        string="Actual Cost",
        currency_field="currency_id",
        compute="_compute_actual_cost",
        store=True,
        readonly=False,
        help="อิงจากจำนวน *ใช้จริง* (used_qty) ไม่ใช่จำนวนที่เบิก — ไม่ hard-code ต้นทุนคลัง",
    )

    old_serial = fields.Char(string="Old Serial")
    new_serial = fields.Char(string="New Serial")
    warranty_replacement = fields.Boolean(string="Warranty Replacement")

    is_ready = fields.Boolean(
        string="Ready",
        compute="_compute_flags",
        help="เบิกครบตามจำนวนที่ขอแล้ว",
    )
    is_reconciled = fields.Boolean(
        string="Reconciled",
        compute="_compute_flags",
        help="จำนวนที่เบิกถูกใช้/คืนครบแล้ว (ไม่มีของค้าง)",
    )

    @api.depends("unit_cost", "used_qty")
    def _compute_actual_cost(self):
        for line in self:
            line.actual_cost = line.unit_cost * line.used_qty

    @api.depends("requested_qty", "issued_qty", "used_qty", "returned_qty")
    def _compute_flags(self):
        for line in self:
            line.is_ready = line.requested_qty > 0 and float_compare(
                line.issued_qty, line.requested_qty, precision_rounding=0.0001
            ) >= 0
            line.is_reconciled = float_compare(
                line.used_qty + line.returned_qty, line.issued_qty, precision_rounding=0.0001
            ) >= 0

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for line in self:
            if line.product_id:
                if not line.description:
                    line.description = line.product_id.display_name
                if not line.product_uom_id:
                    line.product_uom_id = line.product_id.uom_id
                if not line.unit_cost:
                    line.unit_cost = line.product_id.standard_price

    @api.constrains("requested_qty", "issued_qty", "used_qty", "returned_qty", "unit_cost")
    def _check_non_negative(self):
        for line in self:
            for fname in ("requested_qty", "issued_qty", "used_qty", "returned_qty", "unit_cost"):
                if line[fname] < 0:
                    raise ValidationError(_("Quantities and costs cannot be negative."))
