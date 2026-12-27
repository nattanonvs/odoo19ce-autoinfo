# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import api, fields, models

# เกณฑ์มูลค่ารวมขั้นต่ำของผู้ขายหนึ่งรายที่ถือว่ามี "อำนาจต่อรอง"
LEVERAGE_THRESHOLD = 50000.0


class Od19PurchaseDemandBoardLine(models.TransientModel):
    _name = "od19.purchase.demand.board.line"
    _description = "OD19 Purchase Demand Consolidation Board Line"

    board_id = fields.Many2one(
        comodel_name="od19.purchase.demand.board",
        string="บอร์ด",
        required=True,
        ondelete="cascade",
    )
    pr_line_id = fields.Many2one(
        comodel_name="purchase.request.line",
        string="ใบขอซื้อ",
    )
    request_id = fields.Many2one(
        related="pr_line_id.request_id",
        string="ใบขอซื้อ (Request)",
    )
    department_id = fields.Many2one(
        related="pr_line_id.request_id.department_id",
        string="แผนก",
    )
    vendor_id = fields.Many2one(
        comodel_name="res.partner",
        string="ผู้ขาย",
        domain=[("supplier_rank", ">", 0)],
        context={"res_partner_search_mode": "supplier"},
    )
    product_id = fields.Many2one(
        related="pr_line_id.product_id",
        string="สินค้า",
        readonly=True,
    )
    product_uom_id = fields.Many2one(
        related="pr_line_id.product_uom_id",
        string="หน่วย",
        readonly=True,
    )
    quantity = fields.Float(
        string="จำนวน",
        digits="Product Unit of Measure",
    )
    price_unit = fields.Float(
        string="ราคาต่อหน่วย",
        digits="Product Price",
    )
    discount = fields.Float(
        string="ส่วนลด %",
        digits="Discount",
    )
    taxes_id = fields.Many2many(
        comodel_name="account.tax",
        string="ภาษี",
        domain=[("type_tax_use", "=", "purchase")],
    )
    currency_id = fields.Many2one(
        related="pr_line_id.currency_id",
        string="สกุลเงิน",
    )
    price_subtotal = fields.Monetary(
        string="ยอดรวม",
        compute="_compute_price_subtotal",
        currency_field="currency_id",
    )
    selected = fields.Boolean(
        string="เลือก",
        default=True,
    )
    leverage = fields.Boolean(
        string="อำนาจต่อรอง",
        compute="_compute_leverage",
    )

    @api.depends("quantity", "price_unit", "discount")
    def _compute_price_subtotal(self):
        for line in self:
            line.price_subtotal = (
                line.quantity
                * line.price_unit
                * (1 - (line.discount or 0.0) / 100.0)
            )

    @api.depends(
        "vendor_id",
        "board_id.line_ids.vendor_id",
        "board_id.line_ids.price_subtotal",
    )
    def _compute_leverage(self):
        for line in self:
            total = 0.0
            if line.vendor_id and line.board_id:
                total = sum(
                    line.board_id.line_ids.filtered(
                        lambda l, v=line.vendor_id: l.vendor_id == v
                    ).mapped("price_subtotal")
                )
            line.leverage = total >= LEVERAGE_THRESHOLD
