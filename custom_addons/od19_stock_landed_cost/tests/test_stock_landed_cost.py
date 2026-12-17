# -*- coding: utf-8 -*-
from odoo.addons.od19_stock_landed_cost.models.res_company import OD19_LANDED_COST_PRODUCTS
from odoo.tests import tagged, TransactionCase


@tagged("od19_stock_landed_cost")
class TestStockLandedCost(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.journal = cls.env["account.journal"].search(
            [("type", "=", "general"), ("company_id", "=", cls.company.id)], limit=1)
        analytic_plan = cls.env["account.analytic.plan"].search([], limit=1)
        cls.analytic_account = cls.env["account.analytic.account"].create({
            "name": "Landed Cost Analytic Test",
            "plan_id": analytic_plan.id,
        })
        cls.product = cls.env["product.template"].create({
            "name": "Landed Cost Test Product",
            "type": "service",
        }).product_variant_id

    def _create_cost(self):
        return self.env["stock.landed.cost"].create({
            "account_journal_id": self.journal.id,
            "cost_lines": [(0, 0, {
                "name": "Cost line",
                "product_id": self.product.id,
                "price_unit": 100.0,
                "split_method": "equal",
            })],
        })

    def _create_valuation_line(self, cost):
        return self.env["stock.valuation.adjustment.lines"].create({
            "cost_id": cost.id,
            "cost_line_id": cost.cost_lines.id,
            "product_id": self.product.id,
        })

    def test_analytic_distribution_field_available(self):
        self.assertIn("analytic_distribution", self.env["stock.landed.cost.lines"]._fields)

    def test_prepare_values_propagates_analytic_distribution(self):
        cost = self._create_cost()
        cost.cost_lines.analytic_distribution = {str(self.analytic_account.id): 100}
        values = self._create_valuation_line(cost)._prepare_account_move_line_values()
        self.assertEqual(
            list(values.get("analytic_distribution", {}).keys()),
            [str(self.analytic_account.id)],
        )

    def test_prepare_values_without_analytic_distribution(self):
        cost = self._create_cost()
        values = self._create_valuation_line(cost)._prepare_account_move_line_values()
        self.assertFalse(values.get("analytic_distribution"))

    def test_setup_creates_landed_cost_products(self):
        self.env["res.company"]._od19_setup_landed_cost()
        names = [name for name, _code, _split in OD19_LANDED_COST_PRODUCTS]
        products = self.env["product.template"].search([("name", "in", names)])
        self.assertEqual(set(products.mapped("name")), set(names))
        self.assertTrue(all(products.mapped("landed_cost_ok")))
        self.assertEqual(set(products.mapped("type")), {"service"})

    def test_setup_is_idempotent(self):
        names = [name for name, _code, _split in OD19_LANDED_COST_PRODUCTS]
        self.env["res.company"]._od19_setup_landed_cost()
        count = self.env["product.template"].search_count([("name", "in", names)])
        self.env["res.company"]._od19_setup_landed_cost()
        self.assertEqual(
            count, self.env["product.template"].search_count([("name", "in", names)]))

    def test_setup_translations(self):
        self.env["res.company"]._od19_setup_landed_cost()
        active = set(self.env["res.lang"].search([("active", "=", True)]).mapped("code"))
        if "th_TH" not in active:
            return
        field = self.env.ref("stock_landed_costs.field_stock_landed_cost__state")
        self.assertEqual(field.with_context(lang="th_TH").field_description, "สถานะ")
