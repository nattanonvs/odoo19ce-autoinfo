# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.tests import tagged

from .common import Od19SourceDiscountCommon


@tagged("post_install", "-at_install")
class TestAllocationAR(Od19SourceDiscountCommon):
    def test_two_customer_invoices(self):
        so = self._make_so([40000.0, 20000.0])
        so.od19_src_discount_lumpsum = 3000.0
        line_1, line_2 = so.order_line

        bill_1 = self._make_customer_invoice(so, line_1)
        bill_2 = self._make_customer_invoice(so, line_2)

        bill_1.od19_action_allocate_source_discount()
        bill_2.od19_action_allocate_source_discount()

        self.assertAlmostEqual(bill_1.od19_src_discount_total, 2000.0)
        self.assertAlmostEqual(bill_2.od19_src_discount_total, 1000.0)
        self.assertAlmostEqual(so.od19_src_discount_remaining, 0.0)
        self.assertEqual(so.od19_src_discount_state, "closed")

    def test_source_rows_use_sale_order_model(self):
        so = self._make_so([10000.0])
        so.od19_src_discount_lumpsum = 500.0
        self._make_customer_invoice(so, so.order_line).od19_action_allocate_source_discount()
        allocation = so.od19_src_discount_allocation_ids
        self.assertEqual(len(allocation), 1)
        self.assertEqual(allocation.source_res_model, "sale.order")
        self.assertAlmostEqual(allocation.allocated_amount, 500.0)
