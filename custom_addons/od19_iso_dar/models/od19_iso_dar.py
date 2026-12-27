# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# Lifecycle statuses (4-level approval + terminal states)
DRAFT = "draft"
REVIEW = "review"
APPROVAL = "approval"
FINAL_APPROVAL = "final_approval"
APPROVED = "approved"
REJECTED = "rejected"
CANCELLED = "cancelled"
CLOSED = "closed"

DAR_STATUS = [
    (DRAFT, "ร่าง"),
    (REVIEW, "รอตรวจทาน"),
    (APPROVAL, "รออนุมัติ"),
    (FINAL_APPROVAL, "รออนุมัติสุดท้าย"),
    (APPROVED, "อนุมัติแล้ว"),
    (REJECTED, "ถูกปฏิเสธ"),
    (CANCELLED, "ยกเลิก"),
    (CLOSED, "ปิด"),
]

REQUEST_TYPE = [
    ("new", "ออกเอกสารใหม่ (NDR)"),
    ("revise", "แก้ไข / เพิ่ม Revision (EDR)"),
    ("obsolete", "ยกเลิก / เลิกใช้ (CDR)"),
    ("copy_controlled", "ขอสำเนาควบคุม"),
    ("copy_uncontrolled", "ขอสำเนาไม่ควบคุม"),
    ("change_distribution", "เปลี่ยนทะเบียนแจกจ่าย (CDL)"),
    ("print", "ขอพิมพ์เอกสาร (PDR)"),
    ("broad_distribution", "แจกจ่ายวงกว้าง (BDR)"),
    ("new_with_print", "ออกเอกสารใหม่ + พิมพ์ (NDRP)"),
    ("revise_with_print", "แก้ไข + พิมพ์ (EDRP)"),
    ("other", "อื่น ๆ"),
]

# ประเภทที่ต้องอ้างอิงเอกสารเดิม
DOCUMENT_REQUIRED_TYPES = (
    "revise",
    "obsolete",
    "copy_controlled",
    "copy_uncontrolled",
    "change_distribution",
    "print",
    "broad_distribution",
    "revise_with_print",
)

# ประเภทที่ต้องระบุจำนวนสำเนาที่พิมพ์
PRINT_REQUIRED_TYPES = ("print", "new_with_print", "revise_with_print")

PRINT_SCOPE = [
    ("controlled", "สำเนาควบคุม (Controlled)"),
    ("uncontrolled", "สำเนาไม่ควบคุม (Uncontrolled)"),
]


