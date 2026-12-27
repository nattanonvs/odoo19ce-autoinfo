# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .od19_claim_form import CLAIM_TYPE_SELECTION


STATE_SELECTION = [
    ("draft", "ฉบับร่าง"),
    ("submitted", "ยื่นเรื่องแล้ว"),
    ("approved", "อนุมัติ"),
    ("closed", "ปิดเรื่อง"),
    ("cancelled", "ยกเลิก"),
]


class Od19ClaimRequest(models.Model):
    _name = "od19.claim.request"
    _description = "แฟ้มเรื่องเรียกร้อง/คำขอ"
    _inherit = ["mail.thread", "mail.activity.mixin", "od19.validation.mixin"]
    _order = "id desc"

    name = fields.Char("เลขที่เรื่อง", default="/", readonly=True, copy=False)
    claim_type = fields.Selection(
        CLAIM_TYPE_SELECTION, "ชนิดเรื่องเรียกร้อง", required=True,
        tracking=True, index=True,
    )
    subject = fields.Char("เรื่อง", required=True, tracking=True)
    partner_id = fields.Many2one("res.partner", "คู่ค้า/ผู้เกี่ยวข้อง")
    department_id = fields.Many2one("hr.department", "แผนก")
    user_id = fields.Many2one(
        "res.users", "ผู้รับผิดชอบ", default=lambda self: self.env.uid, tracking=True,
    )
    request_date = fields.Date(
        "วันที่ยื่นเรื่อง", default=fields.Date.context_today, required=True,
    )
    description = fields.Text("รายละเอียด")
    state = fields.Selection(
        STATE_SELECTION, "สถานะ", default="draft", tracking=True, index=True,
    )

    form_id = fields.Many2one("od19.claim.form", "แบบฟอร์มที่ใช้")
    category_id = fields.Many2one(
        "od19.document.category", "หมวดเอกสาร", ondelete="restrict",
    )
    retention_policy_id = fields.Many2one(
        "od19.document.retention.policy", "นโยบายอายุ",
    )
    legal_hold = fields.Boolean("ห้ามทำลาย")
    source_ref = fields.Char("เลขอ้างอิงเรื่องต้นทาง")

    attachment_ids = fields.Many2many(
        "ir.attachment",
        "od19_claim_request_attachment_rel",
        "claim_request_id",
        "attachment_id",
        "ไฟล์แนบ/หลักฐาน",
    )
    attachment_count = fields.Integer(
        "จำนวนไฟล์แนบ", compute="_compute_attachment_count",
    )

    @api.depends("attachment_ids")
    def _compute_attachment_count(self):
        for rec in self:
            rec.attachment_count = len(rec.attachment_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("od19.claim.request") or "/"
                )
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Document checks enforced before a claim/request is submitted.

        Submitting a claim/request must identify the counterparty it concerns
        and describe the issue, otherwise the file cannot be processed. The
        messages answer What / Where / What-to-do.
        """
        section = _("Claim File")
        fields_required = ["partner_id", "description"]
        section_map = {field_name: section for field_name in fields_required}
        fix_map = {
            "partner_id": _("select the counterparty / related person"),
            "description": _("describe the claim or request"),
        }
        return {"submit": (fields_required, section_map, fix_map)}

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    def action_submit(self):
        for rec in self:
            if rec.state != "draft":
                raise UserError(_(
                    "Cannot submit this claim because it is in '%(state)s' "
                    "status. Only draft claims can be submitted."
                ) % {"state": rec.state})
            rec._od19_gate("submit", _("submit this claim"))
            rec.state = "submitted"

    def action_approve(self):
        for rec in self:
            if rec.state != "submitted":
                raise UserError(_(
                    "Cannot approve this claim because it is in '%(state)s' "
                    "status. Only submitted claims can be approved."
                ) % {"state": rec.state})
            rec.state = "approved"

    def action_close(self):
        for rec in self:
            if rec.state not in ("submitted", "approved"):
                raise UserError(_(
                    "Cannot close this claim because it is in '%(state)s' "
                    "status. Only submitted or approved claims can be closed."
                ) % {"state": rec.state})
            rec.state = "closed"

    def action_cancel(self):
        for rec in self:
            if rec.state in ("closed", "cancelled"):
                raise UserError(_(
                    "Cannot cancel this claim because it is in '%(state)s' "
                    "status. Closed or cancelled claims cannot be cancelled."
                ) % {"state": rec.state})
            rec.state = "cancelled"

    def action_reset_draft(self):
        for rec in self:
            if rec.state == "draft":
                raise UserError(_(
                    "Cannot reset this claim to draft because it is already in "
                    "'draft' status."
                ))
            rec.state = "draft"

    def action_print_form(self):
        """พิมพ์แบบฟอร์มของเรื่องนี้ (บันทึกประวัติการพิมพ์) เพื่อเก็บเป็น hard copy"""
        self.ensure_one()
        if not self.form_id:
            raise UserError(_(
                "Cannot print this claim because no form has been selected. "
                "Go to Claim File, then select a form in the 'Form' field, "
                "then press Print Form again."
            ))
        return self.form_id.action_print_form()
