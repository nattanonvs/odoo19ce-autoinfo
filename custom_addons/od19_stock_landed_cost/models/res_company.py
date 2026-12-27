# -*- coding: utf-8 -*-
import logging

from odoo import api, models

_logger = logging.getLogger(__name__)

# Landed cost products created for the organisation. Each entry maps a
# dedicated service product onto one of the import cost accounts that already
# exist in the Thai chart of accounts.
#   (name, expense account code, default split method)
OD19_LANDED_COST_PRODUCTS = (
    ("ค่าขนส่งนำเข้า / Import Freight", "511700", "by_current_cost_price"),
    ("อากรขาเข้า / Import Duty", "5112.03", "by_current_cost_price"),
    ("ค่าประกันภัยสินค้า / Cargo Insurance", "5112.05", "by_current_cost_price"),
)

# Corrections for the Thai translations shipped by ``stock_landed_costs``.
# ``(model, xmlid, field_name, translations)``. A ``.po`` overlay cannot fix an
# already stored translation (module terms are loaded with
# ``overwrite=False``), so the values are pushed through
# ``update_field_translations`` instead.
OD19_TH_TRANSLATIONS = (
    ("ir.model.fields", "stock_landed_costs.field_stock_landed_cost__state",
     "field_description", {"th_TH": "สถานะ"}),
    ("ir.model.fields", "stock_landed_costs.field_stock_valuation_adjustment_lines__additional_landed_cost",
     "field_description", {"th_TH": "ต้นทุนแฝงเพิ่มเติม"}),
    ("ir.model.fields", "stock_landed_costs.field_res_company__lc_journal_id",
     "field_description", {"th_TH": "สมุดรายวันต้นทุนแฝง"}),
    ("ir.model.fields", "stock_landed_costs.field_stock_landed_cost__message_needaction_counter",
     "field_description", {"th_TH": "จำนวนการดำเนินการ"}),
    ("ir.model.fields", "stock_landed_costs.field_stock_landed_cost__message_has_error_counter",
     "field_description", {"th_TH": "จำนวนข้อผิดพลาด"}),
    ("ir.model.fields", "stock_landed_costs.field_stock_landed_cost__message_has_error_counter",
     "help", {"th_TH": "จำนวนข้อความที่มีข้อผิดพลาดในการส่ง"}),
    ("ir.model.fields", "stock_landed_costs.field_product_template__landed_cost_ok",
     "help", {"th_TH": "ระบุว่าสินค้าเป็นต้นทุนแฝงหรือไม่: เมื่อได้รับใบเรียกเก็บเงินของผู้จำหน่ายแล้ว "
                       "คุณสามารถปันส่วนต้นทุนนี้ในใบเสร็จรับเงินก่อนหน้าได้"}),
    ("ir.model.fields", "stock_landed_costs.field_product_product__landed_cost_ok",
     "help", {"th_TH": "ระบุว่าสินค้าเป็นต้นทุนแฝงหรือไม่: เมื่อได้รับใบเรียกเก็บเงินของผู้จำหน่ายแล้ว "
                       "คุณสามารถปันส่วนต้นทุนนี้ในใบเสร็จรับเงินก่อนหน้าได้"}),
    ("ir.ui.view", "stock_landed_costs.view_stock_landed_cost_form",
     "arch_db", {"th_TH": {"Compute": "คำนวณ"}}),
)


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _od19_setup_landed_cost(self):
        """Idempotent setup/enablement for landed costs.

        Invoked from ``data/od19_stock_landed_cost_data.xml`` so it runs on both
        install and upgrade.
        """
        self._od19_setup_landed_cost_journal()
        self._od19_setup_landed_cost_products()
        self._od19_fix_landed_cost_translations()

    @api.model
    def _od19_setup_landed_cost_journal(self):
        """Default the landed cost journal to the inventory valuation journal."""
        for company in self.env["res.company"].search([]):
            if company.lc_journal_id:
                continue
            journal = self.env["account.journal"].search(
                [("code", "=", "STJ"), ("company_id", "=", company.id)], limit=1)
            if journal:
                company.lc_journal_id = journal

    @api.model
    def _od19_setup_landed_cost_products(self):
        """Make sure the landed cost service products exist and are flagged.

        Only missing values are filled in so manual edits are preserved.
        """
        ProductTemplate = self.env["product.template"].sudo()
        for name, account_code, split_method in OD19_LANDED_COST_PRODUCTS:
            product = ProductTemplate.search([("name", "=", name)], limit=1)
            if not product:
                product = ProductTemplate.create({
                    "name": name,
                    "type": "service",
                    "landed_cost_ok": True,
                    "split_method_landed_cost": split_method,
                })
            account = self.env["account.account"].search(
                [("code", "=", account_code), ("company_ids", "in", self.env.company.id)], limit=1)
            values = {}
            if not product.landed_cost_ok:
                values["landed_cost_ok"] = True
            if not product.split_method_landed_cost:
                values["split_method_landed_cost"] = split_method
            if account and not product.property_account_expense_id:
                values["property_account_expense_id"] = account.id
            if values:
                product.write(values)

    @api.model
    def _od19_fix_landed_cost_translations(self):
        """Overwrite the incorrect Thai terms shipped by ``stock_landed_costs``."""
        if "th_TH" not in set(self.env["res.lang"].search([("active", "=", True)]).mapped("code")):
            return
        for model_name, xmlid, field_name, translations in OD19_TH_TRANSLATIONS:
            record = self.env.ref(xmlid, raise_if_not_found=False)
            if not record:
                continue
            try:
                record.update_field_translations(field_name, translations)
            except Exception:  # noqa: BLE001 - a cosmetic fix must not break install
                _logger.warning(
                    "od19_stock_landed_cost: unable to update %s.%s", xmlid, field_name, exc_info=True)
