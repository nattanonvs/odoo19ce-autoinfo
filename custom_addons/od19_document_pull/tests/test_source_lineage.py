# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
"""Source-lineage integrity (layer 1 + 2).

Layer 1 keeps the "Source Document" label trustworthy: a transfer that is
really linked to a sale / purchase order exposes the relational source and
locks its label, while a transfer the warehouse created on its own stays
fully editable. Layer 2 lets the warehouse attach such a transfer back to an
order afterwards - the manual creation flow itself is never restricted.
"""

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestSourceLineage(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Confirming an order creates a receipt / delivery. The
        # delivery-label module installed in this database requires a DEPT
        # department code, resolved from the current user's employee record.
        cls.department = cls.env["hr.department"].sudo().create(
            {"name": "Source Lineage Test", "code": "SLT"}
        )
        cls.env["hr.employee"].sudo().create(
            {
                "name": "Source Lineage Test Employee",
                "user_id": cls.env.uid,
                "department_id": cls.department.id,
            }
        )
        cls.warehouse = cls.env["stock.warehouse"].sudo().search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.product = cls.env["product.product"].sudo().create(
            {
                "name": "Lineage Product",
                "type": "consu",
                "is_storable": True,
                # Bill what actually moved so validating a transfer drives the
                # billable quantity on both the purchase and the sale side.
                "purchase_method": "receive",
                "invoice_policy": "delivery",
            }
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _confirmed_so(self, partner=None, qty=3.0):
        partner = partner or self.partner_a
        so = (
            self.env["sale.order"]
            .sudo()
            .create(
                {
                    "partner_id": partner.id,
                    # Use an immediate (cash) payment term so the order is not
                    # a credit sale; otherwise the customer risk gate in
                    # od19_sales_customer_risk_gate blocks a non-approved
                    # partner (e.g. partner_b) and hides the lineage intent of
                    # these tests.
                    "payment_term_id": self.env.ref(
                        "account.account_payment_term_immediate"
                    ).id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.product.id,
                                "product_uom_qty": qty,
                                "price_unit": 90.0,
                                "name": self.product.name,
                            }
                        )
                    ],
                }
            )
        )
        so.action_confirm()
        return so

    def _confirmed_po(self, partner=None, qty=3.0):
        partner = partner or self.partner_a
        po = (
            self.env["purchase.order"]
            .sudo()
            .create(
                {
                    "partner_id": partner.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.product.id,
                                "product_qty": qty,
                                "price_unit": 70.0,
                                "name": self.product.name,
                                "date_planned": "2026-01-01",
                            }
                        )
                    ],
                }
            )
        )
        po.action_od19_submit_for_approval()
        po.action_od19_approve()
        po.button_confirm()
        return po

    def _manual_picking(self, code, qty=3.0, partner=None, origin=False):
        """Create a transfer by hand, exactly like the warehouse would."""
        partner = partner or self.partner_a
        picking_type = (
            self.warehouse.out_type_id
            if code == "outgoing"
            else self.warehouse.in_type_id
        )
        src = picking_type.default_location_src_id
        dest = picking_type.default_location_dest_id
        vals = {
            "picking_type_id": picking_type.id,
            "partner_id": partner.id,
            "location_id": src.id,
            "location_dest_id": dest.id,
            "move_ids": [
                Command.create(
                    {
                        "description_picking": self.product.display_name,
                        "product_id": self.product.id,
                        "product_uom_qty": qty,
                        "product_uom": self.product.uom_id.id,
                        "location_id": src.id,
                        "location_dest_id": dest.id,
                    }
                )
            ],
        }
        if origin:
            vals["origin"] = origin
        picking = self.env["stock.picking"].sudo().create(vals)
        picking.action_confirm()
        return picking

    def _assign_wizard(self, picking):
        return (
            self.env["od19.picking.assign.source"]
            .sudo()
            .create({"picking_id": picking.id})
        )

    def _draft_invoice(self):
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner_a.id,
                "invoice_date": "2026-02-01",
            }
        )

    def _validated_delivery(self, so, qty=None):
        """Validate the delivery the confirmation of ``so`` created."""
        picking = so.picking_ids
        picking.move_ids.write(
            {"quantity": qty or so.order_line.product_uom_qty, "picked": True}
        )
        picking.button_validate()
        return picking

    def _pull(self, document, source):
        wizard = self.env["od19.document.pull.wizard"].create(
            {
                "res_model": "account.move",
                "res_id": document.id,
            }
        )
        wizard.source_ids.filtered(
            lambda r: r.source_model == source._name
            and r.source_id == source.id
        ).selected = True
        wizard._onchange_source_ids()
        return wizard

    # ------------------------------------------------------------------
    # Layer 1 - origin integrity
    # ------------------------------------------------------------------

    def test_picking_from_sale_order_has_source(self):
        so = self._confirmed_so()
        picking = so.picking_ids
        self.assertTrue(picking)
        self.assertTrue(picking.od19_has_source)
        self.assertEqual(picking.od19_source_document, so.name)

    def test_picking_from_purchase_order_has_source(self):
        po = self._confirmed_po()
        self.assertTrue(po.picking_ids.od19_has_source)
        self.assertEqual(po.picking_ids.od19_source_document, po.name)

    def test_manual_picking_has_no_source(self):
        picking = self._manual_picking("outgoing")
        self.assertFalse(picking.sale_id)
        self.assertFalse(picking.purchase_id)
        self.assertFalse(picking.od19_has_source)
        self.assertFalse(picking.od19_source_document)

    def test_manual_picking_origin_is_still_editable(self):
        picking = self._manual_picking("outgoing", origin="WH-ADHOC-01")
        picking.origin = "WH-ADHOC-02"
        self.assertEqual(picking.origin, "WH-ADHOC-02")

    def test_form_locks_origin_and_shows_link(self):
        view = self.env.ref(
            "od19_document_pull.view_picking_form_od19_source"
        )
        self.assertIn("od19_has_source", view.arch)
        self.assertIn("od19_action_open_assign_source_wizard", view.arch)

    # ------------------------------------------------------------------
    # Layer 2 - assign source wizard
    # ------------------------------------------------------------------

    def test_assign_sale_order_links_moves_and_fills_origin(self):
        so = self._confirmed_so()
        picking = self._manual_picking("outgoing")
        self.assertFalse(picking.od19_has_source)

        wizard = self._assign_wizard(picking)
        self.assertEqual(wizard.source_type, "sale")
        wizard.sale_order_id = so
        wizard.action_assign()

        self.assertEqual(picking.sale_id, so)
        self.assertEqual(picking.move_ids.sale_line_id, so.order_line)
        self.assertTrue(picking.od19_has_source)
        self.assertEqual(picking.od19_source_document, so.name)
        self.assertEqual(picking.origin, so.name)

    def test_assign_does_not_overwrite_existing_origin(self):
        so = self._confirmed_so()
        picking = self._manual_picking("outgoing", origin="WH-ADHOC-01")

        wizard = self._assign_wizard(picking)
        wizard.sale_order_id = so
        wizard.action_assign()

        self.assertEqual(picking.origin, "WH-ADHOC-01")
        self.assertEqual(picking.sale_id, so)

    def test_linked_origin_cannot_be_changed_by_hand(self):
        so = self._confirmed_so()
        picking = self._manual_picking("outgoing", origin="WH-ADHOC-01")
        wizard = self._assign_wizard(picking)
        wizard.sale_order_id = so
        wizard.action_assign()

        with self.assertRaises(UserError):
            picking.origin = "HACKED"

    def test_assign_sale_order_partner_mismatch_raises(self):
        so = self._confirmed_so(partner=self.partner_b)
        picking = self._manual_picking("outgoing", partner=self.partner_a)
        wizard = self._assign_wizard(picking)
        wizard.sale_order_id = so
        with self.assertRaises(UserError):
            wizard.action_assign()

    def test_assign_purchase_order_links_moves(self):
        po = self._confirmed_po()
        picking = self._manual_picking("incoming")

        wizard = self._assign_wizard(picking)
        self.assertEqual(wizard.source_type, "purchase")
        wizard.purchase_order_id = po
        wizard.action_assign()

        self.assertEqual(picking.move_ids.purchase_line_id, po.order_line)
        self.assertTrue(picking.od19_has_source)
        self.assertEqual(picking.od19_source_document, po.name)

    def test_wizard_refused_when_picking_done(self):
        picking = self._manual_picking("outgoing", qty=1.0)
        picking.move_ids.write({"quantity": 1.0, "picked": True})
        picking.button_validate()
        self.assertEqual(picking.state, "done")

        with self.assertRaises(UserError):
            picking.od19_action_open_assign_source_wizard()

    # ------------------------------------------------------------------
    # Integration with the existing pull mechanism
    # ------------------------------------------------------------------

    def test_pull_after_assign_has_no_duplicate_line(self):
        so = self._confirmed_so(qty=3.0)
        picking = self._manual_picking("outgoing", qty=3.0)
        wizard = self._assign_wizard(picking)
        wizard.sale_order_id = so
        wizard.action_assign()

        picking.move_ids.write({"quantity": 3.0, "picked": True})
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertEqual(picking.move_ids.sale_line_id, so.order_line)
        self.assertAlmostEqual(so.order_line.qty_delivered, 3.0)
        self.assertAlmostEqual(so.order_line.qty_to_invoice, 3.0)

        invoice = self._draft_invoice()
        pull = self._pull(invoice, picking)
        self.assertEqual(len(pull.line_ids), 1)
        pull.action_pull()

        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(
            invoice.invoice_line_ids.od19_source_picking_id, picking
        )
        self.assertAlmostEqual(invoice.invoice_line_ids.quantity, 3.0)

    def _remove_source(self, document, source):
        """Remove a source's lines through the real confirmation wizard."""
        wizard = self.env["od19.document.pull.remove.wizard"].create(
            {"res_model": "account.move", "res_id": document.id}
        )
        ref = "%s,%s" % (source._name, source.id)
        wizard.source_ids.filtered(
            lambda r: r.source_ref == ref
        ).selected = True
        wizard.action_select_source()
        wizard.action_remove()
        return wizard

    # ------------------------------------------------------------------
    # Layer 3 - dual reference in invoice_origin
    # ------------------------------------------------------------------

    def test_pull_from_sale_order_writes_both_numbers(self):
        so = self._confirmed_so()
        picking = self._validated_delivery(so)
        invoice = self._draft_invoice()

        self._pull(invoice, so).action_pull()

        tokens = invoice._od19_pull_origin_tokens()
        self.assertIn(so.name, tokens)
        self.assertIn(picking.name, tokens)

    def test_pull_from_picking_writes_both_numbers(self):
        so = self._confirmed_so()
        picking = self._validated_delivery(so)
        invoice = self._draft_invoice()

        self._pull(invoice, picking).action_pull()

        tokens = invoice._od19_pull_origin_tokens()
        self.assertIn(so.name, tokens)
        self.assertIn(picking.name, tokens)

    def test_origin_sync_keeps_user_value(self):
        so = self._confirmed_so()
        picking = self._validated_delivery(so)
        invoice = self._draft_invoice()
        invoice.invoice_origin = "MANUAL-REF"

        self._pull(invoice, so).action_pull()

        tokens = invoice._od19_pull_origin_tokens()
        # The hand-typed label is kept as-is; the document numbers are only
        # appended (design principle §5.5 - never overwrite the user).
        self.assertEqual(tokens[0], "MANUAL-REF")
        self.assertIn(so.name, tokens)
        self.assertIn(picking.name, tokens)

    def test_origin_sync_does_not_duplicate(self):
        so = self._confirmed_so()
        self._validated_delivery(so)
        invoice = self._draft_invoice()
        invoice.invoice_origin = so.name

        self._pull(invoice, so).action_pull()

        tokens = invoice._od19_pull_origin_tokens()
        self.assertEqual(tokens.count(so.name), 1)

    def test_remove_keeps_token_used_by_other_source(self):
        so1 = self._confirmed_so()
        delivery1 = self._validated_delivery(so1)
        so2 = self._confirmed_so()
        delivery2 = self._validated_delivery(so2)
        invoice = self._draft_invoice()
        self._pull(invoice, so1).action_pull()
        self._pull(invoice, so2).action_pull()

        self._remove_source(invoice, so1)

        tokens = invoice._od19_pull_origin_tokens()
        # The numbers only ever contributed by so1 are gone ...
        self.assertNotIn(so1.name, tokens)
        self.assertNotIn(delivery1.name, tokens)
        # ... while so2's own lineage is untouched.
        self.assertIn(so2.name, tokens)
        self.assertIn(delivery2.name, tokens)

    # ------------------------------------------------------------------
    # Layer 4 - audit filters / over-billed flag
    # ------------------------------------------------------------------

    def test_search_has_source_domain(self):
        so = self._confirmed_so()
        linked = so.picking_ids
        manual = self._manual_picking("outgoing")

        with_source = self.env["stock.picking"].search(
            [("od19_has_source", "=", True)]
        )
        without_source = self.env["stock.picking"].search(
            [("od19_has_source", "=", False)]
        )
        self.assertIn(linked, with_source)
        self.assertNotIn(linked, without_source)
        self.assertIn(manual, without_source)
        self.assertNotIn(manual, with_source)

    def test_search_has_source_rejects_bad_operator(self):
        # Our search method only supports equality semantics; anything else is
        # refused rather than answered with a wrong domain.
        with self.assertRaises(UserError):
            self.env["stock.picking"]._search_od19_has_source("ilike", "x")
        # Through the ORM a non-equality operator on a boolean field is
        # rejected even earlier, while the domain is optimised at the BASIC
        # level (``_optimize_boolean_in``), so it surfaces as a ValueError.
        with self.assertRaises(ValueError):
            self.env["stock.picking"].search(
                [("od19_has_source", "ilike", "x")]
            )

    def test_over_billed_flag(self):
        # Order worth 90 for one unit; bill two units on the same order line to
        # reproduce a doubled amount (R3). The flag must then light up.
        so = self._confirmed_so(qty=1.0)
        self._validated_delivery(so)
        invoice = self._draft_invoice()
        self._pull(invoice, so).action_pull()
        # Bill two units at the order price. Writing ``quantity`` alone makes
        # Odoo recompute ``price_unit`` from the product's own price list, so
        # the order price is written back explicitly to keep the doubled amount
        # honest (the same pattern the neighbouring accounting tests use).
        invoice.invoice_line_ids.write({"quantity": 2.0, "price_unit": 90.0})
        self.assertIn(so.order_line, invoice.invoice_line_ids.sale_line_ids)
        # The Thai tax module (l10n_th_account_tax) needs the tax-invoice
        # number/date before a document can be posted.
        if invoice.tax_invoice_ids:
            invoice.tax_invoice_ids.write(
                {
                    "tax_invoice_number": "TEST-TINV-001",
                    "tax_invoice_date": fields.Date.today(),
                }
            )
        invoice.action_post()

        summary = self.env["od19.ar.ap.billing.summary"].search(
            [("order_id", "=", so.id), ("document_type", "=", "sale")]
        )
        self.assertEqual(len(summary), 1)
        self.assertGreater(summary.amount_invoiced, summary.amount_total)
        self.assertTrue(summary.od19_over_billed)
        over_billed = self.env["od19.ar.ap.billing.summary"].search(
            [("od19_over_billed", "=", True)]
        )
        self.assertIn(summary, over_billed)
