# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


class TestIsoDocumentSequence(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Doc = cls.env["od19.iso.document"]
        cls.Category = cls.env["od19.iso.document.category"]
        cls.Dept = cls.env["hr.department"]

        cls.cat_fm = cls.env.ref("od19_iso_document_control.iso_doc_cat_fm")
        cls.cat_proc = cls.env.ref("od19_iso_document_control.iso_doc_cat_proc")
        cls.cat_rec = cls.env.ref("od19_iso_document_control.iso_doc_cat_rec")
        cls.dept = cls.Dept.create({"name": "Purchasing", "code": "PU"})

    def _create_doc(self, **overrides):
        vals = {
            "document_title": "Test Document",
            "category_id": self.cat_fm.id,
            "department_id": self.dept.id,
        }
        vals.update(overrides)
        return self.Doc.create(vals)

    # ------------------------------------------------------------------
    # Auto-sequence
    # ------------------------------------------------------------------
    def test_code_auto_generated(self):
        doc = self._create_doc()
        self.assertTrue(doc.code)
        self.assertNotEqual(doc.code, "/")
        self.assertTrue(doc.code.startswith("FM-PU-"))

    def test_code_includes_department_code(self):
        doc = self._create_doc()
        self.assertIn("PU", doc.code.split("-"))

    def test_code_increments(self):
        doc1 = self._create_doc()
        doc2 = self._create_doc()
        num1 = int(doc1.code.split("-")[-1])
        num2 = int(doc2.code.split("-")[-1])
        self.assertEqual(num2, num1 + 1)

    def test_code_falls_back_without_department(self):
        doc = self._create_doc(department_id=False)
        self.assertTrue(doc.code.startswith("FM-XX-"))

    def test_code_generated_on_write_when_missing(self):
        doc = self.Doc.create(
            {
                "document_title": "No Code Yet",
                "category_id": self.cat_fm.id,
            }
        )
        # code should be / or generated with XX
        self.assertTrue(doc.code)
        doc.write({"department_id": self.dept.id})
        self.assertTrue(doc.code.startswith("FM-PU-"))

    def test_different_categories_use_different_sequences(self):
        doc_fm = self._create_doc(category_id=self.cat_fm.id)
        doc_proc = self._create_doc(category_id=self.cat_proc.id)
        self.assertTrue(doc_fm.code.startswith("FM-"))
        self.assertTrue(doc_proc.code.startswith("PM-"))

    def test_category_without_sequence_has_empty_code(self):
        """Categories with "ใช้เลขคุม" off (REC/MANUAL/POL) must not get a code."""
        doc = self._create_doc(category_id=self.cat_rec.id)
        self.assertFalse(doc.code)
        self.assertEqual(doc.display_name, doc.document_title)
        self.assertFalse(doc.filename_pattern.startswith("_"))
        # Writing a department must not regenerate a controlled code.
        doc.write({"department_id": self.dept.id})
        self.assertFalse(doc.code)

    # ------------------------------------------------------------------
    # department_code related field
    # ------------------------------------------------------------------
    def test_department_code_related(self):
        doc = self._create_doc()
        self.assertEqual(doc.department_code, "PU")

    # ------------------------------------------------------------------
    # 4-level approval workflow gates (OD19 Validation & Feedback §8)
    # ------------------------------------------------------------------
    def _fill_roles(self, doc, user=None):
        """Assign every approval role to an active user."""
        user = user or self.env.user
        doc.write(
            {
                "reviewer_id": user.id,
                "approver_id": user.id,
                "final_approver_id": user.id,
            }
        )

    def test_submit_blocked_without_reviewer(self):
        """Gate: cannot submit for review without a reviewer assigned."""
        doc = self._create_doc()
        with self.assertRaises(UserError) as ctx:
            doc.action_submit_for_review()
        self.assertEqual(doc.status, "draft")
        # The error must be actionable (Where / What-to-do), not generic.
        message = str(ctx.exception)
        self.assertIn("Approval", message)
        self.assertIn("reviewer", message.lower())

    def test_review_approve_blocked_without_approver(self):
        """Gate: cannot move to approval without an approver assigned."""
        doc = self._create_doc()
        doc.reviewer_id = self.env.user.id
        doc.action_submit_for_review()
        with self.assertRaises(UserError):
            doc.action_review_approve()
        self.assertEqual(doc.status, "review")

    def test_approve_blocked_without_final_approver(self):
        """Gate: cannot move to final approval without a final approver."""
        doc = self._create_doc()
        self._fill_roles(doc)
        doc.action_submit_for_review()
        doc.action_review_approve()
        # Clear the final approver to isolate the last gate.
        doc.final_approver_id = False
        with self.assertRaises(UserError):
            doc.action_approve()
        self.assertEqual(doc.status, "approval")

    def test_gate_not_bypassable_with_sudo(self):
        """T12: an ORM/RPC/SQL-level caller (sudo, bypassing the form) is still
        blocked by the server-side gate, which does not live only in the UI."""
        doc = self._create_doc()
        with self.assertRaises(UserError):
            doc.sudo().action_submit_for_review()
        self.assertEqual(doc.status, "draft")

    def test_full_approval_flow(self):
        """Happy path: assign every role, walk the 4 approval steps."""
        doc = self._create_doc()
        self._fill_roles(doc)
        doc.action_submit_for_review()
        self.assertEqual(doc.status, "review")
        doc.action_review_approve()
        self.assertEqual(doc.status, "approval")
        doc.action_approve()
        self.assertEqual(doc.status, "final_approval")
        doc.action_final_approve()
        self.assertEqual(doc.status, "approved")
        self.assertTrue(doc.effective_date)
        self.assertTrue(doc.revision_history_ids)


@tagged("post_install", "-at_install")
class TestIsoDocumentActionableFeedback(TransactionCase):
    """Each guard must answer What / Where / What-to-do (§8.2)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Doc = cls.env["od19.iso.document"]
        cls.cat_fm = cls.env.ref("od19_iso_document_control.iso_doc_cat_fm")
        cls.dept = cls.env["hr.department"].create(
            {"name": "Purchasing FB", "code": "PU"}
        )
        cls.other_user = cls.env["res.users"].create(
            {"name": "Other Reviewer", "login": "iso_doc_other_rev"}
        )

    def _create_doc(self, **overrides):
        vals = {
            "document_title": "Feedback Document",
            "category_id": self.cat_fm.id,
            "department_id": self.dept.id,
        }
        vals.update(overrides)
        return self.Doc.create(vals)

    def _assert_actionable(self, message, *needles):
        for needle in needles:
            self.assertIn(needle, message)
        self.assertIn("try again", message)

    def test_code_unique_message_is_actionable(self):
        doc = self._create_doc()
        with self.assertRaises(ValidationError) as ctx:
            self._create_doc(code=doc.code)
        self._assert_actionable(
            str(ctx.exception), "Cannot save this document", "Document Code"
        )

    def test_revision_format_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self._create_doc(revision="AA")
        self._assert_actionable(str(ctx.exception), "Revision")

    def test_submit_wrong_state_message_is_actionable(self):
        doc = self._create_doc(reviewer_id=self.env.user.id)
        doc.status = "review"
        with self.assertRaises(UserError) as ctx:
            doc.action_submit_for_review()
        self._assert_actionable(
            str(ctx.exception), "Cannot submit this document for review", "Status"
        )

    def test_review_approve_wrong_state_message_is_actionable(self):
        doc = self._create_doc(reviewer_id=self.env.user.id)
        with self.assertRaises(UserError) as ctx:
            doc.action_review_approve()
        self._assert_actionable(
            str(ctx.exception), "Waiting for Review", "Status"
        )

    def test_approval_role_not_set_message_is_actionable(self):
        doc = self._create_doc()
        with self.assertRaises(UserError) as ctx:
            doc._check_approval_role("reviewer_id")
        self._assert_actionable(str(ctx.exception), "Reviewer", "Approval")

    def test_approval_role_wrong_user_message_is_actionable(self):
        doc = self._create_doc(reviewer_id=self.env.user.id)
        doc.action_submit_for_review()
        with self.assertRaises(UserError) as ctx:
            doc.with_user(self.other_user).action_review_approve()
        self._assert_actionable(
            str(ctx.exception), "Cannot process this document", "Reviewer"
        )

    def test_mark_obsolete_wrong_state_message_is_actionable(self):
        doc = self._create_doc()
        with self.assertRaises(UserError) as ctx:
            doc.action_mark_obsolete()
        self._assert_actionable(
            str(ctx.exception), "Cannot mark this document obsolete", "Status"
        )

    def test_reset_to_draft_approved_message_is_actionable(self):
        doc = self._create_doc()
        doc.status = "approved"
        with self.assertRaises(UserError) as ctx:
            doc.action_reset_to_draft()
        self._assert_actionable(
            str(ctx.exception), "Cannot reset this document to draft", "Status"
        )
