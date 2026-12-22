# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

import re

from odoo import _, api, fields, models
from odoo.fields import Command

# Same split as the core (``account.move._link_bill_origin_to_purchase_orders``)
# so a token we write is read back as one document reference.
_OD19_ORIGIN_TOKEN_RE = re.compile(r"[^,\s]+")


class AccountMove(models.Model):
    _name = "account.move"
    _inherit = ["account.move", "od19.document.pull.mixin"]

    od19_pull_source_label = fields.Char(
        string="Source Documents",
        compute="_compute_od19_pull_source_label",
    )

    @api.depends(
        "invoice_line_ids.purchase_line_id",
        "invoice_line_ids.sale_line_ids",
        "invoice_line_ids.od19_source_move_line_id",
        "invoice_line_ids.od19_source_picking_id",
    )
    def _compute_od19_pull_source_label(self):
        for move in self:
            parts = [
                "%s (%s)" % (source.display_name, count)
                for source, count in move._od19_pull_bound_sources()
            ]
            move.od19_pull_source_label = ", ".join(parts) or False

    # ------------------------------------------------------------------
    # Contract
    # ------------------------------------------------------------------

    def _od19_pull_source_specs(self):
        self.ensure_one()
        specs = []
        if self.move_type == "in_invoice":
            specs += [
                {
                    "model": "purchase.order",
                    "label": _("Purchase Order"),
                    "domain": [
                        ("partner_id", "=", self.partner_id.id),
                        ("state", "in", ("purchase", "done")),
                    ],
                },
                {
                    "model": "account.move",
                    "label": _("Previous Vendor Bill"),
                    "domain": [
                        ("partner_id", "=", self.partner_id.id),
                        ("move_type", "=", "in_invoice"),
                        ("state", "=", "posted"),
                        ("id", "!=", self.id),
                    ],
                },
            ]
        elif self.move_type == "out_invoice":
            specs += [
                {
                    "model": "sale.order",
                    "label": _("Sale Order"),
                    "domain": [
                        ("partner_id", "=", self.partner_id.id),
                        ("state", "in", ("sale", "done")),
                    ],
                },
            ]
        picking_types = self._od19_pull_picking_types()
        if picking_types:
            specs.append(
                {
                    "model": "stock.picking",
                    "label": _("Receipt/Delivery"),
                    "domain": [
                        ("partner_id", "=", self.partner_id.id),
                        ("picking_type_code", "in", picking_types),
                        ("state", "=", "done"),
                    ],
                }
            )
        return specs

    # ------------------------------------------------------------------
    # Style B — bill by receipt / delivery
    # ------------------------------------------------------------------

    def _od19_pull_picking_types(self):
        """Return the picking types allowed as a source for this document."""
        self.ensure_one()
        if self.move_type == "in_invoice":
            return ("incoming",)
        if self.move_type == "out_invoice":
            return ("outgoing",)
        return ()

    def _od19_pull_picking_source_lines(self, picking):
        """Return the order lines whose stock moves belong to picking."""
        self.ensure_one()
        if self.move_type == "in_invoice":
            return picking.move_ids.purchase_line_id
        if self.move_type == "out_invoice":
            return picking.move_ids.sale_line_id
        return self.env["account.move.line"].browse()

    def _od19_pull_picking_line_filter(self, picking, line):
        """Return True when an order line is billable through this picking."""
        self.ensure_one()
        if picking.state != "done":
            return False
        if not line.move_ids.filtered(lambda m: m.picking_id == picking):
            return False
        if line.qty_to_invoice <= 0:
            return False
        # A line already billed on this document through another path (e.g. by
        # sale order / purchase order) must not be pulled a second time, or the
        # same quantity would be counted twice (R3 - no double count). Compare
        # by id within the line's own model: a picking for a vendor bill carries
        # purchase.order.line and a customer invoice carries sale.order.line, and
        # comparing across the two models would raise a TypeError.
        if line._name == "sale.order.line":
            taken = self.invoice_line_ids.sale_line_ids.ids
        elif line._name == "purchase.order.line":
            taken = self.invoice_line_ids.purchase_line_id.ids
        else:
            taken = []
        if line.id in taken:
            return False
        return True

    def _od19_pull_candidate_lines(self, source):
        self.ensure_one()
        if source._name == "purchase.order":
            taken = self.invoice_line_ids.purchase_line_id.ids
            return source.order_line.filtered(
                lambda l: not l.display_type
                and l.qty_to_invoice > 0
                and l.id not in taken
            )
        if source._name == "sale.order":
            taken = self.invoice_line_ids.sale_line_ids.ids
            return source.order_line.filtered(
                lambda l: not l.display_type
                and l.qty_to_invoice > 0
                and l.id not in taken
            )
        if source._name == "account.move":
            taken = self.invoice_line_ids.od19_source_move_line_id.ids
            return source.invoice_line_ids.filtered(
                lambda l: l.display_type == "product" and l.id not in taken
            )
        if source._name == "stock.picking":
            if source.id in self.invoice_line_ids.od19_source_picking_id.ids:
                return self.env["account.move.line"].browse()
            return self._od19_pull_picking_source_lines(source).filtered(
                lambda l: self._od19_pull_picking_line_filter(source, l)
            )
        return self.env["account.move.line"].browse()

    def _od19_pull_line_info(self, source, line):
        self.ensure_one()
        if source._name in ("purchase.order", "sale.order", "stock.picking"):
            return {
                "res_model": line._name,
                "res_id": line.id,
                "source_name": source.display_name,
                "product_id": line.product_id.id,
                "name": line.name,
                "qty_to_pull": line.qty_to_invoice,
                "price_unit": line.price_unit,
                "product_uom_id": line.product_uom_id.id,
            }
        return {
            "res_model": line._name,
            "res_id": line.id,
            "source_name": source.display_name,
            "product_id": line.product_id.id,
            "name": line.name,
            "qty_to_pull": line.quantity,
            "price_unit": line.price_unit,
            "product_uom_id": line.product_uom_id.id,
        }

    def _od19_pull_next_sequence(self):
        self.ensure_one()
        return (max(self.invoice_line_ids.mapped("sequence") or [0])) + 10

    def _od19_pull_apply(self, source, lines):
        self.ensure_one()
        self._od19_pull_check_editable()
        commands = []
        sequence = self._od19_pull_next_sequence()
        if source._name == "purchase.order":
            for po_line in lines.sorted("sequence"):
                vals = po_line._prepare_account_move_line(self)
                vals["sequence"] = sequence
                commands.append(Command.create(vals))
                sequence += 10
        elif source._name == "sale.order":
            for so_line in lines.sorted("sequence"):
                vals = so_line._prepare_invoice_line()
                vals["move_id"] = self.id
                vals["sequence"] = sequence
                commands.append(Command.create(vals))
                sequence += 10
        elif source._name == "account.move":
            for src_line in lines.sorted("sequence"):
                vals = src_line.copy_data(
                    {
                        "move_id": self.id,
                        "od19_source_move_line_id": src_line.id,
                        "sequence": sequence,
                    }
                )[0]
                vals.pop("move_id", None)
                commands.append(Command.create(vals))
                sequence += 10
        elif source._name == "stock.picking":
            for order_line in lines.sorted("sequence"):
                if order_line._name == "purchase.order.line":
                    vals = order_line._prepare_account_move_line(self)
                else:
                    vals = order_line._prepare_invoice_line()
                    vals["move_id"] = self.id
                vals["sequence"] = sequence
                vals["od19_source_picking_id"] = source.id
                commands.append(Command.create(vals))
                sequence += 10
        if not commands:
            return 0
        self.write({"invoice_line_ids": commands})
        self._od19_pull_origin_sync_after_apply(source)
        return len(commands)

    def _od19_pull_lines_of_source(self, source):
        """Return the destination lines of self bound to ``source``.

        Shared by ``_od19_pull_remove`` and ``_od19_pull_bound_sources`` so the
        lineage lookup lives in one place.
        """
        self.ensure_one()
        if source._name == "purchase.order":
            return self.invoice_line_ids.filtered(
                lambda l: l.purchase_line_id.order_id == source
            )
        if source._name == "sale.order":
            return self.invoice_line_ids.filtered(
                lambda l: source in l.sale_line_ids.order_id
            )
        if source._name == "account.move":
            return self.invoice_line_ids.filtered(
                lambda l: l.od19_source_move_line_id.move_id == source
            )
        if source._name == "stock.picking":
            return self.invoice_line_ids.filtered(
                lambda l: l.od19_source_picking_id == source
            )
        return self.env["account.move.line"].browse()

    def _od19_pull_remove(self, source):
        self.ensure_one()
        self._od19_pull_check_editable()
        names = self._od19_pull_origin_names(source)
        lines = self._od19_pull_lines_of_source(source)
        count = len(lines)
        lines.unlink()
        self._od19_pull_origin_sync_after_remove(names)
        return count

    def _od19_pull_bound_sources(self):
        self.ensure_one()
        found = []
        groups = (
            self.invoice_line_ids.purchase_line_id.order_id,
            self.invoice_line_ids.od19_source_move_line_id.move_id,
            self.invoice_line_ids.sale_line_ids.order_id,
            self.invoice_line_ids.od19_source_picking_id,
        )
        for sources in groups:
            for source in sources:
                found.append(
                    (source, len(self._od19_pull_lines_of_source(source)))
                )
        return found

    def _od19_pull_preview_lines(self, source):
        self.ensure_one()
        return [
            {
                "name": line.name,
                "product_id": line.product_id.id,
                "quantity": line.quantity,
            }
            for line in self._od19_pull_lines_of_source(source)
        ]

    # ------------------------------------------------------------------
    # Layer 3 — dual reference in invoice_origin
    # ------------------------------------------------------------------

    def _od19_pull_origin_names(self, source):
        """Return the document numbers that belong in ``invoice_origin``.

        The label is the display side of the lineage. A transfer always brings
        its order, and an order brings the transfers that actually moved the
        goods, so both numbers end up on the invoice whichever path the
        accountant pulled from (R2).
        """
        self.ensure_one()
        if source._name == "stock.picking":
            order = source.sale_id or source.purchase_id
            return [name for name in (source.name, order.name if order else False) if name]
        if source._name in ("sale.order", "purchase.order"):
            pickings = source.picking_ids.filtered(lambda p: p.state == "done")
            return [source.name] + pickings.mapped("name")
        return [source.name]

    def _od19_pull_origin_tokens(self):
        """Split the current origin label the same way the core does."""
        self.ensure_one()
        return _OD19_ORIGIN_TOKEN_RE.findall(self.invoice_origin or "")

    def _od19_pull_origin_sync_after_apply(self, source):
        """Union the source's document numbers into invoice_origin.

        Existing tokens - including anything the user typed by hand - are kept
        and only the missing ones are appended, so the label is never
        overwritten (design principle §5.5).
        """
        self.ensure_one()
        if self.move_type not in ("in_invoice", "out_invoice"):
            return False
        tokens = self._od19_pull_origin_tokens()
        added = [
            name
            for name in self._od19_pull_origin_names(source)
            if name and name not in tokens
        ]
        if not added:
            return False
        self.invoice_origin = ", ".join(tokens + added)
        return True

    def _od19_pull_origin_sync_after_remove(self, names):
        """Drop ``names`` from invoice_origin once their lines are gone.

        A number is kept when another source still bound to this document also
        contributes it, so removing one path never wipes the label of a source
        that is still linked.
        """
        self.ensure_one()
        if self.move_type not in ("in_invoice", "out_invoice"):
            return False
        still_used = set()
        for bound, _count in self._od19_pull_bound_sources():
            still_used.update(self._od19_pull_origin_names(bound))
        dropped = [name for name in names if name not in still_used]
        if not dropped:
            return False
        tokens = self._od19_pull_origin_tokens()
        kept = [token for token in tokens if token not in dropped]
        if kept == tokens:
            return False
        self.invoice_origin = ", ".join(kept) or False
        return True
