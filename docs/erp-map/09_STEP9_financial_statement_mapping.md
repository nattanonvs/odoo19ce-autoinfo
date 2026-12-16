# ERP End-to-End Module Relationship Map — STEP 9: Financial Statement Mapping

> สถานะเอกสาร: **Active / Working** (STEP 9 เท่านั้น)
> ต่อจาก: [08_STEP8_accounting_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/08_STEP8_accounting_impact.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Odoo 19.0.1.3 CE
> หลักการ: ทุก mapping ดึงจาก DB จริง (`res_company`, `account_tax_repartition_line`, `account_account_tag`, `account_report`) — ไม่เดา

## 1. วิธีการ (Method)

STEP 9 ไล่จาก "บรรทัดบัญชี" ไปสู่ "บรรทัดงบการเงิน" และหาที่มาของบัญชี (default resolution):

```
account.move.line → account_account (account_type) → งบการเงิน (P&L / BS)
                  → account_account_tag → รายงาน (Cash Flow / ภ.พ.30 / PND)
Default account resolution: res_company → product.category → product → partner
```

## 2. Default Account Resolution (ที่มาของบัญชี) — 4 ชั้น

Odoo 19 resolve บัญชีเริ่มต้นเป็นชั้น ๆ (เจาะจงมาก → ทั่วไป). ตรวจจาก DB:

| ชั้น | ที่เก็บ | Field | ค่าจริงใน DB | สถานะ |
|---|---|---|---|---|
| **Company (income/expense)** | `res_company` | `income_account_id` / `expense_account_id` | income = **411100**, expense = **511100** | VERIFIED |
| **Product Category** | `product_category` | `property_account_income_categ_id` / `property_account_expense_categ_id` | **ว่างทั้งหมด** (NULL) | EMPTY |
| **Product Template** | `product_template` | `property_account_income_id` / `property_account_expense_id` | มี field (jsonb) | PARTIAL |
| **Partner (AR/AP)** | `res_partner` | `property_account_receivable_id` / `property_account_payable_id` | มี field (jsonb) | PARTIAL |
| **Stock Valuation** | `res_company` | `account_stock_valuation_id` | (ว่าง) | EMPTY |
| **Tax เริ่มต้น** | `res_company` | `account_sale_tax_id` / `account_purchase_tax_id` | มี field | PARTIAL |

> **ข้อค้นพบ Odoo 19:** property field ย้ายจากตาราง `ir_property` (ไม่มีแล้ว) → เก็บเป็น **jsonb column บนโมเดลเอง** หรืออยู่ใน `properties_base_definition` · `product_category.name` เป็น varchar (ไม่ใช่ jsonb)

**Custom company-level default accounts (od19_*) — ประกาศในโค้ด แต่ยังว่างใน DB:**

| column | ความหมาย | ค่าใน DB |
|---|---|---|
| `od19_vat_input_account_id` | บัญชีภาษีซื้อเริ่มต้น | (NULL) |
| `od19_vat_output_account_id` | บัญชีภาษีขายเริ่มต้น | (NULL) |
| `od19_vat_refund_account_id` | บัญชีภาษีขอคืน | (NULL) |
| `od19_vat_settlement_account_id` | บัญชีชำระภาษี | (NULL) |
| `od19_wht_settlement_account_id` | บัญชีนำส่งหัก ณ ที่จ่าย | (NULL) |
| `od19_deferred_tax_{asset,expense,liability}_account_id` | ภาษีรอตัดบัญชี (DTA/DTE/DTL) | (NULL) |
| `od19_doubtful_debt_{allowance,expense}_account_id` | ค่าเผื่อหนี้สงสัยจะสูญ | (NULL) |
| `od19_stock_valuation_adjustment_account_id` | ปรับมูลค่าสต๊อก | (NULL) |
| `od19_stock_revaluation_account_id` | (jsonb) revalue สต๊อก | (jsonb) |

> → ยืนยันว่ามี **28 custom default-account hook** ที่โค้ด custom ต่อเข้ากับ engine บัญชี (หาที่ตั้งค่าจริงได้ในหน้า Settings — ที่นี่ปล่อยว่าง)

## 3. Tax Repartition Line → Account (ภาษีลงบัญชีใด) — หลักฐานจริง

`account_tax_repartition_line.account_id` บอกว่าภาษีแต่ละตัวลงบัญชีใด (90 repartition rows) → [step9_tax_account_mapping.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_tax_account_mapping.csv)

| ภาษี | ฝั่ง | repartition_type | บัญชีปลายทาง (code) | account_type |
|---|---|---|---|---|
| **VAT 7%** | sale | tax | **213200** Output VAT | liability_current |
| **VAT 7%** | purchase | tax | **114200** Input VAT | asset_current |
| VAT 7% (Reverse Charge PP36) | purchase | tax | 213200 (out) + 114200 (in) | liability_current + asset_current |
| VAT 7% (Non-Deductible) | purchase | tax | (ไม่มี account) | → ลงเป็นต้นทุน (expense) |
| SBT 3% / Local 0.3% | sale | tax | (ไม่มี account) | → ลงเป็นค่าใช้จ่ายภาษี |
| WHT ฝั่งขาย (WH T/A/S/R) | sale | tax | **114300** WHT Creditable | asset_current |
| WHT ฝั่งซื้อ (WH P A/S/T/R) | purchase | tax | **213301** Tax Withheld — PND 3 | liability_current |
| WHT ฝั่งซื้อ (WH C A/S/T/R) | purchase | tax | **213302** Tax Withheld — PND 53 | liability_current |

**บัญชีภาษีหลัก (ยืนยันจาก DB):**

| code | name (en) | account_type |
|---|---|---|
| 114200 | Input VAT | asset_current |
| 114300 | WHT Creditable | asset_current |
| 213200 | Output VAT | liability_current |
| 213301 | Tax Withheld - PND 3 | liability_current |
| 213302 | Tax Withheld - PND 53 | liability_current |

> **C:** ภาษีในระบบนี้ implement ผ่าน `account_tax_repartition_line` (ไม่ใช่ company default) → นี่คือกลไกจริงที่ทำให้ VAT/WHT ลงบัญชี

## 4. Account Type → งบการเงิน (P&L vs Balance Sheet)

15 `account_type` map เข้ากลุ่มงบ:

| account_type | กลุ่มงบ | จำนวนบัญชี |
|---|---|---|
| income, income_other, expense, expense_direct_cost, expense_depreciation | **Profit & Loss (P&L)** | 240 |
| asset_receivable, asset_cash, asset_current, asset_non_current, asset_fixed | **Balance Sheet — สินทรัพย์** | 143 |
| liability_payable, liability_current, liability_non_current | **Balance Sheet — หนี้สิน** | 68 |
| equity, equity_unaffected | **Balance Sheet — ส่วนของเจ้าของ** | 13 |

## 5. Account Tag → รายงานบริหาร/ภาษี — หลักฐานจริง

`account_account_tag` = **29 tags** (16 accounts-applicability + 13 taxes-applicability) → [step9_account_tags.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_account_tags.csv)

**A. Cash Flow / EBITDA tags (accounts) — 94 account links:**

| tag | n_accounts |
|---|---|
| EBITDA / Working Capital | 66 |
| EBITDA / CAPEX (Fixed Asset Additions) | 9 |
| EBITDA / Financial Debt | 6 |
| EBITDA / Exceptional Expense / Income (Below EBITDA) | 4 / 4 |
| EBITDA / Interest Expense / Income | 3 / 1 |
| EBITDA / Taxes | 1 |
| EBITDA / M&A Adj / Normalization, Financing/Investing/Operating Activities | 0 |

> ตัวอย่างจริง: CAPEX tag ผูกกับบัญชี `1311.00`–`1317` (สินทรัพย์ถาวร) · Taxes tag ผูกกับ `5420.01`

**B. Tax tags (taxes) — โครงสร้าง ภ.พ.30 + PND:**

| tag | ใช้กับ |
|---|---|
| 1. Sales amount / 2. Less sales 0% / 3. Less exempted sales | ฐานภาษีขาย |
| 5. Output tax | ภาษีขาย |
| 6. Purchase amount…deductible / 7. Input tax | ภาษีซื้อ |
| 10. Excess tax carried forward | ภาษีเครดิตยกมา |
| Income PND3 / PND53, PND3 / PND53, SUR3 / SUR53 | หัก ณ ที่จ่าย (เงินได้/นำส่ง/เงินเพิ่ม) |

## 6. รายงานที่ define ใน DB (`account_report`)

| id | report | หมายเหตุ |
|---|---|---|
| 1 | Generic Tax report | แม่แบบ |
| 2 | Group by: Account > Tax | มุมมอง |
| 3 | Group by: Tax > Account | มุมมอง |
| 4 | **Tax Report** | โครงสร้าง ภ.พ.30 (24 lines: Output/Input/Net tax) |
| 5 | **PND53** | ใบนำส่งหัก ณ ที่จ่าย (นิติบุคคล) |
| 6 | **PND3** | ใบนำส่งหัก ณ ที่จ่าย (บุคคลธรรมดา) |

> **ข้อสังเกต:** ใน DB นี้ไม่มี report "Profit & Loss" / "Balance Sheet" ในตาราง `account_report` → งบการเงินมาตรฐาน (P&L/BS) มาจาก `account_reports` (Enterprise) หรือ localization เสริม · CE ที่ติดตั้งมีเฉพาะรายงานภาษี

## 7. Fixed Asset Depreciation Account Map

`account_asset_profile` = **41 profiles**. คอลัมน์บัญชี:

| column | ความหมาย |
|---|---|
| `account_asset_id` | บัญชีสินทรัพย์ |
| `account_depreciation_id` | บัญชีค่าเสื่อมสะสม |
| `account_expense_depreciation_id` | บัญชีค่าเสื่อมราคา (expense) |
| `account_plus_value_id` / `account_min_value_id` / `account_residual_value_id` | กำไร/ขาดทุนจำหน่าย, มูลค่าคงเหลือ |

> **ข้อมูลเดโม:** profile ทั้งหมดชี้บัญชี `111100` เหมือนกัน (ข้อมูลตั้งต้น ไม่ใช่ค่าที่ใช้งานจริง) → mapping นี้เป็น **PARTIAL** (โครงสร้างยืนยัน · ค่าจริงเป็นเดโม)

## 8. Findings (STEP 9)

| # | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| 1 | Default income/expense account = 411100 / 511100 (company level) | `res_company` | VERIFIED |
| 2 | VAT/WHT ลงบัญชีผ่าน tax repartition (213200/114200/114300/213301/213302) | `account_tax_repartition_line` | VERIFIED |
| 3 | 28 custom default-account hook (od19_*) ประกาศในโค้ด แต่ว่างใน DB | `res_company` columns | PARTIAL |
| 4 | ไม่มี P&L/BS ใน `account_report` (มีเฉพาะ Tax/PND) | `account_report` | VERIFIED |
| 5 | Cash Flow/EBITDA tags 8 ตัว (94 links) drive รายงานบริหาร | `account_account_account_tag` | VERIFIED |
| 6 | Product category default accounts ว่างทั้งหมด | `product_category` | EMPTY |
| 7 | Asset profile accounts เป็นเดโม (ชี้ 111100 ทั้งหมด) | `account_asset_profile` | PARTIAL |

## 9. Unverified / Missing Info

| # | ประเด็น | ต้องทำ |
|---|---|---|
| 1 | งบ P&L / Balance Sheet ที่จัดวางจริง (Enterprise report template) | STEP 12 / ตรวจ module `account_reports` |
| 2 | ค่า company default ของ od19_vat_* / od19_wht_settlement จริง | ตรวจ Settings ใน UI |
| 3 | Product-level default account (product.template jsonb values) | join product_template |
| 4 | Partner AR/AP account override | join res_partner jsonb |
| 5 | Tax tag ที่ผูกกับ account จริง (ส่วนใหญ่ tag อยู่บน repartition) | STEP 11 (Tax Impact) |
| 6 | Analytic distribution → analytic account (5 lines) | STEP 9/10 |

## 10. Confirmed Mapping (STEP 9)

| ID | ความสัมพันธ์ | หลักฐาน |
|---|---|---|
| C1 | income=411100, expense=511100 (company 1) | `res_company` |
| C2 | Output VAT → 213200 · Input VAT → 114200 | `account_tax_repartition_line` |
| C3 | WHT Creditable → 114300 · PND3 → 213301 · PND53 → 213302 | `account_tax_repartition_line` |
| C4 | 15 account_type → P&L (240) + BS (224) | `account_account` |
| C5 | 29 tags: 8 EBITDA/cashflow + 13 tax (ภ.พ.30/PND) | `account_account_tag` |
| C6 | รายงานใน DB: Tax Report / PND3 / PND53 (ไม่มี P&L/BS) | `account_report` |
| C7 | 28 custom default-account hook (od19_*) ใน `res_company` | `information_schema.columns` |

## 11. แผน STEP 10: Security / Internal Control Mapping

1. Custom `res.groups` + `ir.model.access` (ACL) ต่อ custom model
2. `ir.rule` (record rules) — บริษัท/สาขา/ผู้ใช้
3. Menu ที่ซ่อนด้วย `groups_id` (ค้างจาก STEP 4)
4. Field-level `groups` บน view (from STEP 5/6)

---

## ภาคผนวก: ไฟล์ข้อมูล (data)

- [step9_tax_account_mapping.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_tax_account_mapping.csv) — ภาษี × repartition × บัญชี (90 rows)
- [step9_account_tags.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_account_tags.csv) — 29 tags × จำนวนบัญชี
- [step9_asset_profile_accounts.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_asset_profile_accounts.csv) — 41 asset profiles × บัญชี
- [step8_account_type_map.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_account_type_map.csv) — account_type → จำนวนบัญชี
