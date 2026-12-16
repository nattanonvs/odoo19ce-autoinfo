# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class Od19DeliveryInstructionReason(models.TransientModel):
    _name = "od19.delivery.instruction.reason"
    _description = "Delivery Instruction Hold/Cancel Reason"

    instruction_id = fields.Many2one(
        "od19.delivery.instruction", required=True, ondelete="cascade"
    )
    action_type = fields.Selection(
        [("hold", "Hold"), ("cancel", "Cancel")],
        required=True,
        default="hold",
    )
    reason = fields.Text(string="Reason", required=True)

    def action_apply(self):
        self.ensure_one()
        if self.action_type == "hold":
            self.instruction_id._od19_do_hold(self.reason)
        else:
            self.instruction_id._od19_do_cancel(self.reason)
        return {"type": "ir.actions.act_window_close"}
