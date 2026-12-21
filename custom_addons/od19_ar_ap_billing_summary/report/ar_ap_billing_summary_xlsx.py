import base64
import io

from odoo import models

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError:
    openpyxl = None


class ArApBillingSummaryXlsx(models.AbstractModel):
    _name = "report.od19_ar_ap_billing_summary.billing_xlsx"
    _description = "AR / AP Billing Summary XLSX"

    def create_xlsx_report(self, line_ids, data=None):
        """Build the XLSX workbook for the given wizard lines.

        Returns a base64-encoded string so callers can store it on an
        ``ir.attachment`` and hand out a ``/web/content`` download URL.
        """
        if openpyxl is None:
            raise RuntimeError("openpyxl is not installed")

        lines = self.env["od19.ar.ap.billing.summary.wizard.line"].browse(line_ids)

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "AR AP Billing Summary"

        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="1E5F8C")
        headers = [
            "Group",
            "Document Type",
            "Documents",
            "Order Total",
            "Invoiced / Billed",
            "Un-invoiced / Un-billed",
            "Paid",
            "Unpaid",
        ]
        sheet.append(headers)
        for column, _label in enumerate(headers, start=1):
            cell = sheet.cell(row=1, column=column)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        type_selection = dict(
            self.env["od19.ar.ap.billing.summary.wizard.line"]
            ._fields["document_type"].selection
        )
        totals = [0.0] * 5
        for line in lines:
            sheet.append([
                line.group_label or "",
                type_selection.get(line.document_type, line.document_type or ""),
                line.document_count,
                line.amount_total,
                line.amount_invoiced,
                line.amount_to_invoice,
                line.amount_paid,
                line.amount_unpaid,
            ])
            totals[0] += line.amount_total
            totals[1] += line.amount_invoiced
            totals[2] += line.amount_to_invoice
            totals[3] += line.amount_paid
            totals[4] += line.amount_unpaid

        sheet.append([
            "TOTAL",
            "",
            sum(line.document_count for line in lines),
            totals[0],
            totals[1],
            totals[2],
            totals[3],
            totals[4],
        ])
        for cell in sheet[sheet.max_row]:
            cell.font = Font(bold=True)

        widths = [40, 16, 12, 16, 18, 20, 16, 16]
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[
                openpyxl.utils.get_column_letter(index)
            ].width = width

        buffer = io.BytesIO()
        workbook.save(buffer)
        return base64.b64encode(buffer.getvalue())
