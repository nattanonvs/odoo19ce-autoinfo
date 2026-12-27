# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    od19_di_block_over_stock = fields.Boolean(
        string="Delivery Instruction: Block Over-Stock",
        default=False,
        help="When enabled, submitting a Delivery Instruction that instructs more "
             "than the available stock is blocked. Disabled by default: the check "
             "only warns (availability is information, not authorization).",
    )
    od19_di_require_assign_admin = fields.Boolean(
        string="Delivery Instruction: Require Assigned Admin",
        default=False,
        help="When enabled, an Assigned Admin must be set before submitting a "
             "Delivery Instruction.",
    )
