# ERP End-to-End Module Relationship Map — STEP 8: Accounting Impact Mapping

> สถานะเอกสาร: **Active / Working** (STEP 8 เท่านั้น)
> ต่อจาก: [07_STEP7_document_flow.md](file:///c:/odoo-dev/odoo19/docs/erp-map/07_STEP7_document_flow.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Odoo 19.0.1.3 CE
> หลักการ: ทุกตัวเลขดึงจาก DB จริง (`account_account`, `account_move`, `account_move_line`, `account_tax`, `ir_model_fields`) — ไม่วาดจากความเข้าใจธุรกิจล้วน

## 1. วิธีการ (Method)

STEP 8 ตอบคำถาม "เอกสารแต่ละใบกระทบบัญชีอย่างไร" โดยไล่ 4 ชั้น:

```
Document (STEP 7) → account.move (move_type) → account.move.line → account_account (account_type) → งบการเงิน
                                            ↘ account_tax (VAT/WHT/SBT) → ภาษีนำส่ง (STEP 11)
```

**ข้อค้นพบเชิง Schema ที่ต่างจาก Odoo เวอร์ชันก่อน (ยืนยันจาก DB):**

| ประเด็น | Odoo ≤17 | Odoo 19 (ที่พบจริง) | หลักฐาน |
|---|---|---|---|
| รหัสบัญชีใน `account_account` | คอลัมน์ `code` | **ไม่มีคอลัมน์ `code`** — เก็บใน `code_store` (jsonb key = company id) | `information_schema.columns` |
| ภาษีต่อบรรทัดใน `account_move_line` | คอลัมน์ `tax_ids` | **ไม่มี `tax_ids`** — ใช้ `tax_line_id` / `tax_group_id` + ตาราง link `account_move_line_account_tax_rel` | `information_schema.columns` + `information_schema.tables` |

> หมายเหตุ: DB `odoo19_pdev` เป็น DB เดโม/ตั้งต้น → ข้อมูลธุรกิจเบา (posted entries เพียง 51 ใบ, มีบรรทัดที่ผูกภาษีเพียง 3 บรรทัด, WHT config ว่าง) จึงยืนยัน **โครงสร้าง** ได้ครบ แต่ยืนยัน **ตัวอย่างโพสต์จริง** ได้น้อย — จุดนี้ระบุเป็น PARTIAL ในหัวข้อ 9

## 2. ภาพรวมผลกระทบทางบัญชี (Accounting Impact Overview)

จำแนก custom module ตามระดับผลกระทบทางบัญชี (จาก `ir_model_fields`):

| ระดับ | นิยาม | จำนวนโมดูล | หลักฐาน |
|---|---|---|---|
| **Direct** | define/extend model ในตระกูล `account.*` (สร้าง/แก้ journal entry, tax, asset) | **22** | [step8_custom_accounting_surface.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_custom_accounting_surface.csv) |
| **Indirect** | custom model (non-`account.*`) ที่มี m2o → `account.move` / `account.account` / `account.tax` | **20 models** | [step8_custom_obj_to_accounting.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_custom_obj_to_accounting.csv) |
| **None** | ไม่พบ field/relation สู่ `account.*` | ที่เหลือ | — |

**22 โมดูลที่กระทบบัญชีโดยตรง (Direct):**

| module | accounting model | n_fields |
|---|---|---|
| od19_accounting_advance | account.advance | 49 |
| od19_accounting_cheque | account.cheque / account.cheque.book / account.payment / account.payment.method | 55/15/6/2 |
| od19_accounting_features | account.move / account.bank.statement.line / account.payment / account.payment.register | 9/7/15/2 |
| od19_accounting_payment_voucher_reports | account.payment / account.move / account.bank.statement.line / account.payment.register | 27/5/3/3 |
| od19_accounting_bring_forward | account.move / account.bank.statement.line / account.payment / account.asset | 7/5/4/3 |
| od19_accounting_dncn | account.move / account.bank.statement.line / account.move.line / account.move.dncn.reason | 9/7/3/9 |
| od19_accounting_operational_closure | account.move / account.bank.statement.line | 5/3 |
| od19_accounting_prepayment | account.payment / account.move / account.bank.statement.line | 5/3/1 |
| od19_accounting_payment_fee | account.payment | 6 |
| od19_accounting_analytic_require | account.move | 2 |
| od19_asset_disposal | account.asset / account.move / account.move.line | 8/2/3 |
| od19_currency_rate_bot | account.move / account.bank.statement.line / account.payment | 7/5/7 |
| od19_document_pull | account.move.line / account.move / account.bank.statement.line | 5/3/1 |
| od19_etax_invoice | account.move / account.bank.statement.line | 6/4 |
| od19_thai_tax_reports | account.move / account.move.line / account.bank.statement.line / account.tax / account.withholding.tax | 3/3/1/2/3 |
| od19_hr_expense_enhanced | account.payment | 9 |
| od19_sales_retention | account.move / account.bank.statement.line | 3/1 |
| od19_sales_contract_core | account.move / account.bank.statement.line | 3/1 |
| od19_sales_customer_risk_gate | account.payment.term | 3 |
| od19_sale_wizards | account.move / account.bank.statement.line | 5/3 |
| od19_project_analytic | account.analytic.account | 3 |
| od19_project_timesheet_billing | account.analytic.line | 3 |

## 3. ผังบัญชี (Chart of Accounts) — หลักฐานจริง

`account_account` active ทั้งหมด = **464 บัญชี** (ทุกบัญชีมีรหัสใน `code_store`) · จำแนกตาม `account_type` (15 ประเภท):

| account_type | n_accounts | ความหมาย / กลุ่มงบ | ตัวอย่างรหัส (จาก code_store) |
|---|---|---|---|
| expense | 155 | ค่าใช้จ่าย (P&L) | — |
| asset_current | 51 | สินทรัพย์หมุนเวียน (BS) | — |
| liability_current | 44 | หนี้สินหมุนเวียน (BS) | — |
| asset_fixed | 42 | สินทรัพย์ถาวร (BS) | — |
| expense_direct_cost | 32 | ต้นทุนขาย/บริการ (P&L) | — |
| asset_cash | 23 | เงินสดและเงินฝาก (BS) | `111100` เงินสด, `111200` เงินฝากกระแสรายวัน, `1112.01` Kbank 609-1-00004-9 |
| income | 20 | รายได้ (P&L) | — |
| expense_depreciation | 19 | ค่าเสื่อมราคา (P&L) | — |
| liability_payable | 18 | เจ้าหนี้การค้า (BS) | — |
| asset_non_current | 16 | สินทรัพย์ไม่หมุนเวียน (BS) | — |
| income_other | 14 | รายได้อื่น (P&L) | — |
| equity | 12 | ส่วนของเจ้าของ (BS) | — |
| asset_receivable | 11 | ลูกหนี้การค้า (BS) | — |
| liability_non_current | 6 | หนี้สินไม่หมุนเวียน (BS) | — |
| equity_unaffected | 1 | กำไรสะสม (BS) | — |

> **ข้อสังเกต:** ชุดบัญชีเป็นแบบ **Thailand localization** (มีบัญชีเงินฝากธนาคารแยกรายเลขที่บัญชี Kbank/SCB/UOB) → ยืนยันว่าองค์กรใช้ Thai CoA · ตัวอย่างรหัสแบบเต็มดึงได้จาก `code_store->>'1'`

**การใช้งานจริง (balance ที่โพสต์แล้ว):**

| account_type | n_lines | sum_balance |
|---|---|---|
| asset_cash | 77 | -300,000.00 |
| income | 15 | 300,000.00 |
| asset_current | 5 | -2,320.09 |
| expense_direct_cost | 4 | 3,570.09 |
| liability_payable | 4 | -1,250.00 |

> ข้อมูลเบา (เดโม) — ใช้ยืนยันเส้นทางเดินบัญชี ไม่ใช่ยอดธุรกิจจริง

## 4. สมุดบัญชี (Journals) — หลักฐานจริง

`account_journal` = **7 สมุด**:

| code | type | ชื่อ (en/th) | บทบาท |
|---|---|---|---|
| INV | sale | Sales / การขาย | ขาย/ใบแจ้งหนี้ลูกค้า |
| BILL | purchase | Purchases / รายการที่ซื้อ | ซื้อ/ใบวางบิลผู้ขาย |
| BNK1 | bank | Bank / ธนาคาร | รับ-จ่ายเงินผ่านธนาคาร |
| MISC | general | Miscellaneous Operations / เบ็ดเตล็ด | รายการปรับปรุงทั่วไป |
| EXCH | general | Exchange Difference / ความแตกต่าง | กำไร/ขาดทุนอัตราแลกเปลี่ยน |
| STJ | general | Inventory Valuation / การประเมินมูลค่าคลังสินค้า | ตัดสต๊อก/ต้นทุน |
| CABA | general | Cash Basis Taxes / ภาษีเกณฑ์เงินสด | ภาษีเกณฑ์เงินสด |

## 5. ภาษี (Tax Catalog) — หลักฐานจริง

`account_tax` active = **22 รายการ** (ทั้งหมด `amount_type = percent`, ประเทศ TH) → [step8_tax_catalog.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_tax_catalog.csv)

| กลุ่ม tax_group | type_tax_use | รายการ | อัตรา | หมายเหตุ |
|---|---|---|---|---|
| VAT 7% | sale / purchase | `7%` | 7% | VAT มาตรฐาน |
| VAT Self-Assessed (PP36) | purchase | `VAT 7% (Reverse Charge PP36)` | 7% | นำส่ง ภ.พ.36 (self-assess) |
| Non-Deductible VAT | purchase | `VAT 7% (Non-Deductible)` | 7% | ภาษีซื้อต้องห้าม |
| SBT (ภ.ธ.40) | sale | `ภาษีธุรกิจเฉพาะ 3% (SBT)` | 3% | ภาษีธุรกิจเฉพาะ |
| SBT local | sale | `Local Tax 0.3%` | 0.3% | ภาษีส่วนท้องถิ่น |
| WHT 1/2/3/5% | sale + purchase | `X% WH P/C/S/R/A/T` | 1–5% | หัก ณ ที่จ่าย (amount ติดลบ) |
| (ยกเว้น/ศูนย์) | sale + purchase | `0%`, `0% EXEMPT` | 0% | ยกเว้น VAT |

**จุดสำคัญ:** WHT ถูก implement เป็น `account.tax` ที่ `amount` ติดลบ (เช่น `-5.0000`) ไม่ใช่ผ่าน `account.withholding.tax` — และตาราง `account_withholding_tax` **ว่าง 0 records** ใน DB นี้ → WHT จึงทำงานผ่าน tax engine ปกติ

## 6. เอกสาร → Journal Entry (Document → Account) Mapping

จาก FLOW ใน STEP 7 map เข้ากับ `account.move.move_type` + journal + account_type:

| # | เอกสารต้นทาง (STEP 7 flow) | move_type | journal | Dr (account_type) | Cr (account_type) | สถานะ |
|---|---|---|---|---|---|---|
| 1 | Sales Order → Customer Invoice (FLOW A) | `out_invoice` | INV | asset_receivable | income + liability_current(VAT) | **VERIFIED** (มี 2 ใบ draft) |
| 2 | Purchase Order → Vendor Bill (FLOW B) | `in_invoice` | BILL | expense*/asset_fixed + asset_current(VAT input) | liability_payable | **VERIFIED** (มี 1 ใบ posted) |
| 3 | Goods Receipt (FLOW B) | `in_receipt` | STJ | asset_current(Stock) | liability_current(Stock Interim) | **VERIFIED** (มี 1 ใบ posted) |
| 4 | Customer/Vendor Payment (FLOW A/B) | — (account.payment) | BNK1 | liability_payable / asset_receivable | asset_cash | **PARTIAL** (30 payment records, ไม่มี move posted) |
| 5 | Expense / Advance (FLOW C) | `entry` | MISC | expense | asset_cash / liability_payable | **PARTIAL** (advance 15 records) |
| 6 | Asset Depreciation (FLOW D) | `entry` | MISC/STJ | expense_depreciation | asset_fixed(accum) | **PARTIAL** (asset open 35) |
| 7 | Asset Disposal (FLOW D) | `entry` | MISC | asset_cash / expense | asset_fixed | **PARTIAL** (disposed 5) |
| 8 | Bring Forward / Closing (FLOW E) | `entry` | MISC | equity_unaffected | asset_receivable / liability_payable | **UNVERIFIED** (0 records) |
| 9 | Stock Valuation Adjustment | `entry` | STJ | expense_direct_cost | asset_current | **UNVERIFIED** |
| 10 | Doubtful Debt Provision/Writeoff | `entry` | MISC | expense | asset_receivable | **UNVERIFIED** (0 records) |

> เกณฑ์: **VERIFIED** = มี `account.move` จริงใน DB ที่ตรง move_type · **PARTIAL** = มี record ต้นทางแต่ยังไม่มี move posted ใน DB เดโม · **UNVERIFIED** = ไม่พบ record ทั้งต้นทาง/ปลายทาง

**เฉพาะที่ยืนยันได้จาก posted entries จริง:**

```
account.move: entry/posted 48 · in_invoice/posted 1 · in_receipt/posted 1 · out_invoice/draft 2
```

## 7. Custom Adjustment ที่กระทบภาษี/บัญชี

สามกลุ่ม adjustment ที่ custom module แทรกเข้าไปในสายบัญชี (ยืนยันจาก custom field):

| # | โมดูล | Field | กระทบ | หลักฐาน |
|---|---|---|---|---|
| 1 | **od19_thai_tax_reports** | `account.move.line.od19_vat_deductible` (boolean) | VAT ซื้อ deductibility | ยืนยัน field ใน DB |
| 2 | **od19_thai_tax_reports** | `account.move.od19_tax_invoice_doc_type` (selection) | ประเภทเอกสารภาษี (ภ.พ.30) | ยืนยัน field |
| 3 | **od19_thai_tax_reports** | `account.tax` (+2), `account.withholding.tax` (+3) | catalog ภาษีไทย | ยืนยัน field |
| 4 | **od19_accounting_bring_forward** | `account.move.od19_{customer,vendor}[_cn/_dn]_bf_id` → `od19.bring.forward` | ยกยอดลูกหนี้/เจ้าหนี้ข้ามปี | ยืนยัน field (0 records) |
| 5 | **od19_sales_retention** | `account.move.od19_retention_id` → `od19.sales.retention` | เงินประกันผลงาน (retention) | ยืนยัน field |
| 6 | **od19_accounting_features** | `account.payment.od19_wht_*` (amount/base/type_id/line_ids) | WHT ตอนจ่ายชำระ | ยืนยัน field (15 fields) |
| 7 | **od19_hr_expense_enhanced** | `account.payment.od19_wht_expense_account_id` / `od19_wht_payable_account_id` / `od19_wht_move_id` | WHT + move ที่ generate | ยืนยัน field |
| 8 | **od19_accounting_features** | `account.payment.od19_vat_amount` / `od19_vat_line_ids` → `od19.payment.vat.line` | VAT ตอนจ่ายชำระ | ยืนยัน field |
| 9 | **od19_etax_invoice** | `account.move.od19_etax_*` → `od19.etax.document` | e-Tax Invoice (ภ.พ.30/ใบกำกับ) | ยืนยัน field (0 records) |
| 10 | **od19_document_pull** | `account.move.line.od19_source_picking_id` / `od19_source_move_line_id` | ดึงเอกสารต้นทางเข้าใบตั้งหนี้ | ยืนยัน field |

## 8. Custom Business Object → Accounting (Indirect Impact)

20 custom model ที่ไม่ใช่ตระกูล `account.*` แต่ link เข้า `account.move` โดยตรง:

| custom model | บทบาททางบัญชี |
|---|---|
| od19.bring.forward | ยกยอดลูกหนี้/เจ้าหนี้ต้นปี → create entry |
| od19.sales.retention | เงินประกันผลงาน |
| od19.contract.revenue.line / od19.contract.billing.line | รับรู้รายได้ตามสัญญา |
| od19.deferred.tax.worksheet | ใบงานภาษีรอตัดบัญชี |
| od19.doubtful.debt.provision / .writeoff | ค่าเผื่อหนี้สงสัยจะสูญ / ตัดจำหน่าย |
| od19.etax.document / od19.etax.import | e-Tax |
| od19.expense.claim | ใบเบิกค่าใช้จ่าย |
| od19.hr.advance | เงินทดรองพนักงาน |
| od19.billing.request | คำขอออกบิล |
| od19.product.return | รับคืนสินค้า |
| od19.stock.valuation.adjustment | ปรับมูลค่าสต๊อก |
| od19.money.in.report.line | รายงานเงินรับ |
| od19.payment.vat.line / od19.payment.pull.wizard.line | บรรทัด VAT/การดึงการจ่าย |
| od19.account.move.cancel.reason | เหตุผลยกเลิกใบสำคัญ |
| petty.cash.transaction | เงินสดย่อย |
| helpdesk.ticket | ผูกใบแจ้งซ่อมกับใบวางบิล |

**Fan-in ของ custom object เข้าหา model บัญชี (นับ field ที่อ้างถึง):**

| accounting model | custom models ที่อ้าง | n_fields |
|---|---|---|
| account.account | 34 | 79 |
| account.move | 26 | 42 |
| account.journal | 30 | 37 |
| account.payment | 10 | 12 |
| account.analytic.account | 12 | 12 |
| account.move.line | 6 | 6 |
| account.tax | 6 | 6 |
| account.asset | 5 | 5 |
| account.withholding.tax | 3 | 3 |

## 9. Unverified / Missing Info

| # | ประเด็น | เหตุผล |
|---|---|---|
| 1 | ยอดงบการเงินจริง (Trial Balance/P&L/BS) | DB เดโม — not meaningful; เป็นงาน STEP 9 |
| 2 | WHT record จริงบนบรรทัด | `wht_tax_id is not null` = 0 บรรทัด |
| 3 | ตัวอย่าง journal entry จาก Bring Forward / Retention / Doubtful debt | 0 records |
| 4 | ภาษี ณ บรรทัดจริง | มีเพียง 3 บรรทัดผูก VAT ซื้อ 7% |
| 5 | `account.bank.statement.line` = 0 → FLOW ที่ผ่าน statement ยังพิสูจน์โพสต์ไม่ได้ | 0 records |
| 6 | Default account mapping (product category → income/expense account) | ต้อง join `product_category` (STEP 9) |
| 7 | Tax repartition line (debit/credit account ของภาษี) | ยังไม่ดึง `account_tax_repartition_line` |
| 8 | Analytic distribution → analytic account line flow | มี 5 `account_analytic_line`; STEP 9/10 |

## 10. Confirmed Mapping (STEP 8)

| ID | ความสัมพันธ์ | หลักฐาน |
|---|---|---|
| C1 | `account_account.code_store` = jsonb `{company_id: code}` (ไม่มีคอลัมน์ `code`) | `information_schema.columns` |
| C2 | `account_move_line` ไม่มี `tax_ids`; ภาษีผ่าน `account_move_line_account_tax_rel` | `information_schema.tables` |
| C3 | CoA = Thai localization · 464 บัญชี · 15 account_type | `account_account` |
| C4 | 7 journals (INV/BILL/BNK1/MISC/EXCH/STJ/CABA) | `account_journal` |
| C5 | 22 taxes: VAT7% / PP36 / Non-Deductible / SBT3%+0.3% / WHT1-5% / 0% | `account_tax` |
| C6 | WHT implement เป็น `account.tax` (amount ติดลบ); `account_withholding_tax` ว่าง | `account_tax` + `account_withholding_tax` |
| C7 | 22 module กระทบบัญชีโดยตรง (Direct) | `ir_model_fields` |
| C8 | 20 custom model link → `account.move` (Indirect) | `ir_model_fields` |

## 11. แผน STEP 9: Financial Statement Mapping

1. **Default account resolution:** product category / partner property → income & expense account (`ir_property` / `product.category.property_account_*`)
2. **Tax repartition:** `account_tax_repartition_line` → account ที่ VAT/WHT ลงจริง (ตรวจ `account_account_tag` → ภ.พ.30)
3. **งบการเงิน:** map `account_type` → บรรทัด P&L / Balance Sheet (income/expense → P&L; asset/liability/equity → BS)
4. **จากนั้น STEP 10:** Security/Internal Control (groups, record rules, ACL ของ custom module)

---

## ภาคผนวก: ไฟล์ข้อมูล (data)

- [step8_account_type_map.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_account_type_map.csv) — account_type → จำนวนบัญชี
- [step8_tax_catalog.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_tax_catalog.csv) — 22 ภาษี (name/amount/type/group)
- [step8_custom_accounting_surface.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_custom_accounting_surface.csv) — 22 module × accounting model
- [step8_custom_obj_to_accounting.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_custom_obj_to_accounting.csv) — custom object → accounting model relations
