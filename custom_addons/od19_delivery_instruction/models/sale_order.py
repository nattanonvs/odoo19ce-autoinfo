# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_delivery_instruction_ids = fields.One2many(
        "od19.delivery.instruction",
        "sale_order_id",
        string="Delivery Instructions",
        copy=False,
    )
    od19_delivery_instruction_count = fields.Integer(
        string="Delivery Instructions",
        compute="_compute_od19_delivery_summary",
    )
    od19_delivery_summary_state = fields.Selection(
        [
            ("none", "No Instruction"),
            ("draft", "Draft"),
            ("in_progress", "In Progress"),
            ("partial", "Partially Delivered"),
            ("done", "Fully Delivered"),
            ("hold", "On Hold"),
            ("cancelled", "Cancelled"),
        ],
        string="Delivery Status",
        compute="_compute_od19_delivery_summary",
    )
    od19_delivery_ordered_qty = fields.Float(
        string="Ordered to Deliver",
        compute="_compute_od19_delivery_qty",
        digits="Product Unit of Measure",
    )
    od19_delivery_done_qty = fields.Float(
        string="Delivered",
        compute="_compute_od19_delivery_qty",
        digits="Product Unit of Measure",
    )

    @api.depends(
        "od19_delivery_instruction_ids",
        "od19_delivery_instruction_ids.state",
    )
    def _compute_od19_delivery_summary(self):
        for order in self:
            instructions = order.od19_delivery_instruction_ids
            order.od19_delivery_instruction_count = len(instructions)
            states = set(instructions.mapped("state"))
            if not states or states <= {"cancelled"}:
                order.od19_delivery_summary_state = "none"
            elif "on_hold" in states:
                order.od19_delivery_summary_state = "hold"
            elif states <= {"completed"}:
                order.od19_delivery_summary_state = "done"
            elif states & {"partially_completed"}:
                order.od19_delivery_summary_state = "partial"
            elif states <= {"draft"}:
                order.od19_delivery_summary_state = "draft"
            else:
                order.od19_delivery_summary_state = "in_progress"

    @api.depends(
        "order_line.product_uom_qty",
        "order_line.qty_delivered",
        "order_line.is_storable",
        "order_line.display_type",
    )
    def _compute_od19_delivery_qty(self):
        for order in self:
            lines = order.order_line.filtered(
                lambda line: not line.display_type and line.is_storable
            )
            order.od19_delivery_ordered_qty = sum(lines.mapped("product_uom_qty"))
            order.od19_delivery_done_qty = sum(lines.mapped("qty_delivered"))

    def action_od19_delivery_smart(self):
        """ปุ่มฉลาด: เปิดคำสั่งส่งของตามสถานะปัจจุบัน (เรียกจากปุ่มบนฟอร์ม SO)."""
        self.ensure_one()
        if self.od19_delivery_instruction_count:
            return self.action_od19_view_delivery_instructions()
        if self.state == "sale":
            return self.action_od19_create_delivery_instruction()
        return self.action_od19_view_delivery_instructions()

    def action_od19_create_delivery_instruction(self):
        """Create a draft Delivery Instruction pre-filled with the remaining lines."""
        self.ensure_one()
        lines = []
        for so_line in self.order_line:
            if so_line.display_type:
                continue
            remaining = so_line.od19_remaining_to_instruct
            if remaining <= 1e-9:
                continue
            lines.append(
                (0, 0, {"sale_line_id": so_line.id, "qty_instructed": remaining})
            )
        instruction = self.env["od19.delivery.instruction"].create(
            {"sale_order_id": self.id, "line_ids": lines}
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Delivery Instruction"),
            "res_model": "od19.delivery.instruction",
            "res_id": instruction.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_od19_view_delivery_instructions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Delivery Instructions"),
            "res_model": "od19.delivery.instruction",
            "view_mode": "list,form",
            "domain": [("sale_order_id", "=", self.id)],
            "context": {"default_sale_order_id": self.id},
        }
