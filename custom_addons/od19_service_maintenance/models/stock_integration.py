# -*- coding: utf-8 -*-
"""§P–§U PHASE 2 — Inventory integration back-references.

โมดูลนี้ *ไม่* แก้ไข core ของ Odoo — ใช้ ``_inherit`` เพิ่มเฉพาะฟิลด์เชื่อมกลับ
(reference) ไปยังบรรทัดอะไหล่ ``maintenance.request.part`` เพื่อให้การเบิก/คืน/
ทิ้งอะไหล่ (stock.picking / stock.move / stock.scrap) ตรวจสอบย้อนกลับได้
(traceability) โดยคงพฤติกรรมเดิมของ stock ไว้ทั้งหมด
"""
from odoo import fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    od19_sc_part_id = fields.Many2one(
        "maintenance.request.part",
        string="Service Part",
        ondelete="set null",
        index=True,
        copy=False,
        help="บรรทัดอะไหล่บริการที่เป็นต้นทางของใบโอนนี้",
    )
    od19_sc_request_id = fields.Many2one(
        "maintenance.request",
        string="Service Request",
        ondelete="set null",
        index=True,
        copy=False,
        help="ใบงานบริการที่ใบโอนนี้สังกัด",
    )


class StockMove(models.Model):
    _inherit = "stock.move"

    od19_sc_part_id = fields.Many2one(
        "maintenance.request.part",
        string="Service Part",
        ondelete="set null",
        index=True,
        copy=False,
    )


class StockScrap(models.Model):
    _inherit = "stock.scrap"

    od19_sc_part_id = fields.Many2one(
        "maintenance.request.part",
        string="Service Part",
        ondelete="set null",
        index=True,
        copy=False,
    )
