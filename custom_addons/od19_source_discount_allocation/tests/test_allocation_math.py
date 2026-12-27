# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.tests import tagged

from .common import Od19SourceDiscountCommon


@tagged("post_install", "-at_install")
class TestAllocationMath(Od19SourceDiscountCommon):
    def test_proportional_allocation(self):
        Model = self.env["purchase.order"]
        # 40k/35k/25k out of 100,000 with a 6,000 lumpsum.
        first = Model._od19_sdd_compute_allocated(100000.0, 40000.0, 6000.0, 0.0, False)
        self.assertAlmostEqual(first["proportion"], 0.40)
        self.assertAlmostEqual(first["allocated"], 2400.0)

        second = Model._od19_sdd_compute_allocated(100000.0, 35000.0, 6000.0, 2400.0, False)
        self.assertAlmostEqual(second["proportion"], 0.35)
        self.assertAlmostEqual(second["allocated"], 2100.0)

    def test_final_bill_absorbs_remainder(self):
        Model = self.env["purchase.order"]
        last = Model._od19_sdd_compute_allocated(100000.0, 25000.0, 6000.0, 4500.0, True)
        self.assertTrue(last["is_final"])
        self.assertAlmostEqual(last["allocated"], 1500.0)

    def test_final_bill_never_exceeds_remaining(self):
        Model = self.env["purchase.order"]
        # remaining would be 600 - 500 = 100 even though proportion suggests more.
        result = Model._od19_sdd_compute_allocated(1000.0, 900.0, 600.0, 500.0, False)
        self.assertAlmostEqual(result["allocated"], 100.0)

    def test_no_lumpsum_allocates_zero(self):
        Model = self.env["purchase.order"]
        result = Model._od19_sdd_compute_allocated(100000.0, 40000.0, 0.0, 0.0, False)
        self.assertAlmostEqual(result["allocated"], 0.0)
        self.assertAlmostEqual(result["proportion"], 0.4)

    def test_distribute_lines_sums_to_allocated(self):
        Model = self.env["purchase.order"]
        shares = Model._od19_sdd_distribute_lines(6000.0, [40000.0, 35000.0, 25000.0])
        self.assertEqual(shares, [2400.0, 2100.0, 1500.0])
        self.assertAlmostEqual(sum(shares), 6000.0)

    def test_distribute_lines_absorbs_rounding(self):
        Model = self.env["purchase.order"]
        shares = Model._od19_sdd_distribute_lines(100.0, [3333.33, 3333.33, 3333.34])
        self.assertAlmostEqual(sum(shares), 100.0)

    def test_distribute_empty_lines(self):
        Model = self.env["purchase.order"]
        self.assertEqual(Model._od19_sdd_distribute_lines(100.0, []), [])
