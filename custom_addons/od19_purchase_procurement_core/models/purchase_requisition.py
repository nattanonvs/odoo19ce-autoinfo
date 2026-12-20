from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class PurchaseRequisition(models.Model):
    _inherit = ["purchase.requisition", "od19.validation.mixin"]

    _OD19_APPROVAL_STATE_WRITE_CTX = "od19_allow_approval_state_write"
    _OD19_SKIP_INVALIDATION_CTX = "od19_skip_approval_invalidation"
    _OD19_MATERIAL_FIELDS = {
        "currency_id",
        "date_start",
        "description",
        "line_ids",
        "requisition_type",
        "vendor_id",
    }

    od19_entry_mode = fields.Selection(
        [
            ("requisition", "Purchase Requisition"),
            ("direct", "Direct Purchase Order"),
        ],
        string="Entry Mode",
        default="requisition",
        required=True,
        tracking=True,
    )
    od19_approval_state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
        ],
        string="Approval State",
        default="draft",
        required=True,
        tracking=True,
        copy=False,
    )

    def _od19_reset_approval_if_needed(self):
        reset_candidates = self.filtered(
            lambda requisition: requisition.od19_approval_state == "approved"
            and requisition.state == "draft"
        )
        if not reset_candidates:
            return
        super(
            PurchaseRequisition,
            reset_candidates.with_context(
                **{
                    self._OD19_APPROVAL_STATE_WRITE_CTX: True,
                    self._OD19_SKIP_INVALIDATION_CTX: True,
                }
            ),
        ).write({"od19_approval_state": "draft"})

    def write(self, vals):
        if (
            "od19_approval_state" in vals
            and not self.env.context.get(self._OD19_APPROVAL_STATE_WRITE_CTX)
        ):
            raise UserError(
                _(
                    "Cannot change the Approval State directly because it is "
                    "controlled by the approval buttons. Go to Purchase Agreement "
                    "\u203a Approval State, then use 'Submit for Approval' and "
                    "'Approve' and try again."
                )
            )
        needs_invalidation = (
            not self.env.context.get(self._OD19_SKIP_INVALIDATION_CTX)
            and bool(self._OD19_MATERIAL_FIELDS.intersection(vals))
        )
        reset_candidates = self if needs_invalidation else self.browse()
        result = super().write(vals)
        if reset_candidates:
            reset_candidates._od19_reset_approval_if_needed()
        return result

    # ------------------------------------------------------------------
    # Server-side workflow gate (OD19 Validation & Feedback Standard)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Required data per approval step with Where / How-to-fix.

        Each entry answers *What is wrong?* (the missing field), *Where?*
        (the form section) and *What should the user do?* (the fix) so a
        blocked approval is actionable instead of a generic error. The
        vendor is only mandatory for a Blanket Order, matching the core
        requirement on ``vendor_id``.
        """
        self.ensure_one()
        agreement = _("Purchase Agreement")
        fields_required = ["user_id", "line_ids"]
        section_map = {"user_id": agreement, "line_ids": _("Products")}
        fix_map = {
            "user_id": _(
                "assign the purchase representative responsible for this agreement"
            ),
            "line_ids": _("add at least one product line"),
        }
        if self.requisition_type == "blanket_order":
            fields_required.insert(1, "vendor_id")
            section_map["vendor_id"] = agreement
            fix_map["vendor_id"] = _("select the vendor for this agreement")
        spec = (fields_required, section_map, fix_map)
        return {"submit": spec, "approve": spec}

    def _od19_gate(self, stage, action_label):
        """Block the stage change while any required field is missing."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map
        )

    def action_od19_submit_for_approval(self):
        for requisition in self:
            if requisition.od19_approval_state != "draft":
                raise UserError(
                    _(
                        "Cannot submit this purchase agreement for approval "
                        "because its Approval State is not 'Draft'. Go to "
                        "Purchase Agreement \u203a Approval State, then edit the "
                        "agreement to reset the approval and try again."
                    )
                )
            requisition._od19_gate(
                "submit", _("submit this purchase agreement for approval")
            )
        self.with_context(**{self._OD19_APPROVAL_STATE_WRITE_CTX: True}).write(
            {"od19_approval_state": "submitted"}
        )

    def action_od19_approve(self):
        if not self.env.user.has_group("purchase.group_purchase_manager"):
            raise AccessError(_("Only purchase managers can approve procurement documents."))
        for requisition in self:
            if requisition.od19_approval_state != "submitted":
                raise UserError(
                    _(
                        "Cannot approve this purchase agreement because its "
                        "Approval State is not 'Submitted'. Go to Purchase "
                        "Agreement \u203a Approval State, then click 'Submit for "
                        "Approval' first and try again."
                    )
                )
            requisition._od19_gate(
                "approve", _("approve this purchase agreement")
            )
        self.with_context(**{self._OD19_APPROVAL_STATE_WRITE_CTX: True}).write(
            {"od19_approval_state": "approved"}
        )

    def action_confirm(self):
        self.ensure_one()
        if self.od19_approval_state != "approved":
            raise UserError(
                _(
                    "Cannot confirm this purchase agreement because it has not "
                    "been approved. Go to Purchase Agreement \u203a Approval "
                    "State, then click 'Submit for Approval' and have a Purchase "
                    "Manager click 'Approve' and try again."
                )
            )
        return super().action_confirm()


class PurchaseRequisitionLine(models.Model):
    _inherit = "purchase.requisition.line"

    _OD19_MATERIAL_FIELDS = {
        "price_unit",
        "product_id",
        "product_qty",
        "product_uom_id",
    }

    od19_qty_received = fields.Float(
        string="Received",
        compute="_compute_od19_qty_received",
        digits="Product Unit",
    )

    @api.depends(
        "requisition_id.purchase_ids.state",
        "requisition_id.purchase_ids.order_line.qty_received",
    )
    def _compute_od19_qty_received(self):
        # Mirrors the core ``_compute_ordered_qty`` call-off roll-up but sums the
        # ``qty_received`` of the purchase order lines instead of the ordered
        # quantity, so an agreement line reflects how much was actually received.
        line_found = defaultdict(set)
        for line in self:
            total = 0.0
            for po in line.requisition_id.purchase_ids.filtered(
                lambda purchase_order: purchase_order.state == "purchase"
            ):
                for po_line in po.order_line.filtered(
                    lambda order_line: order_line.product_id == line.product_id
                ):
                    if po_line.product_uom_id != line.product_uom_id:
                        total += po_line.product_uom_id._compute_quantity(
                            po_line.qty_received, line.product_uom_id
                        )
                    else:
                        total += po_line.qty_received
            if line.product_id not in line_found[line.requisition_id]:
                line.od19_qty_received = total
                line_found[line.requisition_id].add(line.product_id)
            else:
                line.od19_qty_received = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        if not self.env.context.get("od19_skip_approval_invalidation"):
            lines.requisition_id._od19_reset_approval_if_needed()
        return lines

    def write(self, vals):
        reset_candidates = (
            self.requisition_id
            if (
                not self.env.context.get("od19_skip_approval_invalidation")
                and bool(self._OD19_MATERIAL_FIELDS.intersection(vals))
            )
            else self.env["purchase.requisition"]
        )
        result = super().write(vals)
        if reset_candidates:
            reset_candidates._od19_reset_approval_if_needed()
        return result

    def unlink(self):
        reset_candidates = (
            self.requisition_id
            if not self.env.context.get("od19_skip_approval_invalidation")
            else self.env["purchase.requisition"]
        )
        result = super().unlink()
        if reset_candidates:
            reset_candidates._od19_reset_approval_if_needed()
        return result
