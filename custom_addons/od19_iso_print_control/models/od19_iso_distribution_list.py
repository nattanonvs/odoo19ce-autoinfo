# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

DRAFT = "draft"
ACTIVE = "active"
SUPERSEDED = "superseded"

LIST_STATE = [
    (DRAFT, "ฉบับร่าง"),
    (ACTIVE, "ประกาศใช้"),
    (SUPERSEDED, "ถูกแทนที่ (มี revision ใหม่)"),
]

COPY_TYPE = [
    ("controlled", "สำเนาควบคุม (Controlled)"),
    ("uncontrolled", "สำเนาไม่ควบคุม (Uncontrolled)"),
]


class Od19IsoDistributionList(models.Model):
    """ทะเบียนแจกจ่าย (Distribution List) — revision-driven."""

    _name = "od19.iso.distribution.list"
    _description = "ISO Distribution List"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "document_id, revision desc, id desc"
    _rec_name = "name"
    _check_company_auto = True

    name = fields.Char(
        string="Register Number",
        default="/",
        copy=False,
        readonly=True,
        help="Format DL{yy}-{NNN} e.g. DL26-001",
    )
    document_id = fields.Many2one(
        "od19.iso.document",
        string="Document",
        required=True,
        ondelete="cascade",
    )
    revision = fields.Char(
        string="Revision (snapshot)",
        help="revision of the document at activation",
    )
    effective_date = fields.Date(
        string="Effective Date", default=fields.Date.today
    )
    state = fields.Selection(
        LIST_STATE, string="Status", default=DRAFT, required=True, tracking=True
    )
    line_ids = fields.One2many(
        "od19.iso.distribution.line", "distribution_list_id", string="Recipient"
    )
    line_count = fields.Integer(
        string="Number of Recipients", compute="_compute_line_count"
    )
    note = fields.Text(string="Note")
    company_id = fields.Many2one(
        "res.company", string="Company", default=lambda self: self.env.company
    )

    @api.depends("line_ids")
    def _compute_line_count(self):
        for rec in self:
            rec.line_count = len(rec.line_ids)

    # ------------------------------------------------------------------
    # Numbering
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "/":
                vals["name"] = self._generate_name()
            if vals.get("document_id") and not vals.get("revision"):
                document = self.env["od19.iso.document"].browse(
                    vals["document_id"]
                )
                vals["revision"] = document.revision
        return super().create(vals_list)

    @api.model
    def _generate_name(self):
        """สร้างเลขที่ DL{yy}-{NNN} จาก ir.sequence od19.iso.distribution.list."""
        year2 = fields.Date.today().strftime("%y")
        sequence = self.env.ref(
            "od19_iso_print_control.seq_iso_distribution_list",
            raise_if_not_found=False,
        )
        number = sequence.next_by_id() if sequence else "001"
        try:
            number = "%03d" % int(number)
        except (TypeError, ValueError):
            number = str(number)
        return "DL%s-%s" % (year2, number)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def action_activate(self):
        for rec in self:
            if rec.state == ACTIVE:
                continue
            if not rec.line_ids:
                raise UserError(_(
                    "Cannot activate this distribution list because it has no "
                    "recipient. Go to Distribution Register \u203a Recipient, "
                    "then add at least one recipient and try again."
                ))
            # ทะเบียน active อื่นของเอกสารเดียวกัน → superseded
            siblings = self.search([
                ("document_id", "=", rec.document_id.id),
                ("state", "=", ACTIVE),
                ("id", "!=", rec.id),
            ])
            siblings.write({"state": SUPERSEDED})
            rec.state = ACTIVE
            rec.message_post(
                body=_("Distribution list %s activated (Rev.%s)")
                % (rec.name, rec.revision or "-")
            )

    def action_supersede(self):
        for rec in self:
            rec.state = SUPERSEDED
            rec.message_post(body=_("Distribution list %s set to superseded") % rec.name)

    def action_reset_draft(self):
        for rec in self:
            if rec.state == SUPERSEDED:
                raise UserError(_(
                    "Cannot reset this distribution list to draft because it "
                    "is superseded. Go to Distribution Register \u203a Status, "
                    "then create a new revision instead and try again."
                ))
            rec.state = DRAFT


class Od19IsoDistributionLine(models.Model):
    """บรรทัดผู้รับในทะเบียนแจกจ่าย."""

    _name = "od19.iso.distribution.line"
    _description = "ISO Distribution Line"
    _order = "distribution_list_id, id"

    distribution_list_id = fields.Many2one(
        "od19.iso.distribution.list",
        string="Distribution Register",
        required=True,
        ondelete="cascade",
    )
    document_id = fields.Many2one(
        "od19.iso.document",
        string="Document",
        related="distribution_list_id.document_id",
        store=True,
        readonly=True,
    )
    recipient_id = fields.Many2one("res.users", string="Recipient (Internal)")
    holder_name = fields.Char(string="Recipient Name (External)")
    department_id = fields.Many2one("hr.department", string="Receiving Department")
    copies_required = fields.Integer(string="Number of Copies to Receive", default=1)
    copy_type = fields.Selection(
        COPY_TYPE, string="Copy Type", default="controlled", required=True
    )
    acknowledged = fields.Boolean(string="Acknowledged/Signed")
    note = fields.Char(string="Note")

    @api.onchange("recipient_id")
    def _onchange_recipient_id(self):
        for rec in self:
            if rec.recipient_id:
                employee = rec.recipient_id.employee_id
                if employee and employee.department_id:
                    rec.department_id = employee.department_id
