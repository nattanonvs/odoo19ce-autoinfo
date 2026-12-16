# พจนานุกรมศัพท์กลาง — Terminology Dictionary

> **Deliverable 8 ของ 16** · ต่อเนื่องจาก [07_proposed_toc.md](07_proposed_toc.md) · [05_role_to_process_matrix.md](05_role_to_process_matrix.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจ · **วันที่จัดทำ:** 2026-12-02 · **ผู้จัดทำ:** AI Agent (Trae) — รออนุมัติ
> **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **แหล่งอ้างอิง (Single Source):** [od19_terminology.csv](../od19_terminology.csv) (128 คำ) · [od19_language_standard_20261202.md](../od19_language_standard_20261202.md) (§2 L1–L8 · §3 T1–T8 · §5 E1–E4)

---

## 1. วัตถุประสงค์และวิธีอ่าน

พจนานุกรมนี้เป็น **แหล่งคำเดียว (Single Source of Truth)** ของคำศัพท์ที่ใช้ในคู่มือฉบับใหม่ (Role-Based) โดยเพิ่มคอลัมน์ **"Role / Task ที่เกี่ยวข้อง"** เพื่อผูกคำแต่ละคำเข้ากับคู่มือที่จัดตามบทบาท — คำเดียวกันใช้คำแปลเดียวกันทั้งระบบ (หลักการ **L6 One Concept, One Term**)

**คอลัมน์:**

| คอลัมน์ | ความหมาย | ที่มา |
|---|---|---|
| `ID` | รหัสคำ (กันซ้ำ) จาก CSV ต้นทาง | `term_id` |
| Canonical EN | คำอังกฤษมาตรฐาน = **msgid** | `canonical_en` |
| Standard TH | คำแปลไทยมาตรฐาน (อยู่ใน `th.po` เท่านั้น) | `standard_th` |
| Context | บริบท/ความหมาย | `context` |
| Module | โมดูลที่ใช้ (`;` คั่น) | `modules` |
| แปล (T) | แปลตาม User Language? `Y/N` | `translate` |
| สองภาษา (B) | ต้องสองภาษา? `Y/N` | `bilingual` |
| Rule | เหตุผล Bilingual ถ้า `Y` (E1–E4) | `bilingual_rule` |
| คำเดิมที่เลิกใช้ | Deprecated term (`;` คั่น) | `deprecated` |
| **Role / Task** | **บทบาท/งานในคู่มือที่คำนี้ปรากฏ** (เพิ่มโดย Deliverable 8) | [07](07_proposed_toc.md) · [05](05_role_to_process_matrix.md) |

> **กฎเหล็ก:** แถวใดที่ยังไม่ยืนยันการใช้งานจริงในระบบติด `[NV]` — **ห้ามยืนยันคำที่ยังไม่ผ่านการตรวจ**

---

## 2. หลักการภาษา (L1–L8)

| # | หลักการ | คำอธิบายย่อ |
|---|---|---|
| **L1** | Single-Language Default | แต่ละหน้าจอแสดงภาษาเดียวตาม User Language เต็มรูปแบบ |
| **L2** | English = Source of Truth | msgid ทุกตัวเขียนเป็นอังกฤษ |
| **L3** | Thai = Translation Layer | คำแปลไทยอยู่ใน `i18n/th.po` เท่านั้น ห้าม hardcode |
| **L4** | Bilingual = Exception | สองภาษาเฉพาะจุดที่เข้าเงื่อนไข §3 (E1–E4) |
| **L5** | No Inline Mixing | ห้าม `"ไทย / English"` ใน `string=`/`name=` โดยค่าเริ่มต้น |
| **L6** | One Concept, One Term | 1 แนวคิด = 1 คำ ต่อ 1 ภาษา (ตามพจนานุกรมนี้) |
| **L7** | Language-neutral = Allowed | ชื่อเฉพาะ/รหัส (เช่น `ภ.พ.30`, `ASL`) คงเดิมได้ แต่ต้องมี msgid |
| **L8** | Report Follows Document Language | เอกสารพิมพ์ใช้ภาษาตาม `partner.lang`/company lang |

---

## 3. กฎการแปล (T1–T8)

| # | กฎ | ถูก / ผิด |
|---|---|---|
| **T1** | msgid อังกฤษ → แปลไทยใน `th.po` | ✅ `string="Payer"` + po · ❌ `string="ผู้จ่ายเงิน / Payer"` |
| **T2** | ห้าม hardcode ไทยใน `string=`/`name=`/`help=` | ✅ `name="Risk & Opportunity"` · ❌ `name="ความเสี่ยงและโอกาส"` |
| **T3** | Selection value: label อังกฤษเป็น msgid | ✅ `('draft','Draft')` · ❌ `('draft','ฉบับร่าง')` |
| **T4** | ครอบข้อความที่แสดงผลด้วย `_()` / `_lt()` | กันข้อความหลุดการแปล |
| **T5** | Dynamic text ส่ง **key/msgid** ไม่ส่งข้อความสำเร็จรูป | แก้ `od19_field_hints` |
| **T6** | ห้ามวงเล็บสองภาษาใน label เดียว | ✅ `Input VAT` · ❌ `VAT (ภาษีซื้อ)` |
| **T7** | รหัสแบบฟอร์มราชการคงไว้ได้ (ชื่อทางการ) | ✅ `ภ.พ.30`, `ภ.ง.ด.53` |
| **T8** | เอกสารพิมพ์: ภาษาตามบริบทเอกสาร | ใบกำกับภาษีไทย → ไทยเป็นหลัก |

---

## 4. กฎ Bilingual Exception (E1–E4)

ใช้สองภาษาได้ **เฉพาะ** เข้าเงื่อนไขอย่างน้อย 1 ข้อ:

| Code | เงื่อนไข | ตัวอย่าง | หลักการที่เกี่ยว |
|---|---|---|---|
| **E1** | ชื่อแบบฟอร์ม/เอกสารราชการตามกฎหมาย | `ภ.พ.30`, `ภ.ง.ด.53` | T7 · L7 |
| **E2** | คำเทคนิคสากลที่แปลไทยแล้วคลาดเคลื่อน/เข้าใจยาก | `CAPA`, `ASL`, `FIFO`, `GRNI` | L7 |
| **E3** | ข้อมูลบัญชี/การเงินสำคัญ ที่ตีความผิดมีผล Workflow | `WHT`, `VAT` ในบริบทเอกสารจ่าย | §5 |
| **E4** | เอกสารควบคุม ISO (Controlled Document) | เอกสารคุณภาพ ISO | L8 |

**ข้อบังคับ:** (1) ระบุ Reason E1–E4 เสมอ · (2) รูปแบบ `Thai (English)` หรือ `English (Thai)` เลือกตามภาษาแม่อ่านของหน้า แล้วใช้สม่ำเสมอ · (3) ไม่เกิน 1 รูปแบบ Bilingual ต่อ 1 label · (4) ห้าม bilingual ที่ Field ทั่วไป/Amount/Date/Status (§6)

---

## 5. พจนานุกรมกลาง (Core Dictionary)

> รวม **128 คำ** จาก `od19_terminology.csv` · จัดกลุ่มตามโดเมน
> **ข้อสังเกต:** เลขรหัส `SYS-012` ไม่มีในไฟล์ต้นทาง (เว้นว่าง) — ดู §7 IV-01

### 5.1 Expense / HR (`EXP-*` — 19 คำ)

บทบาทหลัก: **R1 Employee · R7 Accounting · R8 HR**

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| EXP-001 | Expense Claim | ใบเบิกค่าใช้จ่าย | เอกสารขอเบิก | `od19_hr_expense_claim` | Y | N | | `ใบเบิก`; `Expense Report` | R1.7 · R7.2 · R8.4 |
| EXP-002 | Expense Line | รายการค่าใช้จ่าย | บรรทัดในใบเบิก | `od19_hr_expense_*` | Y | N | | `รายการเบิก` | R1.7 · R7.2 |
| EXP-003 | Expense | ค่าใช้จ่าย | คำรวม | `od19_hr_expense_*` | Y | N | | `รายจ่าย` | R1.7 · R7.2 |
| EXP-004 | Employee Expenses | ค่าใช้จ่ายพนักงาน | ศูนย์งานบัญชี | `od19_hr_expense_claim` | Y | N | | `รายจ่ายพนักงาน`; `Employee Expenses (Legacy)` | R7.2 · R12 |
| EXP-005 | Advance | เงินทดรอง | เงินสำรองจ่าย | `od19_hr_advance` | Y | N | | `เงินทดรองจ่าย` | R7.6 · R8.4 |
| EXP-006 | Requester | ผู้เบิก | ผู้ยื่นคำขอ | `od19_hr_expense_*` | Y | N | | `ผู้ขอเบิก` | R1.7 · R7.2 |
| EXP-007 | Accounting Review | ตรวจสอบโดยฝ่ายบัญชี | ขั้นตอนอนุมัติ | `od19_hr_expense_claim` | Y | N | | `ตรวจบัญชี` | R7.2 |
| EXP-008 | Reimburse | คืนเงิน | จ่ายคืนพนักงาน | `od19_hr_expense_claim` | Y | N | | `ชดใช้` | R7.5 |
| EXP-009 | Submit | ส่ง | ปุ่มยื่นเอกสาร | `od19_hr_expense_*`; `od19_billing_request` | Y | N | | | R1.7 · R7.1 |
| EXP-010 | Send for Accounting | ยืนยันส่งบัญชี | ปุ่มยืนยันส่งฝ่ายบัญชี | `od19_hr_expense_claim` | Y | N | | `ยืนยันส่งบัญชี`(hardcode) | R1.7 |
| EXP-011 | Breakdown | สรุปยอดเบิก | สรุปยอดในใบเบิก | `od19_hr_expense_claim` | Y | N | | `สรุปยอด` | R1.7 · R7.2 |
| EXP-012 | Per Diem | เบี้ยเลี้ยง | ค่าเบี้ยเลี้ยง | `od19_hr_expense_enhanced` | Y | N | | `เบี้ยเลี้ยง ม.42(3)` | R1.7 · R7.2 |
| EXP-013 | Mileage | ค่าเดินทาง | ค่าเดินทางตามระยะทาง | `od19_hr_expense_enhanced` | Y | N | | | R1.7 |
| EXP-014 | Standard Limits | วงเงินมาตรฐาน | เพดานวงเงิน | `od19_hr_expense_enhanced` | Y | N | | | R1.7 · R7.2 |
| EXP-015 | Rate per km | อัตราต่อ กม. | อัตราต่อกิโลเมตร | `od19_hr_expense_enhanced` | Y | N | | | R1.7 |
| EXP-016 | Return Unused Advance | คืนเงินทดรอง | คืนเงินทดรองคงเหลือ | `od19_hr_expense_enhanced` | Y | N | | `Return Cash` | R7.6 · R8.4 |
| EXP-017 | Reset Cash State | รีเซ็ตสถานะเงินสด | รีเซ็ตสถานะการเงิน | `od19_hr_expense_enhanced` | Y | N | | | R7.6 [NV] |
| EXP-018 | Delegate Approval | มอบหมายการอนุมัติ | มอบสิทธิ์อนุมัติ | `od19_hr_expense_enhanced` | Y | N | | | R2.1 |
| EXP-019 | Delegation | การมอบหมาย | การมอบสิทธิ์ | `od19_hr_expense_enhanced` | Y | N | | | R2.1 |

### 5.2 Accounting / Finance (`ACC-*` — 51 คำ)

บทบาทหลัก: **R7 Accounting–Finance** (+ R3 Sales, R4 Purchasing)

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| ACC-001 | Payer | ผู้จ่ายเงิน | ผู้จ่ายในเอกสาร | `od19_accounting_features` | Y | N | | | R7.5 |
| ACC-002 | Payee | ผู้รับเงิน | ผู้รับในเอกสาร | `od19_accounting_features` | Y | N | | | R7.5 |
| ACC-003 | Payment | การจ่ายเงิน | | `account` | Y | N | | | R7.5 |
| ACC-004 | Receipt | การรับเงิน | | `account` | Y | N | | | R7.5 |
| ACC-005 | Document Type | ประเภทเอกสาร | ประเภทการเปิดเอกสาร | `od19_accounting_features` | Y | N | | `ประเภทการเปิดเอกสาร` | R7.1 |
| ACC-006 | Prepare Payment | เตรียมจ่าย | คิวงานจ่าย | `..._voucher_reports` | Y | N | | `เตรียมการจ่าย`; `เตรียมจ่าย / Prepare` | R7.5 |
| ACC-007 | Prepare Receipt | เตรียมรับ | คิวงานรับ | `..._voucher_reports` | Y | N | | `เตรียมการรับ` | R7.5 |
| ACC-008 | Approve | อนุมัติ | ปุ่มอนุมัติ | `..._voucher_reports` | Y | N | | | R2.1 · R7.5 |
| ACC-009 | Override Approval | ข้ามการอนุมัติ | อนุมัติข้ามขั้น | `..._voucher_reports` | Y | N | | `ข้ามการอนุมัติ`; `Override` | R2.1 [NV] |
| ACC-010 | Totals | สรุปยอด | แถบสรุปยอด | `..._voucher_reports` | Y | N | | `สรุปยอด / Totals` | R7.5 |
| ACC-011 | Amount | จำนวนเงิน | | `account` | Y | N | | `ยอดรับ/จ่าย / Amount`; `จำนวนเงิน / Amount` | ทุก Role |
| ACC-012 | Fees | ค่าธรรมเนียม | | `od19_accounting_payment_fee`; `..._voucher_reports` | Y | N | | | R7.5 |
| ACC-013 | Outstanding | ค้างจ่าย | ยังไม่จ่าย | `..._voucher_reports` | Y | N | | `ยังไม่จ่าย / Outstanding` | R7.3 |
| ACC-014 | Print Register | พิมพ์ทะเบียน | พิมพ์สมุดทะเบียน | `..._voucher_reports` | Y | N | | | R7.5 |
| ACC-015 | Payment Voucher | ใบสำคัญจ่าย | | `od19_payment_pull`; `..._voucher_reports` | Y | N | | | R7.5 (T-R7-PAY) |
| ACC-016 | Receipt Voucher | ใบสำคัญรับ | | `od19_payment_pull` | Y | N | | | R7.5 |
| ACC-017 | Source Document | เอกสารต้นทาง | | `od19_document_pull`; `od19_billing_request`; `od19_payment_pull` | Y | N | | `ต้นทาง`; `Source` | R7.1 · R7.5 |
| ACC-018 | Pull Lines | ดึงรายการ | ดึงบรรทัดจากเอกสารต้นทาง | `od19_document_pull`; `_billing_request`; `_payment_pull` | Y | N | | `ดึงรายการ & สร้างใบสำคัญ` | R7.5 [NEW] |
| ACC-019 | Manage/Remove Source | จัดการ/ลบเอกสารต้นทาง | | `od19_document_pull` | Y | N | | | R7.5 |
| ACC-020 | Confirm Removal | ยืนยันการลบ | | `od19_document_pull` | Y | N | | | R7.5 |
| ACC-021 | GRNI | ของรับแล้วยังไม่วางบิล | Goods Received Not Invoiced | `od19_document_pull` | Y | **Y** | **E2** | `GRNI / ของรับแล้วยังไม่วางบิล` | R4.4 · R6.1 · R7.1 |
| ACC-022 | Trade Discount | ส่วนลดพิเศษ | | `od19_purchase_wizards` | Y | N | | | R4.3 |
| ACC-023 | Apply Discount | ใช้ส่วนลด | | `od19_purchase_wizards` | Y | N | | | R4.3 |
| ACC-024 | Vendor Bill | ใบแจ้งหนี้ผู้ขาย | | `od19_purchase_wizards`; `od19_document_pull` | Y | N | | `Create Invoice/Bill`; `Create Bill` | R4.4 · R7.1 |
| ACC-025 | Downpayment | เงินมัดจำ | เงินจ่ายล่วงหน้า | `od19_sale_wizards` | Y | N | | `Downpayment Info` | R3.2 · R7.6 |
| ACC-026 | Retention | เงินประกันผลงาน | | `od19_sales_retention` | Y | N | | | R3.4 · R7.1 |
| ACC-027 | Retention Outstanding | เงินประกันผลงานค้างคืน | | `od19_sales_retention` | Y | N | | `Retention Outstanding (ค้างคืน)` | R3.4 · R7.1 |
| ACC-028 | Bad Debt Write-off | ตัดหนี้สูญ | | `od19_accounting_doubtful_debt` | Y | N | | | R7.8 |
| ACC-029 | Doubtful Debt | หนี้สงสัยจะสูญ | | `od19_accounting_doubtful_debt` | Y | N | | | R7.8 |
| ACC-030 | Doubtful Debt Allowance | ค่าเผื่อหนี้สงสัยจะสูญ | | `od19_accounting_doubtful_debt` | Y | N | | | R7.8 |
| ACC-031 | Aging Buckets | ช่วงอายุหนี้ | | `od19_accounting_doubtful_debt` | Y | N | | | R7.8 |
| ACC-032 | Suspense Account | บัญชีพัก | | `od19_accounting_features` | Y | N | | | R7.3 |
| ACC-033 | Intercompany Account | บัญชีระหว่างบริษัท | | `od19_accounting_features` | Y | N | | | R7.3 |
| ACC-034 | Bring Forward Journal | สมุดรายวันยกมา | สมุดรายวันยกยอด | `od19_accounting_bring_forward` | Y | N | | | R7.7 [NEW] |
| ACC-035 | Petty Cash | เงินสดย่อย | | `od19_accounting_petty_cash` | Y | N | | | R7.5 |
| ACC-036 | Supporting Document | เอกสารประกอบ | | `od19_accounting_petty_cash`; `_hr_expense_enhanced` | Y | N | | `เอกสารประกอบ / Document` | R1.7 · R7.5 |
| ACC-037 | Billing Request | ใบขอวางบิล | | `od19_billing_request` | Y | N | | `คำขอเปิดบิล`; `Billing Requests / คำขอเปิดบิล` | R3.5 · R7.1 |
| ACC-038 | Billing Queue | คิวรอวางบิล | | `od19_billing_request` | Y | N | | `คิวรอออกบิล` | R7.1 |
| ACC-039 | Issue Invoice | ออกใบแจ้งหนี้ | | `od19_billing_request` | Y | N | | `Create Invoice/Bill / ออกบิล` | R7.1 (T-R7-BILL) |
| ACC-040 | Reject | ตีกลับ | ส่งคืนเอกสาร | `od19_billing_request` | Y | N | | | R2.1 · R7.1 |
| ACC-041 | Evidence | หลักฐาน | | `od19_billing_request`; `_sales_billing_evidence` | Y | N | | | R3.4 · R7.1 |
| ACC-042 | AP Original | ต้นฉบับใบแจ้งหนี้ผู้ขาย | | `od19_billing_request` | Y | N | | `AP Original / ต้นฉบับจริง` | R4.4 · R7.1 |
| ACC-043 | Journal | สมุดรายวัน | | `account` | Y | N | | | R7.3 |
| ACC-044 | Value Added Tax (VAT) | ภาษีมูลค่าเพิ่ม | | `account`; `od19_accounting_features` | Y | **Y** | **E3** | `ภาษีมูลค่าเพิ่ม / VAT` | R7.4 |
| ACC-045 | Withholding Tax (WHT) | ภาษีหัก ณ ที่จ่าย | | `account`; `_accounting_features`; `_hr_expense_enhanced` | Y | **Y** | **E3** | `หัก ณ ที่จ่าย / Withholding Tax`; `หัก ณ ที่จ่าย` | R7.4 (T-R7-WHT) |
| ACC-046 | Output VAT | ภาษีขาย | | `od19_accounting_features` | Y | N | | | R7.4 |
| ACC-047 | Input VAT | ภาษีซื้อ | | `od19_accounting_features` | Y | N | | | R7.4 |
| ACC-048 | VAT Payable Account | บัญชีภาษีมูลค่าเพิ่มค้างจ่าย | | `od19_accounting_features` | Y | N | | | R7.4 |
| ACC-049 | VAT Refundable Account | บัญชีภาษีมูลค่าเพิ่มรอขอคืน | | `od19_accounting_features` | Y | N | | | R7.4 |
| ACC-050 | WHT Payable Account | บัญชีภาษีหัก ณ ที่จ่ายค้างจ่าย | | `od19_accounting_features` | Y | N | | | R7.4 |
| ACC-051 | WHT to Remit Account | บัญชีภาษีหัก ณ ที่จ่ายนำส่ง | | `od19_accounting_features` | Y | N | | | R7.4 |

### 5.3 System / Technical / ISO (`SYS-*` — 24 คำ · ไม่มี SYS-012)

บทบาทหลัก: **R9 System Administrator · R11 ISO · R12 Executive**

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| SYS-001 | AI Assistant | ผู้ช่วย AI | | `od19_ai_assistant` | Y | N | | | R12.4 |
| SYS-002 | Chat | บทสนทนา | | `od19_ai_assistant` | Y | N | | `แชท` | R12.4 |
| SYS-003 | Conversation History | ประวัติการสนทนา | | `od19_ai_assistant` | Y | N | | | R12.4 |
| SYS-004 | Capability | ความสามารถ | | `od19_ai_assistant` | Y | N | | | R12.4 |
| SYS-005 | Tool Log | บันทึกการเรียกเครื่องมือ | | `od19_ai_assistant` | Y | N | | | R12.4 |
| SYS-006 | Document Hub | ศูนย์เอกสาร | | `od19_document_hub` | Y | N | | | R1.8 [NV] |
| SYS-007 | Retention Policy | นโยบายการเก็บรักษาเอกสาร | | `od19_document_hub` | Y | N | | | R9.4 |
| SYS-008 | Document Category | หมวดหมู่เอกสาร | | `od19_document_hub` | Y | N | | | R9.4 |
| SYS-009 | Extracted Text | ข้อความที่สกัดได้ | ข้อความจากเอกสารแนบ | `od19_document_hub` | Y | N | | | R9.4 |
| SYS-010 | Offline Draft | ร่างอัตโนมัติ | แบบร่างออฟไลน์ | `od19_offline_draft` | Y | N | | `Offline Draft / ร่างอัตโนมัติ` | R1.1 |
| SYS-011 | Field Hint | คำแนะนำช่องกรอก | | `od19_field_hints` | Y | N | | | ทุก Role (UI) |
| SYS-013 | Nonconformity | ความไม่สอดคล้อง | ISO 9001 | `od19_iso_nonconformity` | Y | N | | `ไม่สอดคล้อง` | R11.2 |
| SYS-014 | Corrective Action (CAPA) | การแก้ไข/ป้องกัน | ISO | `od19_iso_nonconformity` | Y | **Y** | **E2** | `CAPA` | R11.2 (T-R11-DAR) |
| SYS-015 | Risk & Opportunity | ความเสี่ยงและโอกาส | ISO | `od19_iso_risk` | Y | N | | `ความเสี่ยง/โอกาส`; `Risk &amp; Opportunity` | R11.4 |
| SYS-016 | Management Review | การทบทวนของฝ่ายบริหาร | ISO | `od19_iso_management_review` | Y | N | | `การทบทวนระบบจัดการ` | R11.8 |
| SYS-017 | Supplier Quality | คุณภาพผู้จำหน่าย | ISO | `od19_iso_supplier_quality` | Y | N | | | R11.6 |
| SYS-018 | Approved Supplier List (ASL) | รายชื่อผู้จำหน่ายที่อนุมัติ | ISO | `od19_iso_supplier_quality` | Y | **Y** | **E2** | `ASL` | R11.6 · R4.2 |
| SYS-019 | Calibration | การสอบเทียบ | ISO | `od19_iso_calibration` | Y | N | | | R11.5 |
| SYS-020 | Internal Audit | การตรวจสอบภายใน | ISO | `od19_iso_internal_audit` | Y | N | | | R11.3 |
| SYS-021 | Audit Finding | ผลการตรวจสอบ | ISO | `od19_iso_internal_audit` | Y | N | | `ผลการตรวจสอบ (Findings)` | R11.3 |
| SYS-022 | Revision | แก้ไขครั้งที่ | ISO Document Control | `od19_iso_document_control` | Y | N | | `Revision` | R11.1 |
| SYS-023 | Superseded | ถูกแทนที่ | ISO Document Control | `od19_iso_print_control` | Y | N | | `superseded` | R11.1 [NEW] |
| SYS-024 | ISO Dashboard | แดชบอร์ด ISO | | `od19_iso_reporting` | Y | N | | | R11.9 [NEW] |
| SYS-025 | ISO Report | รายงาน ISO | | `od19_iso_reporting` | Y | N | | | R11.9 [NEW] |

### 5.4 Documents / Terms (`DOC-*` — 6 คำ)

บทบาทหลัก: **R3 Sales · R4 Purchasing · R6 Warehouse**

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| DOC-001 | Terms & Conditions | เงื่อนไข | | `od19_sale_terms`; `od19_purchase_terms` | Y | N | | `Terms / เงื่อนไข` | R3.2 · R4.3 |
| DOC-002 | Content | เนื้อหาเงื่อนไข | | `od19_sale_terms`; `od19_purchase_terms` | Y | N | | `Content / เนื้อหาเงื่อนไข` | R3.2 · R4.3 |
| DOC-003 | Internal Note | หมายเหตุภายใน | | `od19_sale_terms` | Y | N | | | R3.2 |
| DOC-004 | Combined Terms Preview | ตัวอย่างข้อความเงื่อนไขรวม | | `od19_sale_terms`; `od19_purchase_terms` | Y | N | | | R3.2 · R4.3 |
| DOC-005 | Change Delivery Date | เปลี่ยนวันที่จัดส่ง | | `od19_sale_wizards` | Y | N | | | R3.6 |
| DOC-006 | Additional Lines | บรรทัดเพิ่มเติม | | `od19_stock_picking_features` | Y | N | | | R6.1 |

### 5.5 Inventory (`INV-*` — 7 คำ)

บทบาทหลัก: **R6 Warehouse–Inventory**

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| INV-001 | Goods Issue | ใบเบิกสินค้า | | `od19_goods_issue` | Y | N | | | R6.3 · R5.4 |
| INV-002 | Issue Type | ประเภทการเบิก | | `od19_goods_issue` | Y | N | | | R6.3 |
| INV-003 | FIFO Valuation | มูลค่าสินค้า FIFO | | `od19_stock_fifo` | Y | **Y** | **E2** | `FIFO Stock Valuation` | R6.6 |
| INV-004 | Valuation As-Of | ประเมินมูลค่า ณ วันที่ | | `od19_stock_fifo` | Y | N | | `FIFO Valuation As-Of` | R6.6 |
| INV-005 | Stock Revaluation | ปรับมูลค่าสินค้า | | `od19_stock_fifo`; `_stock_valuation_adjustment` | Y | N | | | R6.6 |
| INV-006 | BF Stock Revaluation | ปรับมูลค่าสินค้ายกมา | | `od19_stock_fifo` | Y | N | | | R6.6 |
| INV-007 | Apply Revaluation | ยืนยันการปรับมูลค่า | | `od19_stock_fifo` | Y | N | | | R6.6 |

### 5.6 Tax (`TAX-*` — 19 คำ)

บทบาทหลัก: **R7 Accounting–Finance**

> หมายเหตุ: คำรหัสแบบฟอร์มราชการ (E1) ตั้ง `translate=N` โดยเจตนา — คงรูปไทยทุกภาษา (L7/T7)

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| TAX-001 | VAT Sales Register | สมุดรายการภาษีขาย | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-002 | VAT Purchase Register | สมุดรายการภาษีซื้อ | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-003 | WHT Register | สมุดภาษีหัก ณ ที่จ่าย | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-004 | P.P.30 Register | แบบแสดงรายการ ภ.พ.30 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PP30 Register` | R7.4 |
| TAX-005 | P.P.36 Register | แบบแสดงรายการ ภ.พ.36 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PP36 Register` | R7.4 |
| TAX-006 | P.P.40 (SBT) Register | แบบแสดงรายการ ภ.ธ.40 | ภาษีธุรกิจเฉพาะ | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PP40 SBT Register` | R7.4 |
| TAX-007 | P.N.D.3 Register | แบบแสดงรายการ ภ.ง.ด.3 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PND3 Register` | R7.4 |
| TAX-008 | P.N.D.53 Register | แบบแสดงรายการ ภ.ง.ด.53 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PND53 Register` | R7.4 |
| TAX-009 | P.N.D.54 Register | แบบแสดงรายการ ภ.ง.ด.54 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PND54 Register` | R7.4 |
| TAX-010 | P.N.D.50 Register | แบบแสดงรายการ ภ.ง.ด.50 | ภาษีเงินได้นิติบุคคลรายปี | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PND50 Register` | R7.4 · R7.9 |
| TAX-011 | P.N.D.51 Register | แบบแสดงรายการ ภ.ง.ด.51 | ภาษีเงินได้นิติบุคคลครึ่งปี | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `PND51 Register` | R7.4 · R7.9 |
| TAX-012 | e-Withholding Tax | ภาษีหัก ณ ที่จ่ายอิเล็กทรอนิกส์ | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-013 | Deferred Tax (TAS 12) | ภาษีเงินได้รอตัดบัญชี | TAS 12 | `od19_thai_tax_reports` | Y | **Y** | **E2** | `Deferred Tax (TAS 12 — ภาษีเงินได้รอตัดบัญชี)` | R7.9 |
| TAX-014 | Stamp Duty | อากรแสตมป์ | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-015 | Stamp Duty Register | ทะเบียนอากรแสตมป์ | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-016 | Stamp Duty Rates | บัญชีอัตราอากรแสตมป์ | | `od19_thai_tax_reports` | Y | N | | | R7.4 |
| TAX-017 | NPAE Financial Statement | งบการเงินตามแบบ NPAE | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `NPAE Financial Statement` | R7.9 |
| TAX-018 | S.B.Ch.3 Filing | งบการเงินนำส่ง DBD ส.บช.3 | | `od19_thai_tax_reports` | **N** | **Y** | **E1** | `SBC3 DBD Filing` | R7.9 |
| TAX-019 | Buddhist Year (B.E.) | ปีพุทธศักราช (พ.ศ.) | | `od19_thai_localization_base` | Y | **Y** | **E2** | `Use Buddhist Year (พ.ศ.)` | ทุก Role (วันที่) |

### 5.7 Job / Analytic (`JOB-*` — 2 คำ)

บทบาทหลัก: **R5 Project · R7 Accounting**

| ID | Canonical EN | Standard TH | Context | Module | T | B | Rule | คำเดิมที่เลิกใช้ | Role / Task |
|---|---|---|---|---|---|---|---|---|---|
| JOB-001 | Cost Center | ศูนย์งาน | ศูนย์งานฝ่าย | `od19_hr_expense_claim` | Y | N | | `ศูนย์งานฝ่ายบัญชี` | R1.7 · R5.5 · R7.2 |
| JOB-002 | Analytic Account | บัญชีวิเคราะห์ | | `od19_project_analytic` | Y | N | | `Analytic` | R5.2 · R7.3 |

---

## 6. กฎ Field ที่อ่อนไหว (Bilingual ห้ามเด็ดขาด)

| กลุ่ม | กฎ | ถูก | ผิด |
|---|---|---|---|
| จำนวนเงิน / Monetary | ห้าม Bilingual | `Amount` | `จำนวนเงิน / Amount` |
| วันที่ / Date | ห้าม Bilingual | `Date` | `วันที่ / Date` |
| Status / State | ภาษาเดียว | `Draft` | `ฉบับร่าง / Draft` |
| ภาษี / WHT | Bilingual ได้ตาม E1/E3 | `Withholding Tax (ภาษีหัก ณ ที่จ่าย)` | — |
| ชื่อบัญชี CoA | ไทยเป็นหลัก, map ตาม v15 | ใช้ตาม Master Data | — |
| เอกสารพิมพ์ | ภาษาตามกฎหมายไทย → ไทยหลัก | ใบกำกับภาษี | — |
| Audit / Ledger | ภาษาเดียวตาม document lang | AR/AP Card | — |

---

## 7. ข้อสังเกตในพจนานุกรม (Issues Found — ต้องยืนยัน)

| ID | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| IV-01 | รหัส `SYS-012` ขาดหายใน `od19_terminology.csv` (ข้ามจาก SYS-011 → SYS-013) | ไฟล์ CSV บรรทัด 82–83 | Needs Verification |
| IV-02 | คำที่ `translate=N` แต่ `bilingual=Y` (TAX-004–011, 017, 018) — เป็นเจตนา (E1 รหัสราชการ คงรูปไทยทุกภาษา) | E1 · L7 · T7 | Verified (ตามนโยบาย) |
| IV-03 | คำเดิมที่เลิกใช้บางรายการยังเป็น hardcode ไทย (เช่น EXP-010 `ยืนยันส่งบัญชี(hardcode)`) — ต้องแก้ที่โค้ดด้วย ไม่ใช่แค่ Dictionary | Language Standard §1 P2 · §9 P0 | Needs Verification |
| IV-04 | คำที่เกี่ยวกับ Amount/Date/Status (ACC-011 Amount, TAX-019 Buddhist Year) ต้องตรวจว่าไม่มี Bilingual inline ค้างในโค้ด | §6 | Needs Verification |
| IV-05 | Coverage การแปลจริง ~18% (24/132 โมดูล) — คำใน Dictionary ยังไม่มี `th.po` ครบทุกโมดูล | Language Standard §1 P3 | Needs Verification |

---

## 8. Governance ของพจนานุกรม

1. **Single Source** — ทุกโมดูล/คู่มืออ้างพจนานุกรมนี้ ห้ามตั้งคำเอง
2. **Change via PR** — เพิ่ม/แก้คำ → อัปเดต `od19_terminology.csv` พร้อมโค้ด (ตาม wiring convention)
3. **Review Gate** — คำในงานบัญชี/กฎหมาย ต้องให้ผู้ใช้ (Consultant) ยืนยันก่อน apply
4. **CI Guard (Phase 6)** — ตรวจว่าไม่มี pattern ` / ` ใน `string=`/`name=` นอก allowlist E1–E4
5. **Manual Link** — เมื่อเขียนคู่มือ Task ใด ต้องอ้างรหัสคำ (เช่น `ACC-045`) จากพจนานุกรมนี้

---

## 9. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — รวบรวม 128 คำจาก CSV เป็นพจนานุกรมกลาง + เพิ่มคอลัมน์ Role/Task + สรุปหลักการ L1–L8 / T1–T8 / E1–E4 + ข้อสังเกต IV-01…IV-05 |
