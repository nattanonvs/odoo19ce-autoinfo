from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = ["sale.order", "od19.validation.mixin"]

    od19_unbilled_timesheet_count = fields.Integer(
        string="Unbilled Timesheets",
        compute="_compute_od19_unbilled_timesheet",
        compute_sudo=True,
    )
    od19_unbilled_timesheet_hours = fields.Float(
        string="Unbilled Hours",
        compute="_compute_od19_unbilled_timesheet",
        compute_sudo=True,
    )

    @api.depends("order_line")
    def _compute_od19_unbilled_timesheet(self):
        grouped = self.env["account.analytic.line"]._read_group(
            [
                ("od19_is_billable_unbilled", "=", True),
                ("order_id", "in", self.ids),
            ],
            ["order_id"],
            ["__count", "unit_amount:sum"],
        )
        mapped = {order.id: (count, hours) for order, count, hours in grouped if order}
        for order in self:
            count, hours = mapped.get(order.id, (0, 0))
            order.od19_unbilled_timesheet_count = count
            order.od19_unbilled_timesheet_hours = hours

    def _od19_unbilled_timesheet_domain(self):
        self.ensure_one()
        return [
            ("od19_is_billable_unbilled", "=", True),
            ("order_id", "=", self.id),
        ]

    def action_od19_view_unbilled_timesheets(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Unbilled Timesheets"),
            "res_model": "account.analytic.line",
            "view_mode": "list,form",
            "domain": self._od19_unbilled_timesheet_domain(),
        }

    def action_od19_open_timesheet_invoice_wizard(self):
        """Open the date-filtered Timesheet → Invoice wizard for this order."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Invoice Timesheets"),
            "res_model": "od19.timesheet.invoice.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_sale_order_ids": [(6, 0, self.ids)]},
        }

    def action_od19_create_invoice_from_timesheets(self):
        """Invoice every billable, not-yet-invoiced timesheet of this order.

        Uses the core ``sale_timesheet`` machinery (``_create_invoices``) so the
        invoices, quantities and timesheet links stay consistent with the
        standard "Timesheet → Invoice" flow.
        """
        self.ensure_one()
        if self.state != "sale":
            raise UserError(
                _(
                    "Cannot invoice the timesheets because this sales order is in "
                    "'%(state)s' status, not confirmed. Go to the sales order form, "
                    "then click 'Confirm' and try again."
                )
                % {"state": self.state}
            )
        self._od19_gate("bill", _("invoice the timesheets of this sales order"))
        timesheets = self.env["account.analytic.line"].search(
            self._od19_unbilled_timesheet_domain()
        )
        if not timesheets:
            raise UserError(
                _(
                    "Cannot invoice the timesheets because there are no billable, "
                    "not-yet-invoiced timesheets on this sales order. Go to the "
                    "sales order › 'Timesheets' tab, then record time on a line "
                    "that is billed on timesheets and try again."
                )
            )
        invoices = self._create_invoices()
        if not invoices:
            raise UserError(
                _(
                    "Cannot invoice the timesheets because none of the order lines "
                    "are billed on timesheets. Go to the sales order › 'Order Lines' "
                    "tab, then use a product with 'Service Type' = 'Timesheets' and "
                    "'Invoicing Policy' = 'Delivered quantities' and try again."
                )
            )
        return {
            "type": "ir.actions.act_window",
            "name": _("Invoices"),
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", invoices.ids)],
        }

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        return {
            "bill": (
                ["order_line", "partner_invoice_id"],
                {
                    "order_line": _("Sales Order"),
                    "partner_invoice_id": _("Sales Order"),
                },
                {
                    "order_line": _("add at least one order line"),
                    "partner_invoice_id": _("select the invoicing address"),
                },
            ),
        }

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )
