from odoo import fields, models, tools


class ReportArApBillingSummary(models.Model):
    """Document level ledger of what is still to bill on sales and purchases.

    One row per confirmed sale order or purchase order. The amounts are
    untaxed so sale and purchase figures are directly comparable:

    * ``amount_total``     - order total (untaxed)
    * ``amount_invoiced``  - already invoiced (sale) / billed (purchase)
    * ``amount_to_invoice``- un-invoiced (sale) / un-billed (purchase)
    * ``amount_paid``      - gross amount already collected on the linked invoices
    * ``amount_unpaid``    - gross amount still due on the linked invoices

    The model is a SQL view; group by ``partner_id`` or ``date_order`` to get
    the partner and period roll-ups without a second query. Sales rows also
    carry the linked customer project's ``department_id``, ``project_type``,
    ``job_no`` and ``job_type_code`` (e.g. JB / SB / PMT); when an order has no
    project the department falls back to the salesperson's own department.

    The billing zone (``amount_total`` / ``amount_invoiced`` /
    ``amount_to_invoice``) is untaxed so sales and purchases are comparable.
    The settlement zone (``amount_paid`` / ``amount_unpaid``) is gross: it is
    read from the posted invoices / bills linked to the order and split
    proportionally when an invoice covers more than one order. Credit notes
    reduce both figures.
    """

    _name = "od19.ar.ap.billing.summary"
    _description = "AR / AP Billing Summary"
    _auto = False
    _rec_name = "name"
    _order = "date_order desc, name"

    document_type = fields.Selection(
        [("sale", "Sales Order"), ("purchase", "Purchase Order")],
        string="Document Type",
        readonly=True,
    )
    order_id = fields.Integer(string="Order ID", readonly=True)
    name = fields.Char(string="Reference", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Partner", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    currency_id = fields.Many2one("res.currency", string="Currency", readonly=True)
    date_order = fields.Date(string="Order Date", readonly=True)
    state = fields.Char(string="Status", readonly=True)
    invoice_status = fields.Char(string="Billing Status", readonly=True)
    department_id = fields.Many2one(
        "hr.department", string="Department", readonly=True,
    )
    project_type = fields.Selection(
        [
            ("job", "Job"),
            ("pm", "Preventive Maintenance"),
            ("service", "Service"),
            ("sale", "Sales"),
        ],
        string="Project Type",
        readonly=True,
    )
    job_no = fields.Char(string="Job Number", readonly=True)
    job_type_code = fields.Char(
        string="Job Type",
        readonly=True,
        help="Leading code of the job number, e.g. JB / SB / PMT.",
    )
    amount_total = fields.Float(
        string="Order Total", readonly=True, aggregator="sum",
    )
    amount_invoiced = fields.Float(
        string="Invoiced / Billed", readonly=True, aggregator="sum",
    )
    amount_to_invoice = fields.Float(
        string="Un-invoiced / Un-billed", readonly=True, aggregator="sum",
    )
    amount_paid = fields.Float(
        string="Paid", readonly=True, aggregator="sum",
    )
    amount_unpaid = fields.Float(
        string="Unpaid", readonly=True, aggregator="sum",
    )

    def _search(self, domain, offset=0, limit=None, order=None, **kwargs):
        # The view reads the order tables directly, and Odoo keeps their
        # columns in memory until the next flush. Force a flush so the view
        # never returns stale amounts. Overriding ``_search`` (instead of
        # ``search``) also covers ``search_count`` and ``_read_group``, which
        # the report wizard and dashboards rely on.
        self.env.flush_all()
        self.invalidate_model()
        self.env["sale.order.line"].flush_model(
            ["display_type", "price_subtotal", "untaxed_amount_invoiced", "untaxed_amount_to_invoice"]
        )
        self.env["purchase.order.line"].flush_model(
            ["display_type", "price_subtotal", "product_qty", "qty_invoiced", "qty_to_invoice"]
        )
        return super()._search(domain, offset=offset, limit=limit, order=order, **kwargs)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            f"""
            CREATE OR REPLACE VIEW {self._table} AS (
                WITH
                sale_bill_link AS (
                    SELECT
                        sol.order_id AS order_id,
                        aml.move_id AS move_id,
                        aml.price_subtotal AS subtotal
                    FROM sale_order_line_invoice_rel rel
                    JOIN sale_order_line sol ON sol.id = rel.order_line_id
                    JOIN account_move_line aml ON aml.id = rel.invoice_line_id
                    JOIN account_move am ON am.id = aml.move_id
                        AND am.state = 'posted'
                        AND am.move_type IN ('out_invoice', 'out_refund')
                ),
                sale_bill_share AS (
                    SELECT order_id, move_id, SUM(subtotal) AS order_subtotal
                    FROM sale_bill_link
                    GROUP BY order_id, move_id
                ),
                sale_bill_total AS (
                    SELECT move_id, SUM(order_subtotal) AS invoice_subtotal
                    FROM sale_bill_share
                    GROUP BY move_id
                ),
                sale_bill_alloc AS (
                    SELECT
                        share.order_id AS order_id,
                        COALESCE(SUM(
                            (share.order_subtotal / NULLIF(total.invoice_subtotal, 0))
                            * CASE WHEN am.move_type = 'out_invoice' THEN 1 ELSE -1 END
                            * (am.amount_total - am.amount_residual)
                        ), 0.0) AS amount_paid,
                        COALESCE(SUM(
                            (share.order_subtotal / NULLIF(total.invoice_subtotal, 0))
                            * CASE WHEN am.move_type = 'out_invoice' THEN 1 ELSE -1 END
                            * am.amount_residual
                        ), 0.0) AS amount_unpaid
                    FROM sale_bill_share share
                    JOIN sale_bill_total total ON total.move_id = share.move_id
                    JOIN account_move am ON am.id = share.move_id
                    GROUP BY share.order_id
                ),
                purchase_bill_link AS (
                    SELECT
                        pol.order_id AS order_id,
                        aml.move_id AS move_id,
                        aml.price_subtotal AS subtotal
                    FROM account_move_line aml
                    JOIN purchase_order_line pol ON pol.id = aml.purchase_line_id
                    JOIN account_move am ON am.id = aml.move_id
                        AND am.state = 'posted'
                        AND am.move_type IN ('in_invoice', 'in_refund')
                ),
                purchase_bill_share AS (
                    SELECT order_id, move_id, SUM(subtotal) AS order_subtotal
                    FROM purchase_bill_link
                    GROUP BY order_id, move_id
                ),
                purchase_bill_total AS (
                    SELECT move_id, SUM(order_subtotal) AS invoice_subtotal
                    FROM purchase_bill_share
                    GROUP BY move_id
                ),
                purchase_bill_alloc AS (
                    SELECT
                        share.order_id AS order_id,
                        COALESCE(SUM(
                            (share.order_subtotal / NULLIF(total.invoice_subtotal, 0))
                            * CASE WHEN am.move_type = 'in_invoice' THEN 1 ELSE -1 END
                            * (am.amount_total - am.amount_residual)
                        ), 0.0) AS amount_paid,
                        COALESCE(SUM(
                            (share.order_subtotal / NULLIF(total.invoice_subtotal, 0))
                            * CASE WHEN am.move_type = 'in_invoice' THEN 1 ELSE -1 END
                            * am.amount_residual
                        ), 0.0) AS amount_unpaid
                    FROM purchase_bill_share share
                    JOIN purchase_bill_total total ON total.move_id = share.move_id
                    JOIN account_move am ON am.id = share.move_id
                    GROUP BY share.order_id
                )
                SELECT
                    so.id AS id,
                    'sale'::varchar AS document_type,
                    so.id AS order_id,
                    so.name AS name,
                    so.partner_id AS partner_id,
                    so.company_id AS company_id,
                    so.currency_id AS currency_id,
                    so.date_order::date AS date_order,
                    so.state AS state,
                    so.invoice_status AS invoice_status,
                    COALESCE(
                        pp.od19_department_id,
                        sales_dept.department_id
                    ) AS department_id,
                    pp.od19_project_type AS project_type,
                    pp.job_no AS job_no,
                    substring(pp.job_no from '^[A-Za-z]+') AS job_type_code,
                    COALESCE(SUM(sol.price_subtotal), 0.0) AS amount_total,
                    COALESCE(SUM(sol.untaxed_amount_invoiced), 0.0) AS amount_invoiced,
                    COALESCE(SUM(sol.untaxed_amount_to_invoice), 0.0) AS amount_to_invoice,
                    COALESCE(MAX(sale_bill_alloc.amount_paid), 0.0) AS amount_paid,
                    COALESCE(MAX(sale_bill_alloc.amount_unpaid), 0.0) AS amount_unpaid
                FROM sale_order so
                LEFT JOIN project_project pp ON pp.id = so.od19_project_id
                LEFT JOIN LATERAL (
                    -- Fallback owning department: the salesperson's employee
                    -- department. Odoo 19 keeps it on the employee's current
                    -- hr.version, not on hr_employee directly.
                    SELECT v.department_id AS department_id
                    FROM hr_employee e
                    JOIN hr_version v ON v.id = e.current_version_id
                    WHERE e.user_id = so.user_id
                        AND v.department_id IS NOT NULL
                    ORDER BY e.id
                    LIMIT 1
                ) sales_dept ON TRUE
                LEFT JOIN sale_order_line sol
                    ON sol.order_id = so.id
                    AND sol.display_type IS NULL
                LEFT JOIN sale_bill_alloc ON sale_bill_alloc.order_id = so.id
                WHERE so.state IN ('sale', 'done')
                GROUP BY
                    so.id,
                    pp.od19_department_id,
                    pp.od19_project_type,
                    pp.job_no,
                    sales_dept.department_id

                UNION ALL

                SELECT
                    (-po.id) AS id,
                    'purchase'::varchar AS document_type,
                    po.id AS order_id,
                    po.name AS name,
                    po.partner_id AS partner_id,
                    po.company_id AS company_id,
                    po.currency_id AS currency_id,
                    po.date_order::date AS date_order,
                    po.state AS state,
                    po.invoice_status AS invoice_status,
                    NULL::integer AS department_id,
                    NULL::varchar AS project_type,
                    NULL::varchar AS job_no,
                    NULL::varchar AS job_type_code,
                    COALESCE(SUM(pol.price_subtotal), 0.0) AS amount_total,
                    COALESCE(SUM(
                        CASE
                            WHEN pol.product_qty != 0
                            THEN (pol.price_subtotal / pol.product_qty) * pol.qty_invoiced
                            ELSE 0.0
                        END
                    ), 0.0) AS amount_invoiced,
                    COALESCE(SUM(
                        CASE
                            WHEN pol.product_qty != 0
                            THEN (pol.price_subtotal / pol.product_qty) * pol.qty_to_invoice
                            ELSE 0.0
                        END
                    ), 0.0) AS amount_to_invoice,
                    COALESCE(MAX(purchase_bill_alloc.amount_paid), 0.0) AS amount_paid,
                    COALESCE(MAX(purchase_bill_alloc.amount_unpaid), 0.0) AS amount_unpaid
                FROM purchase_order po
                LEFT JOIN purchase_order_line pol
                    ON pol.order_id = po.id
                    AND pol.display_type IS NULL
                LEFT JOIN purchase_bill_alloc ON purchase_bill_alloc.order_id = po.id
                WHERE po.state IN ('purchase', 'done')
                GROUP BY po.id
            )
            """
        )
