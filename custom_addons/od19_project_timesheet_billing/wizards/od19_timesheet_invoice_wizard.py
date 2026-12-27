from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class Od19TimesheetInvoiceWizard(models.TransientModel):
    """เรียกเก็บค่าบริการจาก Timesheet (Timesheet → Invoice)

    G-12 (WS-13): ให้ผู้ใช้เลือกใบสั่งขายและช่วงวันที่ แล้วสร้างใบแจ้งหนี้จาก
    Timesheet ที่ยังไม่ถูกเรียกเก็บ โดยอาศัยกลไกมาตรฐานของ ``sale_timesheet``
    (``_recompute_qty_to_invoice`` + ``_create_invoices``) เพื่อให้จำนวน,
    ใบแจ้งหนี้ และการเชื่อม Timesheet ยังคงสอดคล้องกับ flow มาตรฐาน
    """

    _name = "od19.timesheet.invoice.wizard"
    _inherit = ["od19.validation.mixin"]
    _description = "Invoice Timesheets (Timesheet → Invoice)"

    sale_order_ids = fields.Many2many(
        comodel_name="sale.order",
        string="Sales Orders",
        domain="[('state', '=', 'sale')]",
        help="Select the confirmed sales order to invoice from Timesheet",
    )
    date_start = fields.Date(
        string="Start Date",
        help="Invoice only Timesheets not yet invoiced within this date range (blank = all)",
    )
    date_end = fields.Date(
        string="End Date",
        help="Invoice only Timesheets not yet invoiced within this date range (blank = all)",
    )

    @api.constrains("date_start", "date_end")
    def _check_date_range(self):
        for wizard in self:
            if (
                wizard.date_start
                and wizard.date_end
                and wizard.date_end < wizard.date_start
            ):
                raise ValidationError(
                    _(
                        "Cannot invoice the selected sales orders because the End "
                        "Date (%(end)s) is earlier than the Start Date "
                        "(%(start)s). Go to 'Date Range', then set the End Date on "
                        "or after the Start Date and try again."
                    )
                    % {"start": wizard.date_start, "end": wizard.date_end}
                )

    def action_create_invoices(self):
        self.ensure_one()
        self._od19_gate("invoice", _("invoice the selected sales orders"))
        orders = self.sale_order_ids.filtered(lambda order: order.state == "sale")
        if not orders:
            raise UserError(
                _(
                    "Cannot invoice the selected sales orders because none of them "
                    "is confirmed. Go to the sales order form, then click 'Confirm' "
                    "and try again."
                )
            )
        billable_lines = orders.order_line.filtered(
            lambda sol: sol.product_id._is_delivered_timesheet()
        )
        if not billable_lines:
            raise UserError(
                _(
                    "Cannot invoice the selected sales orders because none of their "
                    "lines are billed on timesheets. Go to the sales order › 'Order "
                    "Lines' tab, then use a product with 'Service Type' = "
                    "'Timesheets' and 'Invoicing Policy' = 'Delivered quantities' "
                    "and try again."
                )
            )
        # คำนวณจำนวนที่เรียกเก็บได้ใหม่ตามช่วงวันที่ ก่อนสร้างใบแจ้งหนี้
        orders.order_line._recompute_qty_to_invoice(self.date_start, self.date_end)
        invoices = orders.with_context(
            timesheet_start_date=self.date_start,
            timesheet_end_date=self.date_end,
        )._create_invoices()
        if not invoices:
            raise UserError(
                _(
                    "Cannot invoice the selected sales orders because no uninvoiced "
                    "timesheets were found in the selected period. Go to 'Date "
                    "Range', then widen the period (or leave it blank to include all "
                    "time) and try again."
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
            "invoice": (
                ["sale_order_ids"],
                {"sale_order_ids": _("Invoice Timesheets")},
                {
                    "sale_order_ids": _(
                        "select at least one confirmed sales order"
                    )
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
