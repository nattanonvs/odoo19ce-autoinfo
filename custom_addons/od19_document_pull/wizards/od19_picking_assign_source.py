# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
"""Link a transfer the warehouse created on its own back to a SO / PO.

The warehouse keeps full freedom to create receipts / deliveries by hand
(from the Inventory app or elsewhere). When such a transfer really belongs
to a sale or purchase order, this wizard establishes the relational link
``sale_id`` / ``purchase_line_id`` afterwards, so the pull wizard can find
the document and the figures stay traceable. Nothing here restricts the
manual creation flow - the wizard is only an opt-in repair/attachment tool.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


class Od19PickingAssignSource(models.TransientModel):
    _name = "od19.picking.assign.source"
    _description = "OD19 Assign Source Document to Transfer"

    picking_id = fields.Many2one(
        comodel_name="stock.picking",
        string="Transfer / ใบรับ-ส่งของ",
        required=True,
        readonly=True,
        ondelete="cascade",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Partner / คู่ค้า",
        related="picking_id.partner_id",
    )
    picking_type_code = fields.Selection(
        related="picking_id.picking_type_code",
    )
    source_type = fields.Selection(
        selection=[
            ("sale", "Sale Order / ใบสั่งขาย"),
            ("purchase", "Purchase Order / ใบสั่งซื้อ"),
        ],
        string="Source Type / ประเภทต้นทาง",
        compute="_compute_source_type",
    )
    sale_order_id = fields.Many2one(
        comodel_name="sale.order",
        string="Sale Order / ใบสั่งขาย",
        domain="[('partner_id', '=', partner_id), ('state', 'in', ['sale', 'done'])]",
    )
    purchase_order_id = fields.Many2one(
        comodel_name="purchase.order",
        string="Purchase Order / ใบสั่งซื้อ",
        domain="[('partner_id', '=', partner_id), ('state', 'in', ['purchase', 'done'])]",
    )
    line_ids = fields.One2many(
        comodel_name="od19.picking.assign.source.line",
        inverse_name="wizard_id",
        string="Lines / รายการ",
    )
    can_assign = fields.Boolean(compute="_compute_can_assign")

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------

    @api.depends("picking_id.picking_type_code")
    def _compute_source_type(self):
        for wizard in self:
            code = wizard.picking_id.picking_type_code
            if code == "incoming":
                wizard.source_type = "purchase"
            elif code == "outgoing":
                wizard.source_type = "sale"
            else:
                wizard.source_type = False

    @api.depends("source_type", "sale_order_id", "purchase_order_id")
    def _compute_can_assign(self):
        for wizard in self:
            if wizard.source_type == "sale":
                wizard.can_assign = bool(wizard.sale_order_id)
            elif wizard.source_type == "purchase":
                wizard.can_assign = bool(wizard.purchase_order_id)
            else:
                wizard.can_assign = False

    # ------------------------------------------------------------------
    # Defaults / onchange
    # ------------------------------------------------------------------

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        picking_id = (
            res.get("picking_id")
            or self.env.context.get("default_picking_id")
            or self.env.context.get("active_id")
        )
        if picking_id:
            res["picking_id"] = picking_id
        return res

    @api.onchange("sale_order_id", "purchase_order_id")
    def _onchange_source(self):
        self.line_ids = [Command.clear()]
        self._od19_build_lines()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _od19_match_source_line(self, move):
        """Return the source line that matches ``move`` on the product."""
        self.ensure_one()
        if self.source_type == "sale" and self.sale_order_id:
            lines = self.sale_order_id.order_line
        elif self.source_type == "purchase" and self.purchase_order_id:
            lines = self.purchase_order_id.order_line
        else:
            return self.env["stock.move"]
        return lines.filtered(lambda line: line.product_id == move.product_id)[:1]

    def _od19_build_lines(self):
        self.ensure_one()
        commands = [Command.clear()]
        for move in self.picking_id.move_ids:
            matched = self._od19_match_source_line(move)
            commands.append(
                Command.create(
                    {
                        "move_id": move.id,
                        "qty": move.product_uom_qty,
                        "source_line_name": matched.display_name if matched else "",
                        "matched": bool(matched),
                    }
                )
            )
        self.line_ids = commands

    # ------------------------------------------------------------------
    # Action
    # ------------------------------------------------------------------

    def action_assign(self):
        self.ensure_one()
        picking = self.picking_id
        if picking.state in ("done", "cancel"):
            raise UserError(
                _(
                    "A transfer that is done or cancelled can not be linked "
                    "to a source document."
                )
            )
        if picking.od19_has_source:
            raise UserError(
                _(
                    "This transfer is already linked to %(source)s.",
                    source=picking.od19_source_document,
                )
            )

        if self.source_type == "sale":
            source = self.sale_order_id
            if not source:
                raise UserError(_("Please select a sale order."))
            if source.partner_id != picking.partner_id:
                raise UserError(
                    _(
                        "The sale order partner must match the transfer's "
                        "partner."
                    )
                )
            # Core inverse: relinks the moves to the sale order lines.
            picking.sale_id = source
            source_name = source.name
        elif self.source_type == "purchase":
            source = self.purchase_order_id
            if not source:
                raise UserError(_("Please select a purchase order."))
            if source.partner_id != picking.partner_id:
                raise UserError(
                    _(
                        "The purchase order partner must match the transfer's "
                        "partner."
                    )
                )
            for move in picking.move_ids:
                line = self._od19_match_source_line(move)
                if line:
                    move.purchase_line_id = line
            source_name = source.name
        else:
            raise UserError(
                _(
                    "A transfer of this type can not be linked to a sale or "
                    "purchase order."
                )
            )

        # Fill the display label only when it is empty (never overwrite).
        if source_name and not picking.origin:
            picking.origin = source_name

        return {"type": "ir.actions.act_window_close"}


class Od19PickingAssignSourceLine(models.TransientModel):
    _name = "od19.picking.assign.source.line"
    _description = "OD19 Assign Source Line"

    wizard_id = fields.Many2one(
        comodel_name="od19.picking.assign.source",
        required=True,
        ondelete="cascade",
    )
    move_id = fields.Many2one(
        comodel_name="stock.move",
        string="Move / รายการ",
        readonly=True,
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product / สินค้า",
        related="move_id.product_id",
    )
    qty = fields.Float(string="Quantity / จำนวน", readonly=True)
    source_line_name = fields.Char(
        string="Matched Source Line / บรรทัดต้นทางที่จับคู่",
        readonly=True,
    )
    matched = fields.Boolean(string="Matched / จับคู่ได้", readonly=True)
