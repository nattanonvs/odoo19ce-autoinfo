# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseRequestLineMakePurchaseOrder(models.TransientModel):
    _inherit = "purchase.request.line.make.purchase.order"

    department_id = fields.Many2one(
        comodel_name="hr.department",
        string="Requesting Department",
        help="Department carried over from the purchase request. Used together "
        "with the purchase type to pick the correct document sequence.",
    )
    od19_purchase_type = fields.Selection(
        [
            ("local", "Local"),
            ("indent", "Indent/Import"),
            ("bulk", "Bulk"),
        ],
        string="Purchase Type",
        default="local",
        required=True,
        help="Local uses the department PB/PT/PI/PF sequence. "
        "Indent/Import uses the department IB/IT/II sequence. "
        "Bulk uses the shared BULK sequence.",
    )
    od19_sequence_preview = fields.Char(
        string="Sequence Preview",
        compute="_compute_od19_sequence_preview",
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get("department_id"):
            return res
        request_ids = [
            cmd[2].get("request_id")
            for cmd in res.get("item_ids", [])
            if len(cmd) > 2 and cmd[2].get("request_id")
        ]
        if not request_ids:
            return res
        departments = (
            self.env["purchase.request"].browse(request_ids).mapped("department_id")
        )
        if len(departments) == 1:
            res["department_id"] = departments.id
        return res

    @api.depends("department_id", "od19_purchase_type")
    def _compute_od19_sequence_preview(self):
        for wiz in self:
            sequence = False
            if wiz.department_id:
                if wiz.od19_purchase_type == "indent":
                    sequence = (
                        wiz.department_id.po_indent_sequence_id
                        or wiz.department_id.po_sequence_id
                    )
                elif wiz.od19_purchase_type == "bulk":
                    sequence = wiz.env.ref(
                        "od19_purchase_document_sequence.seq_purchase_order_bulk",
                        raise_if_not_found=False,
                    )
                else:
                    sequence = wiz.department_id.po_sequence_id
            wiz.od19_sequence_preview = sequence.name if sequence else False

    @api.model
    def _prepare_purchase_order(self, picking_type, company, origin):
        data = super()._prepare_purchase_order(picking_type, company, origin)
        if self.department_id:
            data["department_id"] = self.department_id.id
        data["od19_purchase_type"] = self.od19_purchase_type
        return data

    def make_purchase_order(self):
        self.ensure_one()
        if not self.department_id:
            raise UserError(
                _(
                    "Please select the Requesting Department before creating "
                    "the RFQ. The department decides which document sequence "
                    "(PB/PT/PI/PF or IB/IT/II) is used."
                )
            )
        return super().make_purchase_order()
