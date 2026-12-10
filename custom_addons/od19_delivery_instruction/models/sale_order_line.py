# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    od19_instructed_qty = fields.Float(
        string="Instructed Qty",
        compute="_compute_od19_instructed",
        digits="Product Unit of Measure",
    )
    od19_remaining_to_instruct = fields.Float(
        string="Remaining to Instruct",
        compute="_compute_od19_instructed",
        digits="Product Unit of Measure",
    )

    @api.depends("product_uom_qty", "display_type")
    def _compute_od19_instructed(self):
        Line = self.env["od19.delivery.instruction.line"].sudo()
        for line in self:
            rows = Line._read_group(
                [
                    ("sale_line_id", "=", line.id),
                    ("instruction_id.state", "!=", "cancelled"),
                ],
                [],
                ["qty_instructed:sum"],
            )
            instructed = rows[0][0] if rows else 0.0
            line.od19_instructed_qty = instructed
            line.od19_remaining_to_instruct = line.product_uom_qty - instructed
