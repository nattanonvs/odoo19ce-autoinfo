# สารบัญคู่มือที่เสนอ — Proposed Table of Contents

> **Deliverable 7 ของ 16** · ต่อเนื่องจาก [04_role_inventory.md](04_role_inventory.md) · [06_proposed_information_architecture.md](06_proposed_information_architecture.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจ **ก่อน** เริ่มเขียนเนื้อหา (Deliverable 9–10)
> **วันที่จัดทำ:** 2026-12-02 · **ผู้จัดทำ:** AI Agent (Trae) — รออนุมัติ
> **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)

---

## 1. วิธีอ่านสารบัญนี้

- **Level 1 (Role)** = 12 archetype จาก [04_role_inventory.md §7](04_role_inventory.md)
- **Level 2 (Process)** = กลุ่มงานต่อบทบาท
- **Level 3 (Task)** = งานที่ต้องทำจริง (จะเขียนเป็น T1 Task Page 22 หัวข้อใน Phase 4)
- ป้ายกำกับ: `[NEW]` = ยังไม่มีในคู่มือเดิม · `[NV]` = ต้องยืนยัน · `[SHARED]` = ใช้ร่วมหลาย Role · `[SoD]` = จุดแยกหน้าที่
- **ที่มา (Source)** อ้าง part/โมดูลจริง — Task ที่เขียนได้ทันทีคือ Task ที่มี Source ชัด; Task `[NV]` ต้องตรวจก่อนเขียน

> **หมายเหตุ:** ตัวเลข Task ด้านล่างเป็น **จำนวนเป้าหมาย (proposed)** — จำนวนจริงที่เขียนจะยืนยันตอนทำ Role-to-Process Matrix (Deliverable 5)

---

## 2. สารบัญหลัก (Level 1 → Level 2 → Level 3)

### R1 · พนักงานทั่วไป (Employee) — 4 บทบาท: `role_employee_base`, `meeting_room_user`, `helpdesk_internal`, `knowledge_user`

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 1.1 เริ่มต้นใช้งานระบบ | เข้าสู่ระบบครั้งแรก · ตั้งค่าโปรไฟล์ · เลือกภาษา | part `overview` | Verified (part มี) |
| | ทำความรู้จักหน้าจอ · ค้นหาเมนู · ใช้คู่มือ (route `/od19/guide`) | part `overview` | Verified |
| 1.2 จัดการข้อมูลส่วนตัว | ดู/แก้ข้อมูลพนักงานของตัวเอง | `hr` | [NV] |
| | อัปเดตข้อมูลติดต่อ/ที่อยู่ (partner thai fields) | `od19_partner_thai_fields` | [NV] |
| 1.3 ประชุม & จองห้องประชุม | จองห้องประชุม · ยกเลิก/เลื่อนการจอง | `od19_meeting_room_booking` | Verified (part `website`) |
| 1.4 แจ้งปัญหา & ขอความช่วยเหลือ | เปิดตั๋ว Helpdesk ภายใน · ติดตามสถานะตั๋ว | `od19_helpdesk_extension` | Verified (part `service`) |
| 1.5 ความรู้ & ประกาศ | ค้นหาองค์ความรู้ · รับประกาศบริษัท | `od19_knowledge_enhanced`, `od19_announcement` | Verified (part `documents`) |
| 1.6 การลงเวลา & การลา | ลงเวลาทำงาน · ส่งคำขอลา | `od19_hr_attendance_zkteco`, `hr` | [NV] |
| 1.7 ค่าใช้จ่ายพนักงาน [SHARED→R8] | ส่งใบเบิกค่าใช้จ่าย · ติดตามสถานะใบเบิก | `od19_hr_expense_*` | Verified (part `hr_expense`) |
| 1.8 เอกสารของฉัน | ดูเอกสารที่เกี่ยวข้อง · ลงนามรับทราบ | `od19_document_hub`, `od19_document_sign` | [NV] |

