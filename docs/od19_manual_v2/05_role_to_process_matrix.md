# เมทริกซ์ บทบาท → กระบวนการ → งาน — Role-to-Process Matrix

> **Deliverable 5 ของ 16** · ต่อเนื่องจาก [04_role_inventory.md](04_role_inventory.md) · [06_proposed_information_architecture.md](06_proposed_information_architecture.md) · [07_proposed_toc.md](07_proposed_toc.md)
> **สถานะ:** DRAFT r0 · **วันที่จัดทำ:** 2026-12-02 · **ผู้จัดทำ:** AI Agent (Trae)
> **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)

---

## 1. วัตถุประสงค์

เมทริกซ์นี้เชื่อม **บทบาท → หน้าที่ → กระบวนการ → งาน (Task) → Module/Menu → สิทธิ์ → Input → Output → บทบาทที่เกี่ยวข้อง**
เพื่อเป็นฐานให้คู่มือฉบับใหม่ตอบคำถามได้ว่า *"ฉันต้องทำอะไร ต้องใช้สิทธิ์อะไร ต้องเตรียมอะไรมา และส่งผลลัพธ์ให้ใคร"*

> ทุกแถว **อ้าง Module/Part ที่มีจริง** — แถวที่ระบุ `[NV]` คือยังไม่ยืนยันในระดับ Field/Button/Status (ต้องเปิดแอปจริง)

### คอลัมน์ในเมทริกซ์ (§3)

| คอลัมน์ | ความหมาย |
|---|---|
| Task | ชื่องาน (Level 3) |
| Module / Menu | โมดูลต้นทาง / เส้นทางเมนู |
| สิทธิ์ (Permission) | บทบาท/กลุ่ม Odoo ที่ต้องมี |
| Input | ข้อมูล/เอกสารที่ต้องเตรียม |
| Output | ผลลัพธ์ที่ได้ |
| Related Role | บทบาทที่รับงานต่อ/เกี่ยวข้อง (handoff) |
| Status | Verified / [NV] / [NEW] / [SHARED] |

---

## 2. สัญลักษณ์ Handoff

`⤵` = ส่งงานไปบทบาทถัดไป · `⤴` = รับงานมาจากบทบาทก่อนหน้า · `🔺` = จุด SoD · `♻` = Task ใช้ร่วมหลาย Role

---

## 3. เมทริกซ์หลัก (Role → Process → Task)

### R1 พนักงานทั่วไป — สิทธิ์: `role_employee_base` (+ `meeting_room_user`, `helpdesk_internal`, `knowledge_user`)

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| เข้าสู่ระบบครั้งแรก · ตั้งค่าโปรไฟล์ | Web login / Preferences | `base.group_user` | บัญชีผู้ใช้ | โปรไฟล์พร้อมใช้ | — | Verified |
| ค้นหาเมนู · ใช้คู่มือ | `/od19/guide` | `base.group_user` | — | เข้าใจวิธีใช้ | — | Verified |
| จองห้องประชุม | `od19_meeting_room_booking` | `role_meeting_room_user` | วัน/เวลา/จำนวนคน | การจองยืนยัน | G4 (ผู้อนุมัติห้อง) | Verified |
| เปิดตั๋ว Helpdesk ภายใน | `od19_helpdesk_extension` | `role_helpdesk_internal` | รายละเอียดปัญหา | หมายเลขตั๋ว | F1 (ที่ปรึกษาบริการ) | Verified |
| ส่งใบเบิกค่าใช้จ่าย ♻ | `od19_hr_expense_*` (My Expenses) | `role_employee_base` | ใบเสร็จ + รายละเอียด | ใบเบิก (Draft→Submitted) | R2 อนุมัติ → R7/R8 | Verified (part hr_expense) |
| ค้นหาความรู้ · รับประกาศ | `od19_knowledge_enhanced`, `od19_announcement` | `role_knowledge_user` | คำค้น | องค์ความรู้ | — | Verified |
| ลงเวลา · ขอลา | `hr` / `od19_hr_attendance_zkteco` | `role_employee_base` | การลงเวลา | บันทึกเวลา / ใบลา | R2 → R8 | [NV] |

