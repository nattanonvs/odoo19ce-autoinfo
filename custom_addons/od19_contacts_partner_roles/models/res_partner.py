from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .. import hooks


class ResPartner(models.Model):
    _inherit = "res.partner"

    # Odoo 19 base partner in this workspace has no `mobile` field, but Task 1
    # requires accepting mobile as a valid contact channel.
    mobile = fields.Char(string="Mobile")
    od19_is_commercial_customer = fields.Boolean(string="Commercial Customer")
    od19_is_project_owner = fields.Boolean(string="Project (end-user)")
    od19_is_contractor = fields.Boolean(string="Contractor")

    @staticmethod
    def _od19_normalize_contact_value(value):
        if not value:
            return ""
        return value.strip()

    @api.constrains(
        "od19_is_commercial_customer",
        "od19_is_project_owner",
        "od19_is_contractor",
        "email",
        "phone",
        "mobile",
        "is_company",
    )
    def _check_od19_partner_roles(self):
        for partner in self:
            contact_channels = (
                self._od19_normalize_contact_value(partner.email),
                self._od19_normalize_contact_value(partner.phone),
                self._od19_normalize_contact_value(partner.mobile),
            )
            if partner.od19_is_commercial_customer and not any(contact_channels):
                raise ValidationError(
                    "Commercial customers must have at least one contact channel."
                )

            if partner.od19_is_project_owner and not partner.is_company:
                raise ValidationError("Project owners must be companies.")

            if partner.od19_is_contractor and not partner.is_company:
                raise ValidationError("Contractors must be companies.")

    def _run_od19_sales_partner_role_backfill(self):
        hooks.backfill_sales_partner_roles(self.env)

    def _register_hook(self):
        result = super()._register_hook()
        self._run_od19_sales_partner_role_backfill()
        return result
