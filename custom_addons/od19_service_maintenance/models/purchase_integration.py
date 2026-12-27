# -*- coding: utf-8 -*-
"""§AC–§AD PHASE 3 — Purchase integration back-references.

โมดูลนี้ *ไม่* แก้ไข core ของ Odoo — ใช้ ``_inherit`` เพิ่มเฉพาะฟิลด์เชื่อมกลับ
(reference) จากใบขอซื้อ (``purchase.order`` / ``purchase.order.line``) ไปยัง
บรรทัดอะไหล่ ``maintenance.request.part`` และใบงาน ``maintenance.request``

เพื่อให้ RFQ/PO ที่เกิดจาก "อะไหล่ที่ไม่มีในคลัง" ตรวจสอบย้อนกลับได้ (traceability)
โดยคงพฤติกรรมเดิมของ ``purchase`` ไว้ทั้งหมด
"""
from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    od19_sc_request_id = fields.Many2one(
        "maintenance.request",
        string="Service Request",
        ondelete="set null",
        index=True,
        copy=False,
        help="ใบงานบริการที่เป็นต้นทางของใบขอซื้อนี้",
    )
    od19_sc_part_id = fields.Many2one(
        "maintenance.request.part",
        string="Service Part",
        ondelete="set null",
        index=True,
        copy=False,
        help="บรรทัดอะไหล่บริการที่สั่งซื้อ",
    )
    od19_sc_site_id = fields.Many2one(
        "service.site",
        string="Service Site",
        ondelete="set null",
        index=True,
        copy=False,
        help="สถานที่ปลายทางของอะไหล่ (direct-to-site) — อ้างจาก Site ของใบงาน",
    )


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    od19_sc_part_id = fields.Many2one(
        "maintenance.request.part",
        string="Service Part",
        ondelete="set null",
        index=True,
        copy=False,
    )