### R2 หัวหน้างาน / Supervisor–Manager — สิทธิ์: กลุ่ม `*_manager` / `*_director` + Tier Validation

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| ดูรายการรออนุมัติของทีม | `od19_approval_center` | manager ตามเอกสาร | เอกสารที่ถูกส่งขออนุมัติ | รู้งานค้าง | R1/R3-R7 | [NV] |
| อนุมัติ / ส่งกลับ / ปฏิเสธ | Tier Validation | approver tier | เหตุผล (ถ้าส่งกลับ) | สถานะเปลี่ยน | ผู้ส่ง (ทุก Role) | [NV] |
| ตรวจงบประมาณคงเหลือ | `od19_project_analytic`, `od19_dashboard` | manager | รหัสโครงการ | ยอดงบคงเหลือ | R5 | [NV] |
| อนุมัติวงเงินเครดิต 🔺 | `od19_sales_customer_risk_gate` | `group_od19_credit_approver` | คำขอวงเงิน | วงเงินอนุมัติ | R3 (ขาย) | Verified (SoD-1/2) |
| ดูแดชบอร์ดทีม · มอบหมายงาน | `od19_dashboard` | manager | — | การมอบหมาย | ทีม | Verified (part ai_dashboard) |

### R3 ฝ่ายขาย (Sales) — สิทธิ์: `sales_team.group_sale_salesman` … `group_sale_manager` … `group_sale_director`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| สร้าง/แก้ไขลูกค้า · ผู้ติดต่อ | Sales → Customers | B1 salesman | ข้อมูลลูกค้า | บันทึกลูกค้า | — | Verified |
| ตรวจวงเงินเครดิต/บัญชีดำ 🔺 | `od19_sales_customer_risk_gate` | B1 | รหัสลูกค้า | สถานะเครดิต | B4 ผู้ตรวจเครดิต | Verified |
| สร้างใบเสนอราคา · ตั้งเงื่อนไขขาย | Sales → Quotations (`od19_sale_terms`) | B1 | รายการ/ราคา | Quotation (Draft→Sent) | R2 (อนุมัติพิเศษ) | Verified |
| ขออนุมัติเงื่อนไขพิเศษ/ส่วนลด | `od19_sales_oca_bridge_workflow` | B1→B2/B3 | เหตุผลส่วนลด | อนุมัติเงื่อนไข | R2 | [NV] |
| ยืนยันคำสั่งขาย (confirm stamp) | `od19_sales_confirm_stamp` | B1 | Quotation ผ่านเงื่อนไข | Sales Order | R6/R7 | Verified |
| ส่งเรื่องตรวจสอบเครดิต ⤵ | `od19_sales_customer_risk_gate` | B1 → B4 | คำขอวงเงิน | ผลตรวจเครดิต | B4 🔺 | Verified |
| จัดทำสัญญาขาย | `od19_sales_contract_core` | B1 | เงื่อนไขสัญญา | สัญญา | R7 | Verified |
| แนบหลักฐานการเรียกเก็บเงิน · retention | `od19_sales_billing_evidence`, `_retention` | B1 | เอกสารส่งมอบ | หลักฐานพร้อมวางบิล | R7 | Verified |
| เปิดโครงการจากคำสั่งขาย ⤵ | `od19_sales_project_context` | B5 | Sales Order | โครงการ | R5 | Verified (flow C) |
| ส่งต่องานบริการ ⤵ | `od19_helpdesk_extension` | B1 | รายละเอียดงาน | งานบริการ | R10 | Verified (flow E) |
| ติดตามการวางบิล/รับเงิน | `od19_after_sales_reporting` | B1 | เลขที่เอกสาร | สถานะการเงิน | R7 | Verified (flow D) |

### R4 ฝ่ายจัดซื้อ (Purchasing) — สิทธิ์: `purchase.group_purchase_user` … `_manager` … `group_purchase_director`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| ดูคำขอซื้อ · อนุมัติ/ตีกลับ | `od19_purchase_request_extend` | C1/C2 | PR | PR ผ่าน/ตีกลับ | ผู้ขอ | Verified (part purchase) |
| จัดทำใบขอราคา (RFQ) · เปรียบเทียบผู้ขาย | Purchase → RFQ | C1 | สเปกสินค้า | RFQ + เปรียบเทียบ | — | [NV] |
| สร้างใบสั่งซื้อ · ขออนุมัติ | Purchase → Orders | C1→C3 | RFQ ที่เลือก | Purchase Order | R2 (C3) | Verified |
| ติดตามการรับของ ⤵ | Purchase → Receipts | C1 | PO | รับของ | R6 | Verified (flow F) |
| ส่งต่อใบวางบิลผู้ขาย ⤵ | `od19_billing_request` | C1 | PO + ใบส่งของ | ใบวางบิล | R7 | Verified |
| แก้ไข/ปรับปรุงใบสั่งซื้อ | `od19_purchase_revision` | C2 | เหตุผลแก้ไข | PO ฉบับแก้ | — | Verified |

