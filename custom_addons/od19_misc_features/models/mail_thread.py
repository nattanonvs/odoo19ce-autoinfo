# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models

ADD_CUSTOMER_VENDOR_FOLLOWER_PARAM = "od19_misc_features.add_customer_vendor_follower"


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    def _message_auto_subscribe(self, updated_values, followers_existing_policy="skip"):
        res = super()._message_auto_subscribe(
            updated_values, followers_existing_policy=followers_existing_policy)
        # Only act when a customer/vendor partner field is being set or changed.
        if not any(updated_values.get(fname) for fname in self._mail_get_partner_fields()):
            return res
        # Global switch, off by default. Applies to every mail.thread model
        # (sales, purchases, accounting, ...) regardless of per-model overrides.
        if self.env["ir.config_parameter"].sudo().get_param(
                ADD_CUSTOMER_VENDOR_FOLLOWER_PARAM, "False") != "True":
            return res
        for record in self:
            customer = record._mail_get_customer()
            if customer:
                self.env["mail.followers"]._insert_followers(
                    record._name, record.ids, customer.ids,
                    subtypes=None, check_existing=True, existing_policy="skip")
        return res
