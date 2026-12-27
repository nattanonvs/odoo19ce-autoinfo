# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import _, api, models


class PurchaseRequestLineMakePurchaseOrder(models.TransientModel):
    _inherit = "purchase.request.line.make.purchase.order"

    @api.model
    def _prepare_purchase_order(self, picking_type, company, origin):
        """Propagate vendor_ref and your_ref from PR to PO.

        The origin parameter is the PR origin string. We look up the
        purchase request from the first item to read the vendor/your
        reference fields.
        """
        data = super()._prepare_purchase_order(picking_type, company, origin)
        request = self.item_ids.mapped("request_id")[:1]
        if request:
            if request.od19_vendor_ref:
                data["partner_ref"] = request.od19_vendor_ref
            if request.od19_your_ref:
                data["od19_your_ref"] = request.od19_your_ref
        return data

    def make_purchase_order(self):
        result = super().make_purchase_order()
        self._od19_apply_line_overrides()
        self._od19_notify_po_opened(result)
        return result

    def _od19_apply_line_overrides(self):
        """Carry the negotiated price and project from the PR on to the PO.

        The standard wizard writes ``product_qty`` after creating each PO line,
        which re-runs the stored ``price_unit`` compute and overrides whatever
        was prepared at creation. Re-applying the purchase-request values here
        (on the freshly created draft PO) makes the negotiated price win.
        """
        for item in self.item_ids:
            pr_line = item.line_id
            po_lines = pr_line.purchase_lines
            if not po_lines:
                continue
            vals = {}
            if pr_line.od19_price_unit:
                vals["price_unit"] = pr_line.od19_price_unit
            if pr_line.od19_discount:
                vals["discount"] = pr_line.od19_discount
            if pr_line.od19_taxes_id:
                vals["taxes_id"] = [(6, 0, pr_line.od19_taxes_id.ids)]
            project = (
                pr_line.od19_project_id
                if "od19_project_id" in pr_line._fields
                else False
            )
            if not project and "od19_project_id" in pr_line.request_id._fields:
                project = pr_line.request_id.od19_project_id
            if project and "od19_project_id" in po_lines._fields:
                vals["od19_project_id"] = project.id
            if vals:
                po_lines.write(vals)

    def _od19_notify_po_opened(self, result):
        """Notify the requester and the approver that a PO has been opened."""
        po_ids = []
        for leaf in result.get("domain", []) if isinstance(result, dict) else []:
            if isinstance(leaf, (list, tuple)) and len(leaf) == 3 and leaf[0] == "id":
                po_ids = leaf[2]
        orders = self.env["purchase.order"].browse(po_ids)
        requests = self.item_ids.mapped("request_id")
        partners = requests.mapped("requested_by.partner_id") | requests.mapped(
            "assigned_to.partner_id"
        )
        if not orders or not partners:
            return
        po_names = ", ".join(orders.mapped("name"))
        self.env["notification.service"].notify(
            partners=partners,
            message=_(
                "Purchase Order opened: %s\nFrom purchase request(s): %s"
            )
            % (po_names, ", ".join(requests.mapped("name"))),
            event="purchase_order_open",
            subject=_("Purchase Order Opened: %s") % po_names,
        )
