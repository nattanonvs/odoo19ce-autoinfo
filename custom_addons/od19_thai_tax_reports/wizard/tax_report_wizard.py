# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.exceptions import UserError


class TaxReportWizard(models.TransientModel):
    _name = "thai.tax.report.wizard"
    _description = "Thai Tax Report Wizard"
    _inherit = ["od19.validation.mixin"]

    date_from = fields.Date(
        string="From Date",
        required=True,
        default=fields.Date.context_today,
    )
    date_to = fields.Date(
        string="To Date",
        required=True,
        default=fields.Date.context_today,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    report_type = fields.Selection(
        [
            ("vat_sales", "VAT Sales Register (สมุดรายการภาษีขาย)"),
            ("vat_purchase", "VAT Purchase Register (สมุดรายการภาษีซื้อ)"),
            ("wht", "WHT Register (สมุดภาษีหัก ณ ที่จ่าย)"),
            ("pp30", "PP30 Register (แบบแสดงรายการภาษีมูลค่าเพิ่ม ภ.พ.30)"),
            ("pp36", "PP36 Register (รายงานภาษีนำส่ง ภ.พ.36)"),
            ("pnd3", "PND3 Register (แบบแสดงรายการ ภ.ง.ด.3)"),
            ("pnd53", "PND53 Register (แบบแสดงรายการ ภ.ง.ด.53)"),
            ("pnd54", "PND54 Register (แบบแสดงรายการ ภ.ง.ด.54)"),
            ("pnd50", "PND50 Register (แบบแสดงรายการ ภ.ง.ด.50)"),
            ("pnd51", "PND51 Register (แบบแสดงรายการ ภ.ง.ด.51)"),
            ("npae", "NPAE Financial Statement (งบการเงินตามแบบ NPAE)"),
            ("sbc3", "SBC3 Financial Statement (งบการเงินนำส่ง DBD ส.บช.3)"),
            ("sbt_pp40", "PP40 SBT Register (รายงานภาษีธุรกิจเฉพาะ ภ.ธ.40)"),
            ("stamp_duty", "Stamp Duty Register (ทะเบียนอากรแสตมป์)"),
        ],
        string="Report Type",
        required=True,
        default="vat_sales",
    )

    # ------------------------------------------------------------------
    # Server-side gate (OD19 Validation & Feedback Standard)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Required data to print a report, with Where / How-to-fix.

        Answers *What is wrong?* (the missing field), *Where?* (the form
        section) and *What should the user do?* (the fix) so a blocked print
        is actionable. The gate also runs on the server, so an invalid period
        cannot slip through an import/RPC call that skips the form.
        """
        self.ensure_one()
        period = _("Period")
        report_section = _("Report")
        return {
            "print": (
                ["date_from", "date_to", "company_id", "report_type"],
                {
                    "date_from": period,
                    "date_to": period,
                    "company_id": report_section,
                    "report_type": report_section,
                },
                {
                    "date_from": _("select the start date of the period"),
                    "date_to": _("select the end date of the period"),
                    "company_id": _("select the company to report on"),
                    "report_type": _("select the report type to print"),
                },
            ),
        }

    def _od19_check_date_range(self, action_label):
        """Block an inverted period (From after To) with an actionable message."""
        self.ensure_one()
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise UserError(
                _(
                    "Cannot %(action)s because the From Date (%(start)s) is after "
                    "the To Date (%(end)s). Go to Period \u203a From Date, then "
                    "set a start date on or before the end date and try again."
                )
                % {
                    "action": action_label,
                    "start": self.date_from,
                    "end": self.date_to,
                }
            )

    def _od19_gate(self, stage, action_label):
        """Block printing while the period or the mandatory fields are invalid."""
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required, action_label, section_map=section_map, fix_map=fix_map
        )
        self._od19_check_date_range(action_label)

    def action_print(self):
        self.ensure_one()
        self._od19_gate("print", _("print this tax report"))
        report_map = {
            "vat_sales": "od19_thai_tax_reports.action_vat_sales_register",
            "vat_purchase": "od19_thai_tax_reports.action_vat_purchase_register",
            "wht": "od19_thai_tax_reports.action_wht_register",
            "pp30": "od19_thai_tax_reports.action_pp30_register",
            "pp36": "od19_thai_tax_reports.action_pp36_register",
            "pnd3": "od19_thai_tax_reports.action_pnd3_register",
            "pnd53": "od19_thai_tax_reports.action_pnd53_register",
            "pnd54": "od19_thai_tax_reports.action_pnd54_register",
            "pnd50": "od19_thai_tax_reports.action_pnd50_register",
            "pnd51": "od19_thai_tax_reports.action_pnd51_register",
            "npae": "od19_thai_tax_reports.action_npae_financial_statement",
            "sbc3": "od19_thai_tax_reports.action_sbc3_register",
            "sbt_pp40": "od19_thai_tax_reports.action_sbt_pp40_register",
            "stamp_duty": "od19_thai_tax_reports.action_stamp_duty_register",
        }
        return (
            self.env.ref(report_map[self.report_type])
            .with_context(
                date_from=self.date_from,
                date_to=self.date_to,
                company_id=self.company_id.id,
            )
            .report_action(self)
        )
