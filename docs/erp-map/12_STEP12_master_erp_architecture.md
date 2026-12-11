# ERP End-to-End Module Relationship Map — STEP 12: Master ERP Architecture

> สถานะเอกสาร: **Final / Consolidated** (STEP 12 = STEP สุดท้ายของลำดับ)
> ต่อจาก: [11_STEP11_tax_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/11_STEP11_tax_impact.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Source of truth: `C:\odoo-dev\od19_release\custom_addons` (release path)
> หลักการ: รวบรวมผล STEP 1–11 **โดยไม่อ้างสิ่งที่ไม่ปรากฏในหลักฐาน** — ทุกตัวเลขในเอกสารนี้สืบย้อนไปยัง STEP ต้นทางได้

---

## 1. วัตถุประสงค์และวิธีการ (Purpose & Method)

STEP 12 ไม่ได้เก็บข้อมูลใหม่ แต่ **consolidate** ผลของ 11 STEP ก่อนหน้าให้เป็นแผนที่เดียวที่ตอบคำถาม:

> "ข้อมูลหนึ่งชุดเริ่มจากที่ไหน → ไหลผ่าน Module ใด → บันทึกใน Model/Field ใด → เชื่อมไปเอกสารใด → สุดท้ายกระทบบัญชี/ภาษี และงบการเงินอย่างไร" (และย้อนกลับได้)

| ชั้น (Layer) | ได้จาก STEP | ไฟล์หลักฐาน |
|---|---|---|
| Business Process | STEP 3 | [03_STEP3_business_process_discovery.md](file:///c:/odoo-dev/odoo19/docs/erp-map/03_STEP3_business_process_discovery.md) |
| Module | STEP 1–2 | [02_STEP2_module_inventory.md](file:///c:/odoo-dev/odoo19/docs/erp-map/02_STEP2_module_inventory.md) |
| Menu | STEP 4 | [04_STEP4_menu_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/04_STEP4_menu_mapping.md) |
| Model | STEP 5 | [05_STEP5_model_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/05_STEP5_model_mapping.md) |
| Field / Relationship | STEP 5–6 | [06_STEP6_field_lineage.md](file:///c:/odoo-dev/odoo19/docs/erp-map/06_STEP6_field_lineage.md) |
| Record / Document Flow | STEP 7 | [07_STEP7_document_flow.md](file:///c:/odoo-dev/odoo19/docs/erp-map/07_STEP7_document_flow.md) |
| Accounting Impact | STEP 8 | [08_STEP8_accounting_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/08_STEP8_accounting_impact.md) |
| Financial Statement | STEP 9 | [09_STEP9_financial_statement_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/09_STEP9_financial_statement_mapping.md) |
| Security / Control | STEP 10 | [10_STEP10_security_internal_control.md](file:///c:/odoo-dev/odoo19/docs/erp-map/10_STEP10_security_internal_control.md) |
| Tax | STEP 11 | [11_STEP11_tax_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/11_STEP11_tax_impact.md) |

> หมายเหตุความต่างขอบเขตการนับ: STEP 2 นับ Security จาก **XMLID ที่ custom module สร้าง** (Groups 23) ขณะที่ STEP 10 นับ `res.groups` **ทั้งระบบ** (84 กลุ่ม) — ทั้งสองไม่ขัดกัน แต่เป็นคนละขอบเขต เอกสารนี้ยึด **STEP 10** เป็นทางการด้าน security

---

## 2. Master Architecture — ตัวเลขรวมทุกระบบ (Consolidated Snapshot)

| ชั้น | ตัวชี้วัด | ค่า | ที่มา |
|---|---|---|---|
| Module | ติดตั้งทั้งหมด | **403** | STEP 1/STEP 2 |
| Module | Custom (`od19_*`) | **142** | STEP 2 |
| Module | External deps ของ custom | **76 OCA + 41 Odoo Std + 1 l10n_th** | STEP 2 |
| Model | Models ที่ define (`_name`) | **362** | STEP 2 (source scan) |
| Model | Models ที่ extend (`_inherit`) | **218** | STEP 2 |
| Model | Custom models DB-owned | **579** | STEP 2 (DB) |
| Field | Models ที่มี custom field | **424** | STEP 6 |
| Field | Custom field definitions | **9,102** | STEP 6 |
| Relationship | Relational fields ทั้งหมด | **6,758** | STEP 5 |
| Relationship | Relational fields (custom) | **2,508** | STEP 5 |
| Menu | Menu paths ทั้งหมด | **1,090** | STEP 4 |
| Menu | Menu paths (custom) | **346** | STEP 4 |
| View | Custom views | **853** | STEP 2/6 |
| Security | Groups ทั้งระบบ | **84** (44 = role catalog) | STEP 10 |
| Security | ACL `ir.model.access` | **630** | STEP 10 |
| Security | Record rules `ir.rule` | **103** | STEP 10 |
| Security | Menu ที่ถูกจำกัดสิทธิ์ | **432** (130 custom) | STEP 10 |
| Automation | Reports | **56** | STEP 2 |
| Automation | Scheduled actions (cron) | **33** | STEP 2 |
| Automation | Server actions | **33** | STEP 2 |
| Automation | Wizards | **28** | STEP 6 |
| Accounting | โมดูลกระทบบัญชีตรง | **22** | STEP 2/8 |
| Accounting | ผังบัญชี (accounts) | **464** (15 account_type) | STEP 8 |
| Accounting | Journals | **7** | STEP 8 |
| Accounting | ภาษี | **22** | STEP 8/11 |
| Accounting | Thai tax reports | **16** | STEP 11 |

> CSV สรุปชั้นสถาปัตยกรรม: [step12_master_layer_summary.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_master_layer_summary.csv)

---

## 3. End-to-End Master Map (Process → … → Report)

แผนที่นี้แสดง **แกน 8 ชั้น** ต่อ 1 business domain ที่ยืนยันแล้ว — ทุกช่องมาจาก field/record จริง (STEP 5–11) ไม่ได้อนุมานจากชื่อ

```
Business Process → Module → Menu → Model → Field/Relation → Record → Accounting → Tax → Report
```

### 3.1 Order to Cash (O2C) — ยืนยันครบ (STEP 7 FLOW A)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | Sales / Customer Invoice | STEP 3 (#08, #15) |
| Module | `sale_management` + `od19_sales_*` (12) + `od19_billing_request` | STEP 2/3 |
| Menu | Sales > ... (23 custom leaf) · Billing Requests > ... | STEP 4 |
| Model | `sale.order` → `stock.picking` → `account.move` (`out_invoice`) → `account.payment` | STEP 7 |
| Field/Relation | `sale.order.invoice_ids` (m2m) · `picking.sale_id` (m2o) · `move.sale_line_id` (m2o) · `payment.reconciled_invoice_ids` (m2m) | STEP 7 §2 |
| Custom insertion | `od19.sales.contract` · `od19.sales.retention` · `od19.contract.revenue.line` · `od19.billing.request` | STEP 7 §3 |
| Record | sale.order 17 · picking 4 · account.move(out_invoice) 2 · od19.sales.contract 19 | STEP 7 §3 |
| Accounting | `account.move` (out_invoice) → AR 11  01xx · Income 411100 | STEP 8/9 |
| Tax | Output VAT 213200 · (7%) | STEP 11 C1 |
| Report | ภ.พ.30 · Sales reports (Jasper: `od19_sale_jasper`) | STEP 11 §14 |

### 3.2 Procure to Pay (P2P) — ยืนยันครบ (STEP 7 FLOW B)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | Purchase Request / Purchase / Vendor Bill / Payment | STEP 3 (#11, #12, #16, #17) |
| Module | `purchase_request`+`od19_purchase_*` · `purchase` · `od19_accounting_payment_*` | STEP 2/3 |
| Menu | Purchase Requests > ... · Purchase > ... | STEP 4 |
| Model | `purchase.request` → `purchase.order` → `stock.picking` → `account.move` (`in_invoice`) → `account.payment` | STEP 7 |
| Field/Relation | `purchase.order.invoice_ids` (m2m) · `picking.purchase_id` (m2o) · `move.purchase_line_id` (m2o) · `payment.reconciled_bill_ids` (m2m) | STEP 7 §2 |
| Custom insertion | `od19.purchase.term.template` · `od19.purchase.revision` · `od19.payment.fee.line`/`vat.line`/`wht.line` | STEP 7 §4 |
| Record | purchase.request 16 · purchase.order 31 · account.move(in_invoice 1, in_receipt 1) · account.payment 30 | STEP 7 §4 |
| Accounting | `account.move` (in_invoice) → AP 21 01xx · Expense 5xxxxx | STEP 8/9 |
| Tax | Input VAT 114200 · WHT (PND3 213301 / PND53 213302) | STEP 11 C2, C3 |
| Report | ภ.พ.30 · ภ.ง.ด.3/50/53/54 · ส.บช.3 | STEP 11 §14 |

### 3.3 Expense / Advance — ยืนยันโครงสร้าง (STEP 7 FLOW C)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | Employee Expense | STEP 3 (#05) |
| Module | `hr_expense` + `od19_hr_expense_*` (5) + `od19_hr_advance` | STEP 2/3 |
| Menu | ค่าใช้จ่าย > ... (9 custom leaf) | STEP 4 |
| Model | `hr.expense` → `od19.expense.claim` → `account.payment` → `account.move` | STEP 7 §5 |
| Field/Relation | `hr.expense.od19_claim_id` (m2o) · `od19_reimbursement_payment_id` (m2o) | STEP 7 §2 |
| Custom insertion | `od19.hr.advance` · `od19.expense.claim` · `od19.expense.claim.clear` | STEP 7 §5 |
| Record | hr.expense 38 · od19.expense.claim 1 · **od19.hr.advance 0** | STEP 7 §5 |
| Accounting | `hr.expense` → account.move (expense) → AP/Employee payable | STEP 8 |
| Tax | WHT จากค่าใช้จ่าย (`od19.payment.wht.line`) | STEP 11 |
| Report | Expense reports (Jasper: `od19_reporting_jasper`) | STEP 4 |

### 3.4 Fixed Asset — ยืนยันโครงสร้าง (STEP 7 FLOW D)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | Fixed Asset | STEP 3 (#22) |
| Module | `account_asset_management` + `od19_asset_disposal` + `od19_accounting_bring_forward` + `od19_ta_asset` | STEP 2/3 |
| Model | `account.move.line` → `account.asset` → depreciation/disposal `account.move` | STEP 7 §6 |
| Field/Relation | `account.move.line.od19_target_asset_id` (m2o) · `account.asset.od19_bf_id` · `od19_disposal_move_id` | STEP 7 §2 |
| Record | account.asset 52 · **od19.bring.forward 0** | STEP 7 §6 |
| Accounting | asset 14xxxx · depreciation expense 5xxxxx | STEP 8/9 |
| Report | Asset card / depreciation reports (`asset.card.report` ฯลฯ) | STEP 10 ACL |

### 3.5 Accounting Close / Adjustment — ยืนยันโครงสร้าง (STEP 7 FLOW E)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | Period Closing | STEP 3 (#25 PARTIAL) |
| Module | `od19_accounting_operational_closure` · `od19_accounting_bring_forward` · `od19_accounting_doubtful_debt` · `od19_stock_valuation_adjustment` · `od19_thai_tax_reports` | STEP 2/3 |
| Model | `od19.bring.forward` · `od19.doubtful.debt.provision` · `od19.stock.valuation.adjustment` · `od19.deferred.tax.worksheet` → `account.move` | STEP 7 §7 |
| Accounting | manual/adjustment journal entry (posted 48) | STEP 8 |
| Tax | deferre tax worksheet · e-Tax document | STEP 11 |
| Report | MIS reports (`od19_mis_*`) · financial reports (OCA `account_financial_report`) | STEP 9 |

### 3.6 ISO / Service Center / Support — เฉพาะขององค์กร (Unverified เชิงบัญชี)

| ชั้น | ค่าที่ตรวจพบ | หลักฐาน |
|---|---|---|
| Process | ISO Management · Service Center · Helpdesk | STEP 3 (#10 + ISO cluster) |
| Module | `od19_iso_*` (13) · `od19_sc_*` (7) · `helpdesk_mgmt`, `repair` | STEP 2/3 |
| Menu | ISO Management (39 leaf) · Service Center (6) · Helpdesk (8) | STEP 4 |
| Model | `od19.iso.*` · `od19.sc.*` · `helpdesk.ticket` | STEP 5 |
| Accounting | **None** — ไม่พบหลักฐานโครงสร้างกระทบบัญชี (ยกเว้น `od19_sc_finance` flagged Indirect) | STEP 2 §3 |
| Tax | — | STEP 2 |

---

## 4. Dependency Graph ของ Custom Module (STEP 12.2)

จาก [step2_custom_dependencies.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_dependencies.csv) (735 เส้นทางการพึ่งพา / 142 โมดูล) โครงสร้างการพึ่งพาแบ่งเป็น **5 ชั้นลอจิคัล**:

```
ชั้น 0 — Foundation (พึ่งพาแค่ base/web/mail)
  od19_security_roles · od19_validation · od19_contacts_partner_roles ·
  od19_misc_features · od19_apps_filter · od19_ui_defaults · od19_app_taskbar ·
  od19_thai_font_support · od19_offline_draft · od19_web_navigation
        │
        ▼
ชั้น 1 — Core Domain (พึ่ง Odoo Std: account/sale/purchase/stock/hr)
  od19_accounting_features · od19_partner_thai_fields · od19_thai_localization_base ·
  od19_purchase_procurement_core · od19_project_analytic · od19_project_document_sequence ·
  od19_purchase_document_sequence · od19_sales_project_context · od19_asset_registry
        │
        ▼
ชั้น 2 — Domain Extension (พึ่งชั้น 1 + Std)
  od19_accounting_* (advance/cheque/dncn/petty_cash/payment_fee/…) ·
  od19_sales_* (contract_core/billing_evidence/confirm_stamp/retention/…) ·
  od19_hr_expense_* · od19_inventory_execution_control · od19_stock_picking_features ·
  od19_iso_document_control · od19_service_card/warranty/contract · od19_ta_asset
        │
        ▼
ชั้น 3 — Aggregate / Reporting (พึ่งชั้น 2 หลายตัว)
  od19_dashboard · od19_reporting_jasper · od19_stock_jasper · od19_sale_jasper ·
  od19_purchase_jasper · od19_sales_services_jasper · od19_after_sales_reporting ·
  od19_accounting_reporting · od19_inventory_reporting · od19_iso_reporting ·
  od19_ar_ap_billing_summary · od19_system_monitor
        │
        ▼
ชั้น 4 — Meta / Cross-cutting
  od19_role_catalog (พึ่ง 30+ โมดูล — จุดรวมศูนย์สิทธิ์) ·
  od19_user_guide_tours (พึ่ง ~120 โมดูล — จุดรวมศูนย์คู่มือ) ·
  od19_website · od19_notification_multi_channel
```

### สังเกตสำคัญจาก Dependency Graph

| # | ข้อสังเกต | หลักฐาน |
|---|---|---|
| 1 | `od19_role_catalog` เป็น **hub** ที่พึ่งพาโมดูลมากที่สุด (30+ deps) — เป็นศูนย์กลาง RBAC (STEP 10: 44 groups) | `step2_custom_dependencies.csv` |
| 2 | `od19_user_guide_tours` เป็น **hub** เชิงเอกสาร (พึ่ง ~120 โมดูล) — ใช้ tour/callout ตามหน้าจอแต่ละโมดูล | CSV ข้างต้น L614–723 |
| 3 | `od19_accounting_features` เป็น **base** ของ accounting cluster (9 โมดูลพึ่งพาโดยตรง) | CSV |
| 4 | `od19_reporting_jasper` เป็น **base** ของ reporting cluster (Jasper template, 47 models) | CSV + STEP 2 matrix |
| 5 | ไม่พบ dependency cycle (ชั้น 0→4 เรียงเป็นทิศทางเดียว) | ตรวจจาก CSV |

---

## 5. End-to-End Traceability Matrix (Forward + Reverse)

> ใช้ย้อนกลับได้ — ระบุว่า "field/เอกสารนี้ มาจาก module ใด ขั้นตอนใด"

### 5.1 ตัวอย่าง Forward Trace (O2C เต็มเส้น)

| ขั้น | Module | Model.Field | Record | ปลายทาง | STEP ยืนยัน |
|---|---|---|---|---|---|
| 1 | sale_management | `sale.order` | 17 | — | S3,S7 |
| 2 | (std) | `sale.order.od19_contract_id` (m2o) | — | `od19.sales.contract` | S7 |
| 3 | stock | `stock.picking.sale_id` (m2o) | 4 | sale.order | S7 |
| 4 | account | `sale.order.invoice_ids` (m2m) | 2 | `account.move` (out_invoice) | S7 |
| 5 | account | `account.move.invoice_line_ids` (o2m) | — | `account.move.line` | S7 |
| 6 | account | `account.move.line.account_id` | 105 lines | `account.account` (411100) | S8/S9 |
| 7 | account | `account.move.line.tax_line_id` / rel table | — | `account.tax` (VAT 7%) | S8/S11 |
| 8 | account | `account.payment.reconciled_invoice_ids` (m2m) | 30 | account.move | S7 |

### 5.2 ตัวอย่าง Reverse Trace ("ยอด Output VAT 213200 มาจากไหน")

| Reverse ขั้น | จาก | ผ่าน | ถึง |
|---|---|---|---|
| 1 | `account.tax` (7% sale) | tax repartition → account | `account.account` 213200 |
| 2 | `account.move.line` (tax_line) | rel `account_move_line_account_tax_rel` | account.tax |
| 3 | `account.move` (out_invoice) | `invoice_line_ids` | account.move.line |
| 4 | `sale.order` (17) | `invoice_ids` (m2m) | account.move |
| 5 | Process: Sales | menu: Sales > Orders | Module `sale_management` |

> **ข้อควรระวัง Odoo 19**: `account_move_line` **ไม่มี** `tax_ids` — ต้องผ่าน `tax_line_id`/`tax_group_id` + link table `account_move_line_account_tax_rel` (STEP 8) และ `account_account` **ไม่มี** คอลัมน์ `code` — ใช้ `code_store->>'<company_id>'` (STEP 8)

### 5.3 Traceability Index (แกนตรวจสอบ)

| เอกสารต้นทาง | Linking Field | เอกสารปลายทาง | STEP |
|---|---|---|---|
| sale.order | `invoice_ids` (m2m) | account.move | S7 |
| purchase.order | `invoice_ids` (m2m) | account.move | S7 |
| stock.picking | `sale_id` / `purchase_id` (m2o) | sale.order / purchase.order | S7 |
| account.move.line | `sale_line_ids` / `purchase_line_id` | sale.order.line / purchase.order.line | S7 |
| account.payment | `reconciled_invoice_ids` / `reconciled_bill_ids` | account.move | S7 |
| account.move.line | `od19_target_asset_id` | account.asset | S7 (custom) |
| account.asset | `od19_bf_id` | od19.bring.forward | S7 (custom) |
| hr.expense | `od19_claim_id` | od19.expense.claim | S7 (custom) |
| sale.order | `od19_contract_id` | od19.sales.contract | S7 (custom) |
| account.move | `od19_etax_document_ids` | od19.etax.document | S7/S11 (custom) |

> CSV ทรานแซกชัน index: [step12_traceability_index.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_traceability_index.csv)

---

## 6. สรุปข้อเท็จจริงที่ยืนยันแล้ว (Confirmed Facts รวบ STEP 1–11)

| # | ข้อเท็จจริง | STEP |
|---|---|---|
| F1 | Runtime โหลดโค้ดจาก release path เท่านั้น (repo addons ไม่อยู่ใน addons_path) | S1/S2 |
| F2 | 403 modules ติดตั้ง · 142 custom (`od19_*`) | S1/S2 |
| F3 | 362 models define · 218 extend · 579 custom models (DB) | S2 |
| F4 | 9,102 custom field defs บน 424 models · 2,508 custom relational fields | S5/S6 |
| F5 | 1,090 menu paths (346 custom) · 222 distinct custom res_model | S4 |
| F6 | `base_automation` = 0 → ระบบใช้ cron + server action แทน | S2 |
| F7 | O2C chain ครบ: SO→picking→move→invoice→payment | S7 |
| F8 | P2P chain ครบ: PR→PO→receipt→bill→payment | S7 |
| F9 | 22 โมดูลกระทบบัญชีโดยตรง (Direct) · 20 indirect | S2/S8 |
| F10 | ผังบัญชี 464 บัญชี/15 type · 7 journals · 22 ภาษี | S8 |
| F11 | Default account: income 411100 / expense 511100; Output VAT 213200 / Input VAT 114200 | S9 |
| F12 | WHT: PND3 213301 · PND53 213302 · PND54 · PND51 | S9/S11 |
| F13 | 6 ประเภทภาษี: VAT/WHT/SBT/อากรแสตมป์/e-Tax/deferred | S11 |
| F14 | 16 Thai tax reports (ภ.พ.30/36 · ภ.ง.ด.3/50/51/53/54 · ภ.ธ.40 · ส.บช.3 ฯลฯ) | S11 |
| F15 | Security: 84 groups (44 roles) · 630 ACL · 103 rules · 432 restricted menus | S10 |
| F16 | Internal control: read-only audit models · unlink < create (least privilege) | S10 |
| F17 | ไม่มี Payroll/MRP/POS/Subscriptions (module uninstalled/absent) | S3 |
| F18 | e-Tax chain verified: account.move → od19.etax.document/submission | S11 |
| F19 | Dependency graph เป็น 5 ชั้นไม่มี cycle · `od19_role_catalog` เป็น RBAC hub | S12 |

---

## 7. Unverified / Missing Info Register (รวบรวมทั้งชุด)

| # | ประเด็น | สถานะ | ต้องทำต่อ |
|---|---|---|---|
| U1 | `od19.bring.forward` flow — โครงสร้างครบแต่ **0 records** | UNVERIFIED | ทดสอบด้วยข้อมูลจริง |
| U2 | `od19.sales.retention` flow — **0 records** | UNVERIFIED | ทดสอบ |
| U3 | `od19.etax.document` / `od19.etax.submission` — **0 records** | UNVERIFIED | ทดสอบ e-Tax chain |
| U4 | `od19.hr.advance` — **0 records** | UNVERIFIED | ทดสอบ |
| U5 | `account.bank.statement.line` — **0 records** | UNVERIFIED | bank reconcile ยังไม่มีข้อมูล |
| U6 | SO→PO intercompany — ไม่พบ field ยืนยัน | UNVERIFIED | ตรวจเพิ่ม |
| U7 | compute/depends/inverse — DB ไม่ persist (`ir_model_fields.compute/depends` = 0) | PARTIAL | ต้องอ่าน source Python |
| U8 | Period Closing ใช้กลไกใด (lock-date/close wizard) | PARTIAL | S3 ระบุต้องตรวจ |
| U9 | Financial Statements รันรายงานจริงหรือยัง (OCA + `od19_mis_*`) | PARTIAL | S3/S9 |
| U10 | Product category default account — ว่างทั้งหมดใน DB | UNVERIFIED | ตรวจ config |
| U11 | `od19_*` company default-account hooks (28) — ว่างใน DB | UNVERIFIED | ตรวจ config |
| U12 | Attendance/Leave/Inventory — ข้อมูลน้อย (test data) | PARTIAL | ระบุเป็นข้อจำกัด |
| U13 | Drift 8 โมดูล repo ↔ release | WATCH | เฝ้าระวัง deploy |
| U14 | Cabinet ไม่มี P&L/BS ใน `account_report` (มี 6 report แต่ไม่ใช่ P&L/BS) | UNVERIFIED | ตรวจรายงานจริง |

> CSV ทะเบียน Unverified: [step12_unverified_register.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_unverified_register.csv)

---

## 8. สรุปสถาปัตยกรรม (Architecture Assessment)

### 8.1 จุดแข็ง (Strengths)

1. **แยกชั้นความรับผิดชอบชัดเจน** — โมดูล custom แบ่งเป็น Layer 0–4 (foundation → core → extension → reporting → meta) ด้วย dependency ที่ไม่มี cycle
2. **Accounting integration ครบ** — 22 โมดูลแตะ `account.*` ตรง, document flow O2C/P2P ยืนยันครบถึง payment
3. **Thai localization ครบถ้วน** — CoA 464 บัญชี, 22 ภาษี (VAT/WHT/SBT/อากรแสตมป์/e-Tax/deferred), 16 รายงานภาษี, 44 บทบาท
4. **Internal control ดีในเชิงโครงสร้าง** — role catalog แยกหน้าที่, read-only audit model, unlink < create (least privilege)
5. **Reporting layer ครบ** — Jasper reporting cluster (หลาย hub) + MIS + financial reports

### 8.2 จุดที่ต้องเฝ้าระวัง (Risks / Watchlist)

| # | ความเสี่ยง | หลักฐาน | ข้อเสนอ |
|---|---|---|---|
| R1 | โมดูล custom หลายตัวมีโครงสร้างครบแต่ **0 records** (bring_forward/retention/etax/advance) | S7 | ทำ UAT/seed data เพื่อยืนยัน flow จริง |
| R2 | อธิบาย business logic จาก DB ไม่ครบ เพราะ compute/depends ไม่ persist | S6 | เก็บ source-level lineage เพิ่ม |
| R3 | Drift repo ↔ release 8 โมดูล | S1/S2 | ใช้ pipeline S1 deploy ให้เป็น canon |
| R4 | `od19_oca_th_translations` พึ่ง OCA 60+ โมดูล — fragile ต่อการอัปเกรด OCA | CSV | pin version OCA |
| R5 | Default account (product category / company hooks) ว่างใน DB | S9 | ตรวจ konfig ก่อน go-live |

### 8.3 ข้อเสนอ (Recommendations)

1. **บำรุงรักษา Master Map นี้** เป็น regression artifact: ทุกครั้งที่เพิ่มโมดูล custom ให้รัน STEP 5/7/8 ซ้ำและอัปเดต matrix
2. **ปิดช่อง Unverified U1–U5** ด้วยการ seed/ทดสอบ flow ที่ยัง 0 records (bring_forward, retention, etax, advance, bank statement)
3. **เพิ่ม source-level lineage** สำหรับ compute/depends/inverse (ส่วนที่ DB ไม่เก็บ) เป็นเอกสารเสริมของ STEP 6
4. **รักษา 5-layer dependency** — ห้ามโมดูลชั้นล่างพึ่งชั้นบน (กัน cycle)
5. **ใช้ไฟล์ชุดนี้เป็น Source of Truth** ประกอบการ onboard/audit: เริ่มอ่านจาก STEP 1→12

---

## 9. รายการไฟล์ผลลัพธ์ทั้งชุด (Deliverables Index)

### รายงาน (12 STEP)
| STEP | ไฟล์ |
|---|---|
| 1 | [00_STEP1_system_discovery.md](file:///c:/odoo-dev/odoo19/docs/erp-map/00_STEP1_system_discovery.md) |
| 2 | [02_STEP2_module_inventory.md](file:///c:/odoo-dev/odoo19/docs/erp-map/02_STEP2_module_inventory.md) |
| 3 | [03_STEP3_business_process_discovery.md](file:///c:/odoo-dev/odoo19/docs/erp-map/03_STEP3_business_process_discovery.md) |
| 4 | [04_STEP4_menu_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/04_STEP4_menu_mapping.md) |
| 5 | [05_STEP5_model_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/05_STEP5_model_mapping.md) |
| 6 | [06_STEP6_field_lineage.md](file:///c:/odoo-dev/odoo19/docs/erp-map/06_STEP6_field_lineage.md) |
| 7 | [07_STEP7_document_flow.md](file:///c:/odoo-dev/odoo19/docs/erp-map/07_STEP7_document_flow.md) |
| 8 | [08_STEP8_accounting_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/08_STEP8_accounting_impact.md) |
| 9 | [09_STEP9_financial_statement_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/09_STEP9_financial_statement_mapping.md) |
| 10 | [10_STEP10_security_internal_control.md](file:///c:/odoo-dev/odoo19/docs/erp-map/10_STEP10_security_internal_control.md) |
| 11 | [11_STEP11_tax_impact.md](file:///c:/odoo-dev/odoo19/docs/erp-map/11_STEP11_tax_impact.md) |
| 12 | เอกสารนี้ (12_STEP12_master_erp_architecture.md) |

### CSV (STEP 12 ใหม่)
- [step12_master_layer_summary.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_master_layer_summary.csv)
- [step12_traceability_index.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_traceability_index.csv)
- [step12_domain_cluster.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_domain_cluster.csv)
- [step12_unverified_register.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step12_unverified_register.csv)

---

## 10. ปิดชุดงาน (Closure)

- STEP 1–12 ครบตามลำดับที่กำหนด ทุก STEP มีรายงาน + CSV หลักฐาน
- ทุกความสัมพันธ์ที่ประกาศในเอกสารนี้ **สืบย้อนได้** ไปยัง STEP ต้นทางและ DB/source จริง
- รายการที่ยังยืนยันไม่ได้ถูกรวบรวมใน §7 (Unverified Register) **ไม่ถูกสร้างเป็นความสัมพันธ์ขึ้นเอง** ตามกฎเหล็กข้อ 5
- Master ERP End-to-End Module Relationship Map = **ผลรวมของ §3 (Master Map) + §4 (Dependency Graph) + §5 (Traceability Matrix) + §6 (Confirmed Facts)**
