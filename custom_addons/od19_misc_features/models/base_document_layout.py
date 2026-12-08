# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class BaseDocumentLayout(models.TransientModel):
    _inherit = "base.document.layout"

    # When the company layout is previewed, ``_get_render_information`` passes
    # the wizard itself as ``company`` to the QWeb template, exactly like the
    # core related fields (phone, email, website, vat, ...). The document e-mail
    # fields must therefore exist on the wizard too, otherwise the report footer
    # template raises AttributeError while rendering the preview.
    od19_email_sales = fields.Char(related="company_id.od19_email_sales", readonly=True)
    od19_email_accounts = fields.Char(related="company_id.od19_email_accounts", readonly=True)
