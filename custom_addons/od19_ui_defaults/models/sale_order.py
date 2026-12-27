# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_customer_legal_name = fields.Char(
        string="Customer (full name)",
        compute="_compute_od19_customer_legal_name",
        help="Full legal customer name shown under the document number. "
        "Uses the Thai tax name (e.g. 'บริษัท xxx จำกัด') when available, "
        "otherwise the partner name.",
    )
    od19_address_collapse_label = fields.Char(
        string="Invoice & Delivery Address",
        compute="_compute_od19_address_collapse_label",
        help="One-line summary of the invoice and delivery addresses, shown "
        "in the collapsed header line.",
    )

    @api.depends("partner_id")
    def _compute_od19_customer_legal_name(self):
        for order in self:
            partner = order.partner_id
            if not partner:
                order.od19_customer_legal_name = False
                continue
            # od19_partner_thai_fields adds tax_name when installed; fall back
            # to the plain partner name so the header never shows an empty line.
            tax_name = partner.tax_name if "tax_name" in partner._fields else False
            order.od19_customer_legal_name = tax_name or partner.name

    @api.depends("partner_invoice_id", "partner_shipping_id")
    def _compute_od19_address_collapse_label(self):
        for order in self:
            parts = []
            if order.partner_invoice_id:
                parts.append("Invoice to: %s" % order.partner_invoice_id.display_name)
            if order.partner_shipping_id:
                parts.append("Deliver to: %s" % order.partner_shipping_id.display_name)
            order.od19_address_collapse_label = "   ·   ".join(parts)
