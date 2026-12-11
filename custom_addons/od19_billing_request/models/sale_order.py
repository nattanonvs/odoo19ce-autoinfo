# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_ar_billing_mode = fields.Selection(
        [
            ("default", "Use Partner/Company Default"),
            ("direct", "Direct"),
            ("two_step", "Two Step"),
        ],
        string="AR Billing Mode",
        default="default",
    )

    od19_billing_request_available = fields.Boolean(
        string="Billing Request Available",
        compute="_compute_od19_billing_request_available",
        help="Show the Billing Request button only when at least one line is "
        "set to Invoice Policy 'Ordered quantities' and can still be "
        "invoiced (qty_to_invoice > 0); lines set to 'Delivered quantities' "
        "are excluded so the bill is created from the delivery instead.",
    )

    od19_billing_request_count = fields.Integer(
        string="Billing Requests",
        compute="_compute_od19_billing_summary",
    )
    od19_billing_summary_state = fields.Selection(
        [
            ("none", "Not Requested"),
            ("draft", "Draft"),
            ("submitted", "Awaiting Billing"),
            ("invoiced", "Invoiced"),
        ],
        string="Billing Status",
        compute="_compute_od19_billing_summary",
    )

    @api.depends(
        "state",
        "order_line.product_id",
        "order_line.qty_to_invoice",
    )
    def _compute_od19_billing_request_available(self):
        for order in self:
            order.od19_billing_request_available = order.state == "sale" and any(
                line.product_id.invoice_policy == "order" and line.qty_to_invoice > 0
                for line in order.order_line
            )

    @api.depends("state")
    def _compute_od19_billing_summary(self):
        """Summarise the active billing requests opened from this order.

        Requests are linked back through ``origin_ref`` (a Reference field
        storing ``"sale.order,<id>"``); rejected/cancelled requests are
        excluded so the button only reflects what is still in flight.
        """
        Request = self.env["od19.billing.request"].sudo()
        for order in self:
            requests = Request.search(
                [
                    ("origin_ref", "=", "%s,%s" % (order._name, order.id)),
                    ("state", "in", ("draft", "submitted", "invoiced")),
                ]
            )
            order.od19_billing_request_count = len(requests)
            states = set(requests.mapped("state"))
            if "invoiced" in states:
                order.od19_billing_summary_state = "invoiced"
            elif "submitted" in states:
                order.od19_billing_summary_state = "submitted"
            elif "draft" in states:
                order.od19_billing_summary_state = "draft"
            else:
                order.od19_billing_summary_state = "none"

    def action_od19_create_billing_request(self):
        """เปิดคำขอเปิดบิล (AR) จากใบสั่งขาย (เรียกจากปุ่มบนฟอร์ม Sale Order).

        ดึงเฉพาะบรรทัดที่ยังเปิดบิลได้ (``qty_to_invoice > 0``) เท่านั้น:
        บรรทัดที่ออกบิลไปบางส่วนจะเหลือเฉพาะยอดที่ยังไม่ถูกเปิดบิล และบรรทัด
        ที่ออกบิลครบแล้วจะไม่ถูกดึงเข้ามาเลย.
        """
        self.ensure_one()
        if self.state != "sale":
            raise UserError(
                _("The sales order must be confirmed before a billing "
                  "request can be opened.")
            )
        request = self.env["od19.billing.request"].create(
            {
                "direction": "ar",
                "origin_ref": "%s,%s" % (self._name, self.id),
                "partner_id": self.partner_id.id,
            }
        )
        lines = request._od19_pull_candidate_lines(self)
        if lines:
            request._od19_pull_apply(self, lines)
        return {
            "type": "ir.actions.act_window",
            "name": _("Billing Request"),
            "res_model": "od19.billing.request",
            "res_id": request.id,
            "view_mode": "form",
            "target": "current",
        }
