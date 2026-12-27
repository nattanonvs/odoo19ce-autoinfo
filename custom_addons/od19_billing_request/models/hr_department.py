# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class HrDepartment(models.Model):
    _inherit = "hr.department"

    od19_bri_ar_sequence_id = fields.Many2one(
        "ir.sequence",
        string="Billing Request Sequence (AR)",
        check_company=True,
        help="Sequence used to number customer (AR) billing requests raised by "
        "this department (e.g. prefix BRI/IA/AR/). When empty, a "
        "department-code sequence is provisioned automatically on first use.",
    )
    od19_bri_ap_sequence_id = fields.Many2one(
        "ir.sequence",
        string="Billing Request Sequence (AP)",
        check_company=True,
        help="Sequence used to number vendor (AP) billing requests raised by "
        "this department (e.g. prefix BRI/IA/AP/). When empty, a "
        "department-code sequence is provisioned automatically on first use.",
    )
