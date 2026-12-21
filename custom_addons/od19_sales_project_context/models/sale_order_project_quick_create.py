from odoo import api, fields, models


class Od19SaleProjectQuickCreate(models.TransientModel):
    """Quickly create a customer project and link it to the sale order.

    Exposes only the decisions a user must make (name, type, project manager);
    department, salesperson, job number and analytic account are filled in
    automatically from the sale order / current user.
    """

    _name = "od19.sale.project.quick.create"
    _description = "Quick Create Customer Project"

    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sale Order",
        required=True,
        ondelete="cascade",
    )
    name = fields.Char(string="Project Name", required=True)
    od19_project_type = fields.Selection(
        [
            ("sale", "Sales"),
            ("job", "Job"),
            ("pm", "Preventive Maintenance"),
            ("service", "Service"),
        ],
        string="Project Type",
        required=True,
        default="sale",
    )
    od19_project_manager_id = fields.Many2one(
        "hr.employee",
        string="Project Manager",
        required=True,
        default=lambda self: self.env.user.employee_id,
        help="Set as the project manager (user_id) and added to the project's "
             "responsible persons. Defaults to yourself and can be changed.",
    )
    partner_id = fields.Many2one(
        related="sale_order_id.partner_id",
        string="Customer",
        readonly=True,
    )
    od19_project_owner_id = fields.Many2one(
        "res.partner",
        string="Project (end-user)",
        help="End-user the project is delivered to. Defaults to the end-user "
             "already set on the sale order and can be changed here.",
    )
    od19_sale_person_id = fields.Many2one(
        related="sale_order_id.user_id",
        string="Salesperson",
        readonly=True,
    )
    od19_department_id = fields.Many2one(
        "hr.department",
        string="Department",
        compute="_compute_od19_department_id",
        readonly=True,
    )
    # Read-only mirrors of the values the sale order exposes, so the wizard
    # presents the same field set. They are filled once the project exists.
    od19_job_no = fields.Char(
        string="Job Number",
        related="sale_order_id.od19_job_no",
        readonly=True,
    )
    od19_analytic_account_id = fields.Many2one(
        "account.analytic.account",
        string="Analytic Account",
        related="sale_order_id.od19_analytic_account_id",
        readonly=True,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        order_id = res.get("sale_order_id") or self.env.context.get(
            "default_sale_order_id"
        )
        if order_id and not res.get("od19_project_owner_id"):
            order = self.env["sale.order"].browse(order_id)
            if order.od19_project_owner_id:
                res["od19_project_owner_id"] = order.od19_project_owner_id.id
        return res

    @api.depends("od19_sale_person_id")
    def _compute_od19_department_id(self):
        for wizard in self:
            employee = wizard.od19_sale_person_id.employee_id
            wizard.od19_department_id = employee.department_id or False

    def action_create_project(self):
        self.ensure_one()
        order = self.sale_order_id
        salesperson = order.user_id or self.env.user
        manager = self.od19_project_manager_id

        project_vals = {
            "name": self.name,
            "od19_project_type": self.od19_project_type,
            "od19_sale_person_id": salesperson.id,
            "partner_id": order.partner_id.id,
            "od19_responsible_person_ids": [(6, 0, manager.ids)],
        }
        if self.od19_department_id:
            project_vals["od19_department_id"] = self.od19_department_id.id
        if self.od19_project_owner_id:
            project_vals["project_owner_id"] = self.od19_project_owner_id.id
        if manager.user_id:
            project_vals["user_id"] = manager.user_id.id

        project = self.env["project.project"].create(project_vals)

        order.write(
            {
                "od19_project_id": project.id,
                "od19_project_owner_id": project.project_owner_id.id,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "res_id": order.id,
            "view_mode": "form",
            "target": "current",
        }
