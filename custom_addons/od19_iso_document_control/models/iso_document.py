# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError


# Document lifecycle statuses.
# 4-level approval: draft -> review -> approval -> final_approval -> approved
DRAFT = "draft"
REVIEW = "review"
APPROVAL = "approval"
FINAL_APPROVAL = "final_approval"
APPROVED = "approved"
REJECTED = "rejected"
OBSOLETE = "obsolete"

DOCUMENT_STATUS = [
    (DRAFT, "ร่าง"),
    (REVIEW, "รอตรวจทาน"),
    (APPROVAL, "รออนุมัติ"),
    (FINAL_APPROVAL, "รออนุมัติสุดท้าย"),
    (APPROVED, "อนุมัติแล้ว"),
    (REJECTED, "ถูกปฏิเสธ"),
    (OBSOLETE, "เลิกใช้"),
]

DATE_TYPE = [
    ("AD", "คริสต์ศักราช"),
    ("BE", "พุทธศักราช"),
]

DATE_FORMAT = [
    ("dd/MM/yyyy", "dd/MM/yyyy"),
    ("dd/MMM/yyyy", "dd/MMM/yyyy"),
    ("dd-MM-yyyy", "dd-MM-yyyy"),
    ("dd-MMM-yyyy", "dd-MMM-yyyy"),
    ("yyyy/MM/dd", "yyyy/MM/dd"),
]