### R2 · หัวหน้างาน / Supervisor–Manager (cross-cutting)

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 2.1 ภาพรวมการอนุมัติ | ดูรายการรออนุมัติของทีม · อนุมัติ/ส่งกลับ/ปฏิเสธ (Tier Validation) | `od19_approval_center` | [NV] |
| | ติดตามสถานะงานที่อนุมัติแล้ว | `od19_approval_center` | [NV] |
| 2.2 ตรวจงบประมาณ & วงเงิน | ตรวจงบประมาณคงเหลือ | `od19_project_analytic`, `od19_dashboard` | [NV] |
| | อนุมัติวงเงินเครดิต [SoD] | `od19_sales_customer_risk_gate` | Verified (SoD-1/2) |
| 2.3 ติดตามงานทีม | ดูแดชบอร์ดทีม · มอบหมายผู้รับผิดชอบ | `od19_dashboard` | Verified (part `ai_dashboard`) |
| 2.4 งานค้าง & SLA | ตรวจรายการค้าง | `od19_dashboard` | [NV] |

### R3 · ฝ่ายขาย (Sales) — ครอบครัว B

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 3.1 จัดการลูกค้า & ผู้ติดต่อ | สร้าง/แก้ไขลูกค้า · จัดการผู้ติดต่อ | `sales_team`, part `sales` | Verified |
| | ตรวจวงเงินเครดิต/บัญชีดำลูกค้า [SoD] | `od19_sales_customer_risk_gate` | Verified |
| 3.2 จัดทำใบเสนอราคา | สร้างใบเสนอราคา · ตั้งเงื่อนไขการขาย | `od19_sale_terms`, part `sales` | Verified |
| | ขออนุมัติเงื่อนไขพิเศษ/ส่วนลด | `od19_sales_oca_bridge_workflow` | [NV] |
| 3.3 ยืนยันคำสั่งขาย & ตรวจเครดิต | ยืนยันคำสั่งขาย (confirm stamp) | `od19_sales_confirm_stamp` | Verified |
| | ส่งเรื่องตรวจสอบเครดิต → ผู้ตรวจสอบเครดิต [SoD] | `od19_sales_customer_risk_gate` | Verified |
| 3.4 สัญญาขาย & หลักฐาน | จัดทำสัญญาขาย | `od19_sales_contract_core` | Verified |
| | แนบหลักฐานการเรียกเก็บเงิน · เงินประกันผลงาน | `od19_sales_billing_evidence`, `od19_sales_retention` | Verified |
| 3.5 ส่งต่องาน (Handoff) | เปิดโครงการจากคำสั่งขาย ⤵ R5 | `od19_sales_project_context` | Verified (flow C) |
| | ส่งต่องานบริการ ⤵ R10 | `od19_helpdesk_extension` | Verified (flow E) |
| | ส่งต่อวางบิล ⤵ R7 | `od19_billing_request` | Verified (flow D) |
| 3.6 ติดตามการส่งมอบ & วางบิล | ติดตามสถานะการส่งมอบ · ติดตามการวางบิล/รับเงิน | `od19_after_sales_reporting` | Verified (flow D) |

### R4 · ฝ่ายจัดซื้อ (Purchasing) — ครอบครัว C

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 4.1 ตรวจสอบคำขอซื้อ (PR) | ดูคำขอซื้อที่ได้รับ · อนุมัติ/ตีกลับ | `od19_purchase_request_extend` | Verified (part `purchase`) |
| 4.2 สอบราคา & เปรียบเทียบผู้ขาย | จัดทำใบขอราคา (RFQ) · เปรียบเทียบผู้ขาย | `purchase`, `od19_purchase_procurement_core` | [NV] |
| 4.3 จัดทำใบสั่งซื้อ (PO) | สร้างใบสั่งซื้อ · ขออนุมัติ (director) | `purchase`, `od19_purchase_procurement_core` | Verified (part `purchase`) |
| 4.4 ติดตามการส่งมอบ | ติดตามการรับของ ⤵ R6 · ส่งต่อใบวางบิลผู้ขาย ⤵ R7 | `purchase` | Verified (flow F) |
| 4.5 แก้ไขใบสั่งซื้อ | แก้ไข/ปรับปรุงใบสั่งซื้อ (revision) | `od19_purchase_revision` | Verified |

