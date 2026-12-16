# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    enable_supplier_quality_block = fields.Boolean(
        string="Block PO from non-qualified vendors",
        default=True,
        help="If enabled, the system will not allow creating POs with vendors whose status is disqualified, suspended, or rejected unless the manager confirms an override with a reason",
    )