class IsoDocument(models.Model):
    _name = "od19.iso.document"
    _description = "ISO Controlled Document"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "code"
    _rec_name = "code"

    # ------------------------------------------------------------------
    # Identification
    # ------------------------------------------------------------------
    code = fields.Char(
        string="Document Code",
        required=False,
        readonly=True,
        copy=False,
        tracking=True,
        help="Format e.g. FM-PU-12, PM-QA-01, WI-PU-03 (auto-generated when the document is saved)",
    )
    document_title = fields.Char(
        string="Document Name", required=True, tracking=True
    )
    category_id = fields.Many2one(
        "od19.iso.document.category",
        string="Document Type",
        required=True,
        tracking=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        tracking=True,
        help="Department responsible for this document; used to determine the department code in the document code",
    )
    department_code = fields.Char(
        string="Department Code",
        related="department_id.code",
        store=True,
        readonly=True,
        help="Department code in the document code, e.g. PU, SA, QA, IA (referenced from the department code)",
    )
    standard_ids = fields.Many2many(
        "od19.iso.standard",
        string="ISO Standard",
        tracking=True,
        help="Select the standard this document conforms to (ISO 9001, ISO 14001)",
    )
    iso_clause = fields.Char(
        string="ISO Clause",
        help="Clause/sub-clause of the applicable ISO standard, e.g. 7.5, 8.6",
    )

    # ------------------------------------------------------------------
    # Revision control
    # ------------------------------------------------------------------
    revision = fields.Char(
        string="Revision",
        default="00",
        required=True,
        tracking=True,
        help="Revision Number e.g. 00, 01, 02",
    )
    effective_date = fields.Date(string="Effective Date", tracking=True)
    review_date = fields.Date(
        string="Next Review Date", tracking=True
    )
    status = fields.Selection(
        DOCUMENT_STATUS,
        string="Status",
        default=DRAFT,
        required=True,
        tracking=True,
        copy=False,
    )

    # ------------------------------------------------------------------
    # Roles / 4-level approval
    # ------------------------------------------------------------------
    owner_id = fields.Many2one(
        "res.users", string="Responsible", tracking=True
    )
    drafter_id = fields.Many2one(
        "res.users",
        string="Prepared by",
        default=lambda self: self.env.user,
        tracking=True,
    )
    reviewer_id = fields.Many2one(
        "res.users", string="Reviewer", tracking=True
    )
    approver_id = fields.Many2one(
        "res.users", string="Approver", tracking=True
    )
    final_approver_id = fields.Many2one(
        "res.users", string="Final Approver", tracking=True
    )

    # ------------------------------------------------------------------
    # Formatting / display options (carried over from dtr.report.base)
    # ------------------------------------------------------------------
    date_type = fields.Selection(
        DATE_TYPE, string="Date System", default="AD", tracking=True
    )
    date_format = fields.Selection(
        DATE_FORMAT, string="Date Format", default="dd/MM/yyyy", tracking=True
    )
    allow_e_name = fields.Boolean(
        string="Allow Electronic Name", default=True, tracking=True
    )
    allow_e_signature = fields.Boolean(
        string="Allow Electronic Signature", default=True, tracking=True
    )

    # ------------------------------------------------------------------
    # Attachments & revision history
    # ------------------------------------------------------------------
    document_attachment_ids = fields.Many2many(
        "ir.attachment",
        string="Document File",
        help="Controlled Document File",
    )
    revision_history_ids = fields.One2many(
        "od19.iso.document.revision",
        "document_id",
        string="Revision History",
    )
    active = fields.Boolean(string="Active", default=True)

    # ------------------------------------------------------------------
    # Auto document generation (WP3)
    # ------------------------------------------------------------------
    print_cover_page = fields.Boolean(
        string="Print Document Cover Page",
        default=True,
        help="Show cover page when printing a controlled document",
    )

    # ------------------------------------------------------------------
    # Computed helpers
    # ------------------------------------------------------------------
    display_name = fields.Char(
        compute="_compute_display_name", store=True, string="Display Name"
    )
    filename_pattern = fields.Char(
        compute="_compute_filename_pattern",
        string="File Name Format",
        help="File name to use when downloading the document",
    )

    @api.depends("code", "document_title", "revision")
    def _compute_display_name(self):
        for doc in self:
            if doc.code:
                doc.display_name = f"{doc.code} - {doc.document_title}"
            else:
                doc.display_name = doc.document_title or ""

    @api.depends("code", "document_title", "revision")
    def _compute_filename_pattern(self):
        """Return the filename used when downloading the controlled document.

        Format: {CODE}_{TITLE}_Rev.{REVISION}
        Example: FM-PU-12_ใบปะหน้าสินค้ารอส่ง_Rev.00.pdf
        """
        for doc in self:
            safe_title = (doc.document_title or "").strip()
            # Replace characters that are problematic in filenames.
            for ch in ['/', '\\', ':', '*', '?', '"', "<", ">", "|"]:
                safe_title = safe_title.replace(ch, "_")
            doc.filename_pattern = (
                f"{doc.code}_{safe_title}_Rev.{doc.revision or '00'}"
                if doc.code
                else f"{safe_title}_Rev.{doc.revision or '00'}"
            )

    def _get_download_filename(self, extension="pdf"):
        """Return the full filename for download including extension."""
        self.ensure_one()
        ext = extension.lstrip(".")
        return f"{self.filename_pattern}.{ext}"

    # ------------------------------------------------------------------
    # Auto document generation helpers (WP3)
    # ------------------------------------------------------------------
    def _get_revision_history(self):
        """Return the revision history records (newest first).

        The recordset order follows ``od19.iso.document.revision``
        (effective date desc, then id desc).
        """
        self.ensure_one()
        return self.revision_history_ids.sorted(
            key=lambda rev: (rev.effective_date or date.min, rev.id),
            reverse=True,
        )

    def _get_distribution_lines(self):
        """Return the recipient lines of the active distribution list.

        The distribution list lives in ``od19_iso_print_control`` which
        depends on this module, so the model is resolved dynamically to
        keep this module usable when print control is not installed.
        Prefers the list declared for the document's current revision.
        """
        self.ensure_one()
        DistributionList = self.env.get("od19.iso.distribution.list")
        if DistributionList is None:
            return []
        active_domain = [
            ("document_id", "=", self.id),
            ("state", "=", "active"),
        ]
        distribution = DistributionList.search(
            active_domain + [("revision", "=", self.revision or "")],
            order="effective_date desc, id desc",
            limit=1,
        )
        if not distribution:
            distribution = DistributionList.search(
                active_domain, order="effective_date desc, id desc", limit=1
            )
        return distribution.line_ids

    def _get_print_copies(self):
        """Return the controlled print copies of this document.

        Returns an empty list when ``od19_iso_print_control`` is not installed.
        """
        self.ensure_one()
        PrintCopy = self.env.get("od19.iso.print.copy")
        if PrintCopy is None:
            return []
        return PrintCopy.search(
            [("document_id", "=", self.id)], order="copy_number"
        )

    def _get_content_pdf_streams(self):
        """Return the raw bytes of PDF attachments appended to the report."""
        self.ensure_one()
        streams = []
        for attachment in self.document_attachment_ids:
            if (attachment.mimetype or "") != "application/pdf":
                continue
            data = attachment.raw
            if data:
                streams.append(data)
        return streams

    def action_print_controlled_document(self):
        """Print the controlled document (cover/history/distribution/stamp)."""
        self.ensure_one()
        report = self.env.ref(
            "od19_iso_document_control.action_report_iso_controlled_document"
        )
        return report.report_action(self)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.constrains("code")
    def _check_code_unique(self):
        for doc in self:
            if not doc.code:
                continue
            duplicates = self.search(
                [("code", "=", doc.code), ("id", "!=", doc.id)]
            )
            if duplicates:
                raise ValidationError(
                    _(
                        "Cannot save this document because Document Code "
                        "'%(code)s' is already used by another document. Go to "
                        "Controlled Document \u203a Document Code, then enter a "
                        "unique code and try again.",
                        code=doc.code,
                    )
                )

    @api.constrains("revision")
    def _check_revision_format(self):
        for doc in self:
            if doc.revision and not doc.revision.isdigit():
                raise ValidationError(
                    _(
                        "Cannot save this document because Revision "
                        "'%(revision)s' is not numeric. Go to Controlled "
                        "Document \u203a Revision, then use digits only "
                        "(e.g. 00, 01, 02) and try again.",
                        revision=doc.revision,
                    )
                )

    # ------------------------------------------------------------------
    # Server-side workflow gates
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Required data per approval step with Where / How-to-fix.

        Server-side gate spec for the 4-level document approval workflow
        (OD19 Validation & Feedback Standard §8, Tier-2). Each entry answers
        *What is wrong?* (the missing role), *Where?* (the form section) and
        *What should the user do?* (the fix) so a blocked step is actionable
        instead of a generic error.
        """
        return {
            "review": (
                ["reviewer_id"],
                {"reviewer_id": _("Approval")},
                {"reviewer_id": _("assign the reviewer who will check the document")},
            ),
            "approval": (
                ["approver_id"],
                {"approver_id": _("Approval")},
                {"approver_id": _("assign the approver for the next step")},
            ),
            "final_approval": (
                ["final_approver_id"],
                {"final_approver_id": _("Approval")},
                {
                    "final_approver_id": _(
                        "assign the final approver who will sign off"
                    )
                },
            ),
        }

    def _od19_gate(self, stage, action_label):
        """Block the stage change while any required field is missing."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map,
        )

    # ------------------------------------------------------------------
    # 4-level approval workflow
    # ------------------------------------------------------------------
    def _check_approval_role(self, expected_user_field):
        """Ensure the current user is the expected approver for this step."""
        self.ensure_one()
        field = self._fields[expected_user_field]
        field_label = (
            field.string if isinstance(field.string, str) else expected_user_field
        )
        expected_user = self[expected_user_field]
        if not expected_user:
            raise UserError(
                _(
                    "Cannot process this document because %(field)s is not "
                    "set. Go to Approval \u203a %(field)s, then select a user "
                    "and try again.",
                    field=field_label,
                )
            )
        if self.env.user != expected_user and not self.env.user.has_group(
            "base.group_system"
        ):
            raise UserError(
                _(
                    "Cannot process this document because it is assigned to "
                    "%(name)s. Go to Approval \u203a %(field)s, then ask "
                    "%(name)s to perform this step or assign it to yourself "
                    "and try again.",
                    name=expected_user.name,
                    field=field_label,
                )
            )

    def action_submit_for_review(self):
        """Drafter submits the document for review (step 1 -> 2)."""
        for doc in self:
            if doc.status != DRAFT:
                raise UserError(
                    _(
                        "Cannot submit this document for review because it is "
                        "not in 'Draft' status. Go to Controlled Document "
                        "\u203a Status, then reset it to Draft and try again."
                    )
                )
            doc._od19_gate("review", _("submit this document for review"))
            doc.status = REVIEW
            doc.message_post(
                body=_("Document submitted for review by %s") % self.env.user.name
            )

    def action_review_approve(self):
        """Reviewer approves and sends to approver (step 2 -> 3)."""
        for doc in self:
            if doc.status != REVIEW:
                raise UserError(
                    _(
                        "Cannot approve this review because the document is "
                        "not in 'Waiting for Review' status. Go to Controlled "
                        "Document \u203a Status, then submit it for review and "
                        "try again."
                    )
                )
            doc._check_approval_role("reviewer_id")
            doc._od19_gate("approval", _("send this document to approval"))
            doc.status = APPROVAL
            doc.message_post(
                body=_("Reviewed and approved by %s") % self.env.user.name
            )

    def action_review_reject(self):
        """Reviewer rejects the document back to draft."""
        for doc in self:
            if doc.status != REVIEW:
                raise UserError(
                    _(
                        "Cannot reject this review because the document is not "
                        "in 'Waiting for Review' status. Go to Controlled "
                        "Document \u203a Status, then submit it for review and "
                        "try again."
                    )
                )
            doc._check_approval_role("reviewer_id")
            doc.status = DRAFT
            doc.message_post(
                body=_("Review rejected by %s; returned to draft")
                % self.env.user.name
            )

    def action_approve(self):
        """Approver approves and sends to final approval (step 3 -> 4)."""
        for doc in self:
            if doc.status != APPROVAL:
                raise UserError(
                    _(
                        "Cannot approve this document because it is not in "
                        "'Waiting for Approval' status. Go to Controlled "
                        "Document \u203a Status, then finish the review step "
                        "and try again."
                    )
                )
            doc._check_approval_role("approver_id")
            doc._od19_gate("final_approval", _("send this document to final approval"))
            doc.status = FINAL_APPROVAL
            doc.message_post(
                body=_("Approved by %s") % self.env.user.name
            )

    def action_approve_reject(self):
        """Approver rejects the document back to review."""
        for doc in self:
            if doc.status != APPROVAL:
                raise UserError(
                    _(
                        "Cannot reject this approval because the document is "
                        "not in 'Waiting for Approval' status. Go to "
                        "Controlled Document \u203a Status, then finish the "
                        "review step and try again."
                    )
                )
            doc._check_approval_role("approver_id")
            doc.status = REVIEW
            doc.message_post(
                body=_("Approval rejected by %s; returned to review")
                % self.env.user.name
            )

    def action_final_approve(self):
        """Final approver approves -> document is effective (step 4 -> approved)."""
        for doc in self:
            if doc.status != FINAL_APPROVAL:
                raise UserError(
                    _(
                        "Cannot give final approval because the document is not "
                        "in 'Waiting for Final Approval' status. Go to "
                        "Controlled Document \u203a Status, then finish the "
                        "approval step and try again."
                    )
                )
            doc._check_approval_role("final_approver_id")
            # Create a revision history record.
            self.env["od19.iso.document.revision"].create(
                {
                    "document_id": doc.id,
                    "revision": doc.revision,
                    "effective_date": doc.effective_date,
                    "approved_by": self.env.user.id,
                    "note": _("Officially approved"),
                }
            )
            doc.status = APPROVED
            if not doc.effective_date:
                doc.effective_date = fields.Date.today()
            doc.message_post(
                body=_("Officially approved by %s") % self.env.user.name
            )

    def action_final_reject(self):
        """Final approver rejects back to approval."""
        for doc in self:
            if doc.status != FINAL_APPROVAL:
                raise UserError(
                    _(
                        "Cannot reject the final approval because the document "
                        "is not in 'Waiting for Final Approval' status. Go to "
                        "Controlled Document \u203a Status, then finish the "
                        "approval step and try again."
                    )
                )
            doc._check_approval_role("final_approver_id")
            doc.status = APPROVAL
            doc.message_post(
                body=_("Final approval rejected by %s; returned to pending approval")
                % self.env.user.name
            )

    def action_new_revision(self):
        """Create a new revision from an approved document.

        Increments revision and resets status to draft for re-approval.
        """
        for doc in self:
            if doc.status not in (APPROVED, OBSOLETE):
                raise UserError(
                    _(
                        "Cannot create a new revision because the document is "
                        "not approved or obsolete. Go to Controlled Document "
                        "\u203a Status, then approve or retire the document and "
                        "try again."
                    )
                )
            # Archive current revision history.
            self.env["od19.iso.document.revision"].create(
                {
                    "document_id": doc.id,
                    "revision": doc.revision,
                    "effective_date": doc.effective_date,
                    "note": _("Superseded by new revision"),
                }
            )
            new_rev = f"{int(doc.revision) + 1:02d}"
            doc.revision = new_rev
            doc.status = DRAFT
            doc.message_post(
                body=_("New revision created: Rev.%s") % new_rev
            )

    def action_mark_obsolete(self):
        """Mark the document as obsolete (เลิกใช้)."""
        for doc in self:
            if doc.status != APPROVED:
                raise UserError(
                    _(
                        "Cannot mark this document obsolete because it is not "
                        "approved. Go to Controlled Document \u203a Status, "
                        "then complete the approval workflow and try again."
                    )
                )
            doc.status = OBSOLETE
            doc.active = False
            doc.message_post(
                body=_("Document marked obsolete by %s") % self.env.user.name
            )

    def action_reset_to_draft(self):
        """Allow the drafter/owner to pull back to draft from review/approval."""
        for doc in self:
            if doc.status in (APPROVED, OBSOLETE):
                raise UserError(
                    _(
                        "Cannot reset this document to draft because it is "
                        "already approved or obsolete. Go to Controlled "
                        "Document \u203a Status, then create a new revision "
                        "instead and try again."
                    )
                )
            if self.env.user not in (
                doc.drafter_id,
                doc.owner_id,
            ) and not self.env.user.has_group("base.group_system"):
                raise UserError(
                    _(
                        "Cannot reset this document to draft because only the "
                        "Prepared by or Responsible user can do it. Go to "
                        "Controlled Document \u203a Prepared by, then ask that "
                        "user to reset it or assign yourself and try again."
                    )
                )
            doc.status = DRAFT
            doc.message_post(
                body=_("Document reset to draft by %s") % self.env.user.name
            )

    # ------------------------------------------------------------------
    # Attachment handling: rename uploaded files to include document code
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("code"):
                vals["code"] = self._generate_document_code(vals)
        records = super().create(vals_list)
        records._rename_attachments()
        return records

    def _get_sequence_by_category(self, category):
        """Return the ir.sequence for the given document category prefix."""
        self.ensure_one()
        if not category:
            return False
        prefix = (category.prefix or "").strip().upper()
        seq_xml_id = "od19_iso_document_control.seq_iso_doc_%s" % prefix.lower()
        return self.env.ref(seq_xml_id, raise_if_not_found=False)

    def _generate_document_code(self, vals):
        """Generate the document code: {PREFIX}-{DEPT}-{NNN}.

        Returns an empty string when the category is not set or does not use
        a controlled number ("ใช้เลขคุม" ปิด) — e.g. บันทึก/คู่มือระบบ/นโยบาย.
        """
        category_id = vals.get("category_id")
        if not category_id:
            return "/"
        category = self.env["od19.iso.document.category"].browse(category_id)
        if not category:
            return "/"
        if not category.use_sequence:
            return ""
        prefix = (category.prefix or "").strip().upper()
        if not prefix:
            return "/"
        # Determine department code.
        dept_code = ""
        dept_id = vals.get("department_id")
        if dept_id:
            dept = self.env["hr.department"].browse(dept_id)
            dept_code = (dept.code or "").strip().upper()
        if not dept_code:
            dept_code = "XX"
        sequence = self.env.ref(
            "od19_iso_document_control.seq_iso_doc_%s" % prefix.lower(),
            raise_if_not_found=False,
        )
        number = sequence.next_by_id() if sequence else "001"
        # Normalize number to 3 digits.
        try:
            number = "%03d" % int(number)
        except (TypeError, ValueError):
            number = str(number or "001").zfill(3)
        return "%s-%s-%s" % (prefix, dept_code, number)

    def write(self, vals):
        if "category_id" in vals or "department_id" in vals:
            for doc in self:
                current_code = doc.code or ""
                # A code generated before the department was known carries the
                # "XX" placeholder: regenerate it once the department is set.
                needs_code = (
                    not current_code
                    or current_code == "/"
                    or "-XX-" in current_code
                )
                if needs_code:
                    new_vals = dict(vals)
                    new_vals["category_id"] = vals.get(
                        "category_id", doc.category_id.id
                    )
                    new_vals["department_id"] = vals.get(
                        "department_id", doc.department_id.id
                    )
                    doc.code = doc._generate_document_code(new_vals)
        result = super().write(vals)
        # When attachments are added, rename them to include the document code.
        if "document_attachment_ids" in vals:
            self._rename_attachments()
        return result

    def _rename_attachments(self):
        """Rename linked attachments to follow the document filename pattern."""
        for doc in self:
            for attachment in doc.document_attachment_ids:
                if not attachment.name:
                    continue
                # Preserve the original extension.
                parts = attachment.name.rsplit(".", 1)
                ext = parts[1] if len(parts) == 2 else ""
                new_name = doc._get_download_filename(ext) if ext else doc.filename_pattern
                if attachment.name != new_name:
                    attachment.sudo().write({"name": new_name})


class IsoDocumentRevision(models.Model):
    _name = "od19.iso.document.revision"
    _description = "ISO Document Revision History"
    _order = "effective_date desc, id desc"

    document_id = fields.Many2one(
        "od19.iso.document", string="Document", required=True, ondelete="cascade"
    )
    revision = fields.Char(string="Revision", required=True)
    effective_date = fields.Date(string="Effective Date")
    approved_by = fields.Many2one("res.users", string="Approver")
    note = fields.Char(string="Note")