### R5 โครงการ & วิศวกรรม — สิทธิ์: `role_sales_project_officer`, `project.group_project_user` [NV-01]

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| สร้างโครงการ · มอบหมายงาน | `od19_project_enhanced` | B5 / project_user | Sales Order | โครงการ | ทีมโครงการ | Verified |
| ตั้งงบประมาณ/บัญชีวิเคราะห์ | `od19_project_analytic` | B5 | งบประมาณ | แผนงบ | R2/R7 | Verified |
| อัปเดตสถานะงาน · ลงเวลา | `od19_project_timesheet_billing` | project_user | ชั่วโมงทำงาน | Timesheet | R7 (วางบิล) | Verified |
| ขอเบิกวัสดุจากคลัง ⤵ | `od19_goods_issue` / stock_request | project_user | ใบเบิกวัสดุ | Goods Issue | R6 | Verified (flow C) |
| บันทึกค่าใช้จ่ายโครงการ | `od19_project_enhanced` | B5 | ค่าใช้จ่าย | ต้นทุนโครงการ | R7 | Verified |
| ส่งมอบงาน · ปิดโครงการ | `od19_project_enhanced` | B5 | ผลงาน | ส่งมอบ/ปิด | R3/R7 | Verified (flow D) |

### R6 คลังสินค้า (Warehouse–Inventory) — สิทธิ์: `stock.group_stock_user` … `_manager`, `group_stock_request_user`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| รับสินค้าตามใบสั่งซื้อ · ตรวจสอบ | `od19_stock_picking_features` | D1 | PO / ใบส่งของ | Receipt | R4/R7 | Verified (part inventory) |
| ย้ายสินค้าระหว่างคลัง | `stock`, `od19_stock_fifo` | D1 | รายการย้าย | Transfer | — | Verified |
| เบิกสินค้าตามใบเบิก · ส่งมอบ | `od19_goods_issue`, `od19_delivery_label` | D3 | ใบเบิก | Delivery | R3/R5 | Verified |
| จัดการใบขนส่ง/ป้าย · บันทึกส่งมอบ | `od19_transportation` | D4 | รายการส่ง | ใบขนส่ง | R3/R7 | Verified (part fleet) |
| รับคืนสินค้า (RMA) | `od19_product_return` | D1 | เหตุผลคืน | ใบรับคืน | R3/R10 | Verified |
| ตรวจนับ · ปรับปรุงสต็อก/มูลค่า | `od19_inventory_audit_count`, `_stock_valuation_adjustment` | D5/D2 | ผลนับจริง | ปรับปรุงสต็อก | R7 | Verified |
| อนุมัติปรับปรุงมูลค่าสต็อก | `od19_stock_valuation_adjustment` | D2 (manager) | ผลต่าง | อนุมัติ | R7 | [NV] |

