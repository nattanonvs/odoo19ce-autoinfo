# -*- coding: utf-8 -*-
from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAssetClassBoundary(AccountTestInvoicingCommon):
    """กันข้ามชั้น: อุปกรณ์บริการ/ของลูกค้า ห้ามเชื่อมสินทรัพย์ถาวรของบริษัท."""

    @classmethod
    def get_default_groups(cls):
        groups = super().get_default_groups()
        return groups | cls.env.ref("maintenance.group_equipment_manager")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Equipment = cls.env["maintenance.equipment"]
        asset_account = cls.company_data["default_account_assets"]
        expense_account = cls.company_data["default_account_expense"]
        cls.profile = cls.env["account.asset.profile"].create(
            {
                "name": "Test Profile - 3 Years",
                "account_asset_id": asset_account.id,
                "account_depreciation_id": asset_account.id,
                "account_expense_depreciation_id": expense_account.id,
                "account_residual_value_id": expense_account.id,
                "journal_id": cls.company_data["default_journal_misc"].id,
                "method_time": "year",
                "method_number": 3,
                "method_period": "year",
            }
        )

    def _create_asset(self, name="Company Laptop"):
        return self.env["account.asset"].create(
            {
                "name": name,
                "purchase_value": 1000.0,
                "profile_id": self.profile.id,
                "date_start": fields.Date.context_today(self.env.user),
                "company_id": self.env.company.id,
            }
        )

    def test_service_equipment_cannot_link_accounting_asset(self):
        asset = self._create_asset()
        equipment = self.Equipment.create(
            {"name": "Customer Pump", "od19_asset_class": "customer"}
        )
        with self.assertRaises(ValidationError):
            equipment.asset_id = asset.id

    def test_third_party_equipment_cannot_link_accounting_asset(self):
        asset = self._create_asset()
        equipment = self.Equipment.create(
            {"name": "Vendor Tool", "od19_asset_class": "third_party"}
        )
        with self.assertRaises(ValidationError):
            equipment.asset_id = asset.id

    def test_company_equipment_can_link_accounting_asset(self):
        asset = self._create_asset()
        equipment = self.Equipment.create(
            {"name": "Company Laptop", "od19_asset_class": "company"}
        )
        equipment.asset_id = asset.id
        self.assertEqual(equipment.asset_id, asset)

    def test_reclassify_linked_equipment_to_service_raises(self):
        asset = self._create_asset()
        equipment = self.Equipment.create(
            {
                "name": "Company Laptop",
                "od19_asset_class": "company",
                "asset_id": asset.id,
            }
        )
        with self.assertRaises(ValidationError):
            equipment.od19_asset_class = "customer"
