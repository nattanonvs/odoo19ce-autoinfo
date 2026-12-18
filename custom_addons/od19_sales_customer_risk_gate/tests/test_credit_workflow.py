from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import CreditGateCommon


@tagged("post_install", "-at_install")
class TestCreditWorkflow(CreditGateCommon):
    def test_defaults_are_non_credit(self):
        self.assertEqual(self.customer.od19_blacklist_status, "normal")
        self.assertEqual(self.customer.od19_credit_request_state, "not_requested")
        self.assertFalse(self.customer.od19_credit_sale_allowed)

    def test_sales_can_request_credit(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.assertEqual(self.customer.od19_credit_request_state, "pending")
        self.assertEqual(self.customer.od19_credit_requested_by, self.sales_user)
        self.assertTrue(self.customer.od19_credit_request_date)

    def test_request_schedules_activity_for_review_owner(self):
        self.customer.od19_credit_review_owner_id = self.reviewer
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.assertTrue(
            self.customer.activity_ids.filtered(lambda a: a.user_id == self.reviewer)
        )

    def test_sales_cannot_approve_or_edit_protected_fields(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        with self.assertRaises(AccessError):
            self.customer.with_user(self.sales_user).action_od19_approve_credit()
        with self.assertRaises(AccessError):
            self.customer.with_user(self.sales_user).write(
                {"od19_credit_request_state": "approved"}
            )
        with self.assertRaises(AccessError):
            self.customer.with_user(self.sales_user).write(
                {"od19_blacklist_status": "blacklisted"}
            )

    def test_reviewer_approves_with_note_and_audit(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.customer.od19_credit_review_note = "Docs complete"
        self.customer.with_user(self.reviewer).action_od19_approve_credit()
        self.assertEqual(self.customer.od19_credit_request_state, "approved")
        self.assertTrue(self.customer.od19_credit_sale_allowed)
        self.assertEqual(self.customer.od19_credit_review_owner_id, self.reviewer)
        self.assertTrue(self.customer.od19_credit_review_date)

    def test_approve_requires_review_note(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        with self.assertRaises(UserError):
            self.customer.with_user(self.reviewer).action_od19_approve_credit()

    def test_reject_then_rerequest(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.customer.od19_credit_review_note = "Missing docs"
        self.customer.with_user(self.reviewer).action_od19_reject_credit()
        self.assertEqual(self.customer.od19_credit_request_state, "rejected")
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.assertEqual(self.customer.od19_credit_request_state, "pending")

    def test_only_pending_can_be_reviewed(self):
        with self.assertRaises(UserError):
            self.customer.with_user(self.reviewer).action_od19_approve_credit()

    def test_blacklist_requires_reason_and_reviewer(self):
        with self.assertRaises(UserError):
            self.customer.with_user(self.reviewer).action_od19_set_blacklist()
        self.customer.with_user(self.reviewer).write({"od19_blacklist_reason": "Fraud"})
        self.customer.with_user(self.reviewer).action_od19_set_blacklist()
        self.assertEqual(self.customer.od19_blacklist_status, "blacklisted")

    def test_blacklist_reason_guard_is_actionable(self):
        with self.assertRaisesRegex(UserError, "Go to") as cm:
            self.customer.with_user(self.reviewer).action_od19_set_blacklist()
        message = str(cm.exception)
        self.assertIn("Blacklist Reason is missing.", message)
        self.assertIn("Credit & Risk", message)

    def test_review_note_guard_is_actionable(self):
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        with self.assertRaisesRegex(UserError, "Go to") as cm:
            self.customer.with_user(self.reviewer).action_od19_approve_credit()
        message = str(cm.exception)
        self.assertIn("Review Note is missing.", message)
        self.assertIn("Credit & Risk", message)

    def test_review_state_guard_is_actionable(self):
        with self.assertRaisesRegex(UserError, "Pending Review") as cm:
            self.customer.with_user(self.reviewer).action_od19_approve_credit()
        self.assertIn("Go to", str(cm.exception))

    def test_child_contact_reads_commercial_partner_state(self):
        self.customer.od19_credit_review_note = "ok"
        self.customer.with_user(self.sales_user).action_od19_request_credit()
        self.customer.with_user(self.reviewer).action_od19_approve_credit()
        self.assertTrue(self.contact.commercial_partner_id.od19_credit_sale_allowed)

    def test_every_protected_field_is_blocked_for_non_reviewers(self):
        """Policy: protected risk fields are writable only through the
        sanctioned reviewer/request actions (which use sudo internally).
        A direct write by a non-reviewer is always refused, for every field in
        the protected set - this locks the set and the guard together."""
        protected_fields = {
            "od19_blacklist_status",
            "od19_blacklist_reason",
            "od19_credit_request_state",
            "od19_credit_review_date",
            "od19_credit_limit_amount",
            "od19_credit_expiry_date",
            "od19_credit_aging_hold_enabled",
        }
        self.assertEqual(
            self.env["res.partner"]._OD19_PROTECTED_FIELDS, protected_fields
        )
        for field_name in protected_fields:
            with self.assertRaises(AccessError, msg=field_name):
                self.customer.with_user(self.sales_user).write({field_name: False})
