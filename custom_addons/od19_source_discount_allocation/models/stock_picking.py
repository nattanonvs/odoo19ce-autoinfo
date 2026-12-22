from odoo import models


class StockPicking(models.Model):
    _name = "stock.picking"
    _inherit = ["stock.picking", "od19.source.discount.mixin"]

    def _od19_sdd_editable_states(self):
        return ("draft", "waiting", "confirmed", "assigned", "done")

    def _od19_sdd_net_lines(self):
        """มูลค่าสุทธิของสินค้าที่รับ/ส่งในเอกสารนี้.

        อ้างอิงราคาจากบรรทัดต้นทาง (purchase.order.line / sale.order.line)
        ของแต่ละ stock.move คูณปริมาณที่เคลื่อนไหวจริง.
        """
        self.ensure_one()
        lines = []
        for move in self.move_ids:
            order_line = move.purchase_line_id or move.sale_line_id
            if not order_line:
                continue
            discount = order_line.discount or 0.0
            net = move.product_uom_qty * order_line.price_unit * (1 - discount / 100.0)
            if not net:
                continue
            lines.append(
                {
                    "name": move.description_picking
                    or move.product_id.display_name,
                    "net": round(net, 2),
                }
            )
        return lines
