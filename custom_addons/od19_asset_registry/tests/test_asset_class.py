# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestAssetClass(TransactionCase):
    """ชั้นความเป็นเจ้าของบน maintenance.equipment (od19.asset_class)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Equipment = cls.env["maintenance.equipment"]

    def test_default_class_is_customer(self):
        equipment = self.Equipment.create({"name": "Service Pump"})
        self.assertEqual(equipment.od19_asset_class, "customer")

    def test_explicit_company_class(self):
        equipment = self.Equipment.create(
            {"name": "Company Laptop", "od19_asset_class": "company"}
        )
        self.assertEqual(equipment.od19_asset_class, "company")

    def test_selection_values(self):
        selection = dict(
            self.Equipment._fields["od19_asset_class"]._description_selection(self.env)
        )
        self.assertEqual(
            set(selection),
            {"company", "customer", "third_party"},
        )
