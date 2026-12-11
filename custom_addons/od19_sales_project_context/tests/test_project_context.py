from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestProjectContext(TransactionCase):
    def setUp(self):
        super().setUp()
        self.contractor = self.env["res.partner"].create(
            {
                "name": "Main Contractor",
                "is_company": True,
                "od19_is_contractor": True,
            }
        )
        self.owner = self.env["res.partner"].create(
            {
                "name": "Project Owner",
                "is_company": True,
                "od19_is_project_owner": True,
            }
        )
        self.customer = self.env["res.partner"].create(
            {
                "name": "Commercial Customer",
                "is_company": True,
                "email": "customer@example.com",
                "od19_is_commercial_customer": True,
            }
        )

    def _create_project(self, name, owner=None, contractor=None, job_no=None):
        vals = {
            "name": name,
            "job_no": job_no or f"JOB-{name[:4].upper()}-001",
        }
        if owner:
            vals["project_owner_id"] = owner.id
        if contractor:
            vals["contractor_ids"] = [(6, 0, contractor.ids)]
        return self.env["project.project"].create(vals)

    def test_sale_order_requires_project_context_consistency(self):
        project = self._create_project("Airport Expansion", owner=self.owner)

        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
                "od19_project_id": project.id,
                "od19_project_owner_id": self.owner.id,
            }
        )

        self.assertEqual(
            order.od19_project_id.project_owner_id, order.od19_project_owner_id
        )

    def test_project_owner_mismatch_is_blocked(self):
        project = self._create_project("Hospital Retrofit", owner=self.owner)
        another_owner = self.env["res.partner"].create(
            {"name": "Another Owner"}
        )

        with self.assertRaises(ValidationError):
            self.env["sale.order"].create(
                {
                    "partner_id": self.customer.id,
                    "od19_sale_mode": "one_time",
                    "od19_project_id": project.id,
                    "od19_project_owner_id": another_owner.id,
                }
            )

    def test_project_owner_role_is_enforced_at_model_level(self):
        """Project owner role is validated on the model, not only via the view
        domain, so imports and automated flows cannot bypass the rule."""
        not_an_owner = self.env["res.partner"].create(
            {"name": "Not An Owner", "is_company": True}
        )

        with self.assertRaises(ValidationError):
            self.env["sale.order"].create(
                {
                    "partner_id": self.customer.id,
                    "od19_sale_mode": "one_time",
                    "od19_project_owner_id": not_an_owner.id,
                }
            )

    def test_sale_order_accepts_any_partner_for_core_compatibility(self):
        """Core Odoo modules create sale orders with regular partners.

        Partner role validation is enforced at the view level (domain on
        partner_id), not at the model level, to preserve core compatibility.
        """
        regular_partner = self.env["res.partner"].create(
            {"name": "Regular Partner", "is_company": True}
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": regular_partner.id,
                "od19_sale_mode": "one_time",
            }
        )
        self.assertEqual(order.partner_id, regular_partner)

    def test_onchange_project_sets_project_owner(self):
        project = self._create_project("Onchange Project", owner=self.owner)
        order = self.env["sale.order"].new(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
            }
        )
        order.od19_project_id = project
        order._onchange_od19_project_id()
        self.assertEqual(order.od19_project_owner_id, self.owner)

    def test_onchange_project_fills_core_project_field(self):
        """Selecting a Linked Project must carry the same project into the core
        billable project_id field shown in the "Other Info" tab."""
        project = self._create_project("Other Info Project", owner=self.owner)
        order = self.env["sale.order"].new(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
            }
        )
        order.od19_project_id = project
        order._onchange_od19_project_id()
        self.assertEqual(order.project_id, project)

    def test_onchange_clearing_project_clears_core_project_field(self):
        project = self._create_project("Cleared Project", owner=self.owner)
        order = self.env["sale.order"].new(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
                "od19_project_id": project.id,
                "project_id": project.id,
            }
        )
        order.od19_project_id = False
        order._onchange_od19_project_id()
        self.assertFalse(order.project_id)

    # ------------------------------------------------------------------
    # B7 - Project cost & profit analysis before quoting
    # ------------------------------------------------------------------

    def _create_sale_order(self, project=None):
        vals = {
            "partner_id": self.customer.id,
            "od19_sale_mode": "one_time",
        }
        if project:
            vals["od19_project_id"] = project.id
        return self.env["sale.order"].create(vals)

    def _setup_analytic_accounts(self):
        company = self.env.company
        income = self.env["account.account"].search(
            [
                ("account_type", "=", "income"),
                ("company_ids", "in", company.id),
            ],
            limit=1,
        )
        expense = self.env["account.account"].search(
            [
                ("account_type", "=", "expense"),
                ("company_ids", "in", company.id),
            ],
            limit=1,
        )
        counter = self.env["account.account"].search(
            [
                ("account_type", "=", "asset_current"),
                ("company_ids", "in", company.id),
            ],
            limit=1,
        )
        return income, expense, counter

    def _post_analytic_entry(self, project, account, balance, counter):
        """Post a two-line entry with 100% analytic distribution on project."""
        move = self.env["account.move"].create(
            {
                "move_type": "entry",
                "date": fields.Date.to_date("2026-06-15"),
                "line_ids": [
                    (
                        0,
                        0,
                        {
                            "name": "analytic line",
                            "account_id": account.id,
                            "debit": balance if balance > 0 else 0.0,
                            "credit": -balance if balance < 0 else 0.0,
                            "analytic_distribution": {
                                str(project.account_id.id): 100
                            },
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "name": "counter line",
                            "account_id": counter.id,
                            "debit": -balance if balance < 0 else 0.0,
                            "credit": balance if balance > 0 else 0.0,
                        },
                    ),
                ],
            }
        )
        move.action_post()
        return move

    def test_action_open_project_pnl_analysis_returns_wizard_action(self):
        project = self._create_project("Analysis Project", owner=self.owner)
        order = self._create_sale_order(project=project)
        action = order.action_open_project_pnl_analysis()
        self.assertEqual(action["res_model"], "od19.sale.order.pnl.analysis")
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["context"]["default_sale_order_id"], order.id)

    def test_pnl_analysis_wizard_computes_project_margin(self):
        project = self._create_project("Margin Project", owner=self.owner)
        income, expense, counter = self._setup_analytic_accounts()
        self._post_analytic_entry(project, income, -1000.0, counter)
        self._post_analytic_entry(project, expense, 400.0, counter)
        order = self._create_sale_order(project=project)

        wizard = self.env["od19.sale.order.pnl.analysis"].create(
            {
                "sale_order_id": order.id,
                "date_from": fields.Date.to_date("2026-01-01"),
                "date_to": fields.Date.to_date("2026-12-31"),
            }
        )
        self.assertAlmostEqual(wizard.revenue, 1000.0, 2)
        self.assertAlmostEqual(wizard.cost, 400.0, 2)
        self.assertAlmostEqual(wizard.gross_margin, 600.0, 2)
        self.assertAlmostEqual(wizard.margin_percent, 60.0, 2)
        self.assertTrue(wizard.has_analytic)

    def test_pnl_analysis_wizard_without_project_shows_note(self):
        order = self._create_sale_order()
        wizard = self.env["od19.sale.order.pnl.analysis"].create(
            {"sale_order_id": order.id}
        )
        self.assertFalse(wizard.project_id)
        self.assertEqual(wizard.revenue, 0.0)
        self.assertTrue(wizard.note)

    def test_pnl_analysis_default_get_from_context(self):
        project = self._create_project("Context Project", owner=self.owner)
        order = self._create_sale_order(project=project)
        wizard = (
            self.env["od19.sale.order.pnl.analysis"]
            .with_context(default_sale_order_id=order.id)
            .create({})
        )
        self.assertEqual(wizard.sale_order_id, order)

    # ------------------------------------------------------------------
    # Search: find orders by the linked project / job number
    # ------------------------------------------------------------------

    def test_search_view_targets_linked_project_and_job_no(self):
        """The "Project" search card must filter the real link
        (od19_project_id) instead of the billable project_id, which is empty
        on every order in this deployment, and the job number must be exposed
        as its own search field.
        """
        arch = self.env.ref("sale.view_sales_order_filter").get_combined_arch()
        self.assertIn('name="od19_project_id"', arch)
        self.assertIn('name="od19_job_no"', arch)
        self.assertNotIn('name="project_id"', arch)

    def test_form_header_shows_name_and_job_no_apart(self):
        """The header "Customer Project" shows the project name only (via the
        od19_project_name_only context key) while the job number is a separate
        read-only field, so "(Job No) Name" is not duplicated across the form.
        """
        arch = self.env.ref("sale.view_order_form").get_combined_arch()
        self.assertIn("od19_project_name_only", arch)
        self.assertIn('name="od19_job_no"', arch)

    def test_order_found_by_project_job_number(self):
        """Regression for the empty-list bug: filtering the "Project" card
        with a job number must return the order, because the project is
        searchable by job number (_rec_names_search).
        """
        project = self._create_project("Harbour Bridge", owner=self.owner)
        order = self._create_sale_order(project=project)
        self.assertIn(
            order,
            self.env["sale.order"].search(
                [("od19_project_id", "ilike", project.job_no)]
            ),
        )

    def test_order_found_by_job_no_field(self):
        """The dedicated "Job Number" search field (od19_job_no, a searchable
        non-stored related field) finds orders by job number.
        """
        project = self._create_project("Harbour Bridge", owner=self.owner)
        order = self._create_sale_order(project=project)
        self.assertIn(
            order,
            self.env["sale.order"].search(
                [("od19_job_no", "ilike", project.job_no)]
            ),
        )

    # ------------------------------------------------------------------
    # Sale Projects menu: search by Job Number / Analytic Account
    # ------------------------------------------------------------------

    def test_sale_projects_search_exposes_job_no_and_analytic(self):
        """The "Sale Projects" action must use a search view that exposes the
        Job Number and the Analytic Account. The core project search only
        offered the plain project name, so typing a value such as JB26
        returned an empty list.
        """
        action = self.env.ref(
            "od19_sales_project_context.action_od19_sales_project"
        )
        self.assertTrue(
            action.search_view_id,
            "The Sale Projects action must set an explicit search_view_id.",
        )
        arch = action.search_view_id.get_combined_arch()
        self.assertIn('name="job_no"', arch)
        self.assertIn('name="account_id"', arch)

    # ------------------------------------------------------------------
    # Linked Project -> analytic distribution on lines (ported from v15
    # customer_project -> analytic_account_id behaviour)
    # ------------------------------------------------------------------

    def _create_product(self):
        return self.env["product.product"].create(
            {"name": "Consulting Service", "list_price": 100.0}
        )

    def _create_order_with_line(self, product, analytic_distribution=None):
        line_vals = {"product_id": product.id, "product_uom_qty": 1.0}
        if analytic_distribution:
            line_vals["analytic_distribution"] = analytic_distribution
        return self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
                "order_line": [(0, 0, line_vals)],
            }
        )

    def test_linked_project_exposes_project_analytic_at_header(self):
        project = self._create_project("Header Analytic", owner=self.owner)
        order = self._create_sale_order(project=project)
        self.assertTrue(project.account_id)
        self.assertEqual(order.od19_analytic_account_id, project.account_id)

    def test_linked_project_fills_analytic_on_lines(self):
        project = self._create_project("Fill Analytic", owner=self.owner)
        product = self._create_product()
        order = self._create_order_with_line(product)
        order.od19_project_id = project.id

        self.assertTrue(project.account_id)
        self.assertEqual(
            order.order_line.analytic_distribution,
            {str(project.account_id.id): 100},
        )

    def test_linked_project_overwrites_existing_line_analytic(self):
        """Selecting a Linked Project overwrites the analytic on every line,
        matching the Odoo 15 behaviour."""
        project = self._create_project("Overwrite Analytic", owner=self.owner)
        product = self._create_product()
        other_analytic = self.env["account.analytic.account"].create(
            {
                "name": "Other Analytic",
                "plan_id": project.account_id.plan_id.id,
            }
        )
        order = self._create_order_with_line(
            product, {str(other_analytic.id): 100}
        )
        self.assertEqual(
            order.order_line.analytic_distribution,
            {str(other_analytic.id): 100},
        )

        order.od19_project_id = project.id
        self.assertEqual(
            order.order_line.analytic_distribution,
            {str(project.account_id.id): 100},
        )
