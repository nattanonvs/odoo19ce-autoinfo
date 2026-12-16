# ERP End-to-End Module Relationship Map — STEP 1: System Discovery

> สถานะเอกสาร: **Active / Working Master (STEP 1 เท่านั้น)**
> หลักการ: ทุกข้อความอ้างอิงจาก **หลักฐานจริง** (Database + Source Code + odoo.conf) — ไม่เดา
> วันที่สำรวจ: 2026-12-08

## 1. วิธีการและแหล่งหลักฐาน (Evidence & Method)

| แหล่งหลักฐาน | ที่มา | ระดับความน่าเชื่อถือ |
|---|---|---|
| Odoo Version | `ir_module_module.latest_version` (DB `odoo19_pdev`) | ยืนยันแล้ว (VERIFIED) |
| Installed Modules | ตาราง `ir_module_module` state='installed' | ยืนยันแล้ว (VERIFIED) |
| Addons Path | [odoo.conf](file:///c:/odoo-dev/odoo19/odoo.conf#L30-L56) | ยืนยันแล้ว (VERIFIED) |
| Custom Addon Source | โฟลเดอร์ `custom_addons/` (repo) และ `C:\odoo-dev\od19_release\custom_addons` (runtime) | ยืนยันแล้ว (VERIFIED) |
| OCA Source | `third_party/oca/*` (git submodule) | ยืนยันแล้ว (VERIFIED) |
| กฎการทำงาน | [AGENTS.md](file:///c:/odoo-dev/odoo19/AGENTS.md) | ยืนยันแล้ว (VERIFIED) |

คำสั่งที่ใช้ (อ่านอย่างเดียว):
```
psql -U odoo -h localhost -d odoo19_pdev -w -c "select count(*) from ir_module_module where state='installed';"
```

## 2. Odoo Version & Edition

| รายการ | ค่า | สถานะ |
|---|---|---|
| Odoo Version (DB) | `19.0.1.3` | VERIFIED |
| Edition | Community Edition (CE) — repo `odoo19ce-autoinfo` | VERIFIED (จาก AGENTS.md) |
| ฐานข้อมูลหลัก | `odoo19_pdev` | VERIFIED |
| DB อื่นใน dbfilter | `odoo19_puat`, `odoo19_hist`, `odoo19_mig` | VERIFIED ([odoo.conf](file:///c:/odoo-dev/odoo19/odoo.conf#L20)) |
| HTTP Port | `8070` (gevent 8072) | VERIFIED |

> หมายเหตุ: `odoo19_uat` ถูกกล่าวถึงในคอมเมนต์ odoo.conf แต่ไม่อยู่ใน dbfilter ปัจจุบัน จึงไม่นับเป็น DB ที่ให้บริการ

## 3. Addons Path (จาก odoo.conf — โหลดตามลำดับความสำคัญ)

**กลุ่ม A — Odoo Core (ห้ามแก้):**
1. `C:\odoo-dev\odoo19\addons`
2. `C:\odoo-dev\odoo19\odoo\addons`

**กลุ่ม B — Custom runtime (instance จริงโหลดจากที่นี่):**
3. `C:\odoo-dev\od19_release\custom_addons`  ← **โหลดจริง**
   - หมายเหตุสำคัญ: `c:\odoo-dev\odoo19\custom_addons` (source ในเรพอ) **ไม่ถูกใส่ใน addons_path** ดังนั้น instance ที่รันอยู่ใช้โค้ดจากโฟลเดอร์ release เท่านั้น (ดูข้อ 7 Drift)

**กลุ่ม C — OCA Submodules (23 repos):**
`l10n-thailand, sale-blanket, sale-workflow, server-backend, server-tools, server-ux, helpdesk, account-financial-tools, purchase-workflow, tier-validation, reporting-engine, knowledge, website, currency, stock-logistics-request, account-invoicing, account-financial-reporting, account-reconcile, mis-builder, account-analytic, product-attribute, contract, server-env`

## 4. Module Inventory สรุป

ติดตั้งจริงทั้งหมด = **403 modules**

| ประเภท (Origin) | จำนวน | เกณฑ์จำแนก |
|---|---|---|
| Odoo Standard (Odoo S.A. / Odoo / odoo) | 158 | author = Odoo S.A. |
| Thailand Standard Localization (`l10n_th`) | 1 | author = Almacom (official addon ของ Odoo) |
| OCA (Odoo Community Association) | 102 | author มีคำว่า "Odoo Community Association (OCA)" |
| Custom ของบริษัท (`od19_*`) | 142 | name LIKE 'od19_%' |
| **รวม** | **403** | |

> หมายเหตุ: `od19_currency_rate_bot` มีผู้พัฒนาร่วม OCA แต่จัดเป็น Custom (เพราะเป็นโมดูล od19_)

## 5. Custom Modules (142) — ทะเบียนโมดูล

| Module | ผู้พัฒนา (author) | คำอธิบายสั้น |
|---|---|---|
| od19_accounting_advance | OD19 | OD19 Accounting - Advance Payment |
| od19_accounting_analytic_require | OD19 | OD19 Accounting Analytic Require |
| od19_accounting_bring_forward | OD19 | OD19 Accounting - Bring Forward (ยกยอดปิดงวด) |
| od19_accounting_cheque | Custom | OD19 Accounting - Cheque Management |
| od19_accounting_dncn | Custom | Thai Accounting - Debit Note / Credit Note / Remaster Invoice |
| od19_accounting_document_sequence | OD19 Custom | Accounting Document Sequences (OD19) |
| od19_accounting_doubtful_debt | OD19 | OD19 Accounting - Doubtful Debt (หนี้สงสัยจะสูญ) |
| od19_accounting_features | OD19 | OD19 Accounting Features |
| od19_accounting_money_in_report | TRAE | OD19 Accounting Money In Report |
| od19_accounting_operational_closure | TRAE | OD19 Accounting Operational Closure |
| od19_accounting_payment_fee | OD19 | OD19 Accounting Payment Fee |
| od19_accounting_payment_voucher_reports | Custom | OD19 Accounting - Payment Voucher & Receipt Reports |
| od19_accounting_petty_cash | OD19 | OD19 Accounting - Petty Cash |
| od19_accounting_prepayment | OD19 | OD19 Accounting - Prepare Payment (Billing) |
| od19_accounting_reconcile_ui | OD19 | OD19 Accounting Reconcile UI (OCA bridge) |
| od19_accounting_reporting | TRAE | OD19 Accounting Reporting |
| od19_after_sales_reporting | OD19 | OD19 After-Sales Reporting |
| od19_ai_assistant | OD19 | OD19 AI Assistant |
| od19_announcement | OD19 | Announcement |
| od19_app_taskbar | OD19 | OD19 App Taskbar (แถบแอปแบบ Taskbar) |
| od19_approval_center | The Auto-Info Co., Ltd. | OD19 Approval Center |
| od19_apps_filter | OD19 | OD19 Apps Filter |
| od19_ar_ap_billing_summary | TRAE | OD19 AR / AP Billing Summary |
| od19_asset_disposal | OD19 | Asset Disposal Workflow |
| od19_asset_loan | OD19 | Asset Loan Management |
| od19_asset_registry | OD19 | OD19 Asset Registry |
| od19_barcode_camera | OD19 | OD19 Barcode Camera |
| od19_billing_request | TRAE | OD19 Billing Request (คำขอเปิดบิลกลาง) |
| od19_claim_document | TRAE | OD19 Claim Document Store |
| od19_contacts_partner_roles | TRAE | OD19 Contacts Partner Roles |
| od19_currency_rate_bot | Auto-Info, Ecosoft, OCA | OD19 Currency Rate Bot (BOT Provider + Mini Bar) |
| od19_dashboard | OD19 | OD19 Dashboard Builder |
| od19_delivery_label | TRAE | OD19 Delivery Label (Goods Pending Shipment) |
| od19_dev_field_marker | Custom | OD19 Developer - Custom Field Marker |
| od19_document_hub | TRAE | OD19 Document Hub |
| od19_document_intake | TRAE | OD19 Document Intake |
| od19_document_pull | OD19 | OD19 Document Pull |
| od19_document_scan | OD19 | OD19 Document Scan |
| od19_document_sequence | Custom | Thai Document Sequence |
| od19_document_sign | Custom | Document Signing |
| od19_etax_invoice | OD19 | OD19 e-Tax Invoice & e-Receipt |
| od19_field_hints | OD19 | OD19 Field Hints |
| od19_fleet_accounting | OD19 | Fleet Accounting Integration |
| od19_fleet_notification | OD19 | Fleet Insurance & Service Notifications |
| od19_goods_issue | TRAE | OD19 Goods Issue (ใบเบิกสินค้า) |
| od19_helpdesk_extension | Custom | Helpdesk Extension (Internal + Sales Services) |
| od19_hr_advance | OD19 | OD19 HR - Employee Advance (เงินทดรองจ่ายพนักงาน) |
| od19_hr_attendance_zkteco | OD19 | HR Attendance - ZKTeco Device Integration |
| od19_hr_expense_claim | OD19 | OD19 HR - Expense Claim |
| od19_hr_expense_enhanced | OD19 | HR Expense Enhanced |
| od19_hr_expense_portal | OD19 | HR Expense Portal |
| od19_hr_expense_thai | OD19 | HR Expense Thai Localization |
| od19_internal_issue | OD19 | Internal Issue Management |
| od19_inventory_audit_count | TRAE | OD19 Inventory Audit Count |
| od19_inventory_execution_control | TRAE | OD19 Inventory Execution Control |
| od19_inventory_reporting | OD19 | OD19 Inventory Reporting |
| od19_iso_annual_plan | TRAE | ISO Annual Plan |
| od19_iso_calibration | TRAE | ISO Calibration Management |
| od19_iso_customer_satisfaction | TRAE | ISO Customer Satisfaction |
| od19_iso_dar | TRAE | ISO Document Action Request (DAR) |
| od19_iso_document_control | TRAE | ISO Document Control |
| od19_iso_internal_audit | TRAE | ISO Internal Audit |
| od19_iso_management_review | TRAE | ISO Management Review |
| od19_iso_nonconformity | TRAE | ISO Nonconformity & CAPA |
| od19_iso_print_control | TRAE | ISO Print & Distribution Control |
| od19_iso_reporting | OD19 | OD19 ISO Reporting |
| od19_iso_risk | TRAE | ISO Risk & Opportunity |
| od19_iso_supplier_quality | TRAE | ISO Supplier Quality |
| od19_iso_training | TRAE | ISO Training & Competence |
| od19_knowledge_enhanced | OD19 | Knowledge Enhanced |
| od19_meeting_room_booking | The Auto-Info Co., Ltd. | Meeting Room Booking |
| od19_mis_balance_sheet | TRAE | OD19 MIS Balance Sheet |
| od19_mis_financial_statements | TRAE | OD19 MIS Financial Statements (Header Level) |
| od19_misc_features | OD19 | OD19 Misc Features |
| od19_notification_multi_channel | AutoInfo | Notification Multi-Channel Gateway |
| od19_oca_th_translations | Custom | OCA Thai Translations (OD19) |
| od19_offline_draft | TRAE | OD19 Offline Draft |
| od19_partner_document_sequence | OD19 Custom | Partner Document Sequence (OD19) |
| od19_partner_thai_fields | Custom | Thai Partner Fields |
| od19_payment_pull | OD19 | OD19 Payment Pull |
| od19_product_return | Custom | Product Return / RMA |
| od19_project_analytic | OD19 | OD19 Project & Analytic Accounting |
| od19_project_document_sequence | OD19 Custom | Project Document Sequence (OD19) |
| od19_project_enhanced | OD19 | OD19 Project Enhanced |
| od19_project_timesheet_billing | OD19 | OD19 Project Timesheet Billing |
| od19_purchase_document_sequence | OD19 Custom | Purchase Document Sequence (OD19) |
| od19_purchase_jasper | OD19 | OD19 Purchase - Jasper Print Forms |
| od19_purchase_procurement_core | TRAE | OD19 Purchase Procurement Core |
| od19_purchase_request_extend | OD19 | OD19 Purchase Request Extension |
| od19_purchase_revision | OD19 Custom | Purchase Revision (OD19) |
| od19_purchase_terms | OD19 | OD19 Purchase Terms |
| od19_purchase_wizards | OD19 | OD19 Purchase Wizards |
| od19_quality_control | OD19 | Quality Control Inspection |
| od19_quotation_document_sequence | OD19 Custom | Quotation Document Sequence (OD19) |
| od19_recognition | The Auto-Info Co., Ltd. | Auto-Info Recognition & Belonging |
| od19_reporting_jasper | OD19 | OD19 Reporting - Jasper Reports Foundation |
| od19_role_catalog | OD19 | OD19 Role Catalog (Business Roles) |
| od19_sale_jasper | OD19 | OD19 Sales - Jasper Print Forms |
| od19_sale_report_native | OD19 | OD19 Sales - Native Sale Order Report (QWeb) |
| od19_sale_terms | OD19 | OD19 Sale Terms |
| od19_sale_wizards | OD19 | OD19 Sale Wizards |
| od19_sales_billing_evidence | OD19 | OD19 Sales Billing Evidence |
| od19_sales_confirm_stamp | OD19 Custom | Sales Confirm Stamp (OD19) |
| od19_sales_contract_core | OD19 | OD19 Sales Contract Core |
| od19_sales_currency_amount | OD19 | OD19 Sales Currency Amount |
| od19_sales_customer_risk_gate | OD19 | OD19 Sales Customer Risk and Credit Gate |
| od19_sales_oca_bridge_workflow | OD19 | OD19 Sales OCA Workflow Bridge |
| od19_sales_project_context | OD19 | OD19 Sales Project Context |
| od19_sales_reporting | OD19 | OD19 Sales Reporting |
| od19_sales_retention | OD19 | OD19 Sales - Retention (เงินประกันผลงาน) |
| od19_sales_services_jasper | OD19 | OD19 Sales Services - Jasper Print Forms |
| od19_sales_stamp_report | OD19 Custom | OD19 Sales Stamp Report |
| od19_sc_core | OD19 | OD19 Service Center — Config Engine (ASC) |
| od19_sc_designer | OD19 | OD19 Service Center — Designer |
| od19_sc_finance | OD19 | OD19 Service Center — Template 05 (Finance) |
| od19_sc_hr | OD19 | OD19 Service Center — Template 04 (HR) |
| od19_sc_iso | OD19 | OD19 Service Center — Template 03 (ISO) |
| od19_sc_portal | OD19 | OD19 Service Center — Portal & Reports |
| od19_sc_sd | OD19 | OD19 Service Center — Template 02 (SD) |
| od19_sc_ta | OD19 | OD19 Service Center — Template 01 (TA) |
| od19_security_roles | OD19 | OD19 Security Roles (Access Control Layer) |
| od19_service_card | OD19 | Service Card / Preventive Maintenance |
| od19_service_contract | OD19 | OD19 Service - Contracts |
| od19_service_warranty | OD19 | Service Warranty & Claims |
| od19_stock_fifo | OD19 | OD19 Stock FIFO Valuation |
| od19_stock_jasper | OD19 | OD19 Stock - Jasper Print Forms |
| od19_stock_picking_features | OD19 | OD19 Stock Picking Features |
| od19_stock_valuation_adjustment | OD19 | Stock Valuation Adjustment |
| od19_system_monitor | TRAE | OD19 System Health Monitor |
| od19_ta_asset | OD19 | OD19 TA Asset Register (ทะเบียนสินทรัพย์ ATG) |
| od19_ta_portal | OD19 | OD19 TA Portal |
| od19_ta_service | OD19 | OD19 TA Service (งานบริการ ATG) |
| od19_thai_font_support | TRAE | OD19 Thai Font & UI Localization |
| od19_thai_localization_base | Custom | Thai Localization Base |
| od19_thai_tax_reports | Custom | Thai Tax Reports |
| od19_transportation | OD19 | Transportation Management |
| od19_ui_defaults | OD19 | OD19 UI Defaults |
| od19_user_guide_manual | OD19 | User Guide Manual (Full Handbook) |
| od19_user_guide_tours | OD19 | User Guide Tours |
| od19_validation | OD19 | OD19 Validation Helper |
| od19_web_navigation | The Auto-Info Co., Ltd. | OD19 Web Navigation (Back / Forward) |
| od19_website | The Auto-Info Co., Ltd. | Auto-Info Corporate Website & Employee Portal |

## 6. OCA Modules (102) — ทะเบียนโมดูล

| Module | คำอธิบายสั้น |
|---|---|
| account_analytic_parent | Account Analytic Parent |
| account_analytic_tag | Account Analytic Tag |
| account_asset_management | Assets Management |
| account_billing | Billing Process |
| account_chart_update | Update Account Chart from template |
| account_check_deposit | Account Check Deposit |
| account_ebitda_report | EBITDA Report (MIS Builder) |
| account_financial_report | Account Financial Reports |
| account_fiscal_position_vat_check | Account Fiscal Position VAT Check |
| account_fiscal_year | Account Fiscal Year |
| account_invoice_constraint_chronology | Account Invoice Constraint Chronology |
| account_invoice_merge | Account Invoice Merge |
| account_invoice_pricelist | Account - Pricelist on Invoices |
| account_invoice_pricelist_sale | Account Invoice Pricelist - Sale |
| account_invoice_refund_link | Links between refunds and originator invoices |
| account_invoice_transmit_method | Invoice Transmit Method |
| account_invoice_triple_discount | Account Invoice Triple Discount |
| account_journal_lock_date | Account Journal Lock Date |
| account_lock_date_update | Account Lock Date Update |
| account_move_name_sequence | Account Move Number Sequence |
| account_move_template | Account Move Template |
| account_move_tier_validation | Account Move Tier Validation |
| account_netting | Account netting |
| account_reconcile_analytic_tag | Analytic tags in account reconciliation |
| account_reconcile_oca | Account Reconcile OCA |
| account_statement_base | Bank Statement Base |
| account_tax_balance | Tax Balance |
| auditlog | Audit Log |
| auto_backup | Database Auto-Backup |
| base_comment_template | Base Comments Templates |
| base_cron_exclusion | Base Cron Exclusion |
| base_exception | Exception Rule |
| base_export_manager | Manage model export profiles |
| base_external_dbsource | External Database Sources |
| base_kanban_stage | Kanban - Stage Support |
| base_revision | Base Revision (abstract) |
| base_search_fuzzy | Fuzzy Search |
| base_technical_user | Base Technical User |
| base_tier_validation | Base Tier Validation |
| base_tier_validation_formula | Base Tier Validation Formula |
| base_tier_validation_forward | Base Tier Validation Forward |
| base_user_role | User roles |
| base_view_inheritance_extension | Extended view inheritance |
| bi_sql_editor | BI SQL Editor |
| contract | Recurring - Contracts Management |
| contract_analytic_tag | Contract Analytic Tag |
| currency_rate_update | Currency Rate Update |
| database_cleanup | Database cleanup |
| date_range | Date Range |
| date_range_account | Date Range Account |
| document_knowledge | Documents Knowledge |
| document_page | Document Page |
| document_page_approval | Document Page Approval |
| document_page_tag | Document Page Tag |
| document_url | URL attachment |
| helpdesk_mgmt | Helpdesk Management |
| helpdesk_mgmt_project | Helpdesk Project |
| helpdesk_mgmt_sale | Helpdesk Sale Order |
| helpdesk_mgmt_sale_project | Helpdesk Sale Project |
| helpdesk_product | Helpdesk Product |
| hr_expense_analytic_tag | HR Expense Analytic Tag |
| hr_expense_tier_validation | Expense Tier Validation |
| kpi | Key Performance Indicators |
| l10n_th_account_tax | Thai Localization - VAT & Withholding Tax |
| l10n_th_amount_to_text | Thai Localization - Amount to Thai text |
| l10n_th_base_sequence | Thai Localization - Base Sequence |
| l10n_th_base_utils | Thai Localization - Base Utils Thai |
| mis_builder | MIS Builder |
| mis_builder_budget | MIS Builder Budget |
| mis_builder_cash_flow | MIS Builder Cash Flow |
| partner_statement | Partner Statement |
| product_set | Product set |
| purchase_allowed_product | Purchase and Invoice Allowed Product |
| purchase_order_type | Purchase Order Type |
| purchase_request | Purchase Request |
| purchase_request_tier_validation | Purchase Request Tier Validation |
| report_py3o | Py3o Report Engine |
| report_wkhtmltopdf_param | Report Wkhtmltopdf Param |
| report_xlsx | Base report xlsx |
| report_xlsx_helper | Report xlsx helpers |
| report_xml | XML Reports |
| sale_analytic_tag | Sale Analytic Tag |
| sale_automatic_workflow | Sale Automatic Workflow |
| sale_blanket_order | Sale Blanket Orders |
| sale_cancel_reason | Sale Cancel Reason |
| sale_company_currency | Company Currency in Sale Orders |
| sale_delivery_state | Sale Delivery State |
| sale_exception | Sale Exception |
| sale_order_revision | Sale order revisions |
| sale_order_type | Sale Order Type |
| sale_product_set | Sales product set |
| sale_stock_delivery_state | Sale Stock Delivery State |
| sale_stock_picking_blocking | Sale Stock Picking Blocking |
| scheduler_error_mailer | Scheduler Error Mailer |
| sentry | Sentry |
| server_action_mass_edit | Mass Editing |
| server_environment | Server configuration environment files |
| session_db | Store sessions in DB |
| sql_request_abstract | SQL Request Abstract |
| stock_request | Stock Request |
| stock_request_purchase | Stock Request Purchase |
| website_google_tag_manager | Google Tag Manager |

## 7. ความไม่สอดคล้องของ Source (Integrity / Drift) — พบจริง

| การเปรียบเทียบ | ผล |
|---|---|
| Installed (DB) ↔ Release path | **ตรงกัน 142/142** (release เป็น source of truth ของ instance) |
| Installed (DB) ↔ Repo `custom_addons/` | **ไม่ตรงกัน**: repo มี 138 โฟลเดอร์ |
| โมดูลติดตั้งแล้ว แต่ไม่มีใน repo source | `od19_ar_ap_billing_summary`, `od19_barcode_camera`, `od19_document_intake`, `od19_document_scan`, `od19_sales_stamp_report`, `od19_system_monitor` |
| โมดูลมีใน repo source แต่ยังไม่ติดตั้ง | `od19_service_equipment`, `od19_service_site` |

> ⚠️ ข้อควรระวังสำหรับการวิเคราะห์: repo `custom_addons/` ไม่ใช่ชุดเดียวกับที่ instance โหลดจริง — การวิเคราะห์ source ต้องอ้าง **release path** เป็นหลัก และรายการที่ต่างกัน 8 โมดูลต้องบันทึกเป็นความเสี่ยง

## 8. สิ่งที่ยังยืนยันไม่ได้ / ต้องตรวจเพิ่ม (Open Items)

| # | ประเด็น | ต้องทำอะไรต่อ |
|---|---|---|
| 1 | Dependencies ระหว่างโมดูล (depends) | ดึง `ir_module_module_dependency` เพื่อสร้าง dependency graph จริง |
| 2 | Menus / Actions / Views จริงที่ผู้ใช้เห็น | ดึง `ir_ui_menu`, `ir_actions_act_window`, `ir_ui_view` |
| 3 | Security Groups / ACL / Record Rules | ดึง `res_groups`, `ir_model_access`, `ir_rule` |
| 4 | Automated / Server / Scheduled Actions | ดึง `base_automation`, `ir_actions_server`, `ir_cron` |
| 5 | Reports ที่ใช้งานจริง | ดึง `ir_actions_report` |
| 6 | Accounting configuration (chart of accounts, taxes, journals) | ดึง `account_account`, `account_journal`, `account_tax` |
| 7 | ความต่างระหว่าง repo source กับ release (8 โมดูล) | ตรวจ git status/log ของ custom_addons |
| 8 | โมดูลที่ติดตั้งแต่ "ไม่ใช้งานจริง" (unused menu/model) | ต้องอาศัย STEP 3–4 |

> ทั้งหมดนี้ไม่ใช่ "Unverified Relationship" — ยังไม่ได้เข้าสู่ขั้นความสัมพันธ์ จึงยังไม่มีการสร้างความสัมพันธ์ใด ๆ

## 9. บันทึก Mapping ที่ยืนยันแล้ว (Confirmed Baseline)

- Odoo `19.0.1.3` CE, DB หลัก `odoo19_pdev`, port `8070`
- 403 modules = 158 Odoo Standard + 1 l10n_th + 102 OCA + 142 Custom (`od19_*`)
- Runtime โหลด custom จาก `C:\odoo-dev\od19_release\custom_addons` (142 โมดูล)
- OCA ดึงจาก 23 git submodule ใต้ `third_party/oca/`

## 10. แผน STEP 2 (Module Inventory ระดับลึก)

เป้าหมาย STEP 2: เปลี่ยนจาก "ทะเบียนชื่อโมดูล" เป็น **Module Inventory Matrix** ที่ trace ได้

จะใช้หลักฐานจาก DB (ไม่เดาจากชื่อ) โดยดึง:
- `ir_module_module_dependency` → depends จริงของแต่ละโมดูล (โดยเฉพาะ od19_*)
- `ir_model` + `ir_model_fields` → models/fields ที่แต่ละโมดูลสร้าง (module = 'od19_xxx')
- `ir_model_data` → XML IDs ที่โมดูลสร้าง (menus/actions/views/security)
- `ir_ui_menu`, `ir_actions_act_window`, `ir_ui_view` → menu → action → model → view
- `res_groups`, `ir_model_access`, `ir_rule` → security ต่อโมดูล

ผลลัพธ์ STEP 2 (คอลัมน์ตามโจทย์):
Module · Technical Name · Type · Depends · Main Models · Inherited Models · Menus · Major Functions · Accounting Impact · Related Modules

ลำดับการทำใน STEP 2:
1. Dependency graph ของ 142 custom modules (จัดกลุ่มเป็น cluster)
2. Ownership map: แต่ละ custom module สร้าง model อะไร + inherit model กลางอะไร
3. Cross-reference กับ Standard/OCA ที่เกี่ยวข้อง (โดยเฉพาะ account, sale, purchase, stock, hr_expense)
