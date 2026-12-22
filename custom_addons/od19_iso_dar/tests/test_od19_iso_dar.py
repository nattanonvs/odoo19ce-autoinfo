from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestIsoDar(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.users = cls.env["res.users"].create([
            {"name": "DAR Req", "login": "dar_req"},
            {"name": "DAR Rev", "login": "dar_rev"},
            {"name": "DAR App", "login": "dar_app"},
            {"name": "DAR Fin", "login": "dar_fin"},
        ])

    def _new_dar(self, **kw):
        vals = {"request_type": "other", "reason": "test"}
        vals.update(kw)
        return self.env["od19.iso.dar"].create(vals)

    def test_number_format(self):
        dar = self._new_dar()
        year2 = fields.Date.today().strftime("%y")
        self.assertTrue(dar.name.startswith(f"DC{year2}-"))
        self.assertEqual(len(dar.name), len(f"DC{year2}-") + 3)

    def test_number_sequence_increments(self):
        a = self._new_dar()
        b = self._new_dar()
        self.assertNotEqual(a.name, b.name)
        self.assertEqual(int(b.name[-3:]), int(a.name[-3:]) + 1)

    def test_workflow_happy_path(self):
        dar = self._new_dar(
            requester_id=self.users[0].id,
            reviewer_id=self.users[1].id,
            approver_id=self.users[2].id,
            final_approver_id=self.users[3].id,
        )
        self.assertEqual(dar.status, "draft")
        dar.action_submit_for_review()
        self.assertEqual(dar.status, "review")
        dar.with_user(self.users[1]).action_review_approve()
        self.assertEqual(dar.status, "approval")
        dar.with_user(self.users[2]).action_approve()
        self.assertEqual(dar.status, "final_approval")
        dar.with_user(self.users[3]).action_final_approve()
        self.assertEqual(dar.status, "approved")

    def test_wrong_user_cannot_approve(self):
        dar = self._new_dar(
            reviewer_id=self.users[1].id,
            approver_id=self.users[2].id,
            final_approver_id=self.users[3].id,
        )
        dar.action_submit_for_review()
        with self.assertRaises(UserError):
            dar.with_user(self.users[0]).action_review_approve()

    def test_reject_returns_to_draft(self):
        dar = self._new_dar(reviewer_id=self.users[1].id)
        dar.action_submit_for_review()
        dar.with_user(self.users[1]).action_review_reject()
        self.assertEqual(dar.status, "draft")

    def test_document_required_for_revise(self):
        with self.assertRaises(Exception):
            self._new_dar(request_type="revise")

    def test_security_groups_exist(self):
        for xmlid in (
            "od19_iso_dar.group_iso_dar_user",
            "od19_iso_dar.group_iso_dar_controller",
            "od19_iso_dar.group_iso_dar_manager",
        ):
            self.assertTrue(self.env.ref(xmlid))

    def test_department_rule_exists(self):
        rule = self.env.ref("od19_iso_dar.rule_od19_iso_dar_department")
        self.assertIn("department_id", rule.domain_force)

    def test_approval_source_registered(self):
        source = self.env["od19.approval.source"].search(
            [("model_name", "=", "od19.iso.dar")], limit=1
        )
        self.assertTrue(source)
        self.assertEqual(source.sla_days, 5)
        self.assertEqual(len(source.step_ids), 3)

    def test_change_line_create(self):
        dar = self._new_dar()
        line = self.env["od19.iso.dar.change.line"].create({
            "dar_id": dar.id,
            "field_changed": "ข้อ 4.2",
            "before_value": "เดิม",
            "after_value": "ใหม่",
            "impact": "ต้องอบรมพนักงาน",
        })
        self.assertEqual(line.dar_id, dar)
        self.assertIn(line, dar.change_line_ids)

    def test_dar_ids_and_count(self):
        doc = self.env["od19.iso.document"].create({
            "document_title": "ทดสอบเอกสาร",
            "category_id": self.env["od19.iso.document.category"].search([], limit=1).id,
        })
        self._new_dar(request_type="other", document_id=doc.id)
        self.assertEqual(doc.dar_count, 1)
        self.assertIn("dar_ids", doc._fields)

    def test_new_revision_keep_approved(self):
        doc = self.env["od19.iso.document"].create({
            "document_title": "ทดสอบ Rev",
            "category_id": self.env["od19.iso.document.category"].search([], limit=1).id,
            "status": "approved",
            "revision": "00",
        })
        doc.action_new_revision_keep_approved()
        self.assertEqual(doc.revision, "01")
        self.assertEqual(doc.status, "approved")

    def test_report_renders(self):
        dar = self._new_dar()
        html, _mimetype = self.env["ir.actions.report"]._render_qweb_html(
            "od19_iso_dar.action_report_od19_iso_dar", dar.ids
        )
        self.assertIn(dar.name, html.decode("utf-8"))

    def _approved_doc(self):
        return self.env["od19.iso.document"].create({
            "document_title": "เอกสารอนุมัติ",
            "category_id": self.env["od19.iso.document.category"].search([], limit=1).id,
            "status": "approved",
            "revision": "00",
        })

    def test_effect_revise_keeps_approved(self):
        doc = self._approved_doc()
        dar = self._new_dar(request_type="revise", document_id=doc.id,
                            reviewer_id=self.users[1].id,
                            approver_id=self.users[2].id,
                            final_approver_id=self.users[3].id)
        dar.action_submit_for_review()
        dar.with_user(self.users[1]).action_review_approve()
        dar.with_user(self.users[2]).action_approve()
        dar.with_user(self.users[3]).action_final_approve()
        self.assertEqual(doc.revision, "01")
        self.assertEqual(doc.status, "approved")

    def test_effect_obsolete(self):
        doc = self._approved_doc()
        dar = self._new_dar(request_type="obsolete", document_id=doc.id,
                            reviewer_id=self.users[1].id,
                            approver_id=self.users[2].id,
                            final_approver_id=self.users[3].id)
        dar.action_submit_for_review()
        dar.with_user(self.users[1]).action_review_approve()
        dar.with_user(self.users[2]).action_approve()
        dar.with_user(self.users[3]).action_final_approve()
        self.assertEqual(doc.status, "obsolete")
        self.assertFalse(doc.active)

    def test_effect_not_applied_twice(self):
        doc = self._approved_doc()
        dar = self._new_dar(request_type="revise", document_id=doc.id, status="approved")
        dar._apply_approval_effect()
        dar._apply_approval_effect()
        self.assertEqual(doc.revision, "01")

    def test_wizard_creates_document(self):
        dar = self._new_dar(
            request_type="new",
            category_id=self.env["od19.iso.document.category"].search([], limit=1).id,
            reviewer_id=self.users[1].id,
            approver_id=self.users[2].id,
            final_approver_id=self.users[3].id,
        )
        dar.action_submit_for_review()
        dar.with_user(self.users[1]).action_review_approve()
        dar.with_user(self.users[2]).action_approve()
        dar.with_user(self.users[3]).action_final_approve()
        self.assertEqual(dar.status, "approved")
        wiz = self.env["od19.iso.dar.create.document"].with_context(
            active_id=dar.id, active_model="od19.iso.dar"
        ).create({"document_title": "เอกสารใหม่จาก DAR"})
        wiz.action_create_document()
        self.assertTrue(dar.document_id)
        self.assertEqual(dar.document_id.document_title, "เอกสารใหม่จาก DAR")

    def test_sla_reminder_creates_activity(self):
        dar = self._new_dar(
            requester_id=self.users[0].id,
            reviewer_id=self.users[1].id,
            status="review",
        )
        old = fields.Datetime.subtract(fields.Datetime.now(), days=6)
        self.env.cr.execute(
            "UPDATE od19_iso_dar SET create_date = %s WHERE id = %s",
            (old, dar.id),
        )
        dar.invalidate_recordset(["create_date"])
        self.env["od19.iso.dar"]._cron_dar_sla_reminder()
        dar.invalidate_recordset()
        self.assertTrue(dar.activity_ids)

    def test_copy_record_model(self):
        doc = self._approved_doc()
        dar = self._new_dar(
            request_type="copy_controlled", document_id=doc.id
        )
        rec = self.env["od19.iso.dar.copy.record"].create({
            "dar_id": dar.id,
            "copy_type": "controlled",
            "recipient_id": self.users[0].id,
            "copy_number": "C-001",
        })
        self.assertEqual(rec.dar_id, dar)

    def test_effect_copy_creates_record(self):
        doc = self._approved_doc()
        dar = self._new_dar(
            request_type="copy_controlled", document_id=doc.id,
            reviewer_id=self.users[1].id,
            approver_id=self.users[2].id,
            final_approver_id=self.users[3].id,
        )
        dar.action_submit_for_review()
        dar.with_user(self.users[1]).action_review_approve()
        dar.with_user(self.users[2]).action_approve()
        dar.with_user(self.users[3]).action_final_approve()
        self.assertTrue(dar.copy_record_ids)
        self.assertEqual(dar.copy_record_ids.copy_type, "controlled")

    def test_summary_action_exists(self):
        action = self.env.ref("od19_iso_dar.action_od19_iso_dar_summary")
        self.assertEqual(action.res_model, "od19.iso.dar")


@tagged("post_install", "-at_install")
class TestIsoDarActionableFeedback(TransactionCase):
    """Every DAR blocking error must answer What / Where / What-to-do."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.users = cls.env["res.users"].create([
            {"name": "AF Req", "login": "af_req"},
            {"name": "AF Rev", "login": "af_rev"},
        ])

    def _new_dar(self, **kw):
        vals = {"request_type": "other", "reason": "test"}
        vals.update(kw)
        return self.env["od19.iso.dar"].create(vals)

    def test_document_required_message_is_actionable(self):
        with self.assertRaises(ValidationError) as ctx:
            self._new_dar(request_type="revise")
        message = str(ctx.exception)
        self.assertIn("Cannot save this document action request", message)
        self.assertIn("Source Reference", message)
        self.assertIn("try again", message)

    def test_print_copies_message_is_actionable(self):
        doc = self.env["od19.iso.document"].create({
            "document_title": "AF doc",
            "category_id": self.env["od19.iso.document.category"].search([], limit=1).id,
        })
        with self.assertRaises(ValidationError) as ctx:
            self._new_dar(request_type="print", document_id=doc.id, copies_count=0)
        message = str(ctx.exception)
        self.assertIn("Cannot save this document action request", message)
        self.assertIn("Number of Copies Requested", message)
        self.assertIn("try again", message)

    def test_submit_requires_draft_message_is_actionable(self):
        dar = self._new_dar(status="review", reviewer_id=self.users[1].id)
        with self.assertRaises(UserError) as ctx:
            dar.action_submit_for_review()
        message = str(ctx.exception)
        self.assertIn("Cannot submit this request for review", message)
        self.assertIn("Status", message)
        self.assertIn("try again", message)

    def test_submit_requires_reviewer_message_is_actionable(self):
        dar = self._new_dar()
        with self.assertRaises(UserError) as ctx:
            dar.action_submit_for_review()
        message = str(ctx.exception)
        self.assertIn("Cannot submit this request for review", message)
        self.assertIn("Reviewer", message)
        self.assertIn("try again", message)

    def test_approval_role_not_set_message_is_actionable(self):
        dar = self._new_dar(status="final_approval")
        with self.assertRaises(UserError) as ctx:
            dar._check_approval_role("final_approver_id")
        message = str(ctx.exception)
        self.assertIn("Cannot process this request", message)
        self.assertIn("Final Approver", message)
        self.assertIn("try again", message)

    def test_approval_role_wrong_user_message_is_actionable(self):
        dar = self._new_dar(
            status="review",
            reviewer_id=self.users[1].id,
            approver_id=self.users[1].id,
        )
        with self.assertRaises(UserError) as ctx:
            dar.with_user(self.users[0])._check_approval_role("reviewer_id")
        message = str(ctx.exception)
        self.assertIn("Cannot process this request", message)
        self.assertIn("assigned to", message)
        self.assertIn("try again", message)

    def test_reset_wrong_requester_message_is_actionable(self):
        dar = self._new_dar(status="review", requester_id=self.users[1].id)
        with self.assertRaises(UserError) as ctx:
            dar.with_user(self.users[0]).action_reset_to_draft()
        message = str(ctx.exception)
        self.assertIn("Cannot reset this request to draft", message)
        self.assertIn("Requester", message)
        self.assertIn("try again", message)
