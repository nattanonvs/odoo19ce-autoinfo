# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class IsoDocumentCategory(models.Model):
    _name = "od19.iso.document.category"
    _description = "ISO Document Category"
    _order = "prefix"

    name = fields.Char(string="Document Type", required=True)
    prefix = fields.Char(
        string="Prefix",
        required=True,
        help="Document Code Prefix, e.g. FM, PM, WI, REC, MANUAL",
    )
    use_sequence = fields.Boolean(
        string="Use Control Number",
        default=True,
        help="On = auto-generate code (prefix-department-sequence); Off = do not auto-generate code (e.g. memo/system manual/policy), but the prefix can still be used later if turned back on",
    )
    description = fields.Text(string="Description")
    active = fields.Boolean(string="Active", default=True)
