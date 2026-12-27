from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestSaleProjectQuickCreate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.customer = cls.env["res.partner"].create(
            {
                "name": "Quick Create Customer",
                "is_company": True,
                "email": "qc-customer@example.com",
                "od19_is_commercial_customer": True,
            }
        )
        # Sale project job numbers are built from the salesperson sequence.
        cls.sequence = cls.env["ir.sequence"].create(
            {
                "name": "Test Sale Project Job No.",
                "code": "od19.test.sale.project.job",
                "prefix": "JS",
                "padding": 4,
                "company_id": cls.company.id,
            }
        )
        cls.env.user.project_sale_sequence_id = cls.sequence
        # A project manager employee linked to a user, to check both bindings.
        cls.manager_user = cls.env["res.users"].create(
            {
                "name": "QC Manager",
                "login": "qc_manager_od19",
                "email": "qc-manager@example.com",
                "company_id": cls.company.id,
            }
        )
        cls.manager_employee = cls.env["hr.employee"].create(
            {
                "name": "QC Manager",
                "user_id": cls.manager_user.id,
                "company_id": cls.company.id,
            }
        )
        # The wizard defaults the project manager to the current user's
        # employee; make sure the current user has one so the required
        # field is populated without extra input.
        if not cls.env.user.employee_id:
            cls.env["hr.employee"].create(
                {
                    "name": cls.env.user.name,
                    "user_id": cls.env.user.id,
                    "company_id": cls.company.id,
                }
            )

    def _create_order(self):
        return self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "od19_sale_mode": "one_time",
            }
        )

    def _wizard(self, order, **vals):
        base = {
            "sale_order_id": order.id,
            "name": "Quick Created Project",
            "od19_project_type": "sale",
            "od19_project_manager_id": self.manager_employee.id,
        }
        base.update(vals)
        return self.env["od19.sale.project.quick.create"].create(base)

    def test_action_open_quick_create_returns_wizard_action(self):
        order = self._create_order()
        action = order.action_open_project_quick_create()
        self.assertEqual(action["res_model"], "od19.sale.project.quick.create")
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["context"]["default_sale_order_id"], order.id)

    def test_wizard_creates_project_and_links_to_order(self):
        order = self._create_order()
        wizard = self._wizard(order)
        wizard.action_create_project()

        project = order.od19_project_id
        self.assertTrue(project)
        self.assertEqual(project.name, "Quick Created Project")
        self.assertEqual(project.od19_project_type, "sale")
        self.assertTrue(project.job_no, "Job number should be generated")
        self.assertTrue(project.account_id, "Analytic account should be created")
        self.assertEqual(project.partner_id, self.customer)
        self.assertEqual(project.od19_sale_person_id, self.env.user)

    def test_wizard_sets_project_end_user_from_input(self):
        owner = self.env["res.partner"].create(
            {
                "name": "Wizard End User",
                "is_company": True,
                "od19_is_project_owner": True,
            }
        )
        order = self._create_order()
        wizard = self._wizard(order, od19_project_owner_id=owner.id)
        wizard.action_create_project()

        project = order.od19_project_id
        self.assertEqual(project.project_owner_id, owner)
        self.assertEqual(order.od19_project_owner_id, owner)

    def test_wizard_defaults_end_user_from_order(self):
        owner = self.env["res.partner"].create(
            {
                "name": "Order End User",
                "is_company": True,
                "od19_is_project_owner": True,
            }
        )
        order = self._create_order()
        order.od19_project_owner_id = owner
        wizard = (
            self.env["od19.sale.project.quick.create"]
            .with_context(default_sale_order_id=order.id)
            .create({"name": "Owner Default Project"})
        )
        self.assertEqual(wizard.od19_project_owner_id, owner)

    def test_project_manager_binds_to_user_and_responsible_persons(self):
        order = self._create_order()
        wizard = self._wizard(order)
        wizard.action_create_project()

        project = order.od19_project_id
        self.assertEqual(project.user_id, self.manager_user)
        self.assertIn(self.manager_employee, project.od19_responsible_person_ids)

    def test_project_manager_defaults_to_current_user(self):
        if not self.env.user.employee_id:
            self.env["hr.employee"].create(
                {"name": "Current User", "user_id": self.env.uid,
                 "company_id": self.company.id}
            )
        order = self._create_order()
        wizard = self.env["od19.sale.project.quick.create"].create(
            {"sale_order_id": order.id, "name": "Defaults Project"}
        )
        self.assertEqual(wizard.od19_project_manager_id, self.env.user.employee_id)

    def test_default_get_from_context(self):
        order = self._create_order()
        wizard = (
            self.env["od19.sale.project.quick.create"]
            .with_context(default_sale_order_id=order.id)
            .create({"name": "Context Project"})
        )
        self.assertEqual(wizard.sale_order_id, order)

    def test_name_search_finds_project_by_job_no(self):
        project = self.env["project.project"].create(
            {"name": "Searchable Project", "job_no": "JDEV26-9001"}
        )
        results = dict(self.env["project.project"].name_search("JDEV26-9001"))
        self.assertIn(project.id, results)
        self.assertIn("JDEV26-9001", results[project.id])
        self.assertIn("Searchable Project", results[project.id])

    def test_name_search_partial_job_no(self):
        project = self.env["project.project"].create(
            {"name": "Partial Project", "job_no": "JDEV26-9002"}
        )
        results = dict(self.env["project.project"].name_search("9002"))
        self.assertIn(project.id, results)
