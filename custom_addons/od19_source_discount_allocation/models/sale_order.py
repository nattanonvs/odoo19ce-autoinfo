from odoo import models


class SaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ["sale.order", "od19.source.discount.mixin"]

    def _od19_sdd_editable_states(self):
        return ("draft", "sent")

    def _od19_sdd_net_lines(self):
        """ทุกบรรทัดสินค้าของใบสั่งขาย (มูลค่าสุทธิ = price_subtotal)."""
        self.ensure_one()
        lines = []
        for line in self.order_line:
            if line.display_type:
                continue
            lines.append(
                {
                    "name": line.name or line.product_id.display_name,
                    "net": line.price_subtotal,
                }
            )
        return lines