### R7 บัญชี–การเงิน (Accounting–Finance) — สิทธิ์: `account.group_account_user` … `_manager`, `_invoice`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| ออกใบกำกับภาษี/ใบแจ้งหนี้ลูกค้า | Accounting → Invoices | E1/E3 | คำสั่งขาย/หลักฐาน | Customer Invoice | R3 | Verified |
| รับ/ตรวจใบวางบิลผู้ขาย | Accounting → Bills | E1 | ใบวางบิล | Vendor Bill | R4 | Verified |
| จัดการใบเพิ่มหนี้/ใบลดหนี้ (CN/DN) | `od19_accounting_dncn` | E1 | เหตุผล CN/DN | ใบ CN/DN | R3 | Verified |
| ตรวจสอบใบเบิกค่าใช้จ่าย ♻ | `od19_hr_expense_*` | E1 | ใบเบิกที่อนุมัติ | ลงบัญชี | R1/R2/R8 | Verified |
| บันทึกเจ้าหนี้/ลูกหนี้ · กระทบยอด | `od19_accounting_reconcile_ui` | E1 | ใบแจ้งหนี้/ใบเสร็จ | รายการที่กระทบ | — | Verified |
| ตรวจสอบภาษีหัก ณ ที่จ่าย (WHT) | `od19_thai_tax_reports` | E5 | ใบวางบิล | หนังสือรับรอง | R4 | Verified |
| จัดทำรายงานภาษี (ภ.พ.30) · e-Tax | `od19_thai_tax_reports`, `od19_etax_invoice` | E1 | ข้อมูล VAT | รายงานภาษี | — | Verified |
| เตรียมจ่ายผู้ขาย · ดึงใบวางบิลค้าง | `od19_accounting_prepayment`, `od19_payment_pull` | E1/E3 | บิลค้างชำระ | ใบสำคัญจ่าย | R4 | Verified / [NEW] |
| จ่ายเช็ค | `od19_accounting_cheque` | E4 | ใบสำคัญจ่าย | เช็ค | R2 | Verified |
| เงินสดย่อย | `od19_accounting_petty_cash` | E3 | ใบเบิกเงินสด | บันทึกเงินสดย่อย | R2 | Verified |
| รับเงิน / เงินเข้า | `od19_accounting_money_in_report` | E1/E3 | ลูกหนี้ | บันทึกรับเงิน | R3 | Verified |
| เงินจ่ายล่วงหน้า/ทดรอง | `od19_accounting_advance`, `_prepayment` | E1 | คำขอทดรอง | รายการล่วงหน้า | R2 | Verified |
| ปิดรอบดำเนินงาน · ยกยอดปิดงวด | `od19_accounting_operational_closure`, `_bring_forward` | E2 (manager) | รายการเปิด | ยกยอดครบ | — | Verified / [NEW] |
| ขึ้นทะเบียน/จำหน่ายสินทรัพย์ | `od19_asset_disposal` | E1 | ข้อมูลสินทรัพย์ | ทะเบียน/จำหน่าย | R9 | Verified |
| หนี้สงสัยจะสูญ | `od19_accounting_doubtful_debt` | E2 | รายงานอายุลูกหนี้ | ประมาณการ | R2 | Verified |
| ดูรายงานบัญชี · งบการเงิน | `od19_accounting_reporting`, `od19_mis_financial_statements` | E1/I3 | — | รายงาน/งบ | R12 | Verified / [NEW] |

### R8 บุคคล (HR) — สิทธิ์: `hr.group_hr_user` … `_manager`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| เพิ่มพนักงานใหม่ · แก้ไขข้อมูล | Employees | G1 | ข้อมูลพนักงาน | บันทึกพนักงาน | R9 | [NV] |
| ตั้งสิทธิ์/มอบหมายบทบาท ⤵ | `od19_role_catalog` | G2/A2 | ตำแหน่งงาน | ผู้ใช้+บทบาท | R9 | Verified |
| จัดการ/อนุมัติการลา | Time Off | G1/G2 | ใบลา | ใบลาอนุมัติ | R2 | [NV] |
| ตรวจสอบการลงเวลา | `od19_hr_attendance_zkteco` | G1 | ข้อมูลเครื่องสแกน | บันทึกเวลา | — | [NV] |
| จัดการใบเบิกค่าใช้จ่าย · เงินทดรอง | `od19_hr_expense_*`, `od19_hr_advance` | G1 | ใบเบิก | ใบเบิกพร้อมจ่าย | R7 | Verified |
| ประกาศ/รับทราบ | `od19_recognition`, `od19_announcement` | G1 | เนื้อหา | ประกาศ | R1 | Verified |
| จัดการห้องประชุม · ยานพาหนะ | `od19_meeting_room_booking`, `od19_fleet_accounting` | G4/G3 | คำขอ | การอนุมัติ | R1 | Verified |

