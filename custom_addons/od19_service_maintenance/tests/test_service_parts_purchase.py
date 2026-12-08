# -*- coding: utf-8 -*-
"""§AP PHASE 3 test scenarios — procurement of parts that are out of stock.

Covers the spec scenarios that require the Purchase integration (§AC–§AD):

    TEST 20  A part that is short on stock produces a draft RFQ linked back to
             the part line and the request (traceability), and the ordered
             quantity is reflected on the line so it is not ordered twice
    TEST 21  Creating a request for quotation requires Purchase access
             (business-method check, not just button invisibility)
    TEST 22  No vendor configured on the product -> refused
    TEST 23  Nothing left to purchase -> refused
    TEST 24  A cancelled request cannot procure parts
    TEST 25  A cancelled RFQ stops counting towards the ordered quantity

The module only *drives* ``purchase.order`` / ``purchase.order.line``; it never
writes purchase documents by hand, so every number asserted here is the
consequence of a real RFQ.
"""
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestServicePartsPurchaseIntegration(TransactionCase):
    """PHASE 3 — short parts flow into Purchase (RFQ / traceability)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["maintenance.request"]
        cls.Part = cls.env["maintenance.request.part"]
        cls.Team = cls.env["maintenance.team"].create({"name": "Purchase Team"})

        cls.Customer = cls.env["res.partner"].create(
            {"name": "Purchase Customer", "is_company": True}
        )
        cls.Site = cls.env["service.site"].create(
            {"name": "Purchase Site", "customer_id": cls.Customer.id}
        )
        cls.Equipment = cls.env["maintenance.equipment"].create(
            {
                "name": "Purchase Equipment",
                "site_id": cls.Site.id,
                "customer_id": cls.Customer.id,
            }
        )

        # Vendor + product with a vendor price so ``_od19_vendor`` resolves.
        cls.Vendor = cls.env["res.partner"].create(
            {"name": "Parts Vendor", "is_company": True}
        )
        cls.Product = cls.env["product.product"].create(
            {
                "name": "Out of Stock Part",
                "type": "consu",
                "is_storable": True,
                "standard_price": 40.0,
            }
        )
        cls.env["product.supplierinfo"].create(
            {
                "partner_id": cls.Vendor.id,
                "product_tmpl_id": cls.Product.product_tmpl_id.id,
                "price": 30.0,
            }
        )
        # A part with no vendor at all (used for the "no vendor" scenario).
        cls.ProductNoVendor = cls.env["product.product"].create(
            {
                "name": "No Vendor Part",
                "type": "consu",
                "is_storable": True,
            }
        )

        cls.Warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.StockLocation = cls.Warehouse.lot_stock_id

        cls.group_user = cls.env.ref("base.group_user")
        cls.group_technician = cls.env.ref(
            "od19_service_site.group_service_technician"
        )
        cls.group_purchase = cls.env.ref("purchase.group_purchase_user")
        cls.user_purchase = cls.env["res.users"].create(
            {
                "name": "Buyer Technician",
                "login": "od19_svc_buyer_user",
                "group_ids": [
                    (6, 0, [cls.group_user.id, cls.group_technician.id, cls.group_purchase.id])
                ],
            }
        )
        cls.user_nopurchase = cls.env["res.users"].create(
            {
                "name": "Plain Technician 2",
                "login": "od19_svc_nopurchase_user",
                "group_ids": [(6, 0, [cls.group_user.id, cls.group_technician.id])],
            }
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _make_request(self, **vals):
        base = {
            "name": "Purchase Request",
            "maintenance_team_id": self.Team.id,
            "customer_id": self.Customer.id,
            "site_id": self.Site.id,
            "equipment_id": self.Equipment.id,
        }
        base.update(vals)
        return self.Request.create(base)

    def _make_part(self, req, **vals):
        base = {
            "maintenance_request_id": req.id,
            "product_id": self.Product.id,
            "requested_qty": 5.0,
            "stock_location_id": self.StockLocation.id,
        }
        base.update(vals)
        return self.Part.create(base)

    # ------------------------------------------------------------------
    # TEST 20 — RFQ is created, linked, and reflected on the line
    # ------------------------------------------------------------------
    def test_20_create_rfq_links_and_updates_quantities(self):
        req = self._make_request(name="Procure")
        part = self._make_part(req, requested_qty=5.0)

        self.assertEqual(part.qty_to_purchase, 5.0)
        self.assertEqual(part.purchase_qty, 0.0)

        action = part.action_create_rfq()

        # Opens the freshly created RFQ.
        self.assertEqual(action["res_model"], "purchase.order")
        order = self.env["purchase.order"].browse(action["res_id"])
        self.assertEqual(order.state, "draft")
        self.assertEqual(order.partner_id, self.Vendor)
        self.assertEqual(order.company_id, self.env.company)
        self.assertEqual(order.origin, req.name)
        self.assertEqual(order.od19_sc_request_id, req)
        self.assertEqual(order.od19_sc_part_id, part)
        self.assertEqual(order.od19_sc_site_id, self.Site)

        # One line, correct quantity, linked back to the service part.
        self.assertEqual(len(order.order_line), 1)
        line = order.order_line
        self.assertEqual(line.product_id, self.Product)
        self.assertEqual(line.product_qty, 5.0)
        self.assertEqual(line.od19_sc_part_id, part)
        self.assertEqual(line.price_unit, 30.0)

        # Ordered quantity now covers the requirement -> nothing left to buy.
        self.assertEqual(part.purchase_qty, 5.0)
        self.assertEqual(part.qty_to_purchase, 0.0)
        self.assertEqual(part.purchase_order_count, 1)
        self.assertEqual(req.purchase_order_count, 1)

    def test_20b_rfq_respects_explicit_qty(self):
        req = self._make_request(name="Partial procure")
        part = self._make_part(req, requested_qty=5.0)

        part.action_create_rfq(qty=2.0)

        self.assertEqual(part.purchase_qty, 2.0)
        self.assertEqual(part.qty_to_purchase, 3.0)

    def test_20c_rfq_uses_description_and_unit_cost(self):
        req = self._make_request(name="Descriptive")
        part = self._make_part(
            req, requested_qty=5.0, description="Custom description", unit_cost=12.5
        )

        action = part.action_create_rfq()
        order = self.env["purchase.order"].browse(action["res_id"])

        self.assertEqual(order.order_line.name, "Custom description")
        self.assertEqual(order.order_line.price_unit, 12.5)

    # ------------------------------------------------------------------
    # TEST 21 — Purchase access is enforced in the business method
    # ------------------------------------------------------------------
    def test_21_rfq_requires_purchase_access(self):
        # Owner assignment lets the core rule allow the user to read the request.
        req = self._make_request(name="Authorization", user_id=self.user_purchase.id)
        part = self._make_part(req, requested_qty=1.0)

        with self.assertRaises(AccessError):
            part.with_user(self.user_nopurchase).action_create_rfq()
        self.assertFalse(
            self.env["purchase.order"].search(
                [("od19_sc_part_id", "=", part.id)]
            )
        )

        part.with_user(self.user_purchase).action_create_rfq()
        self.assertEqual(part.purchase_order_count, 1)

    # ------------------------------------------------------------------
    # TEST 22 — a product with no vendor cannot be procured
    # ------------------------------------------------------------------
    def test_22_rfq_without_vendor_is_refused(self):
        req = self._make_request(name="No vendor")
        part = self._make_part(
            req, product_id=self.ProductNoVendor.id, requested_qty=5.0
        )
        with self.assertRaises(UserError):
            part.action_create_rfq()
        self.assertEqual(part.purchase_qty, 0.0)

    # ------------------------------------------------------------------
    # TEST 23 — nothing left to purchase
    # ------------------------------------------------------------------
    def test_23_rfq_nothing_to_purchase_is_refused(self):
        req = self._make_request(name="Nothing to buy")
        part = self._make_part(req, requested_qty=5.0, issued_qty=5.0)
        self.assertEqual(part.qty_to_purchase, 0.0)
        with self.assertRaises(UserError):
            part.action_create_rfq()

    # ------------------------------------------------------------------
    # TEST 24 — a cancelled request cannot procure parts
    # ------------------------------------------------------------------
    def test_24_rfq_on_cancelled_request_is_refused(self):
        req = self._make_request(name="Cancelled")
        part = self._make_part(req, requested_qty=5.0)
        # Arrange the precondition directly: cancelling via the workflow button is
        # a manager-only action and is covered by the PHASE 1 tests.
        req.service_state = "cancelled"
        self.assertEqual(req.service_state, "cancelled")
        with self.assertRaises(UserError):
            part.action_create_rfq()

    # ------------------------------------------------------------------
    # TEST 25 — a cancelled RFQ stops counting towards the ordered qty
    # ------------------------------------------------------------------
    def test_25_cancelled_rfq_excluded_from_ordered_qty(self):
        req = self._make_request(name="Cancel PO")
        part = self._make_part(req, requested_qty=5.0)

        action = part.action_create_rfq()
        order = self.env["purchase.order"].browse(action["res_id"])
        self.assertEqual(part.purchase_qty, 5.0)

        order.button_cancel()
        self.assertEqual(order.state, "cancel")
        self.assertEqual(part.purchase_qty, 0.0)
        self.assertEqual(part.qty_to_purchase, 5.0)
