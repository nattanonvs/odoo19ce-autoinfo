# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
"""Manual source-document picker for the "Invoices" tab of a payment.

The tab already lists the partner's documents in a Many2many; this dialog
gives the clerk a wider, tick-to-select list (any partner's open documents)
and appends the chosen ones to ``od19_source_move_ids``.
"""

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

# Same document types the "Invoices" tab filter accepts.
OD19_SOURCE_BILL_MOVE_TYPES = (
    "in_invoice",
    "in_refund",
    "out_invoice",
    "out_refund",
)


class Od19PaymentAddBillWizard(models.TransientModel):
    _name = "od19.payment.add.bill.wizard"
    _description = "OD19 Payment Add Bill Wizard"

    res_model = fields.Char(string="Destination Model", required=True)
    res_id = fields.Integer(string="Destination ID", required=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        readonly=True,
    )
    partner_id = fields.Many2one("res.partner", string="Partner filter")
    line_ids = fields.One2many(
        "od19.payment.add.bill.wizard.line",
        "wizard_id",
        string="Documents",
    )
    selected_count = fields.Integer(
        string="Selected count",
        compute="_compute_selected_count",
    )

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        for wizard in wizards:
            payment = wizard._od19_get_payment()
            if payment:
                wizard.company_id = payment.company_id
            wizard._od19_reload_lines()
        return wizards

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        self._od19_reload_lines()

    def _od19_get_payment(self):
        """Return the payment this dialog was opened from."""
        self.ensure_one()
        if not (self.res_model and self.res_id):
            return self.env["account.payment"]
        return self.env[self.res_model].browse(self.res_id).exists()

    def _od19_reload_lines(self):
        for wizard in self:
            wizard.line_ids = wizard._od19_prepare_line_commands()

    def _od19_prepare_line_commands(self):
        """List the open documents that can still be appended.

        Documents already linked to the payment are dropped so the clerk
        cannot add the same bill twice.
        """
        self.ensure_one()
        domain = [
            ("move_type", "in", list(OD19_SOURCE_BILL_MOVE_TYPES)),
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
        payment = self._od19_get_payment()
        already = payment.od19_source_move_ids if payment else self.env["account.move"]
        moves -= already
        commands = [Command.clear()]
        for move in moves:
            commands.append(Command.create({"move_id": move.id, "selected": True}))
        return commands

    @api.depends("line_ids.selected")
    def _compute_selected_count(self):
        for wizard in self:
            wizard.selected_count = len(wizard.line_ids.filtered("selected"))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def action_add(self):
        """Append the ticked documents to the payment and close."""
        self.ensure_one()
        payment = self._od19_get_payment()
        if not payment:
            raise UserError(_("The destination payment is no longer available."))
        selected = self.line_ids.filtered("selected")
        if not selected:
            raise UserError(_("Please select at least one document."))
        payment.od19_source_move_ids = [
            Command.link(move.id) for move in selected.move_id
        ]
        return {"type": "ir.actions.act_window_close"}