### R9 ผู้ดูแลระบบ (System Administrator) — สิทธิ์: `base.group_system`, `group_od19_role_manager`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| สร้าง/แก้ไขผู้ใช้ · ตั้งรหัสผ่าน | Settings → Users | A1/A2 | คำขอ | ผู้ใช้ | R8 | Verified |
| มอบหมายบทบาท · ตรวจสอบ SoD | `od19_role_catalog` | A2 | ตำแหน่งงาน | บทบาทที่มอบ | R8 | Verified |
| ตั้งค่าบริษัท/สกุลเงิน | Settings | A1 | ค่าที่ต้องการ | ระบบตั้งค่า | — | Verified |
| ตั้งค่าลำดับเอกสาร | `od19_document_sequence` | A1 | รูปแบบเลข | ลำดับเอกสาร | R7/R3 | Verified |
| จัดการ Master Data (สินค้า/คู่ค้า/บัญชี) | Settings | A1 | ข้อมูล | มาสเตอร์ | ทุก Role | Verified |
| ตั้งค่าการเชื่อมต่อ · อัตราแลกเปลี่ยน | `od19_currency_rate_bot` | A3 | endpoint | การเชื่อมต่อ | — | Verified |
| Service Center (ASC) [NEW] | `od19_sc_core` (+`_sc_designer`…) | A1 | การตั้งค่า 5 มิติ | เมนู/ฟิลด์/ดีไซน์/สูตร/เชื่อมต่อ | ทุก Role | [NEW]/[NV] |

### R10 บริการหลังการขาย (After-Sales–Service) — สิทธิ์: `group_sales_service`, `base.group_user`, `group_od19_document_sign_user`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| เปิดงานบริการ · มอบหมายช่าง | `od19_helpdesk_extension` | F1 | คำร้อง/ตั๋ว | งานบริการ | R3 | Verified (part service) |
| จัดการสัญญาบริการ · บริการรายงวด | `od19_service_contract` | F5 | สัญญา | รอบบริการ | R7 | Verified |
| ตรวจสอบประกัน · บัตรบริการ | `od19_service_warranty`, `_service_card` | F1 | รหัสสินค้า/ลูกค้า | สถานะประกัน | R3 | Verified |
| ตรวจสอบคุณภาพงาน (QC) | `od19_quality_control` | F2 | ผลงาน | ผล QC | F5 | Verified |
| ส่งเอกสารลงนาม · อนุมัติการลงนาม | `od19_document_sign` | F3 → F4 | เอกสาร | เอกสารลงนาม | R7 | Verified |
| เรียกเก็บค่าบริการ | `od19_billing_request` | F1/F5 | งานที่ทำ | ใบวางบิล | R7 | Verified |
| TA (Asset/Service) [NEW] | `od19_ta_asset`, `od19_ta_service` | F1 | เครื่องจักร/ถัง | ทะเบียน TA | R11 | [NEW] |

### R11 ISO / คุณภาพ / ความเสี่ยง — สิทธิ์: `base.group_system` (ISO ACL) → เห็นทุกแผนก

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| ขึ้นทะเบียน/ควบคุมเวอร์ชันเอกสาร · ควบคุมการพิมพ์ | `od19_iso_document_control`, `_iso_print_control` | H1 | เอกสาร | เอกสารควบคุม | ทุก Role | Verified / [NEW] |
| บันทึกความไม่สอดคล้อง · แก้ไข (DAR) | `od19_iso_nonconformity`, `_iso_dar` | H1/H3 | หลักฐาน NCR | NCR + DAR | R5/R6/R10 | Verified (part iso) |
| วางแผน/ดำเนินการตรวจประเมิน · รายงาน | `od19_iso_internal_audit`, `_annual_plan` | H2 | แผนตรวจ | รายงานตรวจ | R2 | Verified |
| ขึ้นทะเบียน/ประเมินความเสี่ยง | `od19_iso_risk` | H3 | รายการเสี่ยง | ทะเบียนเสี่ยง | R2 | Verified |
| บันทึกการสอบเทียบ | `od19_iso_calibration` | H1 | ผลสอบเทียบ | บันทึกสอบเทียบ | R6 | Verified |
| ประเมินคุณภาพผู้ขาย | `od19_iso_supplier_quality` | H5 | ผลประเมิน | คะแนนผู้ขาย | R4 | Verified |
| บันทึกความพึงพอใจลูกค้า | `od19_iso_customer_satisfaction` | H1 | แบบประเมิน | ผลคะแนน | R3 | Verified |
| เตรียมการทบทวนฝ่ายบริหาร | `od19_iso_management_review` | H4 | ข้อมูลรวม | รายงานทบทวน | R12 | Verified |
| ดูรายงาน ISO [NEW] | `od19_iso_reporting` | H1/H4 | — | รายงาน ISO | R12 | [NEW] |

