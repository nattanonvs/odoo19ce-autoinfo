from odoo import _, fields, models
from odoo.exceptions import UserError

GROUPBY_BY_GRANULARITY = {
    "document": ["document_type", "name"],
    "partner": ["document_type", "partner_id"],
    "period": ["document_type", "date_order:month"],
    "department": ["document_type", "department_id"],
    "job_type": ["document_type", "job_type_code"],
}


class ArApBillingSummaryWizard(models.TransientModel):
    _name = "od19.ar.ap.billing.summary.wizard"
    _description = "AR / AP Billing Summary Report"

    date_from = fields.Date(string="From")
    date_to = fields.Date(string="To")
    company_ids = fields.Many2many(
        "res.company",
        string="Companies",
        default=lambda self: self.env.companies,
    )
    partner_ids = fields.Many2many("res.partner", string="Partners")
    document_type = fields.Selection(
        [
            ("all", "Sales and Purchases"),
            ("sale", "Sales Orders"),
            ("purchase", "Purchase Orders"),
        ],
        default="all",
        required=True,
    )
    granularity = fields.Selection(
        [
            ("document", "By Document"),
            ("partner", "By Partner"),
            ("period", "By Period"),
            ("department", "By Department"),
            ("job_type", "By Job Type"),
        ],
        default="partner",
        required=True,
    )
    department_ids = fields.Many2many("hr.department", string="Departments")
    job_type_code = fields.Char(
        string="Job Type",
        help="Filter to a single job number code, e.g. JB / SB / PMT.",
    )
    line_ids = fields.One2many(
        "od19.ar.ap.billing.summary.wizard.line",
        "wizard_id",
        string="Summary",
    )

    def _prepare_domain(self):
        self.ensure_one()
        domain = []
        if self.date_from:
            domain.append(("date_order", ">=", self.date_from))
        if self.date_to:
            domain.append(("date_order", "<=", self.date_to))
        if self.document_type != "all":
            domain.append(("document_type", "=", self.document_type))
        if self.partner_ids:
            domain.append(("partner_id", "in", self.partner_ids.ids))
        if self.department_ids:
            domain.append(("department_id", "in", self.department_ids.ids))
        if self.job_type_code:
            domain.append(("job_type_code", "=", self.job_type_code))
        if self.company_ids:
            domain.append(("company_id", "in", self.company_ids.ids))
        return domain

    def _format_group_label(self, document_type, key):
        self.ensure_one()
        type_label = dict(
            self._fields["document_type"].selection
        ).get(document_type, document_type)
        if self.granularity == "partner":
            suffix = key.display_name if key else _("(No partner)")
        elif self.granularity == "period":
            suffix = key.strftime("%Y-%m") if key else _("(No date)")
        elif self.granularity == "department":
            suffix = key.display_name if key else _("(No department)")
        elif self.granularity == "job_type":
            suffix = key or _("(No job type)")
        else:
            suffix = key or _("(No reference)")
        return "%s · %s" % (type_label, suffix)

    def action_generate(self):
        self.ensure_one()
        self.line_ids.unlink()
        groups = self.env["od19.ar.ap.billing.summary"]._read_group(
            self._prepare_domain(),
            GROUPBY_BY_GRANULARITY[self.granularity],
            [
                "amount_total:sum",
                "amount_invoiced:sum",
                "amount_paid:sum",
                "amount_unpaid:sum",
                "amount_to_invoice:sum",
                "__count",
            ],
        )
        Line = self.env["od19.ar.ap.billing.summary.wizard.line"]
        for sequence, group in enumerate(groups, start=1):
            document_type, key = group[0], group[1]
            (
                amount_total,
                amount_invoiced,
                amount_paid,
                amount_unpaid,
                amount_to_invoice,
                count,
            ) = group[2:]
            partner = key if self.granularity == "partner" and key else False
            Line.create({
                "wizard_id": self.id,
                "sequence": sequence * 10,
                "document_type": document_type,
                "group_label": self._format_group_label(document_type, key),
                "partner_id": partner.id if partner else False,
                "amount_total": amount_total,
                "amount_invoiced": amount_invoiced,
                "amount_paid": amount_paid,
                "amount_unpaid": amount_unpaid,
                "amount_to_invoice": amount_to_invoice,
                "document_count": count,
            })
        return False

    def action_export_xlsx(self):
        self.ensure_one()
        if not self.line_ids:
            self.action_generate()
        if not self.line_ids:
            raise UserError(
                _("No data to export. Adjust the filters and try again.")
            )
        xlsx_data = self.env[
            "report.od19_ar_ap_billing_summary.billing_xlsx"
        ].create_xlsx_report(self.line_ids.ids)
        attachment = self.env["ir.attachment"].create({
            "name": "ar_ap_billing_summary_%s.xlsx" % fields.Datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            ),
            "datas": xlsx_data,
            "res_model": self._name,
            "res_id": self.id,
            "type": "binary",
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % attachment.id,
            "target": "self",
        }


class ArApBillingSummaryWizardLine(models.TransientModel):
    _name = "od19.ar.ap.billing.summary.wizard.line"
    _description = "AR / AP Billing Summary Report Line"
    _order = "sequence, id"

    wizard_id = fields.Many2one(
        "od19.ar.ap.billing.summary.wizard",
        required=True,
        ondelete="cascade",
    )
    sequence = fields.Integer(default=10)
    document_type = fields.Selection(
        [("sale", "Sales Order"), ("purchase", "Purchase Order")],
        readonly=True,
    )
    group_label = fields.Char(string="Group", readonly=True)
    partner_id = fields.Many2one("res.partner", readonly=True)
    amount_total = fields.Float(string="Order Total", readonly=True)
    amount_invoiced = fields.Float(string="Invoiced / Billed", readonly=True)
    amount_paid = fields.Float(string="Paid", readonly=True)
    amount_unpaid = fields.Float(string="Unpaid", readonly=True)
    amount_to_invoice = fields.Float(string="Un-invoiced / Un-billed", readonly=True)
    document_count = fields.Integer(string="Documents", readonly=True)
