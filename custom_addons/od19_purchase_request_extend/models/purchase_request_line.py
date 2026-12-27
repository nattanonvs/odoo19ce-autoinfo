from odoo import api, fields, models


class PurchaseRequestLine(models.Model):
    _inherit = "purchase.request.line"

    od19_project_id = fields.Many2one(
        comodel_name="project.project",
        string="Project",
        compute="_compute_od19_project_id",
        store=True,
        readonly=False,
        index=True,
        help="Project for this line. Defaults to the request's project.",
    )
    od19_justification = fields.Text(
        string="Line Justification",
    )
    od19_asset_id = fields.Many2one(
        comodel_name="account.asset",
        string="Related Asset",
        ondelete="set null",
        help="If this line relates to an existing asset",
    )
    od19_qty_shortfall = fields.Float(
        string="Shortfall Qty",
        digits="Product Unit of Measure",
        compute="_compute_od19_shortfall",
        help="Requested quantity that was not ordered on any RFQ/PO "
        "(requested - ordered).",
    )
    od19_shortfall_value = fields.Monetary(
        string="Shortfall Value",
        currency_field="currency_id",
        compute="_compute_od19_shortfall",
        help="Share of the line estimated cost that corresponds to the shortfall "
        "quantity.",
    )

    @api.depends(
        "product_qty",
        "purchased_qty",
        "estimated_cost",
        "cancelled",
        "purchase_lines",
    )
    def _compute_od19_shortfall(self):
        for rec in self:
            if rec.cancelled:
                rec.od19_qty_shortfall = 0.0
                rec.od19_shortfall_value = 0.0
                continue
            shortfall = max(0.0, rec.product_qty - rec.purchased_qty)
            rec.od19_qty_shortfall = shortfall
            if rec.product_qty:
                rec.od19_shortfall_value = rec.estimated_cost * (
                    shortfall / rec.product_qty
                )
            else:
                rec.od19_shortfall_value = 0.0

    @api.depends("request_id.od19_project_id")
    def _compute_od19_project_id(self):
        for line in self:
            if not line.od19_project_id:
                line.od19_project_id = line.request_id.od19_project_id
