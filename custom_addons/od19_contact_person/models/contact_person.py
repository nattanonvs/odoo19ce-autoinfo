from odoo import api, fields, models


class Od19ContactPersonMixin(models.AbstractModel):
    _name = "od19.contact.person.mixin"
    _description = "OD19 Contact Person Mixin"

    od19_contact_person_id = fields.Many2one(
        comodel_name="res.partner",
        string="Contact Person",
        copy=False,
        help="Person of the counterparty to contact for this document.",
        domain="['|', ('id', '=', partner_id), ('parent_id', '=', partner_id)]",
    )
    od19_contact_phone = fields.Char(
        string="Contact Phone",
        related="od19_contact_person_id.phone",
        readonly=True,
    )
    od19_contact_email = fields.Char(
        string="Contact Email",
        related="od19_contact_person_id.email",
        readonly=True,
    )

    @api.onchange("partner_id")
    def _onchange_partner_id_od19_contact(self):
        for record in self:
            partner = record.partner_id
            if partner and partner.od19_default_contact_id:
                record.od19_contact_person_id = partner.od19_default_contact_id


class StockPicking(models.Model):
    _inherit = ["stock.picking", "od19.contact.person.mixin"]


class AccountMove(models.Model):
    _inherit = ["account.move", "od19.contact.person.mixin"]


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_contact_person = fields.Char(string="Contact Person")
    od19_contact_phone = fields.Char(string="Contact Phone")
    od19_contact_email = fields.Char(string="Contact Email")


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    od19_contact_person = fields.Char(string="Contact Person")
    od19_contact_phone = fields.Char(string="Contact Phone")
    od19_contact_email = fields.Char(string="Contact Email")