### R5 · โครงการ & วิศวกรรม (Project–Engineering) — `role_sales_project_officer` + `project.*` [NV-01]

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 5.1 สร้าง/รับมอบหมายโครงการ | สร้างโครงการ · มอบหมายงาน/ผู้รับผิดชอบ | `od19_project_enhanced`, part `project` | Verified |
| 5.2 วางแผนโครงการ | ตั้งงบประมาณ/บัญชีวิเคราะห์ · วางแผนงาน | `od19_project_analytic` | Verified |
| 5.3 บันทึกความคืบหน้า | อัปเดตสถานะงาน · ลงเวลา (Timesheet) | `od19_project_timesheet_billing` | Verified |
| 5.4 เบิกวัสดุ/อุปกรณ์ | ขอเบิกวัสดุจากคลัง ⤵ R6 | `od19_stock_request`/`od19_goods_issue` | Verified (flow C) |
| 5.5 บันทึกค่าใช้จ่ายโครงการ | บันทึกค่าใช้จ่าย/ต้นทุน · วางบิลงานตามงวด | `od19_project_timesheet_billing` | Verified |
| 5.6 ส่งมอบ & ปิดโครงการ | ส่งมอบงาน · ปิดโครงการ & ตรวจต้นทุน | `od19_project_enhanced` | Verified (flow D) |

### R6 · คลังสินค้า (Warehouse–Inventory) — ครอบครัว D

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 6.1 รับสินค้า | รับสินค้าตามใบสั่งซื้อ · ตรวจสอบสินค้า | `od19_stock_picking_features` | Verified (part `inventory`) |
| 6.2 จัดเก็บ & ย้ายสินค้า | ย้ายสินค้าระหว่างคลัง · จัดเก็บเข้าตำแหน่ง | `stock`, `od19_stock_fifo` | Verified |
| 6.3 เบิกจ่ายสินค้า | เบิกสินค้าตามใบเบิก · ส่งมอบสินค้า | `od19_goods_issue`, `od19_delivery_label` | Verified |
| 6.4 ขนส่ง | จัดการใบขนส่ง/ป้าย · บันทึกการส่งมอบ | `od19_transportation` | Verified (part `fleet`) |
| 6.5 คืนสินค้า | รับคืนสินค้า · ประมวลผลคืนสินค้า (RMA) | `od19_product_return` | Verified |
| 6.6 ตรวจนับ & ปรับปรุงสต็อก | ตรวจนับสต็อก · ปรับปรุงสต็อก/มูลค่า | `od19_inventory_audit_count`, `od19_stock_valuation_adjustment` | Verified |
| 6.7 เบิกวัสดุภายใน | เบิกวัสดุภายใน (stock request) | `stock_request` / `od19_goods_issue` | [NV] |

