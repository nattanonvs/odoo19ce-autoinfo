# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestIsoManagementReview(TransactionCase):
    """Tests for ISO management review meetings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Review = cls.env["od19.iso.management.review"]
        cls.Input = cls.env["od19.iso.mr.input"]
        cls.Decision = cls.env["od19.iso.mr.decision"]

    def _create_review(self, **overrides):
        vals = {
            "title": "Management Review 2026",
            "date": fields.Date.today(),
            "chairman_id": self.env.user.id,
        }
        vals.update(overrides)
        return self.Review.create(vals)

    # ------------------------------------------------------------------
    # gate helpers — fill the required data for each workflow stage
    # ------------------------------------------------------------------
    def _fill_meeting(self, review):
        # Use an active user: a Many2many to res.users hides inactive users on
        # read (active_test), so writing the superuser (id 1, inactive) would
        # leave attendee_ids looking empty and the gate would still block.
        review.write({"attendee_ids": [(6, 0, [self.env.ref("base.user_admin").id])]})

    def _fill_inputs(self, review):
        self.Input.create({
            "review_id": review.id,
            "topic": "audit",
            "summary": "Audit results reviewed",
        })

    def _fill_outputs(self, review):
        review.output_summary = "Reviewed the management system"
        self.Decision.create({
            "review_id": review.id,
            "decision_type": "improvement",
            "decision": "Improve the process",
        })

    def _fill_minutes(self, review):
        review.minutes = "Meeting minutes attached"

    def test_review_defaults(self):
        review = self._create_review()
        self.assertEqual(review.state, "draft")
        self.assertTrue(review.name)
        self.assertNotEqual(review.name, "/")
        self.assertEqual(review.chairman_id, self.env.user)

    def test_review_state_flow(self):
        review = self._create_review()

        self._fill_meeting(review)
        review.action_plan()
        self.assertEqual(review.state, "planned")

        self._fill_inputs(review)
        review.action_start()
        self.assertEqual(review.state, "in_progress")

        self._fill_outputs(review)
        review.action_reviewed()
        self.assertEqual(review.state, "reviewed")

        self._fill_minutes(review)
        review.action_close()
        self.assertEqual(review.state, "closed")
        self.assertTrue(review.close_date)

        review.action_reset_to_draft()
        self.assertEqual(review.state, "draft")

        review.action_cancel()
        self.assertEqual(review.state, "cancel")

    # ------------------------------------------------------------------
    # server-side gates (what is wrong / where / what to do)
    # ------------------------------------------------------------------
    def test_plan_blocked_without_attendee(self):
        review = self._create_review()
        with self.assertRaises(UserError):
            review.action_plan()
        self.assertEqual(review.state, "draft")

    def test_start_blocked_without_input(self):
        review = self._create_review()
        self._fill_meeting(review)
        review.action_plan()
        with self.assertRaises(UserError):
            review.action_start()
        self.assertEqual(review.state, "planned")

    def test_reviewed_blocked_without_output(self):
        review = self._create_review()
        self._fill_meeting(review)
        review.action_plan()
        self._fill_inputs(review)
        review.action_start()
        with self.assertRaises(UserError):
            review.action_reviewed()
        self.assertEqual(review.state, "in_progress")

    def test_close_bypass_via_orm_is_blocked(self):
        """T12 — a gate cannot be bypassed by writing state directly."""
        review = self._create_review()
        with self.assertRaises(UserError):
            review.action_close()
        self.assertEqual(review.state, "draft")


class TestIsoMrInput(TransactionCase):
    """Tests for management review inputs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Review = cls.env["od19.iso.management.review"]
        cls.Input = cls.env["od19.iso.mr.input"]
        cls.review = cls.Review.create(
            {
                "title": "Review with inputs",
                "date": fields.Date.today(),
                "chairman_id": cls.env.user.id,
            }
        )

    def test_input_creation(self):
        item = self.Input.create(
            {
                "review_id": self.review.id,
                "topic": "audit",
                "summary": "Audit results reviewed",
            }
        )
        self.assertIn(item, self.review.input_ids)
        self.assertEqual(item.topic, "audit")

    def test_input_name_get_uses_topic_label(self):
        item = self.Input.create(
            {
                "review_id": self.review.id,
                "topic": "risk",
                "summary": "Risks reviewed",
            }
        )
        self.assertEqual(item.name_get()[0][1], "ความเสี่ยงและโอกาส")

    def test_input_name_get_uses_topic_other(self):
        item = self.Input.create(
            {
                "review_id": self.review.id,
                "topic": "other",
                "topic_other": "Custom topic",
                "summary": "Custom summary",
            }
        )
        self.assertEqual(item.name_get()[0][1], "Custom topic")


class TestIsoMrDecision(TransactionCase):
    """Tests for management review decisions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Review = cls.env["od19.iso.management.review"]
        cls.Decision = cls.env["od19.iso.mr.decision"]
        cls.review = cls.Review.create(
            {
                "title": "Review with decisions",
                "date": fields.Date.today(),
                "chairman_id": cls.env.user.id,
            }
        )

    def test_decision_defaults(self):
        decision = self.Decision.create(
            {
                "review_id": self.review.id,
                "decision_type": "improvement",
                "decision": "Improve the process",
            }
        )
        self.assertEqual(decision.status, "open")
        self.assertIn(decision, self.review.decision_ids)

    def test_decision_status_flow(self):
        decision = self.Decision.create(
            {
                "review_id": self.review.id,
                "decision_type": "resource",
                "decision": "Allocate more resources",
            }
        )

        decision.action_in_progress()
        self.assertEqual(decision.status, "in_progress")

        decision.action_done()
        self.assertEqual(decision.status, "done")

        decision.action_close()
        self.assertEqual(decision.status, "closed")
        self.assertTrue(decision.close_date)
