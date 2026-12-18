import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = ["sale.order", "od19.validation.mixin"]

    od19_is_credit_sale = fields.Boolean(
        string="Credit Sale",
        compute="_compute_od19_is_credit_sale",
        store=True,
        copy=False,
        help="This order uses a credit payment term.",
    )
    od19_risk_status_snapshot = fields.Selection(
        selection=[("normal", "Normal"), ("blacklisted", "Blacklisted")],
        string="Risk Snapshot",
        copy=False,
        readonly=True,
    )
    od19_credit_state_snapshot = fields.Selection(
        selection=[
            ("not_requested", "Not Requested"),
            ("pending", "Pending Review"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        string="Credit Snapshot",
        copy=False,
        readonly=True,
    )
    od19_gate_blocked_reason = fields.Char(
        string="Gate Blocked Reason",
        compute="_compute_od19_gate_blocked_reason",
    )

    @api.depends("payment_term_id.od19_is_credit_term")
    def _compute_od19_is_credit_sale(self):
        for order in self:
            order.od19_is_credit_sale = bool(
                order.payment_term_id and order.payment_term_id.od19_is_credit_term
            )

    def _compute_od19_gate_blocked_reason(self):
        for order in self:
            _reason, message = order._od19_check_customer_gate("read")
            order.od19_gate_blocked_reason = message or ""

    def _od19_gate_action_label(self, stage):
        """Return the human action phrase used to make the gate actionable."""
        if stage in ("quotation_create", "quotation_write"):
            return _("save this quotation")
        if stage == "order_confirm":
            return _("confirm this order")
        return _("process this order")

    def _od19_check_customer_gate(self, stage):
        """Return ``(reason_code, message)`` for the first blocking rule hit.

        Every message answers the three mandatory questions so a blocked user
        knows exactly what is wrong, where to fix it, and what to do next.
        """
        self.ensure_one()
        action = self._od19_gate_action_label(stage)
        # Risk fields are restricted to credit reviewers / partner managers,
        # but the gate must run for every sales user.  Read them with sudo()
        # so the check raises the intended UserError instead of AccessError.
        commercial = self.partner_id.commercial_partner_id.sudo()
        where = _("Contacts \u203a %s \u203a Credit & Risk") % commercial.display_name
        if commercial.od19_blacklist_status == "blacklisted":
            return (
                "blacklist",
                _(
                    "Cannot %(action)s because customer %(partner)s is blacklisted. "
                    "Go to %(where)s, then ask a Credit Reviewer to clear the "
                    "Blacklist Status, or select another customer, and try again."
                )
                % {
                    "action": action,
                    "partner": commercial.display_name,
                    "where": where,
                },
            )
        if self.od19_is_credit_sale and not commercial.od19_credit_sale_allowed:
            return (
                "credit",
                _(
                    "Cannot %(action)s because customer %(partner)s is not approved "
                    "for credit sales. Go to %(where)s, then request credit approval "
                    "or switch the payment term to a cash term, and try again."
                )
                % {
                    "action": action,
                    "partner": commercial.display_name,
                    "where": where,
                },
            )
        if self.od19_is_credit_sale and commercial.od19_credit_on_hold:
            return (
                "credit_hold",
                _(
                    "Cannot %(action)s because customer %(partner)s is on credit hold "
                    "(%(reason)s). Go to %(where)s, then settle the overdue invoices "
                    "or ask a Credit Reviewer to clear the hold, and try again."
                )
                % {
                    "action": action,
                    "partner": commercial.display_name,
                    "where": where,
                    "reason": commercial.od19_credit_hold_reason,
                },
            )
        if (
            self.od19_is_credit_sale
            and commercial.od19_credit_limit_amount
            and commercial.od19_credit_available < self.amount_total
            and stage != "credit_revalidation"
        ):
            return (
                "credit",
                _(
                    "Cannot %(action)s because customer %(partner)s has insufficient "
                    "available credit (available %(available).2f, order %(total).2f). "
                    "Go to %(where)s, then increase the credit limit or reduce the "
                    "order amount, and try again."
                )
                % {
                    "action": action,
                    "partner": commercial.display_name,
                    "where": where,
                    "available": commercial.od19_credit_available,
                    "total": self.amount_total,
                },
            )
        return (None, None)

    def _od19_log_gate_event(self, partner, reason_code, stage, order_ref=False):
        """Log a credit-gate blocked event using the ORM.

        The event record is created in the current transaction so that it is
        committed (or rolled back) atomically together with the sale order
        write that triggered the gate check.  ``sudo()`` ensures the event
        can be persisted even when the acting user lacks create rights on
        the gate-event model.
        """
        order_ref = order_ref or (self.display_name if self else "")
        self.env["od19.credit.gate.event"].sudo().create(
            {
                "partner_id": partner.id,
                "reason_code": reason_code,
                "stage": stage,
                "order_ref": order_ref,
            }
        )
        _logger.info(
            "od19 credit gate blocked [stage=%s reason=%s] order=%s partner=%s",
            stage,
            reason_code,
            order_ref,
            partner.display_name,
        )

    def _od19_raise_if_blocked(self, stage):
        # Demo data ships quotations for customers that are not credit-approved
        # (e.g. sale_project demo).  Skip the gate while demo data is being
        # installed so we do not break the standard demo records; the gate is
        # fully active as soon as a real user creates a quotation.
        if self.env.context.get("install_demo"):
            return
        reason_code, message = self._od19_check_customer_gate(stage)
        if reason_code:
            self._od19_log_gate_event(
                self.partner_id.commercial_partner_id, reason_code, stage
            )
            raise UserError(message)

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        for order in orders:
            if order.state in ("draft", "sent"):
                order._od19_raise_if_blocked("quotation_create")
        return orders

    def write(self, vals):
        res = super().write(vals)
        gate_fields = {"partner_id", "payment_term_id"}
        if gate_fields.intersection(vals):
            for order in self:
                if order.state in ("draft", "sent"):
                    order._od19_raise_if_blocked("quotation_write")
        return res

    def action_confirm(self):
        for order in self:
            order._od19_raise_if_blocked("order_confirm")
        res = super().action_confirm()
        for order in self:
            commercial = order.partner_id.commercial_partner_id.sudo()
            order.write(
                {
                    "od19_risk_status_snapshot": commercial.od19_blacklist_status,
                    "od19_credit_state_snapshot": commercial.od19_credit_request_state,
                }
            )
        return res
