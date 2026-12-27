from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.depends(
        "order_id.partner_id",
        "product_id",
        "order_id.project_id",
        "order_id.od19_project_id",
    )
    def _compute_analytic_distribution(self):
        """Book every line to the linked project's analytic account.

        Mirrors the Odoo 15 behaviour where the sale order carried a single
        analytic account (``customer_project.analytic_account_id``): selecting
        a Linked Project stamps its analytic on all product lines and
        overwrites whatever was there before. Kept as a compute so lines added
        after the project is chosen are filled too.
        """
        super()._compute_analytic_distribution()
        for line in self:
            if line.display_type:
                continue
            project = line.order_id.od19_project_id
            if project and project.account_id:
                line.analytic_distribution = {
                    str(project.account_id.id): 100
                }
