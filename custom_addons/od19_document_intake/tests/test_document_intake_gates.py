# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

import base64

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestDocumentIntakeGates(TransactionCase):
    """Server-side gates that prevent an intake item without a source file
    from being processed or linked into an empty attachment."""

    def setUp(self):
        super().setUp()
        self.category = self.env["od19.document.category"].create({
            "name": "ใบกำกับภาษีซื้อ", "code": "PUR_TAX",
        })

    def _make_inbox(self, with_file=True):
        values = {"name": "เอกสารเข้า"}
        if with_file:
            values.update({
                "filename": "invoice.txt",
                "file": base64.b64encode(b"hello world").decode("utf-8"),
            })
        return self.env["od19.document.inbox"].create(values)

    def test_action_process_without_file_is_blocked(self):
        """Processing a document with no source file must be blocked with a
        message that answers What / Where / What-to-do."""
        inbox = self._make_inbox(with_file=False)
        with self.assertRaises(UserError) as cm:
            inbox.action_process()
        message = str(cm.exception)
        self.assertIn("Go to", message)
        self.assertIn("attach the source document file", message)
        self.assertFalse(inbox.attachment_id)

    def test_action_process_with_file_proceeds(self):
        """Processing a document that has a source file must not be blocked."""
        inbox = self._make_inbox(with_file=True)
        inbox.action_process()
        self.assertIn(inbox.state, ("linked", "to_review"))
        self.assertNotEqual(inbox.state, "failed")

    def test_link_wizard_without_file_is_blocked(self):
        """Manually linking a document with no source file must be blocked."""
        inbox = self._make_inbox(with_file=False)
        wizard = self.env["od19.document.inbox.link.wizard"].create({
            "inbox_id": inbox.id,
            "category_id": self.category.id,
        })
        with self.assertRaises(UserError) as cm:
            wizard.action_confirm()
        message = str(cm.exception)
        self.assertIn("Go to", message)
        self.assertIn("attach the source document file", message)
        self.assertFalse(inbox.attachment_id)

    def test_link_wizard_with_file_links(self):
        """Linking a document that has a source file must create an attachment
        and mark the item as linked."""
        inbox = self._make_inbox(with_file=True)
        wizard = self.env["od19.document.inbox.link.wizard"].create({
            "inbox_id": inbox.id,
            "category_id": self.category.id,
        })
        wizard.action_confirm()
        self.assertTrue(inbox.attachment_id)
        self.assertEqual(inbox.state, "linked")
