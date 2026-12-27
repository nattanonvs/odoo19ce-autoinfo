# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = ["account.move", "od19.validation.mixin"]

    dncn = fields.Selection(
        [
            ("dn", "Debit Note (ใบเพิ่มหนี้)"),
            ("cn", "Credit Note (ใบลดหนี้)"),
            ("re", "Remaster Invoice (ออกใบแจ้งหนี้ใหม่)"),
        ],
        string="DN/CN/Remaster",
        copy=False,
    )
    parent_id = fields.Many2one(
        "account.move",
        string="Parent Invoice",
        ondelete="cascade",
        copy=False,
        help="Original invoice that this DN/CN/Remaster belongs to",
    )
    child_ids = fields.One2many(
        "account.move",
        "parent_id",
        string="Debit/Credit Notes",
        copy=False,
    )
    reason_id = fields.Many2one(
        "account.move.dncn.reason",
        string="Reason",
        copy=False,
    )
    remark = fields.Text(
        string="Remark/Reason Description",
        copy=False,
    )

    # Partner tax info snapshot (for tax invoice printing)
    partner_tax_name = fields.Char(
        string="Tax Invoice Name",
        copy=False,
        help="Partner name as shown on tax invoice",
    )
    partner_branch_code = fields.Char(
        string="Branch Code",
        size=5,
        copy=False,
    )

    @api.constrains("dncn", "reason_id")
    def _check_dncn_reason(self):
        """A posted DN/CN/Remaster must keep its reason.

        Draft documents may be saved without one so the user can complete the
        form; :meth:`action_post` blocks the posting until a reason is set.
        """
        for move in self:
            if move.state == "posted" and move.dncn and not move.reason_id:
                raise ValidationError(_(
                    "Cannot remove the reason from this %(label)s because it "
                    "is already posted. Go to the invoice form header, set the "
                    "Reason again \u2014 or reset the document to draft first "
                    "\u2014 then try again.",
                    label=move._get_dncn_label(),
                ))

    def _get_dncn_label(self):
        self.ensure_one()
        mapping = {
            "dn": _("Debit Note"),
            "cn": _("Credit Note"),
            "re": _("Remaster Invoice"),
        }
        return mapping.get(self.dncn, "")

    # ------------------------------------------------------------------
    # Validation (P5)
    # ------------------------------------------------------------------
    def _od19_state_label(self):
        """Human label of the current state, for actionable error messages."""
        self.ensure_one()
        return dict(self._fields["state"].selection).get(self.state, self.state)

    def _od19_gate_specs(self):
        """Required data enforced before a DN/CN/Remaster document is posted.

        A regular invoice/refund carries no ``dncn`` value, so the reason gate
        only applies to documents created through the DN/CN flow.
        """
        if not self.dncn:
            return {}
        section = _("the invoice form header")
        return {
            "post": (
                ["reason_id"],
                {"reason_id": section},
                {"reason_id": _(
                    "select the Reason for this %s", self._get_dncn_label()
                )},
            )
        }

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        specs = self._od19_gate_specs()
        if stage not in specs:
            return
        fields_required, section_map, fix_map = specs[stage]
        self._od19_require(
            fields_required, action_label,
            section_map=section_map, fix_map=fix_map,
        )

    def _od19_check_can_create_dncn(self, action_label):
        """Server-side guard for the DN/CN/Remaster buttons.

        The buttons are hidden in the view when the invoice is not posted or is
        itself a DN/CN, but that is a UI hint only: an RPC/import caller could
        still trigger the action, so the rule is enforced here as well.
        """
        self.ensure_one()
        if self.dncn:
            raise UserError(_(
                "Cannot %(action)s because this document is already a "
                "%(label)s. Open the parent invoice to create another note, "
                "then try again.",
                action=action_label, label=self._get_dncn_label(),
            ))
        if self.state != "posted":
            raise UserError(_(
                "Cannot %(action)s because the invoice is in the '%(state)s' "
                "state. Only a posted invoice can produce a note, so post the "
                "invoice first and then try again.",
                action=action_label, state=self._od19_state_label(),
            ))

    def action_post(self):
        """Validate DN/CN reason before posting and settle credit notes."""
        for move in self:
            label = move._get_dncn_label()
            action = (
                _("post this %s", label) if label else _("post this document")
            )
            move._od19_gate("post", action)
        res = super().action_post()
        credit_notes = self.filtered(lambda move: move.dncn == "cn")
        if credit_notes:
            credit_notes._od19_reconcile_with_parent()
        return res

    def _od19_get_dncn_open_account(self):
        """Return the receivable/payable account used by this document."""
        self.ensure_one()
        partner = self.partner_id.with_company(self.company_id)
        if self.move_type in ("out_invoice", "out_refund"):
            return partner.property_account_receivable_id
        if self.move_type in ("in_invoice", "in_refund"):
            return partner.property_account_payable_id
        return self.env["account.account"]

    def _od19_reconcile_with_parent(self):
        """Match a credit note against the invoice it settles (ใบลดหนี้).

        A credit note offsets the receivable/payable of its parent invoice,
        so once it is posted the two journal items must be matched.
        Otherwise the parent keeps a residual balance and the customer /
        vendor account shows an amount that is already settled.
        """
        self.ensure_one()
        parent = self.parent_id or self.reversed_entry_id
        if not parent:
            _logger.info(
                "Credit note %s cannot be reconciled: no parent document found.",
                self.name or self.id,
            )
            return False
        if parent.state != "posted" or self.state != "posted":
            _logger.info(
                "Credit note %s cannot be reconciled: parent %s (state=%s) or "
                "credit note (state=%s) is not posted.",
                self.name or self.id, parent.name or parent.id,
                parent.state, self.state,
            )
            return False
        if parent.partner_id != self.partner_id:
            _logger.info(
                "Credit note %s cannot be reconciled: partner %s differs from "
                "parent %s partner %s.",
                self.name or self.id, self.partner_id.display_name,
                parent.name or parent.id, parent.partner_id.display_name,
            )
            return False
        account = self._od19_get_dncn_open_account()
        if not account:
            _logger.info(
                "Credit note %s cannot be reconciled: no open receivable/"
                "payable account resolved.",
                self.name or self.id,
            )
            return False
        lines = (parent.line_ids + self.line_ids).filtered_domain([
            ("account_id", "=", account.id),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
        ])
        result = self._od19_reconcile_move_lines(lines)
        if not result:
            _logger.info(
                "Credit note %s could not be matched against parent %s on "
                "account %s (open lines: %s).",
                self.name or self.id, parent.name or parent.id,
                account.display_name, len(lines),
            )
        return result

    def _prepare_dncn_defaults(self, dncn_type):
        self.ensure_one()
        return {
            "dncn": dncn_type,
            "parent_id": self.id,
            "partner_id": self.partner_id.id,
            "partner_tax_name": self.partner_id.tax_name or self.partner_id.name,
            "partner_branch_code": self.partner_id.branch_code,
            "company_id": self.company_id.id,
            "currency_id": self.currency_id.id,
            "fiscal_position_id": self.fiscal_position_id.id,
            "invoice_origin": self.name,
            "payment_reference": self.payment_reference,
            "invoice_date": fields.Date.context_today(self),
        }

    def action_create_debit_note(self):
        """Create a Debit Note (ใบเพิ่มหนี้) from the current invoice."""
        self.ensure_one()
        self._od19_check_can_create_dncn(_("create a Debit Note"))
        defaults = self._prepare_dncn_defaults("dn")
        defaults["move_type"] = self.move_type  # same type as parent
        defaults["journal_id"] = self.journal_id.id

        # Copy invoice lines with zero price (for adding charges/tax)
        line_vals = []
        for line in self.invoice_line_ids:
            line_vals.append((0, 0, {
                "product_id": line.product_id.id,
                "name": line.name,
                "account_id": line.account_id.id,
                "quantity": line.quantity,
                "price_unit": 0.0,
                "tax_ids": [(6, 0, line.tax_ids.ids)],
            }))
        defaults["invoice_line_ids"] = line_vals

        new_move = self.env["account.move"].create(defaults)
        return {
            "type": "ir.actions.act_window",
            "name": "Debit Note",
            "res_model": "account.move",
            "res_id": new_move.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_create_credit_note(self):
        """Create a Credit Note (ใบลดหนี้) - works for both customer and vendor."""
        self.ensure_one()
        self._od19_check_can_create_dncn(_("create a Credit Note"))
        default_values = {
            "journal_id": self.journal_id.id,
            "date": fields.Date.context_today(self),
            "invoice_date": fields.Date.context_today(self),
            "ref": _("Reversal of: %s", self.name),
            "invoice_origin": self.name,  # Source Document points to the original
        }
        new_move = self._reverse_moves([default_values], cancel=False)
        new_move.write({
            "dncn": "cn",
            "parent_id": self.id,  # required for Jasper / stat button
            "reason_id": self.reason_id.id if self.reason_id else False,
            "remark": self.remark,
            "partner_tax_name": self.partner_id.tax_name or self.partner_id.name,
            "partner_branch_code": self.partner_id.branch_code,
        })
        return {
            "type": "ir.actions.act_window",
            "name": "Credit Note",
            "res_model": "account.move",
            "res_id": new_move.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_remaster_invoice(self):
        """Create a Remaster Invoice (ออกใบแจ้งหนี้ใหม่) - copy of original."""
        self.ensure_one()
        self._od19_check_can_create_dncn(_("create a Remaster Invoice"))
        defaults = self._prepare_dncn_defaults("re")
        defaults["move_type"] = self.move_type
        defaults["journal_id"] = self.journal_id.id

        # Copy invoice lines
        line_vals = []
        for line in self.invoice_line_ids:
            line_vals.append((0, 0, {
                "product_id": line.product_id.id,
                "name": line.name,
                "account_id": line.account_id.id,
                "quantity": line.quantity,
                "price_unit": line.price_unit,
                "tax_ids": [(6, 0, line.tax_ids.ids)],
            }))
        defaults["invoice_line_ids"] = line_vals

        new_move = self.env["account.move"].create(defaults)
        return {
            "type": "ir.actions.act_window",
            "name": "Remaster Invoice",
            "res_model": "account.move",
            "res_id": new_move.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_view_parent(self):
        """Open the parent invoice."""
        self.ensure_one()
        if not self.parent_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": self.parent_id.id,
            "view_mode": "form",
            "target": "current",
        }


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    dncn = fields.Selection(
        related="move_id.dncn",
        store=True,
        string="DN/CN/Remaster",
    )