### R7 · บัญชี–การเงิน (Accounting–Finance) — ครอบครัว E

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 7.1 ใบแจ้งหนี้ & ใบวางบิล | ออกใบกำกับภาษี/ใบแจ้งหนี้ลูกค้า · รับ/ตรวจใบวางบิลผู้ขาย | `account`, part `acc-core` | Verified |
| | จัดการใบเพิ่มหนี้/ใบลดหนี้ (CN/DN) | `od19_accounting_dncn` | Verified |
| 7.2 ตรวจสอบใบเบิกค่าใช้จ่าย [SHARED→R8] | ตรวจใบเบิกค่าใช้จ่าย · อนุมัติ/ตีกลับ | `od19_hr_expense_*` | Verified |
| 7.3 เจ้าหนี้–ลูกหนี้ | บันทึกเจ้าหนี้ · บันทึกลูกหนี้ · กระทบยอด | `od19_accounting_reconcile_ui` | Verified |
| 7.4 ภาษี | ตรวจสอบภาษีหัก ณ ที่จ่าย (WHT) | `od19_thai_tax_reports` | Verified |
| | จัดทำรายงานภาษี (ภ.พ.30) · e-Tax Invoice | `od19_thai_tax_reports`, `od19_etax_invoice` | Verified |
| 7.5 การชำระเงิน | เตรียมจ่ายผู้ขาย · ดึงใบวางบิลค้างเข้าใบสำคัญจ่าย [NEW] | `od19_accounting_prepayment`, `od19_payment_pull` | Verified / [NEW] |
| | จ่ายเช็ค · เงินสดย่อย · รับเงิน/เงินเข้า | `od19_accounting_cheque`, `_petty_cash`, `_money_in_report` | Verified |
| 7.6 เงินทดรอง/ล่วงหน้า | เงินจ่ายล่วงหน้า (advance/prepayment) | `od19_accounting_advance`, `_prepayment` | Verified |
| 7.7 ปิดงวด & ยกยอด | ปิดรอบดำเนินงาน · ยกยอดปิดงวด [NEW] | `od19_accounting_operational_closure`, `od19_accounting_bring_forward` | Verified / [NEW] |
| 7.8 ทรัพย์สิน & ค่าเสื่อม | ขึ้นทะเบียนสินทรัพย์ · จำหน่ายสินทรัพย์ · หนี้สงสัยจะสูญ | `od19_asset_disposal`, `od19_accounting_doubtful_debt` | Verified |
| 7.9 รายงาน & งบการเงิน | ดูรายงานบัญชี · งบการเงิน [NEW] | `od19_accounting_reporting`, `od19_mis_financial_statements` | Verified / [NEW] |

### R8 · บุคคล (HR) — ครอบครัว G

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 8.1 จัดการข้อมูลพนักงาน | เพิ่มพนักงานใหม่ · แก้ไขข้อมูล/ตำแหน่ง | `hr`, part `hr_expense` | [NV] |
| | ตั้งสิทธิ์/มอบหมายบทบาท ⤵ R9 | `od19_role_catalog` | Verified (part `security_approval`) |
| 8.2 การลา | จัดการคำขอลา · อนุมัติการลา | `hr` (leave) | [NV] |
| 8.3 การลงเวลา | ตรวจสอบการลงเวลา | `od19_hr_attendance_zkteco` | [NV] |
| 8.4 ค่าใช้จ่าย & สวัสดิการ | จัดการใบเบิกค่าใช้จ่าย · เงินทดรองพนักงาน | `od19_hr_expense_*`, `od19_hr_advance` | Verified |
| 8.5 เอกสารพนักงาน | จัดการประกาศ/รับทราบ | `od19_recognition`, `od19_announcement` | Verified |
| 8.6 ห้องประชุม & ยานพาหนะ | จัดการห้องประชุม · จัดการยานพาหนะ | `od19_meeting_room_booking`, `od19_fleet_accounting` | Verified |

### R9 · ผู้ดูแลระบบ (System Administrator) — ครอบครัว A

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 9.1 จัดการผู้ใช้ | สร้าง/แก้ไขผู้ใช้ · ตั้งรหัสผ่าน/ปิดการใช้งาน | `base` | Verified (part `security_approval`) |
| 9.2 จัดการสิทธิ์ | มอบหมายบทบาท (role catalog) · ตรวจสอบ SoD | `od19_security_roles`, `od19_role_catalog` | Verified |
| 9.3 ตั้งค่าระบบ | ตั้งค่าบริษัท/สกุลเงิน · ลำดับเอกสาร · ภาษี/บัญชีพื้นฐาน | part `settings_utils`, `od19_document_sequence` | Verified |
| 9.4 จัดการ Master Data | จัดการสินค้า/ราคา · คู่ค้า · ผังบัญชี | part `settings_utils` | Verified |
| 9.5 ตรวจสอบข้อผิดพลาด | ดู error logs | `base` | [NV] |
| 9.6 สนับสนุน & เชื่อมต่อ | ตั้งค่าการเชื่อมต่อ · อัตราแลกเปลี่ยน ธปท. | `od19_currency_rate_bot` | Verified |
| 9.7 Service Center (ASC) [NEW] | ปรับแต่งเมนู · ฟิลด์/Label · ดีไซน์ · สูตรคำนวณ · การเชื่อมต่อ | `od19_sc_core` (+ `_sc_designer` … ) | [NEW]/[NV] |

