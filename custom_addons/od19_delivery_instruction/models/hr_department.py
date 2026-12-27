# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class HrDepartment(models.Model):
    _inherit = "hr.department"

    od19_di_sequence_id = fields.Many2one(
        "ir.sequence",
        string="Delivery Instruction Sequence",
        check_company=True,
        help="Sequence used to number Delivery Instructions raised by this "
        "department (e.g. prefix DI/IA/26/). When empty, a department-code "
        "sequence is provisioned automatically on first use.",
    )
