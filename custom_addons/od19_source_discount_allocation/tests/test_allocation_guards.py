# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import Od19SourceDiscountCommon


@tagged("post_install", "-at_install")
class TestAllocationGuards(Od19SourceDiscountCommon):
    def test_reallocate_is_idempotent(self):
        po = self._make_po([40000.0, 60000.0])
        po.od19_src_discount_lumpsum = 6000.0
        bill = self._make_vendor_bill(po, po.order_line[0])

        bill.od19_action_allocate_source_discount()
        bill.od19_action_allocate_source_discount()

        self.assertEqual(len(bill.od19_src_discount_ids), 1)
        self.assertAlmostEqual(bill.od19_src_discount_total, 2400.0)

    def test_no_lumpsum_raises(self):
        po = self._make_po([40000.0])
        bill = self._make_vendor_bill(po, po.order_line[0])
        with self.assertRaises(UserError):
            bill.od19_action_allocate_source_discount()

    def test_bill_without_source_raises(self):
        bill = self.env["account.move"].create(
            {
                "move_type": "in_invoice",
                "partner_id": self.vendor.id,
                "invoice_line_ids": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "quantity": 1.0,
                            "price_unit": 100.0,
                            "tax_ids": [(5, 0, 0)],
                        },
                    )
                ],
            }
        )
        with self.assertRaises(UserError):
            bill.od19_action_allocate_source_discount()

    def test_cancel_restores_remaining_and_discount(self):
        po = self._make_po([40000.0, 60000.0])
        po.od19_src_discount_lumpsum = 6000.0
        bill = self._make_vendor_bill(po, po.order_line[0])
        bill.od19_action_allocate_source_discount()

        self.assertAlmostEqual(po.od19_src_discount_remaining, 3600.0)

        bill.od19_action_cancel_source_discount()

        self.assertEqual(bill.od19_src_discount_ids.state, "cancelled")
        self.assertAlmostEqual(po.od19_src_discount_remaining, 6000.0)
        self.assertAlmostEqual(bill.invoice_line_ids.discount, 0.0)
        self.assertAlmostEqual(bill.invoice_line_ids.od19_doc_discount_amt, 0.0)

    def test_removing_line_restores_remaining(self):
        po = self._make_po([40000.0, 60000.0])
        po.od19_src_discount_lumpsum = 6000.0
        bill = self._make_vendor_bill(po, po.order_line[0])
        bill.od19_action_allocate_source_discount()
        self.assertAlmostEqual(po.od19_src_discount_remaining, 3600.0)

        bill.invoice_line_ids.unlink()

        self.assertAlmostEqual(po.od19_src_discount_remaining, 6000.0)

    def test_zero_net_source_raises(self):
        po = self._make_po([0.0])
        po.od19_src_discount_lumpsum = 1000.0
        bill = self._make_vendor_bill(po, po.order_line[0])
        with self.assertRaises(UserError):
            bill.od19_action_allocate_source_discount()