### R10 · บริการหลังการขาย (After-Sales–Service) — ครอบครัว F

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 10.1 รับเรื่องบริการ | เปิดงานบริการ · มอบหมายช่าง/ทีม | `od19_helpdesk_extension` | Verified (part `service`) |
| 10.2 บริการ & สัญญา | จัดการสัญญาบริการ · บริการรายงวด | `od19_service_contract` | Verified |
| 10.3 ประกัน & การรับประกัน | ตรวจสอบประกัน · บัตรบริการ | `od19_service_warranty`, `od19_service_card` | Verified |
| 10.4 ตรวจสอบคุณภาพ (QC) | ตรวจสอบคุณภาพงาน | `od19_quality_control` | Verified |
| 10.5 เอกสารลงนาม | ส่งเอกสารลงนาม · อนุมัติการลงนาม (manager) | `od19_document_sign` | Verified |
| 10.6 เรียกเก็บค่าบริการ | เรียกเก็บค่าบริการ | `od19_service_*`,`od19_billing_request` | Verified |
| 10.7 TA (Asset/Service) [NEW] | ทะเบียนเครื่องจักร/ถัง · งานบริการ TA | `od19_ta_asset`, `od19_ta_service` | [NEW] |

### R11 · ISO / คุณภาพ / ความเสี่ยง — ครอบครัว H

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 11.1 ควบคุมเอกสาร ISO | ขึ้นทะเบียนเอกสาร · ควบคุมเวอร์ชัน · ควบคุมการพิมพ์ [NEW] | `od19_iso_document_control`, `od19_iso_print_control` | Verified / [NEW] |
| 11.2 ความไม่สอดคล้อง & CAR | บันทึกความไม่สอดคล้อง · ดำเนินการแก้ไข (DAR) | `od19_iso_nonconformity`, `od19_iso_dar` | Verified (part `iso`) |
| 11.3 การตรวจประเมินภายใน | วางแผนการตรวจ · ดำเนินการตรวจ · รายงานผล | `od19_iso_internal_audit`, `od19_iso_annual_plan` | Verified |
| 11.4 ความเสี่ยง | ขึ้นทะเบียนความเสี่ยง · ประเมิน/ติดตาม | `od19_iso_risk` | Verified |
| 11.5 การสอบเทียบ | บันทึกการสอบเทียบ | `od19_iso_calibration` | Verified |
| 11.6 คุณภาพผู้ขาย | ประเมินผู้ขาย | `od19_iso_supplier_quality` | Verified |
| 11.7 ความพึงพอใจลูกค้า | บันทึกความพึงพอใจ | `od19_iso_customer_satisfaction` | Verified |
| 11.8 การทบทวนฝ่ายบริหาร | เตรียมการทบทวน | `od19_iso_management_review` | Verified |
| 11.9 รายงาน ISO [NEW] | ดูรายงาน ISO | `od19_iso_reporting` | [NEW] |

### R12 · ผู้บริหาร & รายงาน (Executive–Reporting) — ครอบครัว I

| Level 2 (Process) | Level 3 (Task) | Source | สถานะ |
|---|---|---|---|
| 12.1 แดชบอร์ด | ดูแดชบอร์ดผู้บริหาร · ตั้งค่าแดชบอร์ด (manager) | `od19_dashboard` | Verified (part `ai_dashboard`) |
| 12.2 รายงาน | ดูรายงาน Jasper · วิเคราะห์รายงาน | `od19_reporting_jasper` | Verified |
| 12.3 KPI | ติดตาม KPI (flow G) | `od19_dashboard` | Verified (part `flow`) |
| 12.4 ผู้ช่วย AI | ใช้ผู้ช่วย AI | `od19_ai_assistant` | Verified (part `ai_dashboard`) |

---

## 3. สรุปจำนวน (Proposed)

