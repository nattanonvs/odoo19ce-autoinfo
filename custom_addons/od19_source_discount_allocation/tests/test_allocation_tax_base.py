# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.tests import tagged

from .common import Od19SourceDiscountCommon


@tagged("post_install", "-at_install")
class TestAllocationTaxBase(Od19SourceDiscountCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tax = cls.env["account.tax"].create(
            {
                "name": "OD19 SDD VAT 7%",
                "amount": 7.0,
                "amount_type": "percent",
                "type_tax_use": "purchase",
                "company_id": cls.company.id,
            }
        )

    def test_line_subtotal_and_tax_follow_discount(self):
        po = self._make_po([40000.0, 60000.0])
        po.od19_src_discount_lumpsum = 6000.0
        bill = self._make_vendor_bill(po, po.order_line[0], tax_ids=[self.tax.id])

        line = bill.invoice_line_ids
        self.assertAlmostEqual(line.price_subtotal, 40000.0)

        bill.od19_action_allocate_source_discount()

        # allocated = 6000 x (40000/100000) = 2400 -> subtotal 37600, VAT 7% = 40232
        self.assertAlmostEqual(bill.od19_src_discount_total, 2400.0)
        self.assertAlmostEqual(line.price_subtotal, 37600.0)
        self.assertAlmostEqual(line.price_total, 40232.0)
        self.assertAlmostEqual(line.od19_doc_discount_amt, 2400.0)
        self.assertAlmostEqual(line.od19_doc_discount_base, 40000.0)

    def test_discount_percentage_is_adjusted(self):
        po = self._make_po([40000.0, 60000.0])
        po.od19_src_discount_lumpsum = 6000.0
        bill = self._make_vendor_bill(po, po.order_line[0])
        bill.od19_action_allocate_source_discount()
        # 2400 / 40000 = 6%
        self.assertAlmostEqual(bill.invoice_line_ids.discount, 6.0)
