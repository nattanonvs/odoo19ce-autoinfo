# วิเคราะห์ช่องว่าง คู่มือเดิม vs ระบบปัจจุบัน — Gap Analysis

> **Deliverable 2 ของ 16** · ต่อเนื่องจาก [01_manual_audit_report.md](01_manual_audit_report.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจ · **วันที่ตรวจสอบ:** 2026-12-02 · **ผู้ตรวจสอบ:** AI Agent (Trae) — รออนุมัติ
> **ขอบเขต:** เปรียบเทียบ "สิ่งที่คู่มือชุด A อ้างถึง" (138 anchors) กับ "โมดูลที่มีจริงใน `custom_addons/`" (~140 โมดูล)

---

## 1. วิธีอ่าน

- **Documented** = มีหัวข้อ `<h3 class="mod">` อ้างถึงโมดูลนี้ในคู่มือชุด A
- **New** = มีโมดูลจริง แต่ **ไม่มี**ในคู่มือ → ต้องเพิ่ม (ตรงกับความหมาย "New" ของ Phase 1)
- ระดับการตรวจ = Module/Menu (ตรวจจากไฟล์ได้) — ระดับ Field/Button/Status อยู่ใน Needs Verification (ดู Audit Report §7)

---

## 2. สรุปภาพรวมช่องว่าง

| ตัวชี้วัด | ค่า | หลักฐาน |
|---|---|---|
| โมดูลจริงทั้งหมด (มี `__manifest__.py`) | ~140 | `custom_addons/*/__manifest__.py` |
| โมดูลที่คู่มือชุด A อ้างถึง (unique) | ~100 | `docs/od19_user_guide/parts/*.html` |
| หัวข้อ anchors ในคู่มือ | 138 | idem |
| **โมดูลใหม่ที่ยังไม่มีในคู่มือ** | **~16 (ธุรกิจ) + 2 (base/meta)** | §3 |
| ส่วน (parts) ที่ยังเป็น Module/Domain-Based | 18/18 | Audit F-02 |
| Role Index / Cross-Reference / Module-to-Role Index | ไม่มี | Audit F-09 |

---

## 3. โมดูลใหม่ที่ยังไม่มีในคู่มือ (Gap: New Content Required)

> ทุกแถวอ้างหลักฐานจากไฟล์ `__manifest__.py` จริง · คอลัมน์ "สรุป" เอามาจาก `summary`/`description` ในไฟล์ (ไม่ใช่การคาดเดา)

| # | โมดูล | ชื่อ/สรุป (จาก manifest) | โดเมนที่จะไปอยู่ | สถานะ |
|---|---|---|---|---|
| G-01 | `od19_sc_core` | OD19 Service Center — Config Engine (ASC) ปรับแต่ง 5 มิติ (เมนู/ฟิลด์-ดีไซน์/คำนวณ/เชื่อมต่อ) เป็นข้อมูล ไม่ใช่โค้ด | Service Center (ใหม่) | New |
| G-02 | `od19_sc_designer` | Service Center — Designer | Service Center | New |
| G-03 | `od19_sc_finance` | Service Center — Finance | Service Center | New |
| G-04 | `od19_sc_hr` | Service Center — HR | Service Center | New |
| G-05 | `od19_sc_iso` | Service Center — ISO | Service Center | New |
| G-06 | `od19_sc_portal` | Service Center — Portal & Reports (`/my/service-center`) | Service Center | New |
| G-07 | `od19_sc_sd` | Service Center — SD | Service Center | New |
| G-08 | `od19_sc_ta` | Service Center — Template 01 (TA) "TA Service & Equipment Workload Monitoring" | Service Center | New |
| G-09 | `od19_ta_asset` | TA Asset Register (maintenance.equipment + res.partner; `od19.ta.plant`/`od19.ta.tank`) | TA / บริการ | New |
| G-10 | `od19_ta_service` | TA Service (ฐาน OCA `helpdesk_mgmt`; depends `od19_ta_asset`) | TA / บริการ | New |
| G-11 | `od19_accounting_bring_forward` | ยกยอดปิดงวด (AR/AP, CN/DN, Payment, สินทรัพย์ถาวร ฯลฯ) | บัญชี | New |
| G-12 | `od19_payment_pull` | ดึงใบวางบิล/ใบแจ้งหนี้ค้างชำระเข้าใบสำคัญจ่าย (wizard) | บัญชี | New |
| G-13 | `od19_claim_document` | เอกสารประกอบการเคลม | เอกสาร/บริการ | New |
| G-14 | `od19_mis_financial_statements` | งบการเงิน (Financial Statements บน OCA MIS Builder) | บัญชี/รายงาน | New |
| G-15 | `od19_iso_print_control` | ควบคุมการพิมพ์เอกสาร ISO | ISO | New |
| G-16 | `od19_iso_reporting` | รายงาน ISO | ISO | New |
| G-17 | `od19_hr_expense_claim` | โมดูลฐานใบเบิกค่าใช้จ่าย (ถูกอ้างอิงผ่าน `_thai`/`_enhanced`/`_portal` เท่านั้น) | HR/ค่าใช้จ่าย | New (เชิงโครงสร้าง) |
| G-18 | `od19_user_guide_manual` | ตัวให้บริการคู่มือในระบบ (route `/od19/guide`) — ไม่ใช่ฟังก์ชันธุรกิจ | เครื่องมือ (เอกสารผู้ใช้) | New (เครื่องมือ) |

> **หมายเหตุ:** G-01…G-08 อยู่ระหว่างการพัฒนา ("Service Center" ตามข้อเสนอ 2026-11-26) — ยังต้องยืนยันว่าติดตั้งใน `odoo19_pdev` แล้วหรือไม่ (Needs Verification)

---

## 4. โมดูลที่คู่มืออ้างถึงและระบบยังมีจริง (Documented — matched)

> ตรวจสอบแล้วว่าโมดูลที่คู่มืออ้างถึง **ยังมีจริง** ทั้งหมด (ไม่พบโมดูล "อ้างถึงแต่หายไป" ระดับโมดูล) — จึงไม่มีรายการ **Removed** ระดับโมดูลในรอบนี้
> รายการ Removed/Relocated ระดับ เมนู/ฟิลด์/ฟังก์ชัน จะถูกบันทึกใน Deliverable 3 (Content Change Matrix) และ Deliverable 13

กลุ่มที่จับคู่ได้ (ตัวอย่าง จัดกลุ่มตามโดเมน):

| โดเมน | โมดูลที่อ้างถึงและมีจริง (ตัวย่อ) |
|---|---|
| บัญชี/การเงิน | `od19_accounting_features`, `_cheque`, `_dncn`, `_prepayment`, `_petty_cash`, `_payment_fee`, `_reconcile_ui`, `_advance`, `_analytic_require`, `od19_etax_invoice`, `od19_thai_tax_reports`, `od19_mis_balance_sheet`, `od19_accounting_reporting`, `od19_accounting_money_in_report`, `od19_accounting_operational_closure`, `od19_accounting_doubtful_debt`, `od19_accounting_payment_voucher_reports`, `od19_currency_rate_bot`, `od19_billing_request`, `od19_accounting_document_sequence` |
| ขาย/บริการ | `od19_sales_customer_risk_gate`, `_billing_evidence`, `_confirm_stamp`, `_contract_core`, `_currency_amount`, `_oca_bridge_workflow`, `_project_context`, `_reporting`, `_retention`, `_services_jasper`, `od19_sale_report_native`, `od19_sale_terms`, `od19_sale_wizards`, `od19_sale_jasper`, `od19_quotation_document_sequence`, `od19_service_warranty`, `od19_service_card`, `od19_service_contract`, `od19_quality_control`, `od19_helpdesk_extension`, `od19_after_sales_reporting`, `od19_internal_issue` |
| จัดซื้อ | `od19_purchase_procurement_core`, `_request_extend`, `_revision`, `_document_sequence`, `_terms`, `_wizards`, `_jasper` |
| คลัง/โลจิสติกส์ | `od19_stock_picking_features`, `od19_stock_fifo`, `od19_stock_valuation_adjustment`, `od19_inventory_audit_count`, `od19_inventory_execution_control`, `od19_inventory_reporting`, `od19_goods_issue`, `od19_product_return`, `od19_delivery_label`, `od19_stock_jasper` |
| บุคคล/ค่าใช้จ่าย | `od19_hr_expense_thai`, `_enhanced`, `_portal`, `od19_hr_advance`, `od19_hr_attendance_zkteco`, `od19_meeting_room_booking`, `od19_recognition` |
| ISO | `od19_iso_document_control`, `_risk`, `_nonconformity`, `_internal_audit`, `_calibration`, `_training`, `_supplier_quality`, `_customer_satisfaction`, `_management_review`, `_dar`, `_annual_plan` |
| โครงการ | `od19_project_enhanced`, `od19_project_analytic`, `od19_project_timesheet_billing`, `od19_project_document_sequence` |
| ยานพาหนะ/ทรัพย์สิน | `od19_fleet_accounting`, `od19_fleet_notification`, `od19_transportation`, `od19_asset_disposal`, `od19_asset_loan` |
| เอกสาร/ความรู้ | `od19_document_hub`, `od19_document_pull`, `od19_document_sequence`, `od19_document_sign`, `od19_announcement`, `od19_knowledge_enhanced` |
| เว็บไซต์ | `od19_website` |
| AI/แดชบอร์ด/รายงาน | `od19_ai_assistant`, `od19_dashboard`, `od19_reporting_jasper`, `od19_user_guide_tours` |
| ความปลอดภัย/อนุมัติ | `od19_security_roles`, `od19_role_catalog`, `od19_approval_center`, `od19_notification_multi_channel` |
| ตั้งค่า/ยูทิลิตี้ | `od19_thai_localization_base`, `od19_thai_font_support`, `od19_oca_th_translations`, `od19_partner_thai_fields`, `od19_partner_document_sequence`, `od19_contacts_partner_roles`, `od19_web_navigation`, `od19_offline_draft`, `od19_field_hints`, `od19_ui_defaults`, `od19_apps_filter`, `od19_misc_features`, `od19_dev_field_marker` |

---

## 5. ช่องว่างเชิงโครงสร้าง (Structural Gap) — หัวใจของงาน

| มิติ | คู่มือเดิม (ชุด A) | เป้าหมาย (Role-Based + Task-Based) | ช่องว่าง |
|---|---|---|---|
| โครงสร้างหลัก | จัดตามโดเมน/โมดูล (18 parts) | Level 1 Role → Level 2 Process → Level 3 Task | **ต้องออกแบบ IA ใหม่ทั้งชุด** |
| จุดเริ่มของผู้ใช้ | "โมดูล X ทำอะไร" | "ฉันมีหน้าที่อะไร / ต้องทำอะไร" | **ต้องเพิ่ม Role Entry** |
| การเชื่อมงานข้ามฝ่าย | มี Business Flow part (8 เส้นทาง) | Task ที่มี Previous/Next + Handoff ชัด | มีทุน แต่ยังไม่เป็น Task-level |
| การอ้างสิทธิ์ | อธิบายรวมใน part 17 | ผูก Permission ต่อ Task | **ต้องเพิ่ม** |
| การค้นหา | มี search ใน HTML | ค้นได้ 9 มุมมอง (Role/Process/Task/Module/Menu/Status/Error/Keyword) | **ต้องเพิ่ม index หลายชุด** |
| ความซ้ำ/ขัดแย้ง | มีเนื้อหาซ้ำระหว่าง part | Single Source of Truth + Cross-Reference | **ต้องปรับ** |

---

## 6. รายการที่ยังต้องยืนยัน (Needs Verification) ที่เกี่ยวกับ Gap

| ID | ประเด็น | วิธีพิสูจน์ |
|---|---|---|
| NV-G-01 | โมดูล `od19_sc_*` และ `od19_ta_*` ติดตั้งใน `odoo19_pdev` แล้วหรือยัง / เปิดให้ผู้ใช้หรือยัง | ตรวจ `ir_module_module` state ใน DB |
| NV-G-02 | มีโมดูลอื่นที่ "มีจริงแต่ไม่ถูกอ้าง" นอกเหนือจาก §3 (ตรวจด้วยสคริปต์อัตโนมัติ) | สคริปต์ diff module list vs anchors |
| NV-G-03 | โมดูลที่ลบ/ยุบรวมไปแล้ว (เช่น ฟีเจอร์ที่ถูกรวมเข้า `od19_misc_features`) | อ่าน history/spec ย้อนหลัง |
| NV-G-04 | `od19_iso_reporting` / `od19_iso_print_control` / `od19_mis_financial_statements` / `od19_claim_document` มีผลต่อผู้ใช้จริงหรือเป็นงานเบื้องหลัง | เปิด manifest + menus.xml |

---

## 7. ข้อเสนอสำหรับ Phase 2 (Information Architecture)

1. ยึด IA 3 ระดับ: **Role → Business Process → Task/Scenario**
2. ใช้ **43 บทบาท / 10 ครอบครัว** จาก `role-matrix.md` เป็น Role Inventory ตั้งต้น (รอผู้ใช้ยืนยัน/ตัดทอนตามจริง)
3. ดึง Task จาก **Business Flow part เดิม (8 เส้นทาง A–G)** มาแปลงเป็น Task-level
4. จัดทำ Proposed TOC (Deliverable 7) ให้ผู้ใช้ตรวจ **ก่อน** เขียนเนื้อหา

---

## 8. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — Phase 1 Gap Analysis |
