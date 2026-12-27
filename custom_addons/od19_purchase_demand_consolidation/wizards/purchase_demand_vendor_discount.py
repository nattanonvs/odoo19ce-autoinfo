# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import api, fields, models


class Od19PurchaseDemandVendorDiscount(models.TransientModel):
    _name = "od19.purchase.demand.vendor.discount"
    _description = "OD19 Purchase Demand Vendor Discount Wizard"

    board_id = fields.Many2one(
        comodel_name="od19.purchase.demand.board",
        string="บอร์ด",
        required=True,
    )
    vendor_id = fields.Many2one(
        comodel_name="res.partner",
        string="ผู้ขาย",
        required=True,
        domain=[("supplier_rank", ">", 0)],
        context={"res_partner_search_mode": "supplier"},
    )
    discount_type = fields.Selection(
        selection=[
            ("percent", "เปอร์เซ็นต์"),
            ("fixed", "จำนวนเงิน"),
        ],
        string="ประเภทส่วนลด",
        default="percent",
        required=True,
    )
    discount_value = fields.Float(
        string="มูลค่าส่วนลด",
        default=0.0,
        required=True,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get("active_id")
        active_model = self.env.context.get("active_model")
        if active_model == "od19.purchase.demand.board" and active_id:
            res["board_id"] = active_id
        return res

    def action_apply(self):
        """กระจายส่วนลดลงบรรทัดของผู้ขายในบอร์ด (logic เดียวกับ trade discount)."""
        self.ensure_one()
        if self.board_id:
            lines = self.board_id.line_ids.filtered(
                lambda line: line.vendor_id == self.vendor_id
            )
            self.board_id._apply_discount_to_lines(
                lines, self.discount_type, self.discount_value
            )
        return {"type": "ir.actions.act_window_close"}
