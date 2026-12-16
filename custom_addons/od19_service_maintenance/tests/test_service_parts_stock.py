# -*- coding: utf-8 -*-
"""§AP PHASE 2 test scenarios — spare parts moved through Inventory.

Covers the spec scenarios that require real stock movement (§P–§U):

    TEST 7   Stock availability is shown on the part line
    TEST 8   Issuing a part creates a *validated* internal transfer and moves
             real stock; over-issuing beyond the on-hand quantity is refused
    TEST 10  Returning unused parts brings the quantity back to stock
    TEST 11  Scrapping damaged parts records a ``stock.scrap``
    TEST 12  Serialized/lot parts require a Lot/Serial and the lot is carried on
             the stock move line (traceability)
    TEST 17  Moving parts requires Inventory access (business-method check)

The module only *drives* ``stock.picking`` / ``stock.move`` / ``stock.scrap``;
it never adjusts on-hand quantities by hand, so every number asserted here is the
consequence of a validated stock document.
"""
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestServicePartsStockIntegration(TransactionCase):
    """PHASE 2 — parts flow through stock (issue / return / scrap / lot)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env["maintenance.request"]
        cls.Part = cls.env["maintenance.request.part"]
        cls.Team = cls.env["maintenance.team"].create({"name": "Stock Team"})

        cls.Customer = cls.env["res.partner"].create(
            {"name": "Stock Customer", "is_company": True}
        )
        cls.Site = cls.env["service.site"].create(
            {"name": "Stock Site", "customer_id": cls.Customer.id}
        )
        cls.Equipment = cls.env["maintenance.equipment"].create(
            {
                "name": "Stock Equipment",
                "site_id": cls.Site.id,
                "customer_id": cls.Customer.id,
            }
        )

        # Storable product (Odoo 19: consu + is_storable).
        cls.Product = cls.env["product.product"].create(
            {
                "name": "Compressor Part",
                "type": "consu",
                "is_storable": True,
                "standard_price": 25.0,
            }
        )

        cls.Warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.StockLocation = cls.Warehouse.lot_stock_id
        # Seed 100 units on hand (the product's own qty is the source of truth).
        cls.env["stock.quant"].create(
            {
                "product_id": cls.Product.id,
                "location_id": cls.StockLocation.id,
                "quantity": 100.0,
            }
        )
        # The field-service location is normally configured once by a manager
        # (only stock managers may create stock.location) — pre-create it here so
        # the stock-user paths below mirror production.
        cls.ServiceLocation = cls.env["stock.location"].create(
            {
                "name": "Service Parts (Field)",
                "usage": "internal",
                "location_id": cls.Warehouse.view_location_id.id,
                "company_id": cls.env.company.id,
            }
        )

        cls.group_user = cls.env.ref("base.group_user")
        cls.group_technician = cls.env.ref(
            "od19_service_site.group_service_technician"
        )
        cls.group_stock = cls.env.ref("stock.group_stock_user")
        cls.user_stock = cls.env["res.users"].create(
            {
                "name": "Stock Technician",
                "login": "od19_svc_stock_user",
                "group_ids": [
                    (6, 0, [cls.group_user.id, cls.group_technician.id, cls.group_stock.id])
                ],
            }
        )
        cls.user_nostock = cls.env["res.users"].create(
            {
                "name": "Plain Technician",
                "login": "od19_svc_nostock_user",
                "group_ids": [(6, 0, [cls.group_user.id, cls.group_technician.id])],
            }
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _make_request(self, **vals):
        base = {
            "name": "Stock Request",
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

    def _on_hand(self, product=None, location=None):
        product = product or self.Product
        location = location or self.StockLocation
        return product.with_context(
            location=location.id, company_owned=True
        ).qty_available

    # ------------------------------------------------------------------
    # TEST 7 — availability is surfaced from the source location
    # ------------------------------------------------------------------
    def test_07_stock_availability_reflects_on_hand(self):
        req = self._make_request(name="Availability")
        part = self._make_part(req, requested_qty=5.0)

        self.assertEqual(part.qty_available, 100.0)
        self.assertEqual(part.qty_to_issue, 5.0)
        # A second line on a different request sees the same source pool.
        self.assertEqual(part._od19_source_location(), self.StockLocation)

    # ------------------------------------------------------------------
    # TEST 8 — issuing creates a validated internal transfer
    # ------------------------------------------------------------------
    def test_08_issue_creates_validated_transfer(self):
        req = self._make_request(name="Issue")
        part = self._make_part(req, requested_qty=5.0)
        on_hand_before = self._on_hand()

        part.action_issue()

        self.assertEqual(part.issued_qty, 5.0)
        self.assertEqual(part.qty_to_issue, 0.0)
        self.assertTrue(part.is_ready)
        self.assertEqual(part.transfer_count, 1)

        picking = part.picking_ids
        self.assertEqual(picking.state, "done")
        self.assertEqual(picking.od19_sc_part_id, part)
        self.assertEqual(picking.od19_sc_request_id, req)
        self.assertEqual(picking.location_id, self.StockLocation)
        self.assertEqual(picking.location_dest_id, self.ServiceLocation)

        # Real stock left the source location into the field-service location.
        self.assertEqual(self._on_hand(), on_hand_before - 5.0)
        self.assertEqual(self._on_hand(location=self.ServiceLocation), 5.0)

    def test_08b_issue_partial_then_remaining(self):
        req = self._make_request(name="Partial issue")
        part = self._make_part(req, requested_qty=5.0)

        part.action_issue(qty=2.0)
        self.assertEqual(part.issued_qty, 2.0)
        self.assertFalse(part.is_ready)
        self.assertEqual(part.qty_to_issue, 3.0)

        part.action_issue()  # issue the remainder
        self.assertEqual(part.issued_qty, 5.0)
        self.assertTrue(part.is_ready)
        self.assertEqual(part.transfer_count, 2)

    def test_08c_issue_beyond_on_hand_is_refused(self):
        req = self._make_request(name="Over issue")
        part = self._make_part(req, requested_qty=500.0)
        with self.assertRaises(UserError):
            part.action_issue()
        self.assertEqual(part.issued_qty, 0.0)

    def test_08d_issue_more_than_requested_is_refused(self):
        req = self._make_request(name="Over requested")
        part = self._make_part(req, requested_qty=2.0)
        with self.assertRaises(UserError):
            part.action_issue(qty=5.0)
        self.assertEqual(part.issued_qty, 0.0)

    # ------------------------------------------------------------------
    # TEST 10 — returning unused parts
    # ------------------------------------------------------------------
    def test_10_return_unused_parts_restores_stock(self):
        req = self._make_request(name="Return")
        part = self._make_part(req, requested_qty=5.0)
        part.action_issue()
        on_hand_after_issue = self._on_hand()

        part.used_qty = 2.0
        part.action_return()  # returns the outstanding 3 units

        self.assertEqual(part.returned_qty, 3.0)
        self.assertTrue(part.is_reconciled)
        self.assertEqual(part.transfer_count, 2)
        self.assertEqual(self._on_hand(), on_hand_after_issue + 3.0)
        # The return transfer runs the other way round.
        return_picking = part.picking_ids.filtered(
            lambda p: p.location_id == self.ServiceLocation
        )
        self.assertEqual(len(return_picking), 1)
        self.assertEqual(return_picking.state, "done")

    def test_10b_return_more_than_outstanding_is_refused(self):
        req = self._make_request(name="Over return")
        part = self._make_part(req, requested_qty=5.0)
        part.action_issue()
        part.used_qty = 4.0
        with self.assertRaises(UserError):
            part.action_return(qty=3.0)  # only 1 unit outstanding
        self.assertEqual(part.returned_qty, 0.0)

    # ------------------------------------------------------------------
    # TEST 11 — scrapping damaged parts
    # ------------------------------------------------------------------
    def test_11_scrap_damaged_parts(self):
        req = self._make_request(name="Scrap")
        part = self._make_part(req, requested_qty=4.0)
        part.action_issue()
        part.used_qty = 1.0

        part.action_scrap()  # scrap the outstanding 3 units

        self.assertEqual(part.scrapped_qty, 3.0)
        self.assertTrue(part.is_reconciled)
        self.assertEqual(len(part.scrap_ids), 1)
        scrap = part.scrap_ids
        self.assertEqual(scrap.state, "done")
        self.assertEqual(scrap.od19_sc_part_id, part)
        self.assertEqual(scrap.scrap_qty, 3.0)

    def test_11b_scrap_more_than_outstanding_is_refused(self):
        req = self._make_request(name="Over scrap")
        part = self._make_part(req, requested_qty=2.0)
        part.action_issue()
        with self.assertRaises(UserError):
            part.action_scrap(qty=3.0)
        self.assertEqual(part.scrapped_qty, 0.0)

    # ------------------------------------------------------------------
    # TEST 12 — serialized/lot traceability
    # ------------------------------------------------------------------
    def test_12_tracked_part_requires_lot_and_carries_it(self):
        tracked = self.env["product.product"].create(
            {
                "name": "Serialized Part",
                "type": "consu",
                "is_storable": True,
                "tracking": "serial",
            }
        )
        lot = self.env["stock.lot"].create(
            {
                "name": "SN-0001",
                "product_id": tracked.id,
                "company_id": self.env.company.id,
            }
        )
        self.env["stock.quant"].create(
            {
                "product_id": tracked.id,
                "location_id": self.StockLocation.id,
                "lot_id": lot.id,
                "quantity": 1.0,
            }
        )

        req = self._make_request(name="Serialized")
        part = self.Part.create(
            {
                "maintenance_request_id": req.id,
                "product_id": tracked.id,
                "requested_qty": 1.0,
                "stock_location_id": self.StockLocation.id,
            }
        )

        # No Lot/Serial selected -> refused before any stock document exists.
        with self.assertRaises(UserError):
            part.action_issue()
        self.assertFalse(part.picking_ids)

        part.lot_id = lot.id
        part.action_issue()

        self.assertEqual(part.issued_qty, 1.0)
        picking = part.picking_ids
        self.assertEqual(picking.state, "done")
        # Traceability: the lot/serial travels on the move line.
        self.assertEqual(picking.move_ids.lot_ids, lot)
        self.assertEqual(picking.move_line_ids.lot_id, lot)

    # ------------------------------------------------------------------
    # TEST 17 — moving parts requires Inventory access
    # ------------------------------------------------------------------
    def test_17_issue_requires_stock_access(self):
        # Assign the stock technician as owner so core rule
        # ``equipment_request_rule_user`` (base.group_user) lets them read the
        # request they are working on.
        req = self._make_request(name="Authorization", user_id=self.user_stock.id)
        part = self._make_part(req, requested_qty=1.0)

        # A technician without Inventory rights is refused by the business method
        # (UI invisibility is not security).
        with self.assertRaises(AccessError):
            part.with_user(self.user_nostock).action_issue()
        self.assertEqual(part.issued_qty, 0.0)
        self.assertFalse(part.picking_ids)

        # A technician who holds the Inventory group can move the part.
        part.with_user(self.user_stock).action_issue()
        self.assertEqual(part.issued_qty, 1.0)
        self.assertEqual(part.transfer_count, 1)

    # ------------------------------------------------------------------
    # Request-level helper: issue every outstanding line at once
    # ------------------------------------------------------------------
    def test_request_issue_parts_bulk(self):
        req = self._make_request(name="Bulk issue")
        self._make_part(req, requested_qty=3.0)
        self._make_part(req, requested_qty=2.0)

        # ``action_issue_parts`` is only allowed once the request has entered the
        # parts workflow (diagnosis / waiting_parts / ready).
        req.action_assign_technician()
        req.action_start_diagnosis()
        req.action_issue_parts()

        self.assertEqual(req.parts_ready, True)
        self.assertEqual(req.part_transfer_count, 2)
        total_issued = sum(req.part_ids.mapped("issued_qty"))
        self.assertEqual(total_issued, 5.0)
