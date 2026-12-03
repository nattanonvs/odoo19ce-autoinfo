# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    od19_billing_request_count = fields.Integer(
        string="Billing Requests",
        compute="_compute_od19_billing_request_count",
    )

    @api.depends("product_variant_ids")
    def _compute_od19_billing_request_count(self):
        request_model = self.env["od19.billing.request"]
        for template in self:
            template.od19_billing_request_count = request_model.search_count(
                [("line_ids.product_id", "in", template.product_variant_ids.ids)]
            )

    def action_od19_open_billing_requests(self):
        """เปิดรายการคำขอเปิดบิลที่มีสินค้านี้อยู่ (เรียกจากปุ่มบนฟอร์มสินค้า)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Billing Requests / คำขอเปิดบิล"),
            "res_model": "od19.billing.request",
            "view_mode": "list,kanban,form",
            "domain": [("line_ids.product_id", "in", self.product_variant_ids.ids)],
            "context": {"search_default_group_state": 1},
        }
