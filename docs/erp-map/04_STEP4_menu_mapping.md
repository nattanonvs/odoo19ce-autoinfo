# ERP End-to-End Module Relationship Map — STEP 4: Menu Mapping

> สถานะเอกสาร: **Active / Working** (STEP 4 เท่านั้น)
> ต่อจาก: [03_STEP3_business_process_discovery.md](file:///c:/odoo-dev/odoo19/docs/erp-map/03_STEP3_business_process_discovery.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev`
> หลักการ: เส้นทาง menu ทั้งหมด **ดึงจาก DB จริง** (`ir_ui_menu` + `ir_actions_act_window` + `ir_model_data`) ไม่ได้อ่านจากไฟล์ XML เพียงอย่างเดียว — เพื่อให้เห็น "สิ่งที่ผู้ใช้เห็นจริง"

## 1. วิธีการ (Method)

ดึงเส้นทาง menu ด้วย recursive CTE จาก `ir_ui_menu` (root = `parent_id IS NULL`) แล้ว resolve:
- `module` จาก `ir_model_data` (`model='ir.ui.menu'`)
- `action` / `res_model` / `view_mode` จาก `ir_act_window` (แยกด้วย `split_part(action,',',2)`)

ผลลัพธ์: **1,090 menu paths** ทั้งระบบ · ในจำนวนนี้เป็น **custom (`od19_*`) 346 paths** → [step4_custom_menu_paths.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step4_custom_menu_paths.csv) · ทั้งหมด → [step4_menu_paths.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step4_menu_paths.csv)

## 2. รูปแบบเส้นทาง (Path Format)

```
Module → Main Menu → Sub Menu → ... → Action (ir.actions.act_window) → res_model → view_mode
```

ตัวอย่างจริง (ยืนยันจาก DB):

| Module | Path | Action | res_model | view_mode |
|---|---|---|---|---|
| od19_accounting_bring_forward | Accounting > Accounting Entries > Closing > Bring Forward | ir.actions.act_window,1481 | od19.bring.forward | list,form |
| account (core) | Accounting > Accounting Entries > Closing > Secure Entries | ir.actions.act_window,311 | account.secure.entries.wizard | form |
| account_move_template (OCA) | Accounting > Accounting Entries > Create Entry from Template | ir.actions.act_window,1286 | account.move.template.run | form |

## 3. การกระจาย Menu ของ Custom Module ตามโดเมน (leaf ที่มี res_model)

| โดเมน (root menu) | จำนวน menu leaf |
|---|---|
| Accounting | 85 |
| ISO Management | 39 |
| Inventory | 32 |
| Sales | 23 |
| System Health | 10 |
| ค่าใช้จ่าย (Expense) | 9 |
| ศูนย์เอกสาร (Document Hub) | 9 |
| Helpdesk | 8 |
| Settings | 8 |
| Service Center | 6 |
| TA Asset Register | 6 |
| Purchase | 5 |
| Project | 5 |
| Website | 4 |
| อื่น ๆ (Knowledge, Billing, Employees, Calendar, Signing, Stock Requests, Attendances, Dashboards, AI, Repairs, User Guide, Announcements, Maintenance, Fleet) | 20 |

> **222 distinct res_model** ถูกเปิดจาก custom menus — เป็นจุดตั้งต้นสำหรับ STEP 5 (Model Mapping)

## 4. Process → Menu (ผูกกับ STEP 3)

| Process | Root Menu ที่ผู้ใช้เข้า | ตัวอย่าง Sub-path (custom) |
|---|---|---|
| Accounting / GL | Accounting | Accounting > Accounting Entries > Closing > Bring Forward |
| Inventory / Delivery | Inventory | Inventory > ... (32 leaf) |
| Sales | Sales | Sales > ... (23 leaf) |
| Expense | ค่าใช้จ่าย | (9 leaf) |
| Helpdesk / Service | Helpdesk | (8 leaf) |
| Purchase | Purchase / Purchase Requests | (5 leaf) |
| Project | Project | (5 leaf) |
| ISO | ISO Management | (39 leaf) |
| Service Center | Service Center | (6 leaf) |
| Asset | TA Asset Register | (6 leaf) |

> เส้นทางแบบเต็มทุกรายการอยู่ใน Appendix A ด้านล่าง

## 5. Findings (STEP 4)

| # | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| 1 | Root menu "Purchase Requests" ถูก override ทั้งเส้นทางโดย custom | `step4_menu_paths.csv` (module = od19_purchase_request_extend) | VERIFIED |
| 2 | Root menu บางตัว resolve เป็น core module เดิมแต่ไอคอน/ไอเท็มเป็นของ custom | ต้อง resolve `groups_id` เพิ่ม (STEP 10) | PARTIAL |
| 3 | ยังไม่ตรวจ menu ที่ **ซ่อนด้วย groups** (`groups_id` ไม่ว่าง) | ยังไม่ดึง | ต้องทำ STEP 10 |
| 4 | view_mode ส่วนใหญ่เป็น `list,form` (Odoo 19 ใช้ `list` ไม่ใช่ `tree`) | ตัวอย่างจาก DB | VERIFIED |

## 6. สิ่งที่ยังยืนยันไม่ได้ / Missing Info (ก่อน STEP 5)

| # | ประเด็น | ต้องทำ |
|---|---|---|
| 1 | Menu ที่ผูก groups/ซ่อนจากผู้ใช้บาง role | STEP 10 |
| 2 | Field-level ที่ form/tree แสดงจริง (visible/invisible/required) | STEP 5–6 |
| 3 | Action ไม่ใช่ act_window (client/server/report) จาก menu | STEP 6/7 |
| 4 | ความสัมพันธ์ menu → สร้างหรือแก้ไข record | STEP 5 (ตามการ Analyze) |

## 7. Confirmed Baseline หลัง STEP 4

- 1,090 menu paths ทั้งระบบ · 346 เป็น custom
- 222 distinct res_model เปิดจาก custom menu
- โดเมน custom หนาแน่นสุด: Accounting (85), ISO (39), Inventory (32), Sales (23)
- เส้นทาง menu map ตรงกับ 39 apps ที่ยืนยันใน STEP 3

## 8. แผน STEP 5 (Model Mapping)

1. ดึง relationship จริงระดับ field: `ir_model_fields` (`ttype`, `relation`, `related`, `compute`) สำหรับ 222 res_model + โมเดลที่ custom define/extend
2. ระบุ Source Field → Target Model (M2O/O2M/M2M/related)
3. แยกตาม Business Object (Sales Order / Purchase Order / Invoice / Payment / Asset ฯลฯ)
4. ระบุ Relationship Type ให้ครบ (Many2one/One2many/Many2many/Related/Compute/Reference/Inheritance/Delegated)
5. เก็บเป็น Model Map Matrix (Markdown + CSV)

---

## Appendix A — Custom Menu Paths (346 รายการ)

คอลัมน์: Module · Level · Path · Action · res_model · view_mode · (ไฟล์เต็ม: [step4_custom_menu_paths.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step4_custom_menu_paths.csv))

| Module | Lvl | Path | res_model | view_mode |
|---|---|---|---|---|
| od19_accounting_bring_forward | 4 | Accounting > Accounting Entries > Closing > Bring Forward | od19.bring.forward | list,form |
| od19_accounting_features | 3 | Accounting > Accounting Entries > Period Clearing | od19.account.period.clear.wizard | form |
| od19_accounting_features | 3 | Accounting > Accounting Entries > Suspense / Intercompany Clearing | od19.account.suspense.clear.wizard | form |
| od19_accounting_features | 3 | Accounting > Accounting Entries > VAT Clearing | od19.account.vat.clear.wizard | form |
| od19_accounting_features | 3 | Accounting > Accounting Entries > WHT Clearing | od19.account.wht.clear.wizard | form |
| od19_accounting_cheque | 3 | Accounting > Configuration > Cheque Books | account.cheque.book | list,form |
| od19_accounting_dncn | 3 | Accounting > Configuration > DN/CN Reasons | account.move.dncn.reason | list,form |
| od19_reporting_jasper | 3 | Accounting > Configuration > Reports | - | - |
| od19_reporting_jasper | 4 | Accounting > Configuration > Reports > Jasper Database Connection | od19.jasper.db | list,form |
| od19_reporting_jasper | 4 | Accounting > Configuration > Reports > Report Actions | jasper.report.action | list,form |
| od19_reporting_jasper | 4 | Accounting > Configuration > Reports > Report Templates | jasper.report.template | list,form |
| od19_accounting_doubtful_debt | 3 | Accounting > Configuration > ช่วงอายุหนี้ (Aging Buckets) | od19.doubtful.debt.aging.line | list,form |
| od19_accounting_doubtful_debt | 3 | Accounting > Customers > Doubtful Debt | - | - |
| od19_accounting_doubtful_debt | 4 | Accounting > Customers > Doubtful Debt > ตั้งค่าเผื่อหนี้สงสัยจะสูญ | od19.doubtful.debt.provision | list,form |
| od19_accounting_doubtful_debt | 4 | Accounting > Customers > Doubtful Debt > ตัดหนี้สูญ | od19.doubtful.debt.writeoff | list,form |
| od19_accounting_payment_voucher_reports | 3 | Accounting > Customers > Receipt Vouchers | account.payment | list,form |
| od19_service_contract | 3 | Accounting > Customers > Service Contracts | contract.contract | list,form |
| od19_ui_defaults | 2 | Accounting > Dashboards | - | - |
| od19_accounting_reporting | 3 | Accounting > Dashboards > Finance Control Board | - | - |
| od19_etax_invoice | 2 | Accounting > e-Tax Invoice | - | - |
| od19_etax_invoice | 3 | Accounting > e-Tax Invoice > e-Tax Documents | od19.etax.document | list,form |
| od19_etax_invoice | 3 | Accounting > e-Tax Invoice > Import Purchase e-Tax | od19.etax.import | form |
| od19_etax_invoice | 3 | Accounting > e-Tax Invoice > RD Submissions | od19.etax.submission | list,form |
| od19_etax_invoice | 3 | Accounting > e-Tax Invoice > Signing Certificates | od19.etax.certificate | list,form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Advance Clear Form | dtr.adv.clear.form | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Advance Request At Date | dtr.adv.request.at.date.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Advance Request Condition | dtr.adv.request.condition.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Advance Request Form | dtr.adv.request.form | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) AR/AP Aging | ar.ap.aging.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) AR/AP Card | ar.ap.card.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Balance Sheet | balance.sheet.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Billing Condition | billing.condition.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Cheque Balance Report | cheque.balance.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Credit/Debit Note Report | credit.debit.note.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) General Ledger | general.ledger.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Invoice Actual Due Date | invoice.actual.due.date.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Invoice Condition | invoice.condition.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Payment Down Payment | payment.down.payment.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Payment Inbound | payment.inbound.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Payment Outbound | payment.outbound.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Petty Cash Payment Report | petty.cash.payment.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Petty Cash Request Report | petty.cash.request.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Prepayment Condition | prepayment.condition.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Profit and Loss | profit.loss.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Purchase Tax Report | purchase.tax.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Receipt Report | receipt.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Sales Tax Report | sales.tax.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Tax Invoice Report | tax.invoice.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) Trial Balance | trial.balance.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ค่าเสื่อมราคา | asset.depreciation.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ค่าเสื่อมราคา (รายบรรทัด) | asset.depreciation.line.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) งบการเงิน (ระดับ 3) | pl.bs.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) งบการเงิน (ระดับ 4) | pl.bs.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) งบการเงิน (หัวข้อบัญชี) | pl.bs.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ทะเบียนทรัพย์สิน | asset.card.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ทะเบียนทรัพย์สิน (QR) | asset.card.qrcode.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ทะเบียนทรัพย์สิน (บาร์โค้ด) | asset.card.barcode.report | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) ทะเบียนทรัพย์สิน (ฟอร์ม) | asset.card.form | form |
| od19_reporting_jasper | 3 | Accounting > Reporting > (J-Report OD15) มูลค่าตามบัญชี | book.value.report | form |
| od19_accounting_reporting | 3 | Accounting > Reporting > Accounting Operational Closure | od19.report.accounting.operational.closure | list |
| od19_ar_ap_billing_summary | 3 | Accounting > Reporting > AR / AP Billing Board | - | - |
| od19_ar_ap_billing_summary | 3 | Accounting > Reporting > AR / AP Billing Summary | - | - |
| od19_ar_ap_billing_summary | 4 | Accounting > Reporting > AR / AP Billing Summary > By Document | od19.ar.ap.billing.summary | list,pivot,graph |
| od19_ar_ap_billing_summary | 4 | Accounting > Reporting > AR / AP Billing Summary > By Partner | od19.ar.ap.billing.summary | pivot,list,graph |
| od19_ar_ap_billing_summary | 4 | Accounting > Reporting > AR / AP Billing Summary > By Period | od19.ar.ap.billing.summary | graph,pivot,list |
| od19_ar_ap_billing_summary | 4 | Accounting > Reporting > AR / AP Billing Summary > Generate Report | od19.ar.ap.billing.summary.wizard | form |
| od19_accounting_money_in_report | 3 | Accounting > Reporting > Money In Analysis | - | - |
| od19_accounting_money_in_report | 4 | Accounting > Reporting > Money In Analysis > Analysis Lines | od19.money.in.report.line | list,pivot,graph |
| od19_accounting_money_in_report | 4 | Accounting > Reporting > Money In Analysis > Generate Report | od19.money.in.report.wizard | form |
| od19_accounting_money_in_report | 4 | Accounting > Reporting > Money In Analysis > Report Runs | od19.money.in.report.run | list,form |
| od19_thai_tax_reports | 3 | Accounting > Reporting > Thai Tax Reports | - | - |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > Deferred Tax (TAS 12 — ภาษีเงินได้รอตัดบัญชี) | od19.deferred.tax.worksheet | list,form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > e-Withholding Tax (นำส่ง ภ.ง.ด. อิเล็กทรอนิกส์) | od19.ewht.submission | list,form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > NPAE Financial Statement (งบการเงินตามแบบ NPAE) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PND3 Register (แบบแสดงรายการ ภ.ง.ด.3) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PND50 Register (แบบแสดงรายการ ภ.ง.ด.50) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PND51 Register (แบบแสดงรายการ ภ.ง.ด.51) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PND53 Register (แบบแสดงรายการ ภ.ง.ด.53) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PND54 Register (แบบแสดงรายการ ภ.ง.ด.54) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PP30 Register (แบบแสดงรายการภาษีมูลค่าเพิ่ม ภ.พ.30) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PP36 Register (รายงานภาษีนำส่ง ภ.พ.36) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > PP40 SBT Register (รายงานภาษีธุรกิจเฉพาะ ภ.ธ.40) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > SBC3 DBD Filing (งบการเงินนำส่ง DBD ส.บช.3) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > Stamp Duty (อากรแสตมป์) | - | - |
| od19_thai_tax_reports | 5 | Accounting > Reporting > Thai Tax Reports > Stamp Duty (อากรแสตมป์) > Stamp Duty Rates (บัญชีอัตราอากรแสตมป์) | od19.stamp.duty.rate | list,form |
| od19_thai_tax_reports | 5 | Accounting > Reporting > Thai Tax Reports > Stamp Duty (อากรแสตมป์) > Stamp Duty Register (ทะเบียนอากรแสตมป์) | od19.stamp.duty | list,form |
| od19_thai_tax_reports | 5 | Accounting > Reporting > Thai Tax Reports > Stamp Duty (อากรแสตมป์) > Stamp Duty Report (รายงานทะเบียนอากรแสตมป์) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > VAT Purchase Register (สมุดรายการภาษีซื้อ) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > VAT Sales Register (สมุดรายการภาษีขาย) | thai.tax.report.wizard | form |
| od19_thai_tax_reports | 4 | Accounting > Reporting > Thai Tax Reports > WHT Register (สมุดภาษีหัก ณ ที่จ่าย) | thai.tax.report.wizard | form |
| od19_ui_defaults | 2 | Accounting > Treasury | - | - |
| od19_accounting_advance | 3 | Accounting > Treasury > Advance Payments | account.advance | list,form |
| od19_accounting_cheque | 3 | Accounting > Treasury > Cheques | account.cheque | list,form |
| od19_accounting_petty_cash | 3 | Accounting > Treasury > Petty Cash | - | - |
| od19_accounting_petty_cash | 4 | Accounting > Treasury > Petty Cash > Funds | petty.cash.fund | list,form |
| od19_accounting_petty_cash | 4 | Accounting > Treasury > Petty Cash > Transactions | petty.cash.transaction | list,form |
| od19_accounting_payment_voucher_reports | 3 | Accounting > Vendors > Payment Vouchers | account.payment | list,form |
| od19_announcement | 1 | Announcements | - | - |
| od19_announcement | 2 | Announcements > Announcements | announcement | list,form |
| od19_hr_attendance_zkteco | 3 | Attendances > Configuration > ZKTeco Devices | - | - |
| od19_hr_attendance_zkteco | 4 | Attendances > Configuration > ZKTeco Devices > Devices | hr.attendance.device | list,form |
| od19_hr_attendance_zkteco | 4 | Attendances > Configuration > ZKTeco Devices > Punch Logs | hr.attendance.device.log | list,form |
| od19_hr_attendance_zkteco | 2 | Attendances > HR Attendance Board | - | - |
| od19_billing_request | 1 | Billing Requests | - | - |
| od19_billing_request | 2 | Billing Requests > All Requests | od19.billing.request | list,kanban,form |
| od19_billing_request | 2 | Billing Requests > Billing Queue | od19.billing.request | list,kanban,form |
| od19_meeting_room_booking | 2 | Calendar > Meeting Rooms | - | - |
| od19_meeting_room_booking | 3 | Calendar > Meeting Rooms > Bookings | od19.meeting.room.booking | calendar,list,form |
| od19_meeting_room_booking | 3 | Calendar > Meeting Rooms > Room Catalog | od19.meeting.room | list,form |
| od19_dashboard | 2 | Dashboards > Custom Dashboards | - | - |
| od19_dashboard | 3 | Dashboards > Custom Dashboards > Configuration | - | - |
| od19_dashboard | 4 | Dashboards > Custom Dashboards > Configuration > Dashboards | od19.dashboard | list,form |
| od19_dashboard | 4 | Dashboards > Custom Dashboards > Configuration > Data Sources | od19.dashboard.source | list,form |
| od19_dashboard | 3 | Dashboards > Custom Dashboards > My Dashboards | - | - |
| od19_recognition | 2 | Employees > Recognition | - | - |
| od19_recognition | 3 | Employees > Recognition > Badges | od19.recognition.badge | list,form |
| od19_recognition | 3 | Employees > Recognition > Kudos | od19.recognition | list,form |
| od19_fleet_accounting | 3 | Fleet > Fleet > Fleet Accounting | - | - |
| od19_fleet_accounting | 4 | Fleet > Fleet > Fleet Accounting > Expense Categories | od19.vehicle.expense.category | list,form |
| od19_internal_issue | 3 | Helpdesk > Configuration > กฎการส่งเรื่องอัตโนมัติ | helpdesk.routing.rule | list,form |
| od19_helpdesk_extension | 2 | Helpdesk > Internal Helpdesk | - | - |
| od19_helpdesk_extension | 3 | Helpdesk > Internal Helpdesk > Internal Tickets | helpdesk.ticket | kanban,list,form,pivot |
| od19_helpdesk_extension | 3 | Helpdesk > Internal Helpdesk > My Internal Tickets | helpdesk.ticket | kanban,list,form |
| od19_internal_issue | 2 | Helpdesk > IT Support | helpdesk.ticket | list,kanban,form,pivot |
| od19_internal_issue | 2 | Helpdesk > Triage | helpdesk.ticket | list,kanban,form,pivot |
| od19_internal_issue | 2 | Helpdesk > คำขอแซงคิว | helpdesk.queue.request | list,form |
| od19_internal_issue | 2 | Helpdesk > ปรับปรุง-ISO | helpdesk.ticket | list,kanban,form,pivot |
| od19_internal_issue | 2 | Helpdesk > เรื่องของฉัน | helpdesk.ticket | list,kanban,form |
| od19_ui_defaults | 2 | Inventory > Dashboards | - | - |
| od19_inventory_reporting | 3 | Inventory > Dashboards > Logistics Board | - | - |
| od19_stock_fifo | 2 | Inventory > FIFO Valuation / มูลค่า FIFO | - | - |
| od19_stock_fifo | 3 | Inventory > FIFO Valuation / มูลค่า FIFO > BF Revaluation / ปรับมูลค่ายกมา | od19.stock.bf.revaluation | form |
| od19_stock_fifo | 3 | Inventory > FIFO Valuation / มูลค่า FIFO > FIFO As-Of / ประเมิน FIFO ณ วันที่ | od19.stock.fifo.asof | form |
| od19_stock_fifo | 3 | Inventory > FIFO Valuation / มูลค่า FIFO > FIFO Valuation Records / บันทึกมูลค่า FIFO | od19.stock.fifo | list,form |
| od19_inventory_audit_count | 3 | Inventory > Products > Audit Counts | od19.stock.count.session | list,form |
| od19_quality_control | 3 | Inventory > Products > QC Inspections | od19.qc.inspection | list,form |
| od19_service_card | 3 | Inventory > Products > Service Cards | od19.service.card | list,form |
| od19_transportation | 3 | Inventory > Products > Transportation | - | - |
| od19_transportation | 4 | Inventory > Products > Transportation > Transport Orders | od19.transport.order | list,form |
| od19_transportation | 4 | Inventory > Products > Transportation > Transport Routes | od19.transport.route | list,form |
| od19_stock_valuation_adjustment | 3 | Inventory > Products > Valuation Adjustments | od19.stock.valuation.adjustment | list,form |
| od19_inventory_execution_control | 3 | Inventory > Products > Valuation by Lot | od19.stock.valuation.by.lot | list |
| od19_inventory_reporting | 3 | Inventory > Reporting > Inventory Accuracy | od19.report.inventory.accuracy | list |
| od19_inventory_reporting | 3 | Inventory > Reporting > Movement Backlog | od19.report.inventory.movement.backlog | list |
| od19_stock_jasper | 3 | Inventory > Reporting > Stock Reports (J-Report OD15) | - | - |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Dead Stock | dead.stock.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Inventory Valuation | inventory.valuation.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Location Barcode | location.barcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Location QR Code | location.qrcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) LOT or S/N Barcode | product.lot.barcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) LOT or S/N QR Code | product.lot.qrcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Barcode | product.barcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Move (Aging) | inventory.move.aging.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Move (Special) | inventory.move.special.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Moves | inventory.move.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product QR Code | product.qrcode.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Valuation (Aging) | inventory.valuation.aging.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Product Valuation (Special) | inventory.valuation.special.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card | stock.card.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card (Purchase Return) | stock.card.po.return.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card (Purchase) | stock.card.po.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card (Sale Return) | stock.card.so.return.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card (Sale) | stock.card.so.report | form |
| od19_stock_jasper | 4 | Inventory > Reporting > Stock Reports (J-Report OD15) > (J-Report OD15) Stock Card (Stock Moving) | stock.card.stock.moving.report | form |
| od19_barcode_camera | 2 | Inventory > ประวัติการสแกน | od19.barcode.scan.log | list,form |
| od19_barcode_camera | 2 | Inventory > สแกนบาร์โค้ด | - | - |
| od19_iso_document_control | 1 | ISO Management | - | - |
| od19_iso_document_control | 2 | ISO Management > การจัดการ ISO | - | - |
| od19_iso_nonconformity | 3 | ISO Management > การจัดการ ISO > Nonconformity & CAPA | - | - |
| od19_iso_nonconformity | 4 | ISO Management > การจัดการ ISO > Nonconformity & CAPA > รายการไม่สอดคล้อง | od19.iso.nonconformity | list,form |
| od19_iso_management_review | 3 | ISO Management > การจัดการ ISO > การทบทวนระบบจัดการ | - | - |
| od19_iso_management_review | 4 | ISO Management > การจัดการ ISO > การทบทวนระบบจัดการ > รายการการทบทวน | od19.iso.management.review | list,form |
| od19_iso_training | 3 | ISO Management > การจัดการ ISO > การฝึกอบรมและความสามารถ | - | - |
| od19_iso_training | 4 | ISO Management > การจัดการ ISO > การฝึกอบรมและความสามารถ > ความสามารถ/ทักษะ | od19.iso.competence | list,form |
| od19_iso_training | 4 | ISO Management > การจัดการ ISO > การฝึกอบรมและความสามารถ > ตารางความสามารถพนักงาน | od19.iso.employee.competence | list,form |
| od19_iso_training | 4 | ISO Management > การจัดการ ISO > การฝึกอบรมและความสามารถ > หลักสูตรการฝึกอบรม | od19.iso.training.course | list,form |
| od19_iso_calibration | 3 | ISO Management > การจัดการ ISO > การสอบเทียบเครื่องมือ | - | - |
| od19_iso_calibration | 4 | ISO Management > การจัดการ ISO > การสอบเทียบเครื่องมือ > เครื่องมือวัดและสอบเทียบ | od19.iso.calibration.equipment | list,form |
| od19_iso_calibration | 4 | ISO Management > การจัดการ ISO > การสอบเทียบเครื่องมือ > บันทึกการสอบเทียบ | od19.iso.calibration.record | list,form |
| od19_iso_customer_satisfaction | 3 | ISO Management > การจัดการ ISO > ความพึงพอใจลูกค้า | - | - |
| od19_iso_customer_satisfaction | 4 | ISO Management > การจัดการ ISO > ความพึงพอใจลูกค้า > แบบสอบถามความพึงพอใจ | od19.iso.customer.satisfaction | list,form |
| od19_iso_customer_satisfaction | 4 | ISO Management > การจัดการ ISO > ความพึงพอใจลูกค้า > รายงานรายงวด | od19.iso.csat.period.report | list,form |
| od19_iso_risk | 3 | ISO Management > การจัดการ ISO > ความเสี่ยงและโอกาส | - | - |
| od19_iso_risk | 4 | ISO Management > การจัดการ ISO > ความเสี่ยงและโอกาส > รายการความเสี่ยง/โอกาส | od19.iso.risk | list,form |
| od19_iso_supplier_quality | 3 | ISO Management > การจัดการ ISO > คุณภาพผู้จำหน่าย | - | - |
| od19_iso_supplier_quality | 4 | ISO Management > การจัดการ ISO > คุณภาพผู้จำหน่าย > การประเมินผู้จำหน่าย | od19.iso.supplier.evaluation | list,form |
| od19_iso_supplier_quality | 4 | ISO Management > การจัดการ ISO > คุณภาพผู้จำหน่าย > รายชื่อผู้จำหน่ายที่อนุมัติ (ASL) | res.partner | list,form |
| od19_iso_internal_audit | 2 | ISO Management > การตรวจสอบภายใน | - | - |
| od19_iso_internal_audit | 3 | ISO Management > การตรวจสอบภายใน > การตรวจสอบ | od19.iso.audit | list,form |
| od19_iso_internal_audit | 3 | ISO Management > การตรวจสอบภายใน > ผลการตรวจสอบ | od19.iso.audit.finding | list,form |
| od19_iso_internal_audit | 3 | ISO Management > การตรวจสอบภายใน > แผนการตรวจสอบประจำปี | od19.iso.audit.program | list,form |
| od19_iso_document_control | 2 | ISO Management > ควบคุมเอกสาร | - | - |
| od19_iso_print_control | 3 | ISO Management > ควบคุมเอกสาร > ทะเบียนแจกจ่าย | od19.iso.distribution.list | list,form |
| od19_iso_dar | 3 | ISO Management > ควบคุมเอกสาร > ทะเบียนสำเนา | od19.iso.dar.copy.record | list,form |
| od19_iso_print_control | 3 | ISO Management > ควบคุมเอกสาร > ทะเบียนสำเนาควบคุม | od19.iso.print.copy | list,kanban,form |
| od19_iso_print_control | 3 | ISO Management > ควบคุมเอกสาร > ใบขอพิมพ์ | od19.iso.print.request | list,kanban,form |
| od19_iso_dar | 3 | ISO Management > ควบคุมเอกสาร > ใบคำขอ DAR | od19.iso.dar | list,kanban,form |
| od19_iso_print_control | 3 | ISO Management > ควบคุมเอกสาร > รายงานการพิมพ์ | - | - |
| od19_iso_print_control | 4 | ISO Management > ควบคุมเอกสาร > รายงานการพิมพ์ > ทะเบียนแจกจ่าย | od19.iso.distribution.list | list,form |
| od19_iso_print_control | 4 | ISO Management > ควบคุมเอกสาร > รายงานการพิมพ์ > ทะเบียนพิมพ์ | od19.iso.print.copy | list,form |
| od19_iso_print_control | 4 | ISO Management > ควบคุมเอกสาร > รายงานการพิมพ์ > สำเนาค้างคืน | od19.iso.print.copy | list,form |
| od19_iso_dar | 3 | ISO Management > ควบคุมเอกสาร > รายงานสรุป DAR | od19.iso.dar | pivot,graph,list |
| od19_iso_document_control | 3 | ISO Management > ควบคุมเอกสาร > เอกสารควบคุม | od19.iso.document | list,form |
| od19_iso_reporting | 2 | ISO Management > แดชบอร์ด ISO | - | - |
| od19_iso_document_control | 2 | ISO Management > ตั้งค่า | - | - |
| od19_iso_print_control | 3 | ISO Management > ตั้งค่า > ตั้งค่า ISO Print | - | - |
| od19_iso_print_control | 4 | ISO Management > ตั้งค่า > ตั้งค่า ISO Print > Sequences (ISO Print) | ir.sequence | list,form |
| od19_iso_annual_plan | 3 | ISO Management > ตั้งค่า > ประเภทกิจกรรมแผนงาน ISO | od19.iso.plan.activity.type | list,form |
| od19_iso_document_control | 3 | ISO Management > ตั้งค่า > ประเภทเอกสาร | od19.iso.document.category | list,form |
| od19_iso_document_control | 3 | ISO Management > ตั้งค่า > มาตรฐาน ISO | od19.iso.standard | list,form |
| od19_iso_annual_plan | 2 | ISO Management > แผนงาน ISO ประจำปี | - | - |
| od19_iso_annual_plan | 3 | ISO Management > แผนงาน ISO ประจำปี > ตารางแผนงานทั้งปี | od19.iso.annual.plan.line | list,form |
| od19_iso_annual_plan | 3 | ISO Management > แผนงาน ISO ประจำปี > แผนงานประจำปี | od19.iso.annual.plan | list,kanban,form |
| od19_iso_reporting | 2 | ISO Management > รายงาน ISO | - | - |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > คำขอที่ใช้งานอยู่ | od19.iso.dar | list,kanban,form |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > งานค้างรออนุมัติ | od19.iso.dar | list,kanban,form |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > ทะเบียนการพิมพ์ | od19.iso.print.copy | list,kanban,form |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > ทะเบียนเอกสารควบคุม | od19.iso.document | list |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > รายงานทะเบียนแจกจ่าย | od19.iso.distribution.line | list |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > รายงานประวัติการแก้ไข | od19.iso.document.revision | list |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > เอกสาร ISO ทั้งหมด | od19.iso.document | list,form |
| od19_iso_reporting | 3 | ISO Management > รายงาน ISO > เอกสารขึ้นทะเบียน | od19.iso.document | list,form |
| od19_ui_defaults | 2 | Knowledge > Content | - | - |
| od19_knowledge_enhanced | 3 | Knowledge > Content > Articles | document.page | list,form |
| od19_document_scan | 2 | Knowledge > สแกนเป็นบทความ | od19.scan.article.wizard | form |
| od19_asset_loan | 4 | Maintenance > Configuration > Settings > Asset Loan | - | - |
| od19_asset_loan | 5 | Maintenance > Configuration > Settings > Asset Loan > Loans | asset.loan | list,form |
| od19_ui_defaults | 2 | Project > Project Reports | - | - |
| od19_project_enhanced | 3 | Project > Project Reports > P&L Report | od19.project.pnl.report | form |
| od19_project_enhanced | 3 | Project > Project Reports > Projects without Analytic Account | project.project | list,form |
| od19_project_enhanced | 3 | Project > Project Reports > Projects without Job Number | project.project | list,form |
| od19_project_enhanced | 3 | Project > Project Reports > Risk Report | od19.project.risk.report | list,graph,pivot |
| od19_project_enhanced | 2 | Project > Project Types | od19.project.type | list,form |
| od19_purchase_terms | 3 | Purchase > Configuration > Purchase Term Templates | od19.purchase.term.template | list,form |
| od19_document_pull | 3 | Purchase > Reporting > GRNI (Received Not Invoiced) | purchase.order.line | list,pivot,form |
| od19_purchase_jasper | 3 | Purchase > Reporting > Purchases Report (J-Report OD15) | - | - |
| od19_purchase_jasper | 4 | Purchase > Reporting > Purchases Report (J-Report OD15) > (J-Report OD15) Purchase Order By Period | purchase.order.period.report | form |
| od19_purchase_jasper | 4 | Purchase > Reporting > Purchases Report (J-Report OD15) > (J-Report OD15) Purchase Order Outstanding By Period | purchase.order.outstanding.report | form |
| od19_purchase_jasper | 4 | Purchase > Reporting > Purchases Report (J-Report OD15) > (J-Report OD15) Received Order By Period | received.purchase.order.period.report | form |
| od19_service_warranty | 2 | Repairs > Warranty Claims | od19.warranty.claim | list,form |
| od19_ui_defaults | 2 | Sales > After-Sales | - | - |
| od19_after_sales_reporting | 3 | Sales > After-Sales > After-Sales Reporting | - | - |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > After-Sales Dashboard | - | - |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Customer Satisfaction | od19.report.after.sales.csat.period | pivot,graph,list |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Product Returns | od19.report.after.sales.product.return | pivot,graph,list |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Quality Control | od19.report.after.sales.qc.inspection | pivot,graph,list |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Service Cards | od19.report.after.sales.service.card | pivot,graph,list |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Service Tickets | od19.report.after.sales.ticket | pivot,graph,list |
| od19_after_sales_reporting | 4 | Sales > After-Sales > After-Sales Reporting > Warranty Claims | od19.report.after.sales.warranty.claim | pivot,graph,list |
| od19_helpdesk_extension | 3 | Sales > After-Sales > Sales Services | - | - |
| od19_helpdesk_extension | 4 | Sales > After-Sales > Sales Services > My Service Tickets | helpdesk.ticket | kanban,list,form |
| od19_helpdesk_extension | 4 | Sales > After-Sales > Sales Services > Service Tickets | helpdesk.ticket | kanban,list,form,pivot |
| od19_sale_terms | 3 | Sales > Configuration > Sale Term Templates | od19.sale.term.template | list,form |
| od19_ui_defaults | 2 | Sales > Contracts | - | - |
| od19_sales_retention | 3 | Sales > Contracts > Retentions (เงินประกันผลงาน) | od19.sales.retention | list,form |
| od19_sales_retention | 4 | Sales > Contracts > Retentions (เงินประกันผลงาน) > Retention Outstanding (ค้างคืน) | od19.sales.retention | pivot,list,form |
| od19_sales_contract_core | 3 | Sales > Contracts > Revenue Recognition Schedule | od19.contract.revenue.line | list |
| od19_sales_contract_core | 3 | Sales > Contracts > Sales Contracts | od19.sales.contract | list,form |
| od19_product_return | 3 | Sales > Orders > Product Returns | od19.product.return | list,form |
| od19_sales_customer_risk_gate | 3 | Sales > Reporting > Credit Gate | - | - |
| od19_sales_customer_risk_gate | 4 | Sales > Reporting > Credit Gate > Blocked Documents | od19.credit.gate.event | tree |
| od19_sales_customer_risk_gate | 4 | Sales > Reporting > Credit Gate > Credit Pending | res.partner | list,form |
| od19_sales_reporting | 3 | Sales > Reporting > Project Revenue | od19.sales.project.revenue.report | list |
| od19_sales_reporting | 3 | Sales > Reporting > Repeat Business | od19.sales.repeat.business.report | list |
| od19_misc_features | 3 | Sales > Reporting > Repeat Customer Enhanced | od19.repeat.customer.enhanced | list |
| od19_sales_stamp_report | 3 | Sales > Reporting > Stamp Date Analysis | od19.sales.stamp.report | list,pivot,graph |
| od19_sales_stamp_report | 3 | Sales > Reporting > Stamp Date Report (PDF / Excel) | od19.sales.stamp.report.wizard | form |
| od19_sales_project_context | 2 | Sales > Sale Projects | project.project | list,kanban,form |
| od19_project_timesheet_billing | 3 | Sales > To Invoice > Invoice Timesheets | od19.timesheet.invoice.wizard | form |
| od19_sc_core | 1 | Service Center | - | - |
| od19_sc_core | 2 | Service Center > Designed Templates | od19.sc.template | list,form |
| od19_sc_designer | 2 | Service Center > Designer | - | - |
| od19_sc_core | 2 | Service Center > Formulas | od19.sc.formula | list,form |
| od19_sc_core | 2 | Service Center > Integrations | od19.sc.integration.endpoint | list,form |
| od19_sc_portal | 2 | Service Center > KPI Cards | od19.sc.portal.kpi | list,form |
| od19_sc_portal | 2 | Service Center > Portal Pages | od19.sc.portal.page | list,form |
| od19_sc_core | 2 | Service Center > Revisions | od19.sc.revision | list,form |
| od19_ui_defaults | 2 | Settings > OD19 Tools | - | - |
| od19_approval_center | 3 | Settings > OD19 Tools > Approval Center | - | - |
| od19_approval_center | 4 | Settings > OD19 Tools > Approval Center > Approval Sources | od19.approval.source | list,form |
| od19_misc_features | 3 | Settings > OD19 Tools > Misc Features | - | - |
| od19_misc_features | 4 | Settings > OD19 Tools > Misc Features > Runtime Guard | od19.runtime.guard | list,form |
| od19_misc_features | 5 | Settings > OD19 Tools > Misc Features > Runtime Guard > Run Runtime Check | od19.runtime.guard.wizard | form |
| od19_notification_multi_channel | 3 | Settings > OD19 Tools > Notifications | - | - |
| od19_notification_multi_channel | 4 | Settings > OD19 Tools > Notifications > Channels | notification.channel | list,form |
| od19_notification_multi_channel | 4 | Settings > OD19 Tools > Notifications > My Preferences | notification.preference | list,form |
| od19_notification_multi_channel | 4 | Settings > OD19 Tools > Notifications > Queue | od19.notification.queue | list,form |
| od19_apps_filter | 3 | Settings > OD19 Tools > OD19 Modules | ir.module.module | kanban,list |
| od19_offline_draft | 3 | Settings > Technical > Offline Drafts | od19.draft | list,form |
| od19_document_sign | 1 | Signing | - | - |
| od19_document_sign | 2 | Signing > Documents | od19.document | list,form |
| od19_document_sign | 2 | Signing > Templates | od19.document.template | list,form |
| od19_goods_issue | 3 | Stock Requests > Master Data > ประเภทการเบิก / Issue Types | od19.goods.issue.type | list,form |
| od19_goods_issue | 3 | Stock Requests > Operations > ใบเบิกสินค้า / Goods Issue | stock.request.order | list,form |
| od19_system_monitor | 1 | System Health | - | - |
| od19_system_monitor | 2 | System Health > AI Triage | od19.health.ai.triage | list,form |
| od19_system_monitor | 2 | System Health > Capacity Forecast | od19.health.capacity.wizard | form |
| od19_system_monitor | 2 | System Health > Checks | od19.health.check | kanban,list,form,graph |
| od19_system_monitor | 2 | System Health > Configuration | - | - |
| od19_system_monitor | 3 | System Health > Configuration > Alert Rules | od19.health.rule | list,form |
| od19_system_monitor | 3 | System Health > Configuration > Maintenance Windows | od19.health.maintenance | list,calendar,form |
| od19_system_monitor | 3 | System Health > Configuration > Settings | res.config.settings | form |
| od19_system_monitor | 2 | System Health > Dashboard | od19.health.check | kanban,list,graph |
| od19_system_monitor | 2 | System Health > Incidents | od19.health.incident | list,form,graph |
| od19_system_monitor | 2 | System Health > Results | od19.health.result | list,form,graph,pivot |
| od19_system_monitor | 2 | System Health > Watchdogs | od19.health.watchdog | kanban,list,form |
| od19_ta_asset | 1 | TA Asset Register | - | - |
| od19_ta_asset | 2 | TA Asset Register > ATG Equipment | maintenance.equipment | kanban,list,form |
| od19_ta_asset | 2 | TA Asset Register > Plants & Tanks | od19.ta.plant | list,form |
| od19_ta_asset | 3 | TA Asset Register > Plants & Tanks > Tanks | od19.ta.tank | list,form |
| od19_ta_service | 2 | TA Asset Register > Service | - | - |
| od19_ta_service | 3 | TA Asset Register > Service > My Service Tickets | helpdesk.ticket | kanban,list,form |
| od19_ta_service | 3 | TA Asset Register > Service > Service Tickets | helpdesk.ticket | kanban,list,form,pivot |
| od19_ta_asset | 2 | TA Asset Register > TA Companies | res.partner | list,kanban,form |
| od19_user_guide_tours | 1 | User Guide | - | - |
| od19_user_guide_tours | 2 | User Guide > Interactive Tours | web_tour.tour | list,form |
| od19_user_guide_manual | 2 | User Guide > คู่มือการใช้งาน (ฉบับเต็ม) | - | - |
| od19_website | 2 | Website > Customer Portal | - | - |
| od19_website | 3 | Website > Customer Portal > Customer Notices | od19.customer.notice | list,form |
| od19_website | 2 | Website > Recruitment | - | - |
| od19_website | 3 | Website > Recruitment > Applications | od19.job.application | list,form |
| od19_website | 3 | Website > Recruitment > Configuration | - | - |
| od19_website | 4 | Website > Recruitment > Configuration > Published Jobs | od19.job.opening | list,form |
| od19_website | 3 | Website > Recruitment > Job Openings | od19.job.opening | list,form |
| od19_hr_advance | 2 | ค่าใช้จ่าย > Employee Advances | od19.hr.advance | list,form |
| od19_hr_expense_claim | 2 | ค่าใช้จ่าย > เงินสดย่อย (ฝ่ายบัญชี) | od19.expense.claim | list,kanban,form |
| od19_hr_expense_claim | 2 | ค่าใช้จ่าย > ใบขอเงินทดรอง | od19.expense.claim | kanban,list,form |
| od19_hr_expense_claim | 2 | ค่าใช้จ่าย > ใบเบิกของฉัน | od19.expense.claim | kanban,list,form |
| od19_hr_expense_portal | 2 | ค่าใช้จ่าย > ใบเบิกของฉัน | hr.expense | kanban,list,form |
| od19_hr_expense_claim | 2 | ค่าใช้จ่าย > ใบเบิกทั้งหมด | od19.expense.claim | list,kanban,form |
| od19_hr_expense_portal | 2 | ค่าใช้จ่าย > ยื่นใบเบิกค่าใช้จ่าย | od19.expense.quick.create | form |
| od19_hr_expense_enhanced | 2 | ค่าใช้จ่าย > รถของฉัน | od19.employee.vehicle | list,form |
| od19_hr_expense_claim | 2 | ค่าใช้จ่าย > ศูนย์งานฝ่ายบัญชี (Employee Expenses) | od19.expense.claim | list,kanban,form |
| od19_ai_assistant | 1 | ผู้ช่วย AI | - | - |
| od19_ai_assistant | 2 | ผู้ช่วย AI > แชทผู้ช่วย AI | - | - |
| od19_ai_assistant | 2 | ผู้ช่วย AI > ประวัติการสนทนา | od19.ai.chat | list,form |
| od19_document_hub | 1 | ศูนย์เอกสาร | - | - |
| od19_document_intake | 2 | ศูนย์เอกสาร > กฎจัดหมวด | od19.document.classify.rule | list,form |
| od19_document_intake | 2 | ศูนย์เอกสาร > กล่องรับเข้า | od19.document.inbox | kanban,list,form |
| od19_document_hub | 2 | ศูนย์เอกสาร > คลังเอกสารกลาง | ir.attachment | list,form |
| od19_document_intake | 2 | ศูนย์เอกสาร > ช่องทางรับเอกสาร | od19.document.channel | list,form |
| od19_claim_document | 2 | ศูนย์เอกสาร > ทะเบียนแบบฟอร์ม | od19.claim.form | list,form |
| od19_document_hub | 2 | ศูนย์เอกสาร > นโยบายการเก็บรักษา | od19.document.retention.policy | list,form |
| od19_claim_document | 2 | ศูนย์เอกสาร > แฟ้มเรื่องเรียกร้อง | od19.claim.request | list,form |
| od19_document_hub | 2 | ศูนย์เอกสาร > หมวดหมู่เอกสาร | od19.document.category | list,form |
| od19_document_intake | 2 | ศูนย์เอกสาร > อัปโหลดยกชุด | od19.document.intake.upload.wizard | form |
