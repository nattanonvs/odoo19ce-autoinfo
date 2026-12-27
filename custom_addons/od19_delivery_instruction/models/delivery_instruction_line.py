# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# States in which an instruction has "committed" its quantities and therefore
# consumes the ordered quantity of its sale order lines.  ``draft`` and
# ``cancelled`` do not consume anything (a draft can still be freely edited).
COMMITTED_STATES = (
    "submitted",
    "received",
    "in_progress",
    "partially_completed",
    "completed",
    "on_hold",
)


class Od19DeliveryInstructionLine(models.Model):
    _name = "od19.delivery.instruction.line"
    _description = "OD19 Delivery Instruction Line"
    _order = "instruction_id, sequence, id"

    sequence = fields.Integer(default=10)
    instruction_id = fields.Many2one(
        "od19.delivery.instruction",
        string="Delivery Instruction",
        required=True,
        ondelete="cascade",
        index=True,
    )
    sale_line_id = fields.Many2one(
        "sale.order.line",
        string="Sales Order Line",
        ondelete="restrict",
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        related="sale_line_id.product_id",
        store=True,
        readonly=True,
    )
    product_uom_id = fields.Many2one(
        "uom.uom",
        string="Unit",
        related="sale_line_id.product_uom_id",
        readonly=True,
    )
    ordered_qty = fields.Float(
        string="Ordered Qty",
        related="sale_line_id.product_uom_qty",
        digits="Product Unit of Measure",
        readonly=True,
    )
    qty_instructed = fields.Float(
        string="Instructed Qty",
        digits="Product Unit of Measure",
        default=0.0,
        required=True,
    )
    qty_prev_instructed = fields.Float(
        string="Previously Instructed",
        compute="_compute_qty_prev_instructed",
        digits="Product Unit of Measure",
    )
    qty_delivered = fields.Float(
        string="Delivered Qty",
        related="sale_line_id.qty_delivered",
        digits="Product Unit of Measure",
        readonly=True,
    )
    qty_remaining = fields.Float(
        string="Remaining",
        compute="_compute_qty_remaining",
        digits="Product Unit of Measure",
    )
    billing_intent = fields.Selection(
        [
            ("bill_on_delivered", "Bill on Delivered"),
            ("bill_on_complete", "Bill on Complete"),
            ("bill_now", "Bill Now"),
            ("bill_hold", "Hold Billing"),
        ],
        string="Billing Intent",
        default="bill_on_delivered",
        required=True,
    )

    # Execution artefacts (populated when the instruction is started).
    move_id = fields.Many2one(
        "stock.move", string="Stock Move", readonly=True, copy=False
    )
    picking_id = fields.Many2one(
        "stock.picking",
        string="Transfer",
        related="move_id.picking_id",
        store=True,
        readonly=True,
    )

    note = fields.Char(string="Note")

    # Supply readiness (information only — never an authorization).
    od19_supply_on_hand_qty = fields.Float(
        string="On Hand",
        compute="_compute_od19_supply",
        digits="Product Unit of Measure",
    )
    od19_supply_incoming_qty = fields.Float(
        string="Incoming",
        compute="_compute_od19_supply",
        digits="Product Unit of Measure",
    )
    od19_supply_expected_date = fields.Datetime(
        string="Expected On", compute="_compute_od19_supply"
    )
    od19_supply_short = fields.Boolean(
        string="Short Supply", compute="_compute_od19_supply"
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("sale_line_id", "qty_instructed", "instruction_id.state")
    def _compute_qty_prev_instructed(self):
        Line = self.env["od19.delivery.instruction.line"].sudo()
        for line in self:
            if not line.sale_line_id:
                line.qty_prev_instructed = 0.0
                continue
            domain = [
                ("sale_line_id", "=", line.sale_line_id.id),
                ("instruction_id.state", "in", COMMITTED_STATES),
            ]
            if line.instruction_id:
                # "Previously instructed" = committed quantities instructed by
                # instructions created *before* this one (spec §12.1).  Counting
                # every other instruction would wrongly include later rounds and
                # misreport the remaining quantity on earlier instructions.
                domain.append(("instruction_id", "<", line.instruction_id.id))
            rows = Line._read_group(domain, [], ["qty_instructed:sum"])
            line.qty_prev_instructed = rows[0][0] if rows else 0.0

    @api.depends("ordered_qty", "qty_prev_instructed", "qty_instructed")
    def _compute_qty_remaining(self):
        for line in self:
            line.qty_remaining = (
                line.ordered_qty - line.qty_prev_instructed - line.qty_instructed
            )

    @api.depends("product_id", "qty_instructed", "instruction_id.sale_order_id")
    def _compute_od19_supply(self):
        Move = self.env["stock.move"].sudo()
        for line in self:
            product = line.product_id
            so = line.instruction_id.sale_order_id
            on_hand = incoming = 0.0
            expected = False
            if product and product.is_storable:
                on_hand = product.sudo().free_qty
                domain = [
                    ("product_id", "=", product.id),
                    ("picking_code", "=", "incoming"),
                    ("state", "not in", ("done", "cancel")),
                ]
                # Odoo 19 replaced procurement groups with stock.reference:
                # the sales order and its supply chain (e.g. purchase receipts)
                # share the same stock references, so incoming moves linked to
                # this order are those carrying any of its references.
                if so and so.stock_reference_ids:
                    domain.append(
                        ("reference_ids", "in", so.stock_reference_ids.ids)
                    )
                moves = Move.search(domain)
                incoming = sum(moves.mapped("product_uom_qty"))
                dates = [d for d in moves.mapped("date") if d]
                expected = min(dates) if dates else False
            line.od19_supply_on_hand_qty = on_hand
            line.od19_supply_incoming_qty = incoming
            line.od19_supply_expected_date = expected
            line.od19_supply_short = (
                line.qty_instructed > (on_hand + incoming)
            )

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.constrains("qty_instructed", "sale_line_id", "instruction_id")
    def _check_line(self):
        for line in self:
            if line.qty_instructed < 0:
                raise ValidationError(
                    _("Instructed quantity cannot be negative.")
                )
            if line.qty_instructed > 0 and not line.sale_line_id:
                raise ValidationError(
                    _("Select a sales order line for any line with an "
                      "instructed quantity.")
                )
            if (
                line.sale_line_id
                and line.instruction_id.sale_order_id
                and line.sale_line_id.order_id
                != line.instruction_id.sale_order_id
            ):
                raise ValidationError(
                    _("The sales order line must belong to the same sales "
                      "order as the delivery instruction.")
                )

    @api.constrains("sale_line_id", "instruction_id")
    def _check_unique_sale_line(self):
        for line in self:
            if not line.sale_line_id or not line.instruction_id:
                continue
            duplicate = self.search_count(
                [
                    ("instruction_id", "=", line.instruction_id.id),
                    ("sale_line_id", "=", line.sale_line_id.id),
                    ("id", "!=", line.id),
                ]
            )
            if duplicate:
                raise ValidationError(
                    _("A sales order line can only appear once per delivery "
                      "instruction.")
                )

    # ------------------------------------------------------------------
    # CRUD guards — quantities are locked once the instruction is submitted
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            instruction = (
                self.env["od19.delivery.instruction"].browse(
                    vals.get("instruction_id")
                )
            )
            if instruction and instruction.state != "draft":
                raise UserError(
                    _("Cannot add lines to Delivery Instruction %(name)s "
                      "because it is no longer in draft. Cancel or revise it "
                      "instead.") % {"name": instruction.name}
                )
        return super().create(vals_list)

    def write(self, vals):
        if "qty_instructed" in vals:
            for line in self:
                if line.instruction_id.state != "draft":
                    raise UserError(
                        _("Cannot change the instructed quantity on Delivery "
                          "Instruction %(name)s because it is no longer in "
                          "draft. Cancel or revise it instead.")
                        % {"name": line.instruction_id.name}
                    )
        return super().write(vals)

    def unlink(self):
        for line in self:
            if line.instruction_id.state != "draft":
                raise UserError(
                    _("Cannot remove lines from Delivery Instruction %(name)s "
                      "because it is no longer in draft. Cancel or revise it "
                      "instead.") % {"name": line.instruction_id.name}
                )
        return super().unlink()
