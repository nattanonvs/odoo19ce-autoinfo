from odoo import models


class PurchaseOrder(models.Model):
    _name = "purchase.order"
    _inherit = ["purchase.order", "od19.source.discount.mixin"]

    def _od19_sdd_editable_states(self):
        return ("draft", "sent", "to approve", "purchase")

    def _od19_sdd_net_lines(self):
        """ทุกบรรทัดสินค้าของใบสั่งซื้อ (มูลค่าสุทธิ = price_subtotal)."""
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