| Level | จำนวน (proposed) |
|---|---|
| Level 1 — Role archetype | 12 |
| Level 2 — Business Process | ~70 |
| Level 3 — Task | ~140–160 (จะยืนยันใน Deliverable 5) |
| Task ที่มี Source ยืนยันแล้ว | ส่วนใหญ่ (Verified) |
| Task ที่ติด [NV] | ~15 |
| Task ใหม่ [NEW] (ยังไม่มีในคู่มือ) | ~10 (Service Center, TA, bring_forward, payment_pull, mis_financial_statements, iso_reporting, iso_print_control, claim_document) |

---

## 4. ดัชนีรอง (Secondary Indexes — ตาม Deliverable 6 §4)

| # | ดัชนี | ไฟล์ที่เสนอ | หมายเหตุ |
|---|---|---|---|
| 1 | Role Index | `index/role-index.html` | 12 archetype + 43 xml id |
| 2 | Position Index | `index/position-index.html` | ชื่อตำแหน่ง ↔ บทบาท |
| 3 | Process Index | `index/process-index.html` | ~70 process |
| 4 | Task Index | `index/task-index.html` | ~150 Task |
| 5 | Module Index (รอง) | `index/module-index.html` | ~140 โมดูล `od19_*` → Task |
| 6 | Menu Index | `index/menu-index.html` | เส้นทางเมนู → Task |
| 7 | Status Index | `index/status-index.html` | สถานะ → Task |
| 8 | Error Index | `index/error-index.html` | error → วิธีแก้ |
| 9 | Search | คงของเดิม + tag | Role/Process/Module |

---

## 5. เส้นทางอ้างอิงเดิมที่ใช้ต่อ (Reuse Map)

Business Flow part เดิม (`docs/od19_user_guide/parts/01_business_flow.html`) มี **7 เส้นทาง (A–G) + แผนที่ภาพรวม 12 ขั้น + Handoff Matrix** — ใช้เป็น "แผนที่นำทาง" (T2 Process Overview) และเป็นฐาน Handoff ของ Task:

| เส้นทาง | เนื้อหา | ไปเป็น Process ของ Role |
|---|---|---|
| A | รับพนักงานใหม่ → พร้อมเป็นพนักงานขาย | R8 → R3 |
| B | ลูกค้าสนใจ → ใบเสนอราคา → ยืนยันคำสั่งขาย | R3 |
| C | เปิดโครงการ → มอบงานวิศวกร → ลงเวลา/เบิกของ | R5 (→R6) |
| D | ส่งมอบ → ตรวจรับ → วางบิล → รับเงิน | R5/R6 → R7 |
| E | หลังการขาย ประกัน และบริการรายงวด | R10 |
| F | จัดซื้อ–รับของ–จ่ายผู้ขาย | R4 → R6 → R7 |
| G | KPI ผู้บริหาร → สร้างมาตรฐาน ISO | R12 → R11 |

---

## 6. สิ่งที่ยังต้องยืนยัน (Needs Verification)

| ID | ประเด็น | วิธีพิสูจน์ |
|---|---|---|
| NV-TOC-01 | จำนวน Task จริงต่อ Process (ตัวเลข proposed อาจเปลี่ยน) | ทำ Deliverable 5 |
| NV-TOC-02 | Task `[NV]` ทั้งหมด (~15) ต้องเปิดแอปจริงยืนยันก่อนเขียน | เปิด instance 8070 (ต้องถือ lease) |
| NV-TOC-03 | Task ใหม่ `[NEW]` (Service Center/TA/…) ติดตั้งและเปิดใช้แล้วหรือยัง | ตรวจ `ir_module_module` |
| NV-TOC-04 | R2 (Supervisor) ควรเป็น Role แยก หรือเป็น "บทบาทหน้าที่" ที่ฝังในแต่ละ Process | ยืนยันกับผู้ใช้ |

---

## 7. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — สารบัญ 12 Role / ~70 Process / ~150 Task + ดัชนีรอง 9 ชุด + Reuse Map |
