# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)
"""Manual bill picker for the payment-pull wizard.

The pull wizard auto-draws every matching document; this dialog lets the
clerk pick extra documents that fall outside the current filters and append
them to the wizard's ``line_ids`` without disturbing the auto-drawn rows.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

from .od19_payment_pull_wizard import OD19_MOVE_TYPES_BY_PAYMENT_TYPE


class Od19PaymentPullAddWizard(models.TransientModel):
    _name = "od19.payment.pull.add.wizard"
    _description = "OD19 Payment Pull Add Bills Wizard"

    res_model = fields.Char(string="Destination Model", required=True)
    res_id = fields.Integer(string="Destination ID", required=True)
    payment_type = fields.Selection(
        selection=[
            ("outbound", "Outbound (Vendor)"),
            ("inbound", "Inbound (Customer)"),
        ],
        string="Voucher Type",
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        readonly=True,
    )
    partner_id = fields.Many2one("res.partner", string="Partner filter")
    line_ids = fields.One2many(
        "od19.payment.pull.add.wizard.line",
        "wizard_id",
        string="Documents",
    )
    selected_count = fields.Integer(
        string="Selected count",
        compute="_compute_selected_count",
    )

    # -------------------------------------------------------------------------
    # DEFAULTS / LOADING
    # -------------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        for wizard in wizards:
            parent = wizard._od19_get_parent()
            if parent:
                wizard.payment_type = parent.payment_type
                wizard.company_id = parent.company_id
            wizard._od19_reload_lines()
        return wizards

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        self._od19_reload_lines()

    def _od19_get_parent(self):
        """Return the pull wizard this dialog was opened from."""
        self.ensure_one()
        if not (self.res_model and self.res_id):
            return self.env["od19.payment.pull.wizard"]
        return self.env[self.res_model].browse(self.res_id).exists()

    def _od19_reload_lines(self):
        for wizard in self:
            wizard.line_ids = wizard._od19_prepare_line_commands()

    def _od19_prepare_line_commands(self):
        """List the open documents that can still be appended.

        Documents already present on the parent wizard are dropped so the
        clerk cannot add the same bill twice.
        """
        self.ensure_one()
        domain = [
            (
                "move_type",
                "in",
                list(OD19_MOVE_TYPES_BY_PAYMENT_TYPE.get(self.payment_type, [])),
            ),
            ("state", "=", "posted"),
            ("company_id", "=", self.company_id.id),
        ]
        if self.partner_id:
            domain.append(("partner_id", "=", self.partner_id.id))
        moves = self.env["account.move"].search(domain)
        moves = moves.filtered(
            lambda move: move.payment_state != "blocked"
            and not move.currency_id.is_zero(move.amount_residual)
        )
        parent = self._od19_get_parent()
        already = parent.line_ids.move_id if parent else self.env["account.move"]
        moves -= already
        commands = [Command.clear()]
        for move in moves:
            commands.append(Command.create({"move_id": move.id, "selected": True}))
        return commands

    @api.depends("line_ids.selected")
    def _compute_selected_count(self):
        for wizard in self:
            wizard.selected_count = len(wizard.line_ids.filtered("selected"))

    # -------------------------------------------------------------------------
    # ACTIONS
    # -------------------------------------------------------------------------

    def action_add(self):
        """Append the ticked documents to the parent wizard and close."""
        self.ensure_one()
        parent = self._od19_get_parent()
        if not parent:
            raise UserError(
                _("The destination voucher is no longer available.")
            )
        selected = self.line_ids.filtered("selected")
        if not selected:
            raise UserError(_("Please select at least one document."))
        parent.line_ids = [
            Command.create(
                {
                    "move_id": line.move_id.id,
                    "selected": True,
                    "amount_to_pay": line.move_id.amount_residual,
                }
            )
            for line in selected
        ]
        return {"type": "ir.actions.act_window_close"}
