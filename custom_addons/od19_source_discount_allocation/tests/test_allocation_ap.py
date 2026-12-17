# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.tests import tagged

from .common import Od19SourceDiscountCommon


@tagged("post_install", "-at_install")
class TestAllocationAP(Od19SourceDiscountCommon):
    def _setup_po(self):
        po = self._make_po([40000.0, 35000.0, 25000.0])
        po.od19_src_discount_lumpsum = 6000.0
        return po

    def test_source_net_and_state(self):
        po = self._setup_po()
        self.assertAlmostEqual(po.od19_src_discount_net, 100000.0)
        self.assertAlmostEqual(po.od19_src_discount_remaining, 6000.0)
        self.assertEqual(po.od19_src_discount_state, "open")

    def test_three_bills_proportional_and_final(self):
        po = self._setup_po()
        line_1, line_2, line_3 = po.order_line

        bill_1 = self._make_vendor_bill(po, line_1)
        bill_2 = self._make_vendor_bill(po, line_2)
        bill_3 = self._make_vendor_bill(po, line_3)

        bill_1.od19_action_allocate_source_discount()
        bill_2.od19_action_allocate_source_discount()
        bill_3.od19_action_allocate_source_discount()

        self.assertAlmostEqual(bill_1.od19_src_discount_total, 2400.0)
        self.assertAlmostEqual(bill_2.od19_src_discount_total, 2100.0)
        self.assertAlmostEqual(bill_3.od19_src_discount_total, 1500.0)

        self.assertAlmostEqual(po.od19_src_discount_allocated, 6000.0)
        self.assertAlmostEqual(po.od19_src_discount_remaining, 0.0)
        self.assertEqual(po.od19_src_discount_state, "closed")

    def test_ledger_rows_created(self):
        po = self._setup_po()
        line_1, line_2, line_3 = po.order_line
        for po_line in (line_1, line_2, line_3):
            self._make_vendor_bill(po, po_line).od19_action_allocate_source_discount()

        allocations = po.od19_src_discount_allocation_ids
        self.assertEqual(len(allocations), 3)
        self.assertEqual(set(allocations.mapped("source_res_model")), {"purchase.order"})
        self.assertEqual(set(allocations.mapped("source_res_id")), {po.id})
        self.assertEqual(set(allocations.mapped("state")), {"applied"})
        self.assertEqual(sum(allocations.mapped("allocated_amount")), 6000.0)

    def test_partial_open_keeps_remaining(self):
        po = self._setup_po()
        line_1 = po.order_line[0]
        self._make_vendor_bill(po, line_1).od19_action_allocate_source_discount()
        self.assertAlmostEqual(po.od19_src_discount_remaining, 3600.0)
        self.assertEqual(po.od19_src_discount_state, "open")
