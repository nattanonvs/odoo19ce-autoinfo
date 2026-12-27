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

    @api.depends("request_id.od19_project_id")
    def _compute_od19_project_id(self):
        for line in self:
            if not line.od19_project_id:
                line.od19_project_id = line.request_id.od19_project_id