### R12 ผู้บริหาร & รายงาน — สิทธิ์: `od19_dashboard.group_od19_dashboard_user` … `_manager`, `account.group_account_invoice`

| Task | Module / Menu | สิทธิ์ | Input | Output | Related Role | Status |
|---|---|---|---|---|---|---|
| ดูแดชบอร์ดผู้บริหาร · ตั้งค่าแดชบอร์ด | `od19_dashboard` | I1/I2 | — | KPI/แดชบอร์ด | R2 | Verified (part ai_dashboard) |
| ดูรายงาน Jasper · วิเคราะห์ | `od19_reporting_jasper` | I3/I4 | พารามิเตอร์ | รายงาน | R7 | Verified |
| ติดตาม KPI | `od19_dashboard` | I1 | — | ตัวชี้วัด | R2 | Verified (flow G) |
| ใช้ผู้ช่วย AI | `od19_ai_assistant` | I1 | คำถาม | คำตอบ/สรุป | — | Verified |

---

## 4. ตารางคุณลักษณะ Task (Task Attribute) — งานในสายโซ่หลัก (Business Flow A–G)

> เติมครบตามที่ผู้ใช้กำหนด: ใครเริ่ม / ตรวจ / อนุมัติ / ดำเนินการต่อ · ข้อมูล/ผลลัพธ์ · ก่อนหน้า→ถัดไป · Module · สิทธิ์ · Validation / Exception

| Task (รหัส) | ผู้เริ่ม | ผู้ตรวจ | ผู้อนุมัติ | ดำเนินการต่อ | Input | Output | Prev → Next | Module | สิทธิ์ | Validation / Exception |
|---|---|---|---|---|---|---|---|---|---|---|
| T-R3-QUOTE สร้างใบเสนอราคา | R3/B1 | B2 (ถ้าพิเศษ) | B3 (ถ้าเกินวงเงิน) | R3 | ข้อมูลลูกค้า/ราคา | Quotation | R3.1 → R3.3 | Sales (Quotation) | B1 | ต้องมีลูกค้า+รายการ; ส่วนลดเกินเกณฑ์ → ต้องอนุมัติ [NV] |
| T-R3-CONFIRM ยืนยันคำสั่งขาย | R3/B1 | — | (ผ่านเงื่อนไขอัตโนมัติ) | R5/R6/R7 | Quotation | Sales Order | R3.2 → R3.5 | `od19_sales_confirm_stamp` | B1 | ลูกค้าติดบัญชีดำ/เกินวงเงิน → block; ต้องผ่านผลตรวจเครดิต |
| T-R3-CREDIT ตรวจเครดิต 🔺 | R3/B1 | B4 | B4/E2 | R3 | คำขอวงเงิน | ผลอนุมัติเครดิต | R3.3 → R3.3 | `od19_sales_customer_risk_gate` | `group_od19_credit_approver` | SoD-1: ห้ามผู้ตรวจเป็นพนักงานขาย |
| T-R5-PROJ เปิดโครงการ | R3/B5 | R2 | R2 | R5 | Sales Order | โครงการ | R3.5 → R5.2 | `od19_sales_project_context` | B5 | ต้องมี Sales Order ยืนยันแล้ว |
| T-R5-TS ลงเวลา/วางบิลงวด | R5 | R2 | R7 | R7 | ชั่วโมงทำงาน | Timesheet + ใบวางบิล | R5.3 → R7 | `od19_project_timesheet_billing` | project_user | Timesheet ต้องผ่านอนุมัติหัวหน้า; อัตราคิดเงินต้องตรงสัญญา [NV] |
| T-R4-PO จัดทำใบสั่งซื้อ | R4/C1 | C2 | C3 | R6/R7 | RFQ ที่เลือก | Purchase Order | R4.2 → R4.4 | Purchase | C1 | ยอดเกินวงเงิน → ต้องอนุมัติ C3 [NV] |
| T-R6-RECEIVE รับสินค้า | R6/D1 | QC (F2) | — | R7 | PO/ใบส่งของ | Receipt | R4.4 → R7 | `od19_stock_picking_features` | D1 | ของไม่ครบ/ชำรุด → เปิด NCR (R11) |
| T-R6-ISSUE เบิกจ่ายสินค้า | R3/R5 | D2 | D2 | R3/R7 | ใบเบิก | Delivery | R5.4 → R7 | `od19_goods_issue` | D3 | สต็อกไม่พอ → block; เกินสิทธิ์ → D2 อนุมัติ [NV] |
| T-R7-BILL วางบิล/ออกใบแจ้งหนี้ | R3/R5/C1 | E1 | E2 | R3 | หลักฐานส่งมอบ | Customer Invoice | R3.6 → R7.5 | Accounting | E1 | เงื่อนไขวางบิลยังไม่ครบ (retention) → block [NV] |
| T-R7-WHT ภาษีหัก ณ ที่จ่าย | R4 | E5 | E2 | R7 | ใบวางบิลผู้ขาย | หนังสือรับรอง WHT | R7.1 → R7.5 | `od19_thai_tax_reports` | E5 | อัตรา WHT ผิด → เตือน [NV] |
| T-R7-PAY เตรียมจ่าย/ดึงบิลค้าง | E1 | E2 | E2 | E4/E3 | บิลค้างชำระ | ใบสำคัญจ่าย | R7.5 → R7.5 | `od19_accounting_prepayment`, `od19_payment_pull` | E1/E3 | เลือกบิลผิด/ซ้ำ → ต้องตรวจ; กระทบยอดก่อนจ่าย |
| T-R7-CLOSE ปิดงวด/ยกยอด | E1 | E2 | E2 | — | รายการเปิด | ยกยอดครบ | R7.8 → R7.9 | `od19_accounting_operational_closure`, `_bring_forward` | E2 | มียอดค้างกระทบ → block [NV] |
| T-R8-ROLE มอบหมายบทบาท | R8/G2 | A2 | A2 | R9 | ตำแหน่งงาน | บทบาทที่มอบ | R8.1 → R9 | `od19_role_catalog` | A2/G2 | SoD-1/2 → block ถ้าซ้ำ [verified] |
| T-R11-DAR แก้ไขข้อบกพร่อง ISO | R5/R6/R10 | H1 | H1 | R5/R6 | NCR | DAR ปิด | R11.2 → R11.3 | `od19_iso_nonconformity`, `_iso_dar` | H1 | ไม่ปิด DAR → ค้างในรายงานตรวจ [NV] |

