# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields, models


class Od19IsoDarChangeLine(models.Model):
    _name = "od19.iso.dar.change.line"
    _description = "ISO DAR Change Line"

    dar_id = fields.Many2one(
        "od19.iso.dar", string="DAR Request", required=True, ondelete="cascade"
    )
    field_changed = fields.Char(string="Subject/Topic Changed")
    before_value = fields.Char(string="Old Value")
    after_value = fields.Char(string="New Value")
    impact = fields.Text(string="Impact")
    note = fields.Char(string="Note")
