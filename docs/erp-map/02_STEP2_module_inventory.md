# ERP End-to-End Module Relationship Map — STEP 2: Module Inventory (ระดับลึก)

> สถานะเอกสาร: **Active / Working** (STEP 2 เท่านั้น — ยังไม่เริ่ม STEP 3)
> ต่อจาก: [00_STEP1_system_discovery.md](file:///c:/odoo-dev/odoo19/docs/erp-map/00_STEP1_system_discovery.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Source of truth: `C:\odoo-dev\od19_release\custom_addons` (release path)
> หลักการ: ทุกตัวเลข/รายการมาจาก **Database query + Source scan จริง** — ไม่เดาจากชื่อโมดูล

## 1. ขอบเขตและวิธีการ (Method & Evidence)

| มิติ | แหล่งหลักฐาน | วิธี |
|---|---|---|
| Depends (dependency graph) | `ir_module_module_dependency` + source `__manifest__.py` | join DB + อ่าน manifest |
| Models ที่ **define** (`_name`) | Source scan release path | class-block parser (`_name`) |
| Models ที่ **extend** (`_inherit`) | Source scan + DB cross-check | DB owned − defined |
| Menus → Action → Model → View | `ir_ui_menu` + `ir_act_window` + `ir_ui_view` | join ผ่าน `ir_model_data` module |
| Security | `res_groups`, `ir_model_access`, `ir_rule` | นับ XMLID ต่อโมดูล |
| Automation | `base_automation`, `ir_act_server`, `ir_cron` | นับ XMLID ต่อโมดูล |
| Reports | `ir_act_report_xml` | นับ XMLID ต่อโมดูล |

คำสั่งหลักที่ใช้ (อ่านอย่างเดียว, ไม่เขียน DB):
```
psql -U odoo -h localhost -d odoo19_pdev -w --csv -c "<query>" -o "<file>"
```

### นิยามสำคัญ (เพื่อกันการตีความผิด)
- **Main Models (defined)** = โมดูลประกาศ `_name = ...` → เป็น *เจ้าของ* โมเดล
- **Inherited/Extended Models** = DB ระบุ XMLID ของโมเดลนั้นอยู่ในโมดูลนี้ แต่ **ไม่ใช่** `_name` definer → เป็น *ส่วนขยาย* (รวมกรณี Odoo 19 pattern `_name` + `_inherit` ชื่อเดียวกัน)
- **Accounting Impact** = จำแนกจาก *หลักฐานเชิงโครงสร้าง* เท่านั้น:
  - `Direct` = โมดูล define/extend โมเดล `account.*`
  - `Indirect` = depends บน `account*` / `payment*` / `l10n_th*` แต่ไม่แตะโมเดล `account.*` โดยตรง
  - `None` = ไม่พบหลักฐานโครงสร้างว่ากระทบบัญชี

## 2. สรุปภาพรวม (Summary)

| ตัวชี้วัด | ค่า | ที่มา |
|---|---|---|
| Custom modules (`od19_*`) ติดตั้งจริง | **142** | `ir_module_module` |
| Models ที่ define (source `_name`) | **362** | source scan |
| Models ที่ extend (DB owned − defined) | **218** | DB × source |
| Menus | **346** | `ir_ui_menu` |
| Actions (act_window) | **~150** | `ir_actions` |
| Views | **~721** | `ir_ui_view` |
| ACL (`ir.model.access`) | **630** | `ir_model_access` |
| Record Rules (`ir.rule`) | **103** | `ir_rule` |
| Security Groups (`res.groups`) | **23** | `res_groups` |
| Reports (`ir.actions.report`) | **56** | `ir_act_report_xml` |
| Scheduled Actions (`ir.cron`) | **33** | `ir_cron` |
| Server Actions (`ir.actions.server`) | **25** | `ir_act_server` |
| Automated Actions (`base_automation`) | **0 (ตารางว่าง)** | ยืนยันแล้ว — ระบบไม่ใช้ base_automation |
| External deps ของ custom | **76 OCA + 41 Odoo Std + 1 l10n_th** | manifest/DB |

> หมายเหตุ: ตัวเลข menus/views/acl/rules/reports/crons ที่นี่นับจาก **XMLID ที่โมดูลนั้นสร้าง** (`ir_model_data.module`) ซึ่งแม่นกว่าการนับจากชื่อตารางตรง ๆ

## 3. Accounting Impact (จำแนกจากหลักฐานเชิงโครงสร้าง)

| ระดับ | จำนวน | ความหมาย |
|---|---|---|
| Direct | **22** | define/extend โมเดล `account.*` โดยตรง |
| Indirect | **28** | depends account/payment/l10n_th แต่ไม่แตะ `account.*` |
| None | **92** | ไม่พบหลักฐานโครงสร้างกระทบบัญชี |

### 22 โมดูลที่กระทบบัญชีโดยตรง (Direct) — ยืนยันแล้ว

| Module | account.* models ที่ touched |
|---|---|
| od19_accounting_advance | account.advance |
| od19_accounting_analytic_require | account.move |
| od19_accounting_bring_forward | account.asset; account.move; account.payment |
| od19_accounting_cheque | account.cheque; account.cheque.book; account.payment; account.payment.method |
| od19_accounting_dncn | account.move; account.move.dncn.reason; account.move.line |
| od19_accounting_features | account.move; account.payment; account.payment.register |
| od19_accounting_operational_closure | account.move |
| od19_accounting_payment_fee | account.payment |
| od19_accounting_payment_voucher_reports | account.move; account.payment; account.payment.register |
| od19_accounting_prepayment | account.move; account.payment |
| od19_asset_disposal | account.asset; account.move; account.move.line |
| od19_currency_rate_bot | account.move; account.payment |
| od19_document_pull | account.move; account.move.line |
| od19_etax_invoice | account.move |
| od19_hr_expense_enhanced | account.payment |
| od19_project_analytic | account.analytic.account |
| od19_project_timesheet_billing | account.analytic.line |
| od19_sale_wizards | account.move |
| od19_sales_contract_core | account.move |
| od19_sales_customer_risk_gate | account.payment.term |
| od19_sales_retention | account.move |
| od19_thai_tax_reports | account.move; account.move.line; account.tax; account.withholding.tax |

> ⚠️ **หมายเหตุความแม่นยำ**: การจำแนกนี้ยึด **โมเดล/ดีเพนเดนซี** ไม่ได้ยืนยันว่าเข้า journal entry จริงหรือไม่ — การยืนยันระดับ posting/journal ต้องทำใน STEP 7–8 (Accounting/Tax Traceability) เท่านั้น

## 4. Security สรุป (STEP 2.4)

- ACL 630 รายการ, Record Rules 103 รายการ, Groups 23 กลุ่ม กระจายใน 142 โมดูล
- โมดูลที่มีกลุ่มของตัวเองชัดเจน ได้แก่ `od19_role_catalog` (44 groups), `od19_security_roles` (4), `od19_iso_dar` (3), `od19_iso_print_control` (3), `od19_document_hub` (3)
- รายละเอียดต่อโมดูล: [step2_custom_groups.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_groups.csv) · [step2_custom_acl.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_acl.csv) · [step2_custom_rules.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_rules.csv)
- ยัง **ไม่** วิเคราะห์ว่า group ใด map กับ approval/posting — ต้องทำ STEP 10 (Security & Control)

## 5. Automation & Reports สรุป (STEP 2.5)

- Reports 56 รายการ · Crons 33 รายการ · Server Actions 25 รายการ
- **`base_automation` = 0 rows** → ระบบนี้ **ไม่ใช้** Odoo Automated Actions (ยืนยันแล้ว) — ตรรกะอัตโนมัติทั้งหมดอยู่ใน `ir.cron` + `ir.actions.server` + โค้ด Python
- รายละเอียด: [step2_custom_reports.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_reports.csv) · [step2_custom_crons.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_crons.csv) · [step2_custom_server_actions.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_custom_server_actions.csv)

## 6. Domain Clusters (ตาม Category)

กลุ่มโดเมนที่มีจำนวนโมดูลมาก: Sales 11 · Localization 10 · Productivity 9 · After-Sales 8 · ISO 8 · Service Center 8 · Payments 6 · Quality 6 · Accounting 5 · Tools 5 · Expenses 5 · Invoicing 4 · Project 4 · Inventory 3 · Purchases 3 · Reporting 3 · Document Management 3 (ที่เหลือกลุ่มละ 1–2)

> Category มาจาก `ir_module_category` จริง — ใช้จัดกลุ่มเพื่ออ่านง่าย **ไม่ใช่** หลักการทางกระบวนการธุรกิจ (Business Process จะทำใน STEP 3)

## 7. Findings / ความไม่สอดคล้องที่พบ (STEP 2)

| # | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| 1 | DB นับ model ownership ได้ 579 แต่ source `_name` ได้เพียง 362 | DB owned 579 − defined 362 = 217 ≈ extend 218 | VERIFIED (อธิบายได้ด้วย Odoo 19 pattern `_name`+`_inherit` ซ้ำ) |
| 2 | `ir_model_data` ใช้ XMLID **ชื่อเดียวกัน** ข้ามโมดูล (เช่น `model_res_partner`) → map module→model จาก DB ตรง ๆ ไม่น่าเชื่อถือ | ตรวจ `od19_partner_thai_fields`, `od19_accounting_features` | VERIFIED → จึงยึด source scan เป็นหลักสำหรับ defined/extend |
| 3 | Runtime โหลดโค้ดจาก release path เท่านั้น (repo `custom_addons/` ไม่อยู่ใน addons_path) | [odoo.conf](file:///c:/odoo-dev/odoo19/odoo.conf#L30-L56) + STEP 1 §7 | VERIFIED |
| 4 | Drift 8 โมดูลระหว่าง repo ↔ release | STEP 1 §7 | VERIFIED (ต้องเฝ้าระวัง) |
| 5 | `base_automation` ว่าง | query count = 0 | VERIFIED |

## 8. สิ่งที่ยังยืนยันไม่ได้ / Missing Info (ก่อนเข้า STEP 3)

| # | ประเด็น | เหตุผลที่ยังไม่ยืนยัน | ต้องทำใน STEP |
|---|---|---|---|
| 1 | Model→Model relationship (M2O/O2M/M2M/related/compute) | ยังไม่ดึง field-level relations | STEP 5–6 |
| 2 | Menu ที่ผู้ใช้เห็นจริง vs menu ที่ inherit/ซ่อน | ยังไม่ resolve `groups_id`/`action` depth | STEP 4 |
| 3 | Accounting posting จริง (journal/account/tax) | ต้องอ่าน config + data | STEP 7–8 |
| 4 | Approval flow / tier validation จริงต่อโมดูล | ต้อง resolve `tier.definition` | STEP 10 |
| 5 | โมดูลที่ "ติดตั้งแต่ไม่มีใครใช้" | ต้องอาศัย usage ลึก | STEP 3–4 |
| 6 | Mapping OCA ที่ custom อ้าง (76 โมดูล) ว่าใช้จริงส่วนใด | ยังไม่วิเคราะห์ OCA ภายใน | STEP 5–6 |

> ทั้งหมดยังไม่ใช่ "Unverified Relationship" — ยังไม่ถึงขั้นประกาศความสัมพันธ์ระหว่าง Model/Field

## 9. Confirmed Baseline หลัง STEP 2

- 142 custom modules: **362 models defined**, **218 models extended**
- Security: 630 ACL / 103 rules / 23 groups · Automation: 56 reports / 33 crons / 25 server actions / 0 base_automation
- Accounting Impact (เชิงโครงสร้าง): Direct 22 · Indirect 28 · None 92
- Custom พึ่งพา **76 OCA + 41 Odoo Std + 1 l10n_th**
- ไฟล์ผลลัพธ์ STEP 2 ทั้งหมดอยู่ใน [docs/erp-map/data/](file:///c:/odoo-dev/odoo19/docs/erp-map/data/)
- **Matrix หลัก**: [step2_module_inventory_matrix.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_module_inventory_matrix.csv)

## 10. แผน STEP 3 (Business Process Discovery)

STEP 3 = เปลี่ยนจาก "โมดูลมีอะไร" เป็น "องค์กรทำธุรกิจอะไร" โดย **ตรวจว่าระบบจริงมี process ใด** ก่อน (ไม่ถือว่ารายการโจทย์มีครบ):
1. ดึง model ทั้งหมดที่ **มีข้อมูลจริง** (`ir_model` ที่มี record > 0) เพื่อยืนยัน process ที่ใช้งาน
2. จัดกลุ่ม process → map กับ module ที่ยืนยันใน STEP 2
3. ระบุ process ที่ **ไม่มีหลักฐาน** ว่าใช้จริง → mark `Unverified / Not Present`
4. ส่งต่อ STEP 4 (Menu Mapping) เฉพาะ process ที่ยืนยัน

---

## Appendix A — Module Inventory Matrix (142 โมดูล)

คอลัมน์: **Module · Category · Acct Impact · Models Defined · Models Extended · Menus · ACL · Reports · Crons · Depends (external)** — รายการโมเดลแบบเต็มอยู่ใน [step2_module_inventory_matrix.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step2_module_inventory_matrix.csv)

| Module | Category | Acct Impact | Def | Ext | Menu | ACL | Rpt | Cron | Depends (external) |
|---|---|---|---|---|---|---|---|---|---|
| od19_accounting_advance | Payments | Direct | 1 | 0 | 1 | 2 | 0 | 0 | account |
| od19_accounting_analytic_require | Accounting | Direct | 0 | 2 | 0 | 2 | 0 | 0 | account |
| od19_accounting_bring_forward | Invoicing | Direct | 2 | 7 | 1 | 4 | 0 | 0 | account |
| od19_accounting_cheque | Payments | Direct | 3 | 3 | 2 | 4 | 1 | 0 | account |
| od19_accounting_dncn | Localization | Direct | 1 | 2 | 1 | 3 | 0 | 0 | account |
| od19_accounting_document_sequence | Account Charts | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account |
| od19_accounting_doubtful_debt | Invoicing | Indirect | 7 | 2 | 4 | 14 | 2 | 0 | account |
| od19_accounting_features | Localization | Direct | 12 | 5 | 4 | 22 | 1 | 0 | account |
| od19_accounting_money_in_report | Reporting | Indirect | 5 | 0 | 4 | 3 | 0 | 0 | account |
| od19_accounting_operational_closure | Uncategorized | Direct | 0 | 4 | 0 | 0 | 0 | 0 | account |
| od19_accounting_payment_fee | Accounting | Direct | 1 | 1 | 0 | 2 | 0 | 0 | account |
| od19_accounting_payment_voucher_reports | Payments | Direct | 0 | 5 | 2 | 0 | 3 | 0 | account |
| od19_accounting_petty_cash | Payments | Indirect | 2 | 0 | 3 | 4 | 1 | 0 | account |
| od19_accounting_prepayment | Payments | Direct | 0 | 3 | 0 | 0 | 0 | 0 | account |
| od19_accounting_reconcile_ui | Localization | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account_reconcile_oca |
| od19_accounting_reporting | Uncategorized | Indirect | 1 | 0 | 2 | 1 | 0 | 0 | account |
| od19_after_sales_reporting | After-Sales | None | 6 | 0 | 8 | 6 | 0 | 0 | - |
| od19_ai_assistant | Productivity | None | 7 | 2 | 3 | 3 | 0 | 0 | base_setup |
| od19_announcement | Internal | None | 2 | 0 | 2 | 4 | 0 | 1 | base |
| od19_app_taskbar | Productivity | None | 0 | 1 | 0 | 0 | 0 | 0 | web |
| od19_approval_center | Productivity | None | 2 | 0 | 2 | 2 | 0 | 0 | base |
| od19_apps_filter | Tools | None | 0 | 0 | 1 | 0 | 0 | 0 | base |
| od19_ar_ap_billing_summary | Uncategorized | Indirect | 3 | 0 | 6 | 3 | 0 | 0 | account |
| od19_asset_disposal | Accounting & Finance | Direct | 0 | 3 | 0 | 0 | 0 | 1 | account_asset_management |
| od19_asset_loan | Internal Operations | Indirect | 2 | 1 | 2 | 4 | 1 | 3 | account_asset_management |
| od19_asset_registry | Maintenance | None | 0 | 1 | 0 | 0 | 0 | 0 | mail |
| od19_barcode_camera | Inventory | None | 2 | 2 | 2 | 2 | 0 | 0 | barcodes |
| od19_billing_request | Accounting | Indirect | 2 | 8 | 3 | 12 | 0 | 0 | account |
| od19_claim_document | Document Management | None | 3 | 0 | 2 | 6 | 0 | 0 | hr |
| od19_contacts_partner_roles | Uncategorized | None | 0 | 1 | 0 | 0 | 0 | 0 | base |
| od19_currency_rate_bot | Configuration | Direct | 0 | 8 | 0 | 0 | 0 | 0 | currency_rate_update |
| od19_dashboard | Productivity | Indirect | 6 | 0 | 5 | 16 | 0 | 0 | account |
| od19_delivery_label | Delivery | None | 0 | 2 | 0 | 1 | 1 | 0 | hr |
| od19_dev_field_marker | Tools | None | 0 | 0 | 0 | 0 | 0 | 0 | base |
| od19_document_hub | Document Management | None | 5 | 1 | 4 | 8 | 0 | 0 | base |
| od19_document_intake | Document Management | None | 6 | 1 | 4 | 9 | 0 | 2 | - |
| od19_document_pull | Accounting | Direct | 7 | 4 | 1 | 6 | 0 | 0 | account |
| od19_document_scan | Document | None | 3 | 2 | 1 | 2 | 0 | 0 | base |
| od19_document_sequence | Localization | Indirect | 0 | 1 | 0 | 0 | 0 | 0 | l10n_th_base_sequence |
| od19_document_sign | Sign | None | 4 | 0 | 3 | 8 | 1 | 1 | mail |
| od19_etax_invoice | Localization | Direct | 5 | 4 | 5 | 12 | 1 | 0 | account |
| od19_field_hints | Productivity | None | 1 | 2 | 0 | 0 | 0 | 0 | base_setup |
| od19_fleet_accounting | Accounting | Indirect | 1 | 2 | 2 | 2 | 0 | 0 | account_fleet |
| od19_fleet_notification | Fleet | None | 0 | 2 | 0 | 0 | 0 | 1 | fleet |
| od19_goods_issue | Warehouse | None | 1 | 2 | 2 | 2 | 2 | 0 | hr |
| od19_helpdesk_extension | After-Sales | Indirect | 0 | 2 | 6 | 2 | 0 | 0 | account |
| od19_hr_advance | Expenses | Indirect | 2 | 1 | 1 | 5 | 0 | 0 | account |
| od19_hr_attendance_zkteco | Attendances | None | 2 | 2 | 4 | 4 | 0 | 1 | hr |
| od19_hr_expense_claim | Expenses | None | 2 | 2 | 5 | 7 | 1 | 0 | base_tier_validation |
| od19_hr_expense_enhanced | Expenses | Direct | 6 | 5 | 1 | 5 | 1 | 0 | account |
| od19_hr_expense_portal | Expenses | None | 1 | 1 | 2 | 3 | 1 | 0 | base_tier_validation |
| od19_hr_expense_thai | Expenses | None | 0 | 1 | 0 | 1 | 0 | 0 | base_tier_validation |
| od19_internal_issue | Internal Operations | None | 2 | 2 | 6 | 4 | 0 | 1 | base_tier_validation |
| od19_inventory_audit_count | Uncategorized | None | 2 | 0 | 1 | 4 | 0 | 0 | - |
| od19_inventory_execution_control | Uncategorized | None | 1 | 3 | 1 | 2 | 0 | 0 | - |
| od19_inventory_reporting | Uncategorized | None | 2 | 0 | 3 | 2 | 0 | 0 | - |
| od19_iso_annual_plan | Quality | None | 4 | 0 | 4 | 8 | 0 | 1 | base |
| od19_iso_calibration | ISO | None | 2 | 0 | 3 | 4 | 0 | 1 | hr |
| od19_iso_customer_satisfaction | ISO | None | 3 | 0 | 3 | 6 | 0 | 0 | hr |
| od19_iso_dar | Quality | None | 4 | 1 | 3 | 9 | 1 | 1 | base |
| od19_iso_document_control | Quality | None | 4 | 2 | 7 | 8 | 1 | 0 | base |
| od19_iso_internal_audit | ISO | None | 3 | 0 | 4 | 6 | 0 | 2 | hr |
| od19_iso_management_review | ISO | None | 3 | 0 | 2 | 6 | 0 | 0 | hr |
| od19_iso_nonconformity | ISO | None | 2 | 0 | 2 | 4 | 0 | 1 | hr |
| od19_iso_print_control | Quality | None | 5 | 1 | 9 | 16 | 4 | 1 | base |
| od19_iso_reporting | Quality | None | 0 | 1 | 10 | 0 | 0 | 0 | - |
| od19_iso_risk | ISO | None | 2 | 0 | 2 | 4 | 0 | 1 | hr |
| od19_iso_supplier_quality | ISO | None | 2 | 3 | 3 | 4 | 0 | 0 | hr |
| od19_iso_training | ISO | None | 4 | 0 | 4 | 8 | 0 | 1 | hr |
| od19_knowledge_enhanced | Knowledge | None | 0 | 1 | 1 | 0 | 0 | 0 | base |
| od19_meeting_room_booking | Productivity | None | 2 | 0 | 3 | 4 | 0 | 0 | calendar |
| od19_mis_balance_sheet | Invoicing | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account |
| od19_mis_financial_statements | Invoicing | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account |
| od19_misc_features | Tools | None | 4 | 4 | 4 | 4 | 0 | 0 | base |
| od19_notification_multi_channel | Tools | None | 4 | 2 | 4 | 5 | 0 | 1 | base |
| od19_oca_th_translations | Localization | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account_analytic_parent |
| od19_offline_draft | Productivity | None | 1 | 1 | 1 | 2 | 0 | 1 | web |
| od19_partner_document_sequence | CRM | None | 0 | 1 | 0 | 0 | 0 | 0 | base |
| od19_partner_thai_fields | Localization | None | 0 | 2 | 0 | 0 | 0 | 0 | base |
| od19_payment_pull | Payments | Indirect | 2 | 0 | 0 | 2 | 0 | 0 | account |
| od19_product_return | Sales | Indirect | 2 | 0 | 1 | 3 | 0 | 0 | account |
| od19_project_analytic | Project | Direct | 0 | 2 | 0 | 0 | 0 | 0 | hr |
| od19_project_document_sequence | Project | None | 0 | 4 | 0 | 0 | 0 | 0 | hr |
| od19_project_enhanced | Project | Indirect | 4 | 2 | 5 | 6 | 1 | 1 | account |
| od19_project_timesheet_billing | Project | Direct | 1 | 3 | 1 | 1 | 0 | 0 | account |
| od19_purchase_document_sequence | Purchases | None | 0 | 3 | 0 | 0 | 0 | 0 | hr |
| od19_purchase_jasper | Purchase | None | 6 | 0 | 4 | 12 | 0 | 0 | base_tier_validation |
| od19_purchase_procurement_core | Uncategorized | None | 0 | 5 | 0 | 0 | 0 | 0 | - |
| od19_purchase_request_extend | Purchase Management | Indirect | 0 | 2 | 0 | 0 | 0 | 0 | account_asset_management |
| od19_purchase_revision | Purchases | None | 0 | 1 | 0 | 0 | 0 | 0 | - |
| od19_purchase_terms | Purchases | None | 1 | 2 | 1 | 2 | 0 | 0 | purchase |
| od19_purchase_wizards | Purchase Management | Indirect | 2 | 4 | 0 | 4 | 0 | 0 | account |
| od19_quality_control | Quality | None | 2 | 1 | 1 | 4 | 0 | 0 | - |
| od19_quotation_document_sequence | Sales | None | 2 | 2 | 0 | 2 | 0 | 0 | hr |
| od19_recognition | Human Resources | None | 2 | 0 | 3 | 4 | 0 | 0 | hr |
| od19_reporting_jasper | Reporting | Indirect | 47 | 0 | 39 | 90 | 1 | 0 | account |
| od19_role_catalog | Administration | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account |
| od19_sale_jasper | Sales | None | 9 | 0 | 0 | 16 | 0 | 0 | - |
| od19_sale_report_native | Sales | None | 0 | 1 | 0 | 0 | 12 | 0 | - |
| od19_sale_terms | Sales | None | 1 | 1 | 1 | 2 | 0 | 0 | mail |
| od19_sale_wizards | Sales | Direct | 1 | 4 | 0 | 1 | 0 | 0 | account |
| od19_sales_billing_evidence | Uncategorized | None | 2 | 1 | 0 | 2 | 0 | 0 | - |
| od19_sales_confirm_stamp | Sales | None | 0 | 2 | 0 | 0 | 1 | 0 | hr |
| od19_sales_contract_core | Uncategorized | Direct | 5 | 3 | 2 | 5 | 0 | 0 | mail |
| od19_sales_currency_amount | Sales | None | 0 | 1 | 0 | 0 | 0 | 0 | sale |
| od19_sales_customer_risk_gate | Sales | Direct | 1 | 6 | 3 | 6 | 0 | 1 | account |
| od19_sales_oca_bridge_workflow | Uncategorized | None | 0 | 3 | 0 | 0 | 0 | 0 | base_exception |
| od19_sales_project_context | Uncategorized | None | 2 | 2 | 1 | 2 | 0 | 0 | mail |
| od19_sales_reporting | Uncategorized | None | 2 | 0 | 2 | 2 | 0 | 0 | - |
| od19_sales_retention | Sales | Direct | 1 | 3 | 2 | 1 | 1 | 2 | mail |
| od19_sales_services_jasper | Sales | None | 7 | 0 | 0 | 14 | 0 | 0 | - |
| od19_sales_stamp_report | Reporting | None | 5 | 0 | 2 | 2 | 1 | 0 | hr |
| od19_sc_core | Service Center | None | 7 | 0 | 5 | 14 | 0 | 0 | base |
| od19_sc_designer | Service Center | None | 1 | 0 | 1 | 1 | 0 | 0 | - |
| od19_sc_finance | Service Center | Indirect | 0 | 0 | 0 | 0 | 0 | 0 | account |
| od19_sc_hr | Service Center | None | 0 | 0 | 0 | 0 | 0 | 0 | hr |
| od19_sc_iso | Service Center | None | 0 | 0 | 0 | 0 | 0 | 0 | - |
| od19_sc_portal | Service Center | None | 2 | 0 | 2 | 4 | 0 | 0 | - |
| od19_sc_sd | Service Center | None | 0 | 0 | 0 | 0 | 0 | 0 | helpdesk_mgmt |
| od19_sc_ta | Service Center | None | 0 | 0 | 0 | 0 | 0 | 0 | maintenance |
| od19_security_roles | Administration | None | 0 | 3 | 0 | 0 | 0 | 1 | base |
| od19_service_card | After-Sales | None | 1 | 1 | 1 | 2 | 0 | 0 | hr |
| od19_service_contract | After-Sales | None | 0 | 2 | 1 | 0 | 0 | 2 | contract |
| od19_service_warranty | After-Sales | None | 1 | 3 | 1 | 2 | 0 | 0 | product_expiry |
| od19_stock_fifo | Inventory | None | 5 | 1 | 4 | 6 | 0 | 1 | mail |
| od19_stock_jasper | Inventory | None | 27 | 0 | 20 | 54 | 0 | 0 | base_tier_validation |
| od19_stock_picking_features | Operations | None | 1 | 1 | 0 | 2 | 0 | 0 | hr |
| od19_stock_valuation_adjustment | Stock Valuation | Indirect | 2 | 1 | 1 | 4 | 0 | 0 | account |
| od19_system_monitor | Productivity | None | 8 | 1 | 12 | 16 | 0 | 3 | base |
| od19_ta_asset | After-Sales | None | 2 | 2 | 5 | 4 | 0 | 0 | base |
| od19_ta_portal | After-Sales | None | 0 | 1 | 0 | 3 | 0 | 0 | - |
| od19_ta_service | After-Sales | None | 0 | 4 | 3 | 0 | 0 | 0 | helpdesk_mgmt |
| od19_thai_font_support | Localization | None | 0 | 0 | 0 | 0 | 0 | 0 | web |
| od19_thai_localization_base | Localization | Indirect | 0 | 2 | 0 | 0 | 0 | 0 | l10n_th |
| od19_thai_tax_reports | Localization | Direct | 20 | 6 | 20 | 16 | 16 | 0 | account |
| od19_transportation | Delivery | None | 2 | 2 | 3 | 4 | 0 | 0 | base_tier_validation |
| od19_ui_defaults | Tools | None | 0 | 1 | 8 | 0 | 0 | 0 | base |
| od19_user_guide_manual | User Guide | None | 0 | 0 | 1 | 0 | 0 | 0 | - |
| od19_user_guide_tours | User Guide | Indirect | 0 | 1 | 2 | 0 | 0 | 0 | account_asset_management |
| od19_validation | Technical | None | 1 | 0 | 0 | 0 | 0 | 0 | base |
| od19_web_navigation | Productivity | None | 0 | 0 | 0 | 0 | 0 | 0 | web |
| od19_website | Website | None | 3 | 6 | 7 | 9 | 0 | 0 | mail |
