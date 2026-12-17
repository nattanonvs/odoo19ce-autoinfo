# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestWarranty(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product',
            'type': 'consu',
            'warranty_type': 'years',
            'warranty_duration': 1,
        })
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Customer',
        })
        cls.lot = cls.env['stock.lot'].create({
            'name': 'LOT001',
            'product_id': cls.product.id,
            'company_id': cls.env.company.id,
        })

    def test_warranty_days_computation(self):
        """Warranty duration in days should be computed correctly."""
        self.product.warranty_type = 'years'
        self.product.warranty_duration = 1
        self.assertEqual(self.product.product_tmpl_id._get_warranty_days(), 365)

        self.product.warranty_type = 'months'
        self.product.warranty_duration = 3
        self.assertEqual(self.product.product_tmpl_id._get_warranty_days(), 90)

        self.product.warranty_type = 'days'
        self.product.warranty_duration = 30
        self.assertEqual(self.product.product_tmpl_id._get_warranty_days(), 30)

        self.product.warranty_type = 'none'
        self.assertEqual(self.product.product_tmpl_id._get_warranty_days(), 0)

    def test_lot_warranty_end_date(self):
        """Warranty end date on lot should be computed from start + duration."""
        today = fields.Date.context_today(self.env.user)
        self.lot.warranty_start_date = today
        expected_end = today + timedelta(days=365)
        self.assertEqual(self.lot.warranty_end_date, expected_end)
        self.assertEqual(self.lot.warranty_status, 'active')

    def test_lot_warranty_expired(self):
        """Warranty status should be expired when end date is past."""
        today = fields.Date.context_today(self.env.user)
        self.lot.warranty_start_date = today - timedelta(days=400)
        self.assertEqual(self.lot.warranty_status, 'expired')

    def test_lot_no_warranty(self):
        """Warranty status should be 'none' when no warranty on product."""
        self.product.warranty_type = 'none'
        today = fields.Date.context_today(self.env.user)
        self.lot.warranty_start_date = today
        self.assertFalse(self.lot.warranty_end_date)
        self.assertEqual(self.lot.warranty_status, 'none')

    def test_claim_under_warranty(self):
        """Claim should detect active warranty from lot."""
        today = fields.Date.context_today(self.env.user)
        self.lot.warranty_start_date = today
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'lot_id': self.lot.id,
            'claim_type': 'warranty',
            'description': 'Defective product',
        })
        self.assertTrue(claim.under_warranty)

    def test_claim_not_under_warranty(self):
        """Claim should detect expired warranty."""
        today = fields.Date.context_today(self.env.user)
        self.lot.warranty_start_date = today - timedelta(days=400)
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'lot_id': self.lot.id,
            'claim_type': 'warranty',
            'description': 'Defective product',
        })
        self.assertFalse(claim.under_warranty)

    def test_claim_workflow(self):
        """Claim should follow draft -> confirmed -> in_progress -> done."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'rma',
            'description': 'Test claim',
        })
        self.assertEqual(claim.state, 'draft')

        claim.action_confirm()
        self.assertEqual(claim.state, 'confirmed')

        claim.action_start()
        self.assertEqual(claim.state, 'in_progress')

        claim.resolution = 'Replaced the defective unit'
        claim.action_done()
        self.assertEqual(claim.state, 'done')

    def test_claim_reject(self):
        """Claim can be rejected from draft."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'rma',
            'description': 'Test claim',
        })
        claim.action_reject()
        self.assertEqual(claim.state, 'rejected')

    def test_claim_sequence(self):
        """Claim name should be generated from sequence."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'rma',
            'description': 'Test claim',
        })
        self.assertTrue(claim.name.startswith('WC/'))

    def test_create_repair_order(self):
        """Creating repair order from claim should link both."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'repair',
            'description': 'Needs repair',
        })
        claim.action_confirm()
        action = claim.action_create_repair_order()
        self.assertEqual(claim.state, 'in_progress')
        self.assertTrue(claim.repair_order_id)
        self.assertEqual(claim.repair_order_id.partner_id, self.partner)
        self.assertEqual(action['res_model'], 'repair.order')

    def test_create_repair_order_rejected_claim(self):
        """A rejected claim must not spawn a repair order."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'repair',
            'description': 'Not covered',
        })
        claim.action_reject()
        with self.assertRaises(UserError):
            claim.action_create_repair_order()
        self.assertFalse(claim.repair_order_id)

    def test_create_repair_order_is_idempotent(self):
        """Re-running the action must reuse the existing repair order."""
        claim = self.env['od19.warranty.claim'].create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'repair',
            'description': 'Needs repair',
        })
        claim.action_confirm()
        claim.action_create_repair_order()
        first_repair = claim.repair_order_id
        claim.action_create_repair_order()
        self.assertEqual(claim.repair_order_id, first_repair)

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _create_claim(self, **kwargs):
        vals = {
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'claim_type': 'warranty',
            'description': 'Test claim',
        }
        vals.update(kwargs)
        return self.env['od19.warranty.claim'].create(vals)

    def _create_tracked_product(self):
        return self.env['product.product'].create({
            'name': 'Tracked Warranty Product',
            'type': 'consu',
            'is_storable': True,
            'tracking': 'lot',
            'warranty_type': 'years',
            'warranty_duration': 1,
        })

    def test_confirm_requires_lot_for_tracked_product(self):
        """A tracked product must identify the serial/lot before confirming."""
        tracked = self._create_tracked_product()
        claim = self._create_claim(product_id=tracked.id)
        with self.assertRaises(UserError) as ctx:
            claim.action_confirm()
        message = str(ctx.exception)
        # What is wrong / Where / What-to-do, in one actionable message.
        self.assertIn('Cannot confirm this warranty claim', message)
        self.assertIn('Lot/Serial', message)
        self.assertIn('select the Serial/Lot of the product', message)
        self.assertEqual(claim.state, 'draft')

    def test_confirm_succeeds_for_tracked_product_with_lot(self):
        tracked = self._create_tracked_product()
        lot = self.env['stock.lot'].create({
            'name': 'TRK001',
            'product_id': tracked.id,
            'company_id': self.env.company.id,
        })
        claim = self._create_claim(product_id=tracked.id, lot_id=lot.id)
        claim.action_confirm()
        self.assertEqual(claim.state, 'confirmed')

    def test_confirm_gate_reports_missing_fields_actionably(self):
        """The gate stays server-side and names every missing field.

        ``new()`` builds an in-memory record that skips the database required
        check, standing in for an RPC/import caller that never filled the form.
        """
        rec = self.env['od19.warranty.claim'].new({})
        with self.assertRaises(UserError) as ctx:
            rec._od19_gate('confirm', 'confirm this warranty claim')
        message = str(ctx.exception)
        self.assertIn('Cannot confirm this warranty claim', message)
        self.assertIn('Customer', message)
        self.assertIn('go to', message)

    def test_confirm_gate_cannot_be_bypassed_server_side(self):
        """A superuser/RPC caller still hits the gate: it lives on the server."""
        tracked = self._create_tracked_product()
        claim = self._create_claim(product_id=tracked.id)
        with self.assertRaises(UserError):
            claim.sudo().action_confirm()

    def test_confirm_when_not_draft_reports_current_state(self):
        claim = self._create_claim()
        claim.action_confirm()
        with self.assertRaises(UserError) as ctx:
            claim.action_confirm()
        message = str(ctx.exception)
        self.assertIn('Cannot confirm this warranty claim', message)
        self.assertIn("'confirmed'", message)

    def test_done_blocked_without_resolution(self):
        """Completion requires the resolution so the outcome is always recorded."""
        claim = self._create_claim()
        claim.action_confirm()
        claim.action_start()
        with self.assertRaises(UserError) as ctx:
            claim.action_done()
        message = str(ctx.exception)
        self.assertIn('Cannot complete this warranty claim', message)
        self.assertIn('Resolution Notes', message)
        self.assertIn('record how the claim was resolved', message)
        self.assertEqual(claim.state, 'in_progress')

        claim.resolution = 'Unit replaced under warranty'
        claim.action_done()
        self.assertEqual(claim.state, 'done')

    def test_reject_when_done_reports_current_state(self):
        claim = self._create_claim()
        claim.action_confirm()
        claim.action_start()
        claim.resolution = 'Resolved'
        claim.action_done()
        with self.assertRaises(UserError) as ctx:
            claim.action_reject()
        message = str(ctx.exception)
        self.assertIn('Cannot reject this warranty claim', message)
        self.assertIn("'done'", message)

    def test_cancel_when_done_reports_current_state(self):
        claim = self._create_claim()
        claim.action_confirm()
        claim.action_start()
        claim.resolution = 'Resolved'
        claim.action_done()
        with self.assertRaises(UserError) as ctx:
            claim.action_cancel()
        self.assertIn('Cannot cancel this warranty claim', str(ctx.exception))
