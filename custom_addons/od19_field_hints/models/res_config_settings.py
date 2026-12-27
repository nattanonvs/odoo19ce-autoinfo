# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    od19_field_hints_enabled = fields.Boolean(
        string="Field Hint",
        config_parameter="od19_field_hints.enabled",
        default=True,
        help="Show gray sample/hint/warning text in empty fields; it is display-only and not saved as actual data (refresh the web page after changing the value)",
    )
    od19_field_hints_apply_core = fields.Boolean(
        string="Also applies to standard modules (Core/OCA)",
        config_parameter="od19_field_hints.apply_core",
        default=False,
        help="If off, only our od19_* modules are shown",
    )
    od19_field_hints_required_ux = fields.Boolean(
        string="Highlight required fields",
        config_parameter="od19_field_hints.required_ux",
        default=True,
        help="Add visual cues to required fields: a 'Required' tag under the label "
        "(red when empty, faded when filled), a brand-coloured underline while empty, "
        "a count of empty fields on each tab, and a warning dialog on save that lists "
        "the fields still empty (refresh the web page after changing the value)",
    )
    od19_field_hints_example_hints = fields.Boolean(
        string="Show example text under fields",
        config_parameter="od19_field_hints.example_hints",
        default=False,
        help="Show example text under input fields, only for fields that define their own "
        "hint (override) (refresh the web page after changing the value)",
    )
    od19_field_hints_readiness = fields.Boolean(
        string="Show readiness indicator",
        config_parameter="od19_field_hints.readiness",
        default=True,
        help="Show a form-level readiness badge in the header and a per-line status on "
        "multi-line (one2many) lists — Ready, Warning, Error, Waiting for Review, "
        "Missing Info (refresh the web page after changing the value)",
    )

    def set_values(self):
        super().set_values()
        # `ir.config_parameter.set_param(key, False)` ลบ parameter ทิ้ง และ
        # `_get_client_config` จะอ่านค่า default "True" เมื่อ parameter หายไป
        # จึงต้องเก็บค่าเป็นสตริง "True"/"False" เพื่อให้การปิดสวิตช์ติดจริง
        params = self.env["ir.config_parameter"].sudo()
        params.set_param(
            "od19_field_hints.enabled",
            "True" if self.od19_field_hints_enabled else "False",
        )
        params.set_param(
            "od19_field_hints.required_ux",
            "True" if self.od19_field_hints_required_ux else "False",
        )
        params.set_param(
            "od19_field_hints.example_hints",
            "True" if self.od19_field_hints_example_hints else "False",
        )
        params.set_param(
            "od19_field_hints.readiness",
            "True" if self.od19_field_hints_readiness else "False",
        )
