# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    od19_instruction_id = fields.Many2one(
        "od19.delivery.instruction",
        string="Delivery Instruction",
        copy=False,
        index=True,
        help="Delivery Instruction (Sales authorization) that this transfer "
             "executes.",
    )
