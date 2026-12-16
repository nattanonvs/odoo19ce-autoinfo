from odoo import _, fields, models
from odoo.exceptions import UserError


class Od19TimesheetInvoiceWizard(models.TransientModel):
    """เรียกเก็บค่าบริการจาก Timesheet (Timesheet → Invoice)

    G-12 (WS-13): ให้ผู้ใช้เลือกใบสั่งขายและช่วงวันที่ แล้วสร้างใบแจ้งหนี้จาก
    Timesheet ที่ยังไม่ถูกเรียกเก็บ โดยอาศัยกลไกมาตรฐานของ ``sale_timesheet``
    (``_recompute_qty_to_invoice`` + ``_create_invoices``) เพื่อให้จำนวน,
    ใบแจ้งหนี้ และการเชื่อม Timesheet ยังคงสอดคล้องกับ flow มาตรฐาน
    """

    _name = "od19.timesheet.invoice.wizard"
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

    def action_create_invoices(self):
        self.ensure_one()
        orders = self.sale_order_ids.filtered(lambda order: order.state == "sale")
        if not orders:
            raise UserError(_("Select at least one confirmed sales order"))
        billable_lines = orders.order_line.filtered(
            lambda sol: sol.product_id._is_delivered_timesheet()
        )
        if not billable_lines:
            raise UserError(
                _("No time-and-materials (timesheet) sales lines found in the selected sales orders")
            )
        # คำนวณจำนวนที่เรียกเก็บได้ใหม่ตามช่วงวันที่ ก่อนสร้างใบแจ้งหนี้
        orders.order_line._recompute_qty_to_invoice(self.date_start, self.date_end)
        invoices = orders.with_context(
            timesheet_start_date=self.date_start,
            timesheet_end_date=self.date_end,
        )._create_invoices()
        if not invoices:
            raise UserError(_("No uninvoiced timesheets found in the selected period"))
        return {
            "type": "ir.actions.act_window",
            "name": _("Invoices"),
            "res_model": "account.move",
            "view_mode": "list,form",
            "domain": [("id", "in", invoices.ids)],
        }
