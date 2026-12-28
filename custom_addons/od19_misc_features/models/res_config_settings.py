# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    od19_logo_iso = fields.Binary(
        related="company_id.od19_logo_iso",
        readonly=False,
        string="ISO Logo",
    )
    od19_email_sales = fields.Char(
        related="company_id.od19_email_sales",
        readonly=False,
        string="Document E-mail: Sales",
    )
    od19_email_accounts = fields.Char(
        related="company_id.od19_email_accounts",
        readonly=False,
        string="Document E-mail: Accounting",
    )
    od19_add_customer_vendor_follower = fields.Boolean(
        string="Add Customer/Vendor to Followers",
        config_parameter="od19_misc_features.add_customer_vendor_follower",
        default=False,
        help="When enabled, the customer (sales) or vendor (purchases) of a document "
             "is automatically added as a follower on the chatter of every module. "
             "Off by default.",
    )
