from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    od19_price_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Price Terms",
        domain=[("term_type", "=", "price")],
        tracking=True,
    )
    od19_delivery_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Delivery Terms",
        domain=[("term_type", "=", "delivery")],
        tracking=True,
    )
    od19_payment_product_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Payment Terms (Product)",
        domain=[("term_type", "=", "payment_product")],
        tracking=True,
    )
    od19_payment_engineering_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Payment Terms (Engineering)",
        domain=[("term_type", "=", "payment_engineering")],
        tracking=True,
    )
    od19_validity_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Validity Terms",
        domain=[("term_type", "=", "validity")],
        tracking=True,
    )
    od19_warranty_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Warranty Terms",
        domain=[("term_type", "=", "warranty")],
        tracking=True,
    )
    od19_credit_term_id = fields.Many2one(
        "od19.sale.term.template",
        string="Credit Terms",
        domain=[("term_type", "=", "credit")],
        tracking=True,
    )
    od19_price_term_text = fields.Text(
        string="Price Terms (Custom)",
        help="Free text for this document only. It replaces the selected Price "
        "Terms template and is not stored as a reusable template.",
    )
    od19_delivery_term_text = fields.Text(
        string="Delivery Terms (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Delivery Terms template and is not stored as a reusable template.",
    )
    od19_payment_product_term_text = fields.Text(
        string="Payment Terms (Product) (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Payment Terms (Product) template and is not stored as a reusable template.",
    )
    od19_payment_engineering_term_text = fields.Text(
        string="Payment Terms (Engineering) (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Payment Terms (Engineering) template and is not stored as a reusable template.",
    )
    od19_validity_term_text = fields.Text(
        string="Validity Terms (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Validity Terms template and is not stored as a reusable template.",
    )
    od19_warranty_term_text = fields.Text(
        string="Warranty Terms (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Warranty Terms template and is not stored as a reusable template.",
    )
    od19_credit_term_text = fields.Text(
        string="Credit Terms (Custom)",
        help="Free text for this document only. It replaces the selected "
        "Credit Terms template and is not stored as a reusable template.",
    )
    od19_terms_text = fields.Text(
        string="Terms Text",
        compute="_compute_od19_terms_text",
        help="Concatenated text of all selected term templates for report display.",
    )

    @api.depends(
        "od19_price_term_id.content",
        "od19_delivery_term_id.content",
        "od19_payment_product_term_id.content",
        "od19_payment_engineering_term_id.content",
        "od19_validity_term_id.content",
        "od19_warranty_term_id.content",
        "od19_credit_term_id.content",
        "od19_price_term_text",
        "od19_delivery_term_text",
        "od19_payment_product_term_text",
        "od19_payment_engineering_term_text",
        "od19_validity_term_text",
        "od19_warranty_term_text",
        "od19_credit_term_text",
    )
    def _compute_od19_terms_text(self):
        """Concatenate the effective terms text for every slot.

        For each slot (price, delivery, payment product, payment
        engineering, validity, warranty, credit) the manually typed text
        takes precedence over the selected template. Slots are concatenated
        in a fixed order so the resulting block is deterministic regardless
        of the order in which the user filled them in.
        """
        pairs = (
            ("od19_price_term_id", "od19_price_term_text"),
            ("od19_delivery_term_id", "od19_delivery_term_text"),
            ("od19_payment_product_term_id", "od19_payment_product_term_text"),
            ("od19_payment_engineering_term_id", "od19_payment_engineering_term_text"),
            ("od19_validity_term_id", "od19_validity_term_text"),
            ("od19_warranty_term_id", "od19_warranty_term_text"),
            ("od19_credit_term_id", "od19_credit_term_text"),
        )
        for order in self:
            parts = []
            for term_field, text_field in pairs:
                manual = order[text_field]
                if manual and manual.strip():
                    parts.append(manual.strip())
                    continue
                template = order[term_field]
                if template and template.content:
                    parts.append(template.content.strip())
            order.od19_terms_text = "\n\n".join(parts) if parts else False
