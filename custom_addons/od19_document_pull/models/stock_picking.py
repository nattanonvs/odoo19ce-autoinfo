# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
"""Keep the "Source Document" label of a receipt / delivery trustworthy.

In Odoo 19 the real lineage of a transfer is relational (``sale_id`` /
``purchase_id``): the pull wizard looks source documents up by partner and
state, so a mistyped ``origin`` can no longer hide a document. The ``origin``
text is therefore only a display label - this module keeps that label honest
by (1) exposing the relational source next to it and (2) making it read-only
once the transfer is really linked. A transfer the warehouse created on its
own has no source, so it stays fully editable.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    od19_has_source = fields.Boolean(
        string="Has Source / มีเอกสารต้นทาง",
        compute="_compute_od19_source",
        search="_search_od19_has_source",
        help="Set when the transfer is linked to a sale or purchase order.",
    )
    od19_source_document = fields.Char(
        string="Relational Source / ต้นทาง (เชิงสัมพันธ์)",
        compute="_compute_od19_source",
        help="Name of the linked sale / purchase order, read from the "
        "relational link - not from the editable origin text.",
    )

    @api.depends("sale_id", "purchase_id")
    def _compute_od19_source(self):
        for picking in self:
            source = picking.sale_id or picking.purchase_id
            picking.od19_has_source = bool(source)
            picking.od19_source_document = (
                source.display_name if source else False
            )

    def _search_od19_has_source(self, operator, value):
        """Make the computed flag usable in search filters / report domains.

        The ORM normalises ``("od19_has_source", "=", True)`` into the ``in``
        operator before it reaches this method (``_operator_equal_as_in``), so
        both the plain and the normalised operators are accepted.
        """
        if operator in ("=", "in"):
            wants_source = True
        elif operator in ("!=", "not in"):
            wants_source = False
        else:
            raise UserError(
                _("Unsupported operator for the source line filter.")
            )
        if wants_source:
            return [
                "|",
                ("sale_id", "!=", False),
                ("purchase_id", "!=", False),
            ]
        return [
            "&",
            ("sale_id", "=", False),
            ("purchase_id", "=", False),
        ]

    def write(self, vals):
        # Keep a linked transfer's label in sync with its real source: once a
        # transfer has a source and a label, the label can not be re-typed by
        # hand (fix the link instead). An unlinked transfer is untouched, and
        # an empty label can still be filled.
        if "origin" in vals and not self.env.context.get("od19_allow_origin_change"):
            new_origin = vals["origin"]
            for picking in self:
                if (
                    picking.od19_has_source
                    and picking.origin
                    and new_origin != picking.origin
                ):
                    raise UserError(
                        _(
                            "The source document of %(picking)s is linked to "
                            "%(source)s; its label can not be changed by hand.",
                            picking=picking.display_name,
                            source=picking.od19_source_document,
                        )
                    )
        return super().write(vals)

    def od19_action_open_assign_source_wizard(self):
        """Open the wizard that links this transfer back to a SO / PO."""
        self.ensure_one()
        if self.state in ("done", "cancel"):
            raise UserError(
                _(
                    "A transfer that is done or cancelled can not be linked "
                    "to a source document."
                )
            )
        if self.od19_has_source:
            raise UserError(
                _(
                    "This transfer is already linked to %(source)s.",
                    source=self.od19_source_document,
                )
            )
        return {
            "name": _("Assign Source Document / ผูกเอกสารต้นทาง"),
            "type": "ir.actions.act_window",
            "res_model": "od19.picking.assign.source",
            "view_mode": "form",
            "target": "new",
            "context": {"default_picking_id": self.id},
        }
