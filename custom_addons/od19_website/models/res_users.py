from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    od19_portal_home = fields.Boolean(
        string="Land on the Employee Portal",
        default=False,
        help="When enabled, this user is taken to the employee portal right "
             "after logging in instead of the backend. Leave it off for staff "
             "who work mainly in the backend. Administrators always keep "
             "landing on the backend.",
    )