class Od19IsoDar(models.Model):
    _name = "od19.iso.dar"
    _description = "ISO Document Action Request (DAR)"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _rec_name = "name"

    # ------------------------------------------------------------------
    # Identification
    # ------------------------------------------------------------------
    name = fields.Char(
        string="DAR Number",
        readonly=True,
        copy=False,
        default="/",
        tracking=True,
        help="Format DC{2-digit AD year}-{3-digit sequence} e.g. DC26-001",
    )
    request_type = fields.Selection(
        REQUEST_TYPE,
        string="Request Type",
        required=True,
        default="new",
        tracking=True,
    )
    document_id = fields.Many2one(
        "od19.iso.document", string="Source Reference", tracking=True
    )
    category_id = fields.Many2one(
        "od19.iso.document.category", string="Document Type", tracking=True
    )
    department_id = fields.Many2one("hr.department", string="Department", tracking=True)
    standard_ids = fields.Many2many("od19.iso.standard", string="ISO Standard")
    iso_clause = fields.Char(string="ISO Clause")
    reason = fields.Text(string="Reason & Justification")
    description = fields.Html(string="Request Details")

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    status = fields.Selection(
        DAR_STATUS,
        string="Status",
        default=DRAFT,
        required=True,
        tracking=True,
        copy=False,
    )
    requester_id = fields.Many2one(
        "res.users",
        string="Requester",
        default=lambda self: self.env.user,
        tracking=True,
    )
    reviewer_id = fields.Many2one("res.users", string="Reviewer", tracking=True)
    approver_id = fields.Many2one("res.users", string="Approver", tracking=True)
    final_approver_id = fields.Many2one(
        "res.users", string="Final Approver", tracking=True
    )
    effective_date = fields.Date(string="Effective Date", tracking=True)
    reject_reason = fields.Text(string="Rejection Reason")
    effect_applied = fields.Boolean(
        string="Result Auto-Generated",
        default=False,
        copy=False,
        readonly=True,
        help="Prevent duplicate post-approval effects (idempotent guard)",
    )

    # ------------------------------------------------------------------
    # Relations
    # ------------------------------------------------------------------
    change_line_ids = fields.One2many(
        "od19.iso.dar.change.line", "dar_id", string="Change Line"
    )
    copy_record_ids = fields.One2many(
        "od19.iso.dar.copy.record", "dar_id", string="Copy Register"
    )
    attachment_ids = fields.Many2many("ir.attachment", string="Attached Document")
    company_id = fields.Many2one(
        "res.company", string="Company", default=lambda self: self.env.company
    )

    # ------------------------------------------------------------------
    # Print / distribution (WP1)
    # ------------------------------------------------------------------
    print_request_id = fields.Many2one(
        "od19.iso.print.request",
        string="Print Request Created",
        readonly=True,
        copy=False,
        help="Print requests auto-created from this request (print/new_with_print/revise_with_print/broad_distribution)",
    )
    distribution_list_id = fields.Many2one(
        "od19.iso.distribution.list",
        string="Reference Distribution Register",
        help="Distribution register selected/referenced for a change or distribution request",
    )
    target_holder_ids = fields.Many2many(
        "res.users",
        string="Target Recipient",
        help="Destination Recipient for Wide Distribution (BDR)",
    )
    copies_count = fields.Integer(
        string="Number of Copies Requested",
        default=1,
        help="Number of copies to print (required when type in print/new_with_print/revise_with_print)",
    )
    print_scope = fields.Selection(
        PRINT_SCOPE,
        string="Print Scope",
        default="controlled",
        help="Scope of printed copies (controlled/uncontrolled)",
    )

    # ------------------------------------------------------------------
    # Create / numbering
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "/":
                vals["name"] = self._generate_dar_number()
        return super().create(vals_list)

    @api.model
    def _generate_dar_number(self):
        """สร้างเลขที่ DC{yy}-{NNN} จาก ir.sequence od19.iso.dar."""
        year2 = fields.Date.today().strftime("%y")
        sequence = self.env.ref("od19_iso_dar.seq_iso_dar", raise_if_not_found=False)
        number = sequence.next_by_id() if sequence else "001"
        try:
            number = "%03d" % int(number)
        except (TypeError, ValueError):
            number = str(number or "001").zfill(3)
        return "DC%s-%s" % (year2, number)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.constrains("request_type", "document_id", "copies_count")
    def _check_document_required(self):
        for dar in self:
            if dar.request_type in DOCUMENT_REQUIRED_TYPES and not dar.document_id:
                raise ValidationError(_(
                    "Cannot save this document action request because Source "
                    "Reference is required for Request Type "
                    "'%(type)s'. Go to Document Action Request \u203a Source "
                    "Reference, then select the referenced document and try "
                    "again.",
                    type=dict(REQUEST_TYPE)[dar.request_type],
                ))
            if dar.request_type in PRINT_REQUIRED_TYPES and (dar.copies_count or 0) <= 0:
                raise ValidationError(_(
                    "Cannot save this document action request because Number "
                    "of Copies Requested must be greater than 0 for Request "
                    "Type '%(type)s'. Go to Document Action Request \u203a "
                    "Number of Copies Requested, then enter 1 or more and try "
                    "again.",
                    type=dict(REQUEST_TYPE)[dar.request_type],
                ))

    # ------------------------------------------------------------------
    # Approval helper (mirrors od19.iso.document._check_approval_role)
    # ------------------------------------------------------------------
    def _check_approval_role(self, expected_user_field):
        self.ensure_one()
        field = self._fields[expected_user_field]
        field_label = (
            field.string if isinstance(field.string, str) else expected_user_field
        )
        expected_user = self[expected_user_field]
        if not expected_user:
            raise UserError(_(
                "Cannot process this request because %(field)s is not set. Go "
                "to Document Action Request \u203a %(field)s, then select a "
                "user and try again.",
                field=field_label,
            ))
        if self.env.user != expected_user and not self.env.user.has_group(
            "base.group_system"
        ):
            raise UserError(_(
                "Cannot process this request because it is assigned to "
                "%(name)s. Go to Document Action Request \u203a %(field)s, "
                "then ask %(name)s to perform this step or reassign "
                "%(field)s and try again.",
                name=expected_user.name,
                field=field_label,
            ))

    # ------------------------------------------------------------------
    # 4-level approval workflow
    # ------------------------------------------------------------------
    def action_submit_for_review(self):
        for dar in self:
            if dar.status != DRAFT:
                raise UserError(_(
                    "Cannot submit this request for review because it is not "
                    "in 'Draft' status. Go to Document Action Request \u203a "
                    "Status, then reset it to Draft and try again."
                ))
            if not dar.reviewer_id:
                raise UserError(_(
                    "Cannot submit this request for review because Reviewer "
                    "is not set. Go to Document Action Request \u203a "
                    "Reviewer, then select a reviewer and try again."
                ))
            dar.status = REVIEW
            dar.message_post(body=_("Request submitted for review by %s") % self.env.user.name)

    def action_review_approve(self):
        for dar in self:
            if dar.status != REVIEW:
                raise UserError(_(
                    "Cannot approve the review because this request is not in "
                    "'Waiting Review' status. Go to Document Action Request "
                    "\u203a Status, then submit it for review first and try "
                    "again."
                ))
            dar._check_approval_role("reviewer_id")
            if not dar.approver_id:
                raise UserError(_(
                    "Cannot approve the review because Approver is not set. "
                    "Go to Document Action Request \u203a Approver, then "
                    "select an approver and try again."
                ))
            dar.status = APPROVAL
            dar.message_post(body=_("Review approved by %s") % self.env.user.name)

    def action_review_reject(self):
        for dar in self:
            if dar.status != REVIEW:
                raise UserError(_(
                    "Cannot reject the review because this request is not in "
                    "'Waiting Review' status. Go to Document Action Request "
                    "\u203a Status, then submit it for review first and try "
                    "again."
                ))
            dar._check_approval_role("reviewer_id")
            dar.status = DRAFT
            dar.message_post(body=_("Review rejected by %s, returned to draft") % self.env.user.name)

    def action_approve(self):
        for dar in self:
            if dar.status != APPROVAL:
                raise UserError(_(
                    "Cannot approve this request because it is not in "
                    "'Waiting Approval' status. Go to Document Action Request "
                    "\u203a Status, then make sure the review is approved first "
                    "and try again."
                ))
            dar._check_approval_role("approver_id")
            if not dar.final_approver_id:
                raise UserError(_(
                    "Cannot approve this request because Final Approver is not "
                    "set. Go to Document Action Request \u203a Final Approver, "
                    "then select a final approver and try again."
                ))
            dar.status = FINAL_APPROVAL
            dar.message_post(body=_("Approved by %s") % self.env.user.name)

    def action_approve_reject(self):
        for dar in self:
            if dar.status != APPROVAL:
                raise UserError(_(
                    "Cannot reject this request because it is not in "
                    "'Waiting Approval' status. Go to Document Action Request "
                    "\u203a Status, then make sure the review is approved first "
                    "and try again."
                ))
            dar._check_approval_role("approver_id")
            dar.status = DRAFT
            dar.message_post(body=_("Rejected by %s, returned to draft") % self.env.user.name)

    def action_final_approve(self):
        for dar in self:
            if dar.status != FINAL_APPROVAL:
                raise UserError(_(
                    "Cannot give final approval because this request is not in "
                    "'Waiting Final Approval' status. Go to Document Action "
                    "Request \u203a Status, then approve it first and try "
                    "again."
                ))
            dar._check_approval_role("final_approver_id")
            dar.status = APPROVED
            if not dar.effective_date:
                dar.effective_date = fields.Date.today()
            dar._apply_approval_effect()
            dar.message_post(body=_("Officially approved by %s") % self.env.user.name)

    def action_final_reject(self):
        for dar in self:
            if dar.status != FINAL_APPROVAL:
                raise UserError(_(
                    "Cannot reject this request because it is not in 'Waiting "
                    "Final Approval' status. Go to Document Action Request "
                    "\u203a Status, then approve it first and try again."
                ))
            dar._check_approval_role("final_approver_id")
            dar.status = DRAFT
            dar.message_post(body=_("Final rejection by %s, returned to draft") % self.env.user.name)

    def action_cancel(self):
        for dar in self:
            if dar.status in (APPROVED, CANCELLED, CLOSED):
                raise UserError(_(
                    "Cannot cancel this request because its Status is already "
                    "Approved, Cancelled or Closed. Go to Document Action "
                    "Request \u203a Status, then only cancel requests that are "
                    "still in progress and try again."
                ))
            dar.status = CANCELLED
            dar.message_post(body=_("Request cancelled by %s") % self.env.user.name)

    def action_close(self):
        for dar in self:
            if dar.status != APPROVED:
                raise UserError(_(
                    "Cannot close this request because it is not approved. Go "
                    "to Document Action Request \u203a Status, then complete "
                    "the approval first and try again."
                ))
            dar.status = CLOSED
            dar.message_post(body=_("Request closed by %s") % self.env.user.name)

    def action_reset_to_draft(self):
        for dar in self:
            if dar.status in (APPROVED, CLOSED):
                raise UserError(_(
                    "Cannot reset this request to draft because its Status is "
                    "already Approved or Closed. Go to Document Action Request "
                    "\u203a Status, then only reset requests that are still in "
                    "progress and try again."
                ))
            if self.env.user != dar.requester_id and not self.env.user.has_group(
                "base.group_system"
            ):
                raise UserError(_(
                    "Cannot reset this request to draft because it was created "
                    "by %(name)s. Go to Document Action Request \u203a "
                    "Requester, then ask %(name)s to reset it or sign in as "
                    "the requester and try again.",
                    name=dar.requester_id.name,
                ))
            dar.status = DRAFT
            dar.message_post(body=_("Reset to draft by %s") % self.env.user.name)

    # ------------------------------------------------------------------
    # Post-approval effect (Task T10)
    # ------------------------------------------------------------------
    def _apply_approval_effect(self):
        """ทำผลอัตโนมัติหลังอนุมัติ ตาม request_type (idempotent).

        ทำงานครั้งเดียวต่อใบ — ป้องกันผลซ้ำด้วย ``effect_applied``
        ทำงานด้วยสิทธิ์ระบบ (sudo) เพราะเป็นผลอัตโนมัติหลังอนุมัติ
        ผู้อนุมัติไม่จำเป็นต้องมีสิทธิ์จัดการทะเบียนพิมพ์/แจกจ่ายเอง
        """
        for dar in self.sudo():
            if dar.effect_applied:
                continue
            rtype = dar.request_type
            if rtype == "revise" and dar.document_id:
                dar.document_id.action_new_revision_keep_approved()
            elif rtype == "revise_with_print" and dar.document_id:
                dar.document_id.action_new_revision_keep_approved()
                dar._create_print_request()
            elif rtype == "obsolete" and dar.document_id:
                if dar.document_id.status == "approved":
                    dar.document_id.action_mark_obsolete()
                dar._recall_pending_copies()
            elif rtype in ("copy_controlled", "copy_uncontrolled"):
                copy_type = (
                    "controlled"
                    if rtype == "copy_controlled"
                    else "uncontrolled"
                )
                self.env["od19.iso.dar.copy.record"].create({
                    "dar_id": dar.id,
                    "copy_type": copy_type,
                    "issued_date": fields.Date.today(),
                })
            elif rtype == "change_distribution" and dar.document_id:
                dar._create_distribution_revision()
            elif rtype == "print" and dar.document_id:
                dar._create_print_request()
            elif rtype == "broad_distribution" and dar.document_id:
                dar._create_broad_distribution()
            # 'new' / 'new_with_print' -> ใช้ wizard สร้างเอกสาร (new_with_print จะสร้างใบพิมพ์ต่อ)
            # 'other' -> ไม่มีผลอัตโนมัติ
            dar.effect_applied = True

    # ------------------------------------------------------------------
    # Print / distribution helpers (WP1 §3.4)
    # ------------------------------------------------------------------
    def _create_print_request(self, copy_type=None):
        """สร้างใบขอพิมพ์ (od19.iso.print.request) จาก DAR และส่งขออนุมัติทันที."""
        self.ensure_one()
        if self.print_request_id:
            return self.print_request_id
        request = self.env["od19.iso.print.request"].create({
            "document_id": self.document_id.id,
            "revision": self.document_id.revision,
            "request_type": "new_print",
            "copies_count": self.copies_count or 1,
            "copy_type": copy_type or self.print_scope or "controlled",
            "distribution_list_id": self.distribution_list_id.id or False,
            "requester_id": self.requester_id.id or self.env.user.id,
            "note": _("Automatically created from DAR %s") % self.name,
        })
        request.action_submit()
        self.print_request_id = request.id
        self.message_post(
            body=_("Print request %s (%s copies) created from this request")
            % (request.name, request.copies_count)
        )
        return request

    def _recall_pending_copies(self):
        """ยกเลิก/เรียกคืนสำเนาที่ค้างทั้งหมดของเอกสาร (เมื่อเอกสารถูกเลิกใช้)."""
        for dar in self:
            if not dar.document_id:
                continue
            copies = self.env["od19.iso.print.copy"].search([
                ("document_id", "=", dar.document_id.id),
                ("state", "in", ("reserved", "issued")),
            ])
            (copies.filtered(lambda c: c.state == "issued")).write(
                {"state": "returned", "return_date": fields.Date.today()}
            )
            (copies.filtered(lambda c: c.state == "reserved")).write(
                {"state": "destroyed"}
            )

    def _create_distribution_revision(self):
        """สร้างทะเบียนแจกจ่ายเวอร์ชันใหม่ (snapshot revision) และ supersede ของเดิม."""
        for dar in self:
            document = dar.document_id
            source = dar.distribution_list_id or self.env[
                "od19.iso.distribution.list"
            ].search([
                ("document_id", "=", document.id),
                ("state", "=", "active"),
            ], limit=1)
            line_vals = [
                (0, 0, {
                    "recipient_id": line.recipient_id.id,
                    "holder_name": line.holder_name,
                    "department_id": line.department_id.id,
                    "copies_required": line.copies_required,
                    "copy_type": line.copy_type,
                    "note": line.note,
                })
                for line in source.line_ids
            ]
            new_list = self.env["od19.iso.distribution.list"].create({
                "document_id": document.id,
                "revision": document.revision,
                "line_ids": line_vals,
                "note": _("Created from DAR %s (change distribution list)") % dar.name,
            })
            if new_list.line_ids:
                new_list.action_activate()
            dar.message_post(
                body=_("Distribution list %s (Rev.%s) created from change request")
                % (new_list.name, new_list.revision or "-")
            )

    def _create_broad_distribution(self):
        """แจกจ่ายวงกว้าง: สร้าง distribution.line ให้ target_holder_ids + ใบพิมพ์ uncontrolled."""
        for dar in self:
            document = dar.document_id
            line_vals = [
                (0, 0, {
                    "recipient_id": user.id,
                    "copies_required": 1,
                    "copy_type": "uncontrolled",
                })
                for user in dar.target_holder_ids
            ]
            new_list = self.env["od19.iso.distribution.list"].create({
                "document_id": document.id,
                "revision": document.revision,
                "line_ids": line_vals,
                "note": _("Broad distribution from DAR %s") % dar.name,
            })
            if new_list.line_ids:
                new_list.action_activate()
            if (dar.copies_count or 0) > 0:
                dar._create_print_request(copy_type="uncontrolled")

    def action_view_print_request(self):
        """เปิดใบขอพิมพ์ที่สร้างจากคำขอนี้."""
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "od19_iso_print_control.action_od19_iso_print_request"
        )
        action["res_id"] = self.print_request_id.id
        action["view_mode"] = "form"
        action["views"] = [(False, "form")]
        return action

    # ------------------------------------------------------------------
    # SLA reminder (Task T12)
    # ------------------------------------------------------------------
    SLA_DAYS = 5
    PENDING_STATES = (REVIEW, APPROVAL, FINAL_APPROVAL)

    @api.model
    def _cron_dar_sla_reminder(self):
        """แจ้งเตือนใบที่ค้างเกิน SLA (5 วัน) ในแต่ละขั้นที่รออนุมัติ."""
        deadline = fields.Datetime.subtract(
            fields.Datetime.now(), days=self.SLA_DAYS
        )
        pending = self.search([
            ("status", "in", self.PENDING_STATES),
            ("create_date", "<", deadline),
        ])
        for dar in pending:
            if dar.activity_ids:
                continue
            approver = (
                dar.reviewer_id
                or dar.approver_id
                or dar.final_approver_id
                or dar.requester_id
            )
            dar.activity_schedule(
                "mail.mail_activity_data_todo",
                user_id=(approver or self.env.user).id,
                summary=_("DAR pending for more than %s days") % self.SLA_DAYS,
                note=_("Request %s pending approval beyond SLA") % dar.name,
            )
        return True
