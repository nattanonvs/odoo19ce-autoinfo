# -*- coding: utf-8 -*-
from odoo import api, fields, models


class Od19TaPlant(models.Model):
    """เพิ่มฟิลด์ช่วยรายงาน coverage ที่พอร์ทัลลูกค้า (และแดชบอร์ด) ต้องใช้.

    เป็นการ *เสริม* เท่าที่จำเป็นต่อพอร์ทัลเท่านั้น ไม่รื้อโครงเดิมของ
    ``od19_ta_asset`` — คำนวณสด ๆ จากจำนวนถัง/ถังที่มีอุปกรณ์ ATG ที่มีอยู่แล้ว
    """

    _inherit = "od19.ta.plant"

    od19_ta_coverage_pct = fields.Float(
        string="ATG Coverage %",
        compute="_compute_od19_ta_coverage_pct",
        help="Proportion of tanks with ATG equipment to total tanks at the site (0-100)",
    )

    @api.depends("tank_count", "atg_tank_count")
    def _compute_od19_ta_coverage_pct(self):
        for plant in self:
            plant.od19_ta_coverage_pct = (
                round(100.0 * plant.atg_tank_count / plant.tank_count, 1)
                if plant.tank_count
                else 0.0
            )
