# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import fields
from odoo.tests.common import TransactionCase


class Od19SourceDiscountCommon(TransactionCase):
    """Base helpers for building source documents + bills with lineage."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.vendor = cls.env["res.partner"].create({"name": "OD19 SDD Vendor"})
        cls.customer = cls.env["res.partner"].create({"name": "OD19 SDD Customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "OD19 SDD Product",
                "purchase_ok": True,
                "sale_ok": True,
                "type": "consu",
                "taxes_id": [(5, 0, 0)],
                "supplier_taxes_id": [(5, 0, 0)],
            }
        )

    # ------------------------------------------------------------------
    # Purchase (AP)
    # ------------------------------------------------------------------
    def _make_po(self, amounts):
        """Create a PO with one line per amount (qty 1, no tax)."""
        return self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_qty": 1.0,
                            "price_unit": amount,
                            "tax_ids": [(5, 0, 0)],
                        },
                    )
                    for amount in amounts
                ],
            }
        )

    def _make_vendor_bill(self, po, po_lines, tax_ids=None):
        """Create a draft vendor bill pulling the given PO lines."""
        return self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 1.0,
                            "price_unit": po_line.price_unit,
                            "purchase_line_id": po_line.id,
                            "tax_ids": [(6, 0, tax_ids or [])],
                        },
                    )
                    for po_line in po_lines
                ],
            }
        )

    # ------------------------------------------------------------------
    # Sale (AR)
    # ------------------------------------------------------------------
    def _make_so(self, amounts):
        return self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1.0,
                            "price_unit": amount,
                            "tax_ids": [(5, 0, 0)],
                        },
                    )
                    for amount in amounts
                ],
            }
        )

    def _make_customer_invoice(self, so, so_lines):
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.customer.id,
                "invoice_date": fields.Date.today(),
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 1.0,
                            "price_unit": so_line.price_unit,
                            "sale_line_ids": [(6, 0, [so_line.id])],
                            "tax_ids": [(5, 0, 0)],
                        },
                    )
                    for so_line in so_lines
                ],
            }
        )
