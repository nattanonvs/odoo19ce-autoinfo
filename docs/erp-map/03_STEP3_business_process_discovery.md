# ERP End-to-End Module Relationship Map — STEP 3: Business Process Discovery

> สถานะเอกสาร: **Active / Working** (STEP 3 เท่านั้น)
> ต่อจาก: [02_STEP2_module_inventory.md](file:///c:/odoo-dev/odoo19/docs/erp-map/02_STEP2_module_inventory.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev`
> หลักการ: **ไม่ถือว่ารายการ process ในโจทย์มีอยู่ทั้งหมด** — ยืนยันจากหลักฐานจริง (root menu + โมดูลที่ติดตั้ง + ข้อมูลจริงในโมเดล)

## 1. วิธีการ (Method)

| ขั้น | หลักฐาน | วิธี |
|---|---|---|
| ขอบเขตธุรกิจที่ผู้ใช้เห็น | `ir_ui_menu` (root, `parent_id IS NULL`) | ดึง app menu ทั้งหมด |
| โมดูลที่รองรับ process | `ir_module_module.state` | ตรวจ installed / uninstalled / uninstallable |
| **process ที่ใช้งานจริง** | record count ของ "anchor model" ของแต่ละ process | `count(*)` ในตารางจริง |

คำสั่ง: `psql -U odoo -h localhost -d odoo19_pdev -w -c "select count(*) from <table>;"`
ผลดิบ: [step3_model_data_presence.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step3_model_data_presence.csv) · [step3_process_modules.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step3_process_modules.csv) · [step3_root_menus.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step3_root_menus.csv)

## 2. ขอบเขตธุรกิจจริง (39 Root Menu / App)

Accounting · Settings · Apps · Tests · Calendar · Contacts · CRM · Knowledge · Fleet · Helpdesk · Employees · Attendances · ค่าใช้จ่าย (hr_expense) · Time Off · Recruitment · Timesheets · Discuss · Maintenance · ผู้ช่วย AI · Announcements · Billing Requests · ศูนย์เอกสาร · Signing · ISO Management · Service Center · System Health · TA Asset Register · User Guide · Project · To-do · Purchase · Purchase Requests · Repairs · Sales · Dashboards · Inventory · Stock Requests · Link Tracker · Website

> หมายเหตุ: root menu "Purchase Requests" เป็นของ OCA `purchase_request` (ไอคอนถูก override โดย `od19_purchase_request_extend`) — ต้องยืนยันใน STEP 4

## 3. Process ที่ **ยืนยันว่ามีจริง** (มีหลักฐานข้อมูล)

เกณฑ์: anchor model มีตารางจริง + record > 0 (หรือโมดูล installed + menu)

| # | Process | Anchor Module | Anchor Model | Rows | สถานะ |
|---|---|---|---|---|---|
| 01 | Employee Lifecycle / HR | hr | hr.employee | 1 | VERIFIED (มีข้อมูลน้อย = ชุดทดสอบ) |
| 02 | HR – Departments | hr | hr.department | 2 | VERIFIED |
| 03 | Attendance | hr_attendance | hr.attendance | 0 | PARTIAL (โมดูล+เมนูติดตั้ง แต่ยังไม่มีข้อมูล) |
| 03b | Leave / Time Off | hr_holidays | hr.leave | 0 | PARTIAL |
| 04 | Payroll | — | hr.payslip | NO_TABLE | **NOT PRESENT** (ไม่มีโมดูล hr_payroll) |
| 05 | Employee Expense | hr_expense (+od19_hr_expense_*) | hr.expense | 38 | VERIFIED |
| 06 | Customer / Vendor | contacts/base | res.partner | 88 | VERIFIED |
| 07 | CRM | crm | crm.lead | 2 | VERIFIED |
| 08 | Sales | sale_management | sale.order | 17 | VERIFIED |
| 09 | Project | project | project.project / project.task | 14 / 8 | VERIFIED |
| 10 | Service / Support | helpdesk_mgmt / repair | helpdesk.ticket / repair.order | 9 / 16 | VERIFIED |
| 11 | Purchase Request | purchase_request (OCA) | purchase.request | 16 | VERIFIED |
| 12 | Purchase | purchase | purchase.order | 31 | VERIFIED |
| 13 | Inventory | stock | stock.picking / stock.quant | 4 / 0 | PARTIAL |
| 14 | Delivery | stock | stock.picking | 4 | PARTIAL |
| 15 | Customer Invoice | account | account.move | 52 | VERIFIED |
| 16 | Vendor Bill | account | account.move | 52 (รวม) | VERIFIED (ต้องแยก move_type) |
| 17 | Payment | account | account.payment | 30 | VERIFIED |
| 19 | Cash / Bank | account | account.journal (bank/cash) | 7 journals | VERIFIED (statement ยัง 0) |
| 22 | Fixed Asset | account (+od19_asset_*) | account.asset | 52 | VERIFIED |
| 23 | Tax | account / l10n_th_account_tax | account.tax | 22 | VERIFIED |
| 24 | General Ledger | account | account.move.line | 105 | VERIFIED |
| + | Fleet | fleet | fleet.vehicle | 43 | VERIFIED |
| + | Billing Request (custom) | od19_billing_request | od19.billing_request | 1 | VERIFIED |
| + | Cheque (custom) | od19_accounting_cheque | account.cheque | 20 | VERIFIED |
| + | Advance Payment (custom) | od19_accounting_advance | account.advance | 15 | VERIFIED |
| + | Maintenance | maintenance | maintenance.equipment | 18 | PARTIAL |

## 4. Process ที่ **ไม่มี / ยืนยันไม่ได้ว่าใช้จริง**

| Process (ตามโจทย์) | หลักฐาน | สถานะ |
|---|---|---|
| 04 Payroll | ไม่มีโมดูล `hr_payroll` ติดตั้ง; ไม่มีตาราง `hr_payslip` | NOT PRESENT |
| Manufacturing (ไม่อยู่ในโจทย์แต่ตรวจ) | `mrp` = uninstalled | NOT PRESENT |
| Point of Sale | `point_of_sale` = uninstalled | NOT PRESENT |
| Subscriptions | `sale_subscription` = uninstallable | NOT PRESENT |
| 25 Period Closing | ต้องมีหลักฐาน lock-date/close wizard — ยังไม่ยืนยัน (คาดว่าใช้ `od19_accounting_operational_closure`, `od19_accounting_bring_forward`) | PARTIAL — ตรวจ STEP 7/8 |
| 26 Financial Statements | มี OCA `account_financial_report`, `mis_builder`, custom `od19_mis_*` — ยังไม่ยืนยันว่ารันรายงานจริง | PARTIAL |
| 27 ยื่นภาษี/หน่วยงานภายนอก | มี `l10n_th_account_tax` + `od19_thai_tax_reports` + `od19_etax_invoice` — ยังไม่ยืนยัน output จริง | PARTIAL — ตรวจ STEP 8 |

## 5. การจับคู่ Process → Module (เบื้องต้น)

| Process | Module ที่มีหลักฐานว่าเกี่ยวข้อง |
|---|---|
| Purchase Request | `purchase_request` (OCA) + `od19_purchase_request_extend` + `od19_purchase_procurement_core` |
| Purchase | `purchase` + `od19_purchase_terms`, `od19_purchase_revision`, `od19_purchase_wizards`, `od19_purchase_jasper` |
| Sales | `sale_management` + `od19_sales_*` (12 โมดูล) + `sale_blanket_order` (OCA) |
| Inventory/Delivery | `stock` + `od19_stock_*`, `od19_delivery_label`, `od19_goods_issue` |
| Accounting | `account` + `od19_accounting_*` (10 โมดูล) + OCA account-financial-* |
| Tax | `l10n_th_account_tax` (OCA) + `od19_thai_tax_reports` + `od19_etax_invoice` |
| Expense | `hr_expense` + `od19_hr_expense_*` (4 โมดูล) |
| Service/Support | `helpdesk_mgmt`, `repair`, `maintenance` + `od19_service_*`, `od19_after_sales_reporting` |
| ISO | `od19_iso_*` (13 โมดูล) — ระบบบริหาร ISO เฉพาะ |
| Service Center | `od19_sc_*` (7 โมดูล) — ASC config engine |

## 6. สิ่งที่ยังยืนยันไม่ได้ / Missing Info (ก่อน STEP 4)

| # | ประเด็น | ต้องทำ |
|---|---|---|
| 1 | Process → Menu → Action → View ที่ผู้ใช้เห็นจริง | STEP 4 (Menu Mapping) |
| 2 | Vendor Bill vs Customer Invoice แยกจาก move_type จริง | STEP 4/7 |
| 3 | Period Closing / Financial Statement ใช้กลไกใด | STEP 7–8 |
| 4 | Tax output/filing จริง | STEP 8 |
| 5 | Approval / tier validation flow | STEP 10 |
| 6 | Attendance/Leave/Inventory มีข้อมูลจริงน้อย — เป็นแค่ test data | ระบุเป็นข้อจำกัด |

> รายการในข้อ 4 ไม่ใช่ "Unverified Relationship" — ยังไม่ถึงขั้นประกาศความสัมพันธ์ระหว่าง Model/Field

## 7. Confirmed Baseline หลัง STEP 3

- 39 business apps (root menu) — ยืนยันจาก DB
- Process ที่ **มีข้อมูลจริง**: Expense, CRM, Sales, Project, Service/Support, Purchase(Request), Inventory/Delivery, Invoice/Bill, Payment, Asset, Tax, GL, Fleet, Billing Request, Cheque, Advance
- Process ที่ **ไม่มีในระบบ**: Payroll, Manufacturing, POS, Subscriptions
- Process ที่ **ยังไม่ยืนยัน output**: Period Closing, Financial Statements, Tax filing

## 8. แผน STEP 4 (Menu Mapping)

1. สร้างเส้นทาง `Module → Main Menu → Sub Menu → Action → View → Model` จริงจาก DB (`ir_ui_menu` + `ir_act_window` + `ir_ui_view`)
2. ระบุว่า menu/action ใด **สร้าง/แก้ไข** ข้อมูลใน model ใด (จาก `res_model` + view type)
3. ผูก menu เข้ากับ 39 process ที่ยืนยันใน STEP 3
4. ระบุ menu ที่ inherit/ซ่อน (`groups_id`) เพื่อกัน "menu ที่เห็นใน XML ≠ menu ที่ผู้ใช้เห็น"