> **หมายเหตุ:** ช่อง Validation/Exception ที่กำกับ `[NV]` ต้องยืนยันด้วยการเปิดแอปจริงก่อนใส่ในคู่มือ (ตามกฎห้ามคาดเดา)

---

## 5. สรุปสายโซ่ Handoff (Cross-Role Chain)

```
flow A  R8 (HR) ──⤵── R3 (Sales)
flow B  R3: ลูกค้า → ใบเสนอราคา → ยืนยันคำสั่งขาย (ตรวจเครดิต 🔺 R3.3)
flow C  R3 ──⤵── R5 (โครงการ) ──⤵── R6 (เบิกวัสดุ)
flow D  R5/R6 (ส่งมอบ) ──⤵── R7 (วางบิล) ──⤵── รับเงิน
flow E  R3 ──⤵── R10 (บริการ/ประกัน)
flow F  R4 (จัดซื้อ) ──⤵── R6 (รับของ) ──⤵── R7 (จ่ายผู้ขาย)
flow G  R12 (KPI ผู้บริหาร) ──⤵── R11 (มาตรฐาน ISO)
```

---

## 6. สิ่งที่ยังต้องยืนยัน (Needs Verification)

| ID | ประเด็น | วิธีพิสูจน์ |
|---|---|---|
| NV-RTP-01 | เส้นทางเมนูจริง (Menu → Submenu) ของทุก Task | เปิด instance ไล่เมนู |
| NV-RTP-02 | ชั้นการอนุมัติ (Tier) ต่อเอกสาร: ใคร กี่ชั้น | อ่าน tier config + `od19_approval_center` |
| NV-RTP-03 | Validation/Warning/Error จริงในช่องตามตาราง §4 | ทดสอบใน DB ทดสอบ |
| NV-RTP-04 | สิทธิ์ระดับ Field (readonly/required) ต่อ Role | อ่าน `fields_view_get` + security csv |
| NV-RTP-05 | Task `[NV]` ใน §3 ที่เหลือ (~15) | เปิดแอปจริง |

---

## 7. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — เมทริกซ์ 12 Role × Process × Task + ตาราง Task Attribute สายโซ่หลัก + Handoff Chain |
