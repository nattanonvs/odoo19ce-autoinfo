# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

"""P3 server-side gates + actionable feedback for ``od19.etax.document``.

Covers the OD19 Validation & Feedback Standard §6 workflow gate matrix
(row 25, ``od19_etax_invoice``) and the T12 "no bypass through RPC/import"
requirement: the ``draft -> generated -> signed`` pipeline must be blocked on
the server until every legal element is present.

* issuing company Tax ID (VAT) -- always required
* customer Tax ID (VAT) -- required by the families that report the buyer
  (every family but the abbreviated tax invoice and the cancellation note)
* at least one billable line -- required by every family but the minimal
  cancellation-note profile

Every blocking message must answer *What is wrong? / Where? / What should the
user do?*, and the gate lives on the server so it cannot be skipped by calling
the method directly (no UI).
"""

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from .test_etax_document import (
    _disable_external_86_4,
    _generate_self_signed_certificate,
)

SELLER_VAT = "0105558000014"
BUYER_VAT = "0105551000001"


@tagged("post_install", "-at_install")
class TestEtaxGuards(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]
        key_pem, cert_pem = _generate_self_signed_certificate()
        cls.certificate = cls.env["od19.etax.certificate"].create({
            "name": "OD19 Guard Certificate",
            "company_id": cls.company.id,
            "private_key": key_pem.decode(),
            "certificate": cert_pem.decode(),
        })
        cls.certificate.action_verify()
        cls.company.od19_etax_certificate_id = cls.certificate.id
        cls.company.od19_etax_enabled = True
        cls.company.vat = SELLER_VAT
        _disable_external_86_4(cls.company)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _document(self, document_type="tax_invoice", move_type="out_invoice",
                  buyer_vat=BUYER_VAT, post=True, lines=True):
        # The billable lines are dropped while the entry is still a draft: a
        # posted journal item cannot be unlinked and Odoo refuses to post an
        # invoice without lines, so the line-less scenario stays draft.
        invoice = self._create_invoice(move_type=move_type, post=False)
        if not lines:
            invoice.invoice_line_ids.unlink()
        if buyer_vat:
            invoice.partner_id.vat = buyer_vat
        if post and lines:
            invoice.action_post()
        return self.env["od19.etax.document"].create({
            "move_id": invoice.id,
            "document_type": document_type,
        })

    # ------------------------------------------------------------------
    # Generate gate
    # ------------------------------------------------------------------
    def test_generate_blocks_without_company_tax_id(self):
        """T12: the server gate blocks the XML without the seller Tax ID."""
        self.company.vat = False
        document = self._document()
        with self.assertRaises(UserError) as ctx:
            document.action_generate_xml()
        message = str(ctx.exception)
        self.assertIn("Cannot generate the e-Tax XML", message)
        self.assertIn("Company Tax ID is missing", message)
        self.assertIn("try again", message)
        self.assertEqual(document.state, "draft")
        self.assertFalse(document.xml_file)

    def test_generate_blocks_without_customer_tax_id(self):
        document = self._document(buyer_vat=False)
        with self.assertRaises(UserError) as ctx:
            document.action_generate_xml()
        message = str(ctx.exception)
        self.assertIn("Cannot generate the e-Tax XML", message)
        self.assertIn("Customer Tax ID is missing", message)
        self.assertIn("try again", message)
        self.assertFalse(document.xml_file)

    def test_generate_blocks_without_billable_lines(self):
        document = self._document(lines=False)
        with self.assertRaises(UserError) as ctx:
            document.action_generate_xml()
        message = str(ctx.exception)
        self.assertIn("Cannot generate the e-Tax XML", message)
        self.assertIn("Invoice Lines is missing", message)
        self.assertIn("add at least one billable product line", message)

    def test_generate_aggregates_all_blockers(self):
        """Every missing element is reported in one actionable summary."""
        self.company.vat = False
        document = self._document(buyer_vat=False, lines=False)
        with self.assertRaises(UserError) as ctx:
            document.action_generate_xml()
        message = str(ctx.exception)
        self.assertIn("3 required fields are missing", message)
        self.assertIn("Company Tax ID is missing", message)
        self.assertIn("Customer Tax ID is missing", message)
        self.assertIn("Invoice Lines is missing", message)

    # ------------------------------------------------------------------
    # The gate only demands what the family actually reports
    # ------------------------------------------------------------------
    def test_abbreviated_invoice_needs_no_customer_tax_id(self):
        """The abbreviated profile omits the buyer, so it is not required."""
        document = self._document(
            document_type="abbreviated_tax_invoice", buyer_vat=False
        )
        self.assertEqual(document._od19_issue_blockers(), [])
        document.action_generate_xml()
        self.assertEqual(document.state, "generated")

    def test_cancellation_note_needs_no_lines_or_buyer(self):
        """The minimal profile carries neither a buyer nor a line item."""
        document = self._document(
            document_type="cancellation_note", buyer_vat=False, lines=False
        )
        self.assertEqual(document._od19_issue_blockers(), [])

    # ------------------------------------------------------------------
    # Sign gate
    # ------------------------------------------------------------------
    def test_sign_blocks_without_customer_tax_id(self):
        document = self._document(buyer_vat=False)
        with self.assertRaises(UserError) as ctx:
            document.action_sign()
        message = str(ctx.exception)
        self.assertIn("Cannot sign the e-Tax document", message)
        self.assertIn("Customer Tax ID is missing", message)
        self.assertEqual(document.state, "draft")

    def test_sign_requires_posted_move_is_actionable(self):
        document = self._document(post=False)
        with self.assertRaises(UserError) as ctx:
            document.action_sign()
        message = str(ctx.exception)
        self.assertIn("Cannot sign the e-Tax document", message)
        self.assertIn("is not posted", message)
        self.assertIn("Post the journal entry first", message)

    def test_generate_blocks_when_signed(self):
        document = self._document()
        document.action_sign()
        with self.assertRaises(UserError) as ctx:
            document.action_generate_xml()
        message = str(ctx.exception)
        self.assertIn("signed e-Tax document cannot be regenerated", message)

    # ------------------------------------------------------------------
    # RD submission state gate
    # ------------------------------------------------------------------
    def test_submit_state_guard_is_actionable(self):
        document = self._document()
        with self.assertRaises(UserError) as ctx:
            document.action_submit_to_rd()
        message = str(ctx.exception)
        self.assertIn("Cannot submit the e-Tax document to the RD", message)
        self.assertIn("Draft", message)
        self.assertIn("Sign the document first", message)

    # ------------------------------------------------------------------
    # Constraints -- actionable messages (L4)
    # ------------------------------------------------------------------
    def test_check_move_rejects_non_customer_move(self):
        bill = self.env["account.move"].create({
            "move_type": "in_invoice",
            "partner_id": self.partner_a.id,
        })
        with self.assertRaises(ValidationError) as ctx:
            self.env["od19.etax.document"].create({
                "move_id": bill.id,
                "document_type": "tax_invoice",
            })
        message = str(ctx.exception)
        self.assertIn("Cannot save this e-Tax document", message)
        self.assertIn("is not a customer invoice", message)
        self.assertIn("try again", message)

    # ------------------------------------------------------------------
    # Readiness flag
    # ------------------------------------------------------------------
    def test_issue_ready_flag_follows_the_gate(self):
        document = self._document(buyer_vat=False)
        self.assertFalse(document.od19_issue_ready)
        document.move_id.partner_id.vat = BUYER_VAT
        self.assertTrue(document.od19_issue_ready)
