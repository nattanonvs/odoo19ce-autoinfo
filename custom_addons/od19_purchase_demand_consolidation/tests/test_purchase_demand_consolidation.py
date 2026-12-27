# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo.tests.common import TransactionCase


class TestPurchaseDemandConsolidation(TransactionCase):
    """Tests for the purchase demand consolidation board."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # การอนุมัติใบขอซื้อในฐานข้อมูลนี้ถูกควบคุมด้วย OCA tier validation
        # บอร์ดสนใจเฉพาะใบขอซื้อที่อนุมัติแล้ว จึงปลดด่านนั้นออกสำหรับเทสต์
        cls.env["tier.definition"].search(
            [("model_id.model", "=", "purchase.request")]
        ).unlink()
        cls.Board = cls.env["od19.purchase.demand.board"]
        cls.Request = cls.env["purchase.request"]
        cls.RequestLine = cls.env["purchase.request.line"]
        cls.Product = cls.env["product.product"]
        cls.SellerInfo = cls.env["product.supplierinfo"]

        cls.vendor_a = cls.env["res.partner"].create(
            {"name": "PDC Vendor A", "supplier_rank": 1}
        )
        cls.vendor_b = cls.env["res.partner"].create(
            {"name": "PDC Vendor B", "supplier_rank": 1}
        )
        cls.product_a = cls.Product.create(
            {"name": "PDC Product A", "type": "consu", "purchase_ok": True}
        )
        cls.product_b = cls.Product.create(
            {"name": "PDC Product B", "type": "consu", "purchase_ok": True}
        )
        cls.SellerInfo.create(
            {
                "partner_id": cls.vendor_a.id,
                "product_tmpl_id": cls.product_a.product_tmpl_id.id,
                "price": 100.0,
                "min_qty": 0.0,
                "sequence": 1,
            }
        )
        cls.SellerInfo.create(
            {
                "partner_id": cls.vendor_b.id,
                "product_tmpl_id": cls.product_b.product_tmpl_id.id,
                "price": 120.0,
                "min_qty": 0.0,
                "sequence": 2,
            }
        )
        cls.department = cls.env["hr.department"].create({"name": "PDC Dept"})

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _make_request(self, product, qty, price, department=None):
        """สร้างใบขอซื้อ 1 ใบ + บรรทัด แล้วยืนยัน (state = approved)."""
        department = department or self.department
        request = self.Request.create({"requested_by": self.env.user.id})
        # ตั้งแผนกตรง ๆ (readonly=False) เพื่อไม่ให้ compute ทับค่า
        request.department_id = department
        vals = {
            "request_id": request.id,
            "product_id": product.id,
            "product_qty": qty,
            "product_uom_id": product.uom_id.id,
        }
        if "od19_price_unit" in self.RequestLine._fields:
            vals["od19_price_unit"] = price
        self.RequestLine.create(vals)
        request.button_approved()
        self.assertEqual(request.state, "approved")
        return request

    def _open_board(self, department=None):
        """เปิดบอร์ดโดยกรองเฉพาะแผนกที่กำหนด."""
        department = department or self.department
        board = self.Board.with_context(
            default_department_id=department.id
        ).create({"department_id": department.id})
        # create() ไม่เรียก default_get จึงต้องสั่งสร้างบรรทัดเอง
        # (บนหน้าจอจริง client จะเรียก default_get ตอนเปิดฟอร์ม)
        board.action_refresh()
        return board

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    def test_board_builds_lines_and_totals(self):
        self._make_request(self.product_a, 10.0, 100.0)
        self._make_request(self.product_b, 5.0, 120.0)

        board = self._open_board()
        lines = board.line_ids.filtered(
            lambda l: l.product_id in (self.product_a | self.product_b)
        )
        self.assertEqual(len(lines), 2)

        line_a = lines.filtered(lambda l: l.product_id == self.product_a)
        self.assertAlmostEqual(line_a.quantity, 10.0)
        self.assertEqual(line_a.vendor_id, self.vendor_a)
        self.assertAlmostEqual(line_a.price_unit, 100.0)
        self.assertAlmostEqual(line_a.price_subtotal, 1000.0)
        self.assertFalse(line_a.leverage)

        line_b = lines.filtered(lambda l: l.product_id == self.product_b)
        self.assertEqual(line_b.vendor_id, self.vendor_b)
        self.assertAlmostEqual(line_b.price_subtotal, 600.0)

        self.assertEqual(board.vendor_count, 2)
        self.assertAlmostEqual(board.total_amount, 1600.0)

    def test_leverage_tag(self):
        self._make_request(self.product_a, 600.0, 100.0)
        board = self._open_board()
        line = board.line_ids.filtered(
            lambda l: l.product_id == self.product_a
        )[:1]
        self.assertAlmostEqual(line.price_subtotal, 60000.0)
        self.assertTrue(line.leverage)

    def test_action_create_rfqs_splits_vendors(self):
        self._make_request(self.product_a, 10.0, 100.0)
        self._make_request(self.product_b, 5.0, 120.0)

        board = self._open_board()
        board.line_ids.filtered(
            lambda l: l.product_id == self.product_a
        ).discount = 10.0

        action = board.action_create_rfqs()
        self.assertEqual(action["res_model"], "purchase.order")
        po_ids = action["domain"][0][2]
        orders = self.env["purchase.order"].browse(po_ids)
        self.assertEqual(len(orders), 2)
        self.assertEqual(
            set(orders.mapped("partner_id")), {self.vendor_a, self.vendor_b}
        )

        po_a = orders.filtered(lambda o: o.partner_id == self.vendor_a)
        self.assertAlmostEqual(po_a.order_line.discount, 10.0)
        self.assertAlmostEqual(po_a.order_line.price_unit, 100.0)
