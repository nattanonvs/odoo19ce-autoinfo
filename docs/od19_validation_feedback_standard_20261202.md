# OD19 Validation & Required-Data Governance Standard (TH/EN)

> **Status:** DRAFT — รอ Review / อนุมัติจากผู้ใช้ก่อนเริ่มแก้ไขโค้ด
> **Version:** r0 · 2026-12-02
> **Scope:** Odoo 19 CE (AutoInfo) · `custom_addons/od19_*` + OCA overlays
> **Owner:** Odoo Consultant (review/approve) · AI Agent (audit/propose/execute หลังอนุมัติ)
> **หลักการสูงสุด:** *Prevent error ก่อนเกิด — ไม่ใช่ Report error หลังเกิด*
> **เอกสารที่เกี่ยวข้อง:** [`od19_language_standard_20261202.md`](./od19_language_standard_20261202.md) · [`od19_validation_matrix_20261202.csv`](./od19_validation_matrix_20261202.csv) · `TH_PROCESS_GAP_AND_WAVE6_PLAN_TH.md`

---

## 0. บทสรุปผู้บริหาร (Executive Summary)

การตรวจจริงจากซอร์สโค้ด (2026-12-02) พบว่า **ระบบ "มี" validation อยู่จำนวนมาก แต่ "คุณภาพและตำแหน่ง" ของมันไม่สม่ำเสมอ** ทำให้เกิดพฤติกรรม 9 ข้อที่ผู้ใช้รายงาน

ตัวเลขเชิงประจักษ์ (สแกนทั้ง repo):

| ตัวชี้วัด | ค่า | ความหมาย |
|---|---|---|
| โมดูล custom ทั้งหมด | **132** | ต้องครอบคลุมทุกโมดูล |
| โมดูลที่มี state machine | **54** | มี workflow ให้ควบคุม |
| `raise UserError/ValidationError` | **615 จุด** | มีการตรวจ แต่ส่วนใหญ่เป็นข้อความสั้น/แจ้งครั้งละ 1 เรื่อง |
| `@api.constrains` | **93 จุด** | ตรวจเฉพาะบางเงื่อนไข |
| ฟิลด์ `required=True` (Python) | **777 จุด** | Odoo บังคับ แต่ feedback เป็น popup แบบรวม ("fields are invalid") |
| โมดูล state machine ที่**ไม่มี validation เลย** | **2** | `od19_after_sales_reporting`, `od19_inventory_reporting` (ตรวจ: เป็น report read-only หรือไม่) |
| โมดูลที่มี `i18n/th.po` | **24 / 132 (~18%)** | Validation message ส่วนใหญ่ hardcode ไทยหรืออังกฤษ ← ขัด Language Standard |

**ข้อสรุป:** ปัญหาไม่ใช่ "ไม่มี validation" แต่คือ:
1. **ไม่มี Validation Governance** — ไม่มีนิยามว่า field ใดควรบังคับ/เตือน/when-required ที่เป็นมาตรฐานเดียวกัน
2. **ข้อความไม่ Actionable** — ไม่บอก *ผิดอะไร / ตรงไหน / ต้องทำอะไร* (ส่วนใหญ่เป็น "Please select a journal." ขาดบริบท)
3. **ไม่มี Workflow Gate ที่ระบบ** — พึ่ง front-end indicator เป็นหลัก แก้ผ่าน import/API ได้
4. **ไม่มี Readiness / Completeness Indicator** — เอกสารหลายบรรทัดไม่บอกว่ารายการไหนมีปัญหา
5. **ภาษาไม่สม่ำเสมอ** — ปนไทย/อังกฤษในข้อความ validation เดียวกัน

→ ต้องตรวจนโยบายเดียว (เอกสารนี้) แล้วแก้เป็นกลุ่ม ตามลำดับ Phase

---

## 1. ขอบเขต & วิธีตรวจสอบ (Phase 1 — System-wide Validation Audit)

**วิธี (ทำจริงแล้ว):**
1. สแกนทั้ง repo ด้วยสคริปต์ (read-only) → [`data/_val_audit_scan.py`](../data/_val_audit_scan.py) → [`data/_val_audit_summary.md`](../data/_val_audit_summary.md)
2. นับ state machine / constrains / raises / required ต่อโมดูล เพื่อหา candidate ของ "workflow ที่ไม่มี gate"
3. อ่านโค้ดจริงของ workflow ความเสี่ยงสูง (บัญชี/จ่าย/เบิก/ภาษี) เพื่อประเมินคุณภาพข้อความและเงื่อนไข
4. จัดกลุ่มตามโดเมน และจัดลำดับความเสี่ยง

**ขอบเขตการ Audit ครั้งนี้ (Phase 1) vs ที่เหลือ:**
| ระดับ | ขอบเขต | สถานะ |
|---|---|---|
| Deep audit | บัญชี/การเงิน/จ่าย/เช็ค/เบิก/วางบิล/ภาษี (โมดูลเงิน-ภาษี) | ✅ ทำแล้ว (ในเอกสารนี้) |
| Structured queue | ISO, Inventory, Purchase, Sales/Service, HR Att. | ⏳ Wave 2–3 |
| Regression guard | ทั้ง 132 โมดูล (CI check + readiness) | ⏳ Wave 4 |

> **หมายเหตุ:** เอกสารนี้วาง *มาตรฐาน + โครงสร้าง Matrix* ให้ครบ และลงรายละเอียดเชิงลึกกับ workflow ความเสี่ยงสูงก่อน ส่วนโมดูลที่เหลือจะถูก audit ตามคิวด้วยมาตรฐานเดียวกัน

---

## 2. ผลการตรวจสอบเชิงประจักษ์ (Validation Audit Report)

### 2.1 ตัวอย่างคุณภาพข้อความที่พบ (จริงจากโค้ด)

| ไฟล์ | ข้อความจริง | ปัญหา |
|---|---|---|
| `od19_accounting_advance/models/account_advance.py#L195` | `"Partner is required."` | ไม่บอกว่า field อยู่ Tab/Section ไหน |
| `od19_accounting_advance/...#L211` | `"Please select a journal."` | ขาดบริบทว่า "ก่อน Post" |
| `od19_billing_request/models/billing_request.py#L583` | `"ยังไม่ได้รับต้นฉบับเอกสาร — กรุณาระบุ 'รับต้นฉบับจริงแล้ว' ก่อนออกบิล"` | ดี (Actionable) แต่เป็นไทย hardcode ← ขัด Language Standard |
| `od19_hr_expense_claim/...#L408` | `"ต้องระบุจำนวนเงินทดรองที่ต้องการเบิก"` | ดี (Actionable) แต่ไทย hardcode |
| `od19_billing_request/models/billing_request.py#L566` | `"This request already has a target document."` | ไม่บอกต้องทำอะไรต่อ (Reset? เปิดเอกสาร?) |

**สรุป:** โทนข้อความ **ไม่เป็นระบบเดียวกัน** — บางข้อความดีมาก (billing/expense) บางข้อความสั้นจนไม่ actionable

### 2.2 พฤติกรรม 9 ข้อที่ผู้ใช้รายงาน → Root Cause

| # | อาการที่พบ | Root Cause |
|---|---|---|
| 1 | ไม่แสดง Required Indicator | ฟิลด์ที่ควรบังคับถูกตั้งเป็น required ใน *บาง* ที่ ไม่สม่ำเสมอ / ตั้งเฉพาะ conditional flow |
| 2 | ไม่แสดง Help Text | ไม่มีนโยบายให้ใส่ `help=` |
| 3 | ไม่มี Warning | ไม่มีกลไก Non-blocking warning |
| 4 | ไม่แสดง Validation Message | validation อยู่แต่ฝั่ง server ลึก (constraint) → ผู้ใช้เห็น popup ช้า/กว้าง |
| 5 | ไม่แสดง Error Message | event ไม่ถูกยิงในหน้า form (พึ่ง save แล้ว error รวม) |
| 6 | ไม่ระบุว่าขาดข้อมูลอะไร | ข้อความ generic + required=True หลายตัว → Odoo รวมเป็น "fields are invalid" |
| 7 | ไม่เน้น Field ที่มีปัญหา | ไม่มี field-level highlight / ไม่มี error summary |
| 8 | ไม่แจ้งว่าต้องดำเนินการอะไร | ข้อความสั้น ไม่มี "What to do" |
| 9 | ยังดำเนิน workflow ต่อได้ | Business logic อยู่แต่ UI (attrs) และบางปุ่มไม่ gate ที่ server |

---

## 3. Field Requirement Classification (นิยามมาตรฐาน A–F)

ทุกฟิลด์ในระบบต้องถูกจัดเป็น 1 ใน 6 ประเภทนี้ — ห้ามใช้ "ตั้ง required=True ทุกฟิลด์" เป็นวิธีแก้

| ประเภท | นิยาม | บังคับเมื่อใด | Feedback | ตัวอย่าง OD19 |
|---|---|---|---|---|
| **A. Always Required** | ต้องมีตั้งแต่สร้าง record | ตอน create/save | L1 Indicator + L4 Error | `account.advance.partner_id`, `hr.advance.amount` |
| **B. Conditionally Required** | บังคับเมื่อเข้าเงื่อนไข | ตอนเงื่อนไขเป็นจริง (onchange/constraint) | L1 (ظهر แบบ dynamic) + L4 | `petty_cash → cash_fund_id`; `bank transfer → bank_account` |
| **C. Workflow Required** | ว่างใน Draft ได้ แต่ต้องมีก่อนเปลี่ยน state | ที่ workflow gate (ปุ่ม state change) | L5 Blocking + Error Summary | `purpose`/`advance_account_id` ก่อน Submit |
| **D. Recommended / Warning** | ไม่บังคับ แต่ควรเตือน | Non-blocking ตอน state change | L3 Warning | เอกสารไม่มีแนบไฟล์ประกอบ |
| **E. Optional** | ไม่ต้องเตือน/ไม่ block | — | — | `memo`, `note` |
| **F. System Generated** | ระบบสร้าง ห้ามผู้ใช้กรอก/บังคับ | — | อ่านอย่างเดียว | `state`, `move_id`, `remaining_amount` |

**กฎการจัดประเภท:**
1. Field ที่ผู้ใช้ *ไม่มีความรู้* จะระบุ → **ห้าม** เป็น A/B ที่ stage ของผู้ใช้ → ย้ายไป C ที่ stage ผู้รับผิดชอบ (Right Person, Right Time)
2. Field ที่ Derived/Computed → **F** (readonly) ห้ามบังคับ
3. Field ที่กระทบ **บัญชี/ภาษี/กฎหมาย** → อย่างน้อย **C** และต้อง Blocking
4. Field ที่เป็นข้อมูลประกอบ → **D** (warning) ไม่ block

---

## 4. Validation Matrix (Deliverable 3)

ตารางเต็มอยู่ในไฟล์ machine-readable: [`od19_validation_matrix_20261202.csv`](./od19_validation_matrix_20261202.csv)

**คอลัมน์ (ครบตามข้อกำหนด):** Module · Menu · Model · Form · Field · Business Meaning · Required Type (A–F) · Required Condition · Responsible Role · Validation Point · Blocking/Non-Blocking · Message (EN/TH) · Workflow State · Dependency · Risk if missing · Recommended Fix · Priority · Evidence

**สรุปจาก matrix (workflow ความเสี่ยงสูงที่ audit แล้ว):**

| Workflow | Gate หลักที่ต้องมี | ประเภท | ที่ต้อง Block |
|---|---|---|---|
| Expense Claim (advance) | `purpose`, `advance_account_id`, `amount>0` ก่อน Submit | C, A | ✅ |
| Expense Claim (ทั่วไป) | `line_ids ≥ 1`, Paid By ตรงกัน | A, B | ✅ |
| HR Advance | `employee_id`, `amount>0` → `advance_account_id`/`journal_id` ก่อนจ่าย | A, C | ✅ |
| Accounting Advance | `partner_id`, `journal_id`, `amount>0`, tax account (ถ้ามี VAT) | A, C | ✅ |
| Cheque | `partner_id`/`pay_to`, `amount`, วันที่; `bank_id` ตามชนิด | A, C | ✅ |
| Billing Request | `partner_id`, `line_ids≥1`, evidence verified, "รับต้นฉบับจริง" | A, C, D | ✅ |
| Purchase Requisition | `requester_id`, `department_id` ก่อน Approve | C | ✅ |
| e-Tax / ภ.พ.30 / ISO | *AUDIT-QUEUE (Wave 2)* | — | ⏳ |

---

## 5. Role × Required Data Matrix (Deliverable 4)

> หลักการ: **Right Data · Right Person · Right Time · Right Stage**
> Employee ไม่ควรถูกบังคับกรอกข้อมูลที่ตนไม่รู้ (เช่น รหัสบัญชี) — ให้ Accounting เติมที่ stage ของตน

| ข้อมูล (Data) | Employee | Manager/Approver | Accounting | Purchasing | Warehouse | HR | QA/ISO | System |
|---|---|---|---|---|---|---|---|---|
| Purpose / เหตุผลการเบิก | ● กรอก | ○ ตรวจ | | | | | | |
| ยอดเงิน (Amount) | ● กรอก | ○ ตรวจ | | | | | | |
| Analytic / Cost Center | ○ (ถ้าทราบ) | ○ | ● บังคับก่อน Post | | | ● (เบี้ยเลี้ยง) | | |
| บัญชี (Account) | ✗ ห้ามบังคับ | ✗ | ● กรอก/ตรวจ | | | | | |
| สมุดรายวัน (Journal) | ✗ | ✗ | ● | | | | | |
| ภาษี (Tax) | ○ เลือก | | ● ตรวจ | ○ | | | | |
| Partner/Customer | ○ | ○ | ● ตรวจ | ● | | | | |
| หลักฐาน (Evidence) | ● แนบ (ไม่บังคับไฟล์) | ○ ตรวจ | ● ยืนยัน | | | | | |
| Approver / ผู้อนุมัติ | | ● กำหนด | | ● | | ● | ● | |
| Doc No / Revision (ISO) | | | | | | | ● | ○ auto |
| `state` / `move_id` | | | | | | | | ● system |

● = ผู้รับผิดชอบกรอก/ยืนยัน · ○ = เกี่ยวข้อง/ตรวจ · ✗ = ห้ามบังคับ ณ stage นั้น

**การนำไปใช้:** workflow gate ต้องอ้าง "role ของ stage" — บังคับข้อมูลของ Accounting ที่ปุ่ม Post ของ Accounting ไม่ใช่ที่ปุ่ม Submit ของ Employee

---

## 6. Workflow Gate Matrix (Deliverable 5)

รูปแบบมาตรฐานของทุก transition:
```
[From State] --(Button, Role)--> [To State]
   PRE-GATE (Blocking): field-list ที่ต้องครบ
   WARN (Non-blocking): field-list ที่ควรมี
   SIDE-EFFECT: move/payment/notification
```

| Model | Transition | Role | Pre-Gate (Blocking) | Warn | Side-effect |
|---|---|---|---|---|---|
| `od19.expense.claim` | draft→submitted | Employee | purpose*, amount*>0, (advance_account) | หลักฐานแนบ | notify approver |
| `od19.expense.claim` | submitted→approved | Manager | **analytic/cost center**, วงเงิน policy | — | notify accounting |
| `od19.expense.claim` | approved→paid | Accounting | advance_account, journal, ภาษี | — | create account.payment |
| `od19.hr.advance` | draft→submitted | Employee | employee, amount>0 | — | notify |
| `od19.hr.advance` | submitted→paid | Accounting | advance_account, journal | — | create payment |
| `account.advance` | draft→posted | Accounting | partner, journal, amount>0, tax(ถ้ามี) | — | create+post move |
| `account.cheque` | draft→(issue/deposit) | Accounting | partner/pay_to, amount, dates, bank(ตามชนิด) | — | create moves |
| `od19.billing.request` | draft→submitted | Accounting | partner, lines≥1, evidence verified, ต้นฉบับ | — | notify |
| `od19.billing.request` | submitted→invoiced | Accounting | partner, lines≥1 | — | create move |
| `purchase.requisition` | draft→approved | Manager | requester, department | — | notify |
| ISO controlled doc | draft→approved | QA/Manager | doc_no, revision, effective_date, approver | — | version lock |

\* = บังคับแบบ conditional

**ข้อกำหนดบังคับ:** Pre-Gate ต้องอยู่ที่ **server method** (ไม่ใช่แค่ `attrs` ใน view) เพื่อกันการ bypass ผ่าน import/API/RPC

---

## 7. Risk Classification (Deliverable 6)

| ระดับ | นิยาม | ตัวอย่าง OD19 | การจัดการ |
|---|---|---|---|
| **P1 – Critical** | กระทบเงินจริง/ภาษี/กฎหมาย; ถ้าพลาด = สูญเสีย/ผิดกฎ | Advance, Cheque, Expense payment, Billing (ภาษี), e-Tax, ภ.พ.30 | บังคับ gate server + test บังคับ + audit trail |
| **P2 – High** | กระทบการควบคุม/ISO/report; แก้ย้อนยาก | ISO doc control, DAR, Requisition, Inventory count, Warranty claim | readiness indicator + server gate |
| **P3 – Medium** | กระทบ UX/ความถูกต้องทั่วไป | Product return, Asset loan, Meeting room | warning + inline validation |
| **P4 – Low** | กระทบความสวยงาม/เอกสาร | Report-only modules | ตรวจว่าเป็น read-only, ถ้าใช่จัด F |

---

## 8. User Feedback Standard (Deliverable 7)

### 8.1 ระดับ Feedback (L1–L5)

| Level | ชื่อ | ลักษณะ | ตัวอย่างการแสดง |
|---|---|---|---|
| **L1** | Required Indicator | `*` สีตามสีแบรนด์ ถัดจาก label | `Cost Center *` |
| **L2** | Inline Guidance | ข้อความช่วยใต้ช่อง (help) | "เลือก Cost Center ของโครงการนี้" |
| **L3** | Warning | เหลือง · ดำเนินการต่อได้ | "เอกสารนี้ยังไม่มีไฟล์แนบ — ดำเนินการต่อได้" |
| **L4** | Validation Error | แดง · ต้องแก้ก่อนบันทึก | "จำนวนต้องมากกว่า 0" |
| **L5** | Workflow Blocking | แดง + Error Summary + ลิงก์ไป field | "ส่งอนุมัติไม่ได้เนื่องจากขาด Cost Center" |

### 8.2 กฎข้อความ (Actionable Message Rule)

ทุก L4/L5 ต้องตอบ 3 ข้อ: **What is wrong? · Where? · What should I do?**

**เทมเพลต:**
```
[What] ไม่สามารถ {action} ได้ เนื่องจาก {problem}
[Where] ส่วน {Section/Tab} · ช่อง {Field Label}
[To Do] {วิธีแก้เป็นขั้นตอน} แล้วลองอีกครั้ง
```
**EN (msgid):** `Cannot {action} because {problem}. Go to {Section} › {Field}, then {fix} and try again.`
**TH (ใน th.po):** คำแปลตาม Dictionary (Language Standard §4)

**ห้ามใช้:** `"ข้อมูลไม่ครบ"`, `"Invalid Data"`, `"Validation Error"`, `"Please select a journal."`

**ตัวอย่างที่ถูก:**
> ไม่สามารถส่งใบเบิกเพื่ออนุมัติได้ เนื่องจากยังไม่ได้ระบุ Cost Center
> → ส่วน Accounting Information · ช่อง Cost Center
> → กรุณาเลือก Cost Center ของโครงการ แล้วกด Submit อีกครั้ง
> `Cannot submit the claim because Cost Center is missing. Go to Accounting Information › Cost Center, select the project cost center, then try again.`

### 8.3 Form Completeness / Readiness Indicator (Deliverable 7 ต่อ)

สำหรับ form ที่มีหลายรายการ (Expense/Billing/Document lines) ต้องมี **สถานะความพร้อม** ทั้งระดับ Form และ Line:

```
Expense Claim  [● Ready]         ← Form-level badge (มุม header)
  ├── Line 01  ✓ Ready
  ├── Line 02  ⚠ Missing: Cost Center
  ├── Line 03  ✕ Error: จำนวน < 0
  └── Line 04  ✓ Ready
```

| สถานะ | ความหมาย | สี |
|---|---|---|
| ● Ready | ครบ · พร้อมดำเนินการ | เขียว |
| ⚠ Warning | มีข้อมูลควรตรวจ (ไม่ block) | เหลือง |
| ✕ Error | ข้อมูลผิด/จำเป็นหาย (block) | แดง |
| ◌ Waiting for Review | รอผู้อื่นดำเนินการ | ฟ้า/เทา |
| ⧗ Missing Info | ยังไม่กรอกข้อมูลบังคับ | ส้ม |

ผู้ใช้ต้อง **เห็นจากหน้าหลัก** ว่ารายการใดมีปัญหา โดยไม่ต้องเปิดทีละรายการ

---

## 9. UX/UI Standard Proposal (Deliverable 7 — รายละเอียด)

| องค์ประกอบ | มาตรฐาน |
|---|---|
| **Typography** | Sarabun / "Noto Sans Thai" (ไทย) · อังกฤษ fallback · Tahoma สำรอง |
| **Font size** | Label 13px/500 · Field 14px/400 · Help 12px/400 italic · Error 12.5px/500 |
| **Weight** | Label 500 · Section header 600 · Error 500 · Ready badge 600 |
| **Spacing** | Field gap 8px · Section 16px · Tab padding 12px |
| **Colors** | Maroon `#9E2424` (brand/Required `*`) · Warning `#B7791F` (เหลือง) · Error `#C0392B` · Ready `#2F855A` · Info `#2B6CB0` · Missing `#C05621` |
| **Required Indicator** | `*` Maroon หลัง label + `aria-required` |
| **Icon** | ✓ ready · ⚠ warning · ✕ error · ◌ waiting · ⧗ missing |
| **Background** | Standard · ห้ามเทาเข้มในช่องว่าง (ตาม user preference) |
| **Chatter** | พับได้ · `#71639e` · ไอคอนขาว · สูงเท่า Navbar |
| **Form Density** | Compact 24–28px row (Accounting/List) · Comfortable 32–36px (Employee form) |
| **i18n** | ทุกข้อความ = EN msgid + `th.po` (ห้าม hardcode · ห้าม bilingual inline · ตาม Language Standard) |

**ข้อบังคับ:** Required `*`, Warning, Error ต้องมีสถานะ **ทั้ง 3 (Hover/Focus/Active)** ที่เป็นพื้นหลังโปร่งใส (ตาม user preference) และต้องมี **text alternative** สำหรับ screen reader

---

## 10. Front-end Mockups (Deliverables 8–10)

> ไฟล์ HTML (เปิดดูในเบราว์เซอร์ได้) — เสนอ 3 Design Directions ให้เลือก

| Option | ไฟล์ | แนวทาง | เหมาะกับ |
|---|---|---|---|
| **A — Minimal / Clean** | [`deliverables/od19_validation_mockup_A_minimal_20261202.html`](../deliverables/od19_validation_mockup_A_minimal_20261202.html) | Required `*` + Inline validation เท่าที่จำเป็น · เรียบ | ผู้ใช้ทั่วไป / Employee |
| **B — Guided Business Form** | [`deliverables/od19_validation_mockup_B_guided_20261202.html`](../deliverables/od19_validation_mockup_B_guided_20261202.html) | Section Status + Help + Warning + Missing Info | งานที่ต้อง guidance (Billing/Claim) |
| **C — Professional Control Workspace** | [`deliverables/od19_validation_mockup_C_control_20261202.html`](../deliverables/od19_validation_mockup_C_control_20261202.html) | Readiness + Error Summary + Line Status + Workflow Control | Accounting / Approver / Admin |

แต่ละ mockup แสดงครบ: Required · Conditional Required · Missing · Warning · Blocking Error · Ready · Help Text · Error Summary · Line-level Status · Form-level Status · ปุ่มที่ถูก Block · ปุ่มที่พร้อมดำเนินการ

---

## 11. Recommended Design (Deliverable 11)

**ข้อเสนอ: ใช้แบบผสม "B เป็นฐาน + C เฉพาะงานควบคุม" (Hybrid) และ A สำหรับ Portal/Employee**

| บริบท | แนวทางที่แนะนำ | เหตุผล |
|---|---|---|
| Employee Form (Expense/Advance/Portal) | **Option A** (Minimal) | ลด cognitive load พนักงานมือถือ · Required + inline พอ |
| Guided Business Form (Billing Request, Contract, Claim) | **Option B** | งานมีหลายขั้น/หลาย section ต้อง guided + readiness |
| Accounting / Approver / Admin (Post/Pay/Approve) | **Option C** | ต้อง Error Summary + Line Status + gate ชัดเจน |
| รายงาน / read-only | ไม่ต้องมี indicator (จัด F) | ลด visual noise |

**เหตุผลหลัก:**
1. สอดคล้องแนวคิด Right-Person/Right-Stage — Employee ไม่ถูก inundate ด้วย control UI
2. ลด Visual Noise (ข้อกำหนดผู้ใช้) — ใช้ C เฉพาะที่ควบคุมเงิน/ภาษี
3. รองรับ TH/EN เต็มรูปแบบผ่าน msgid + th.po
4. ใช้ `od19_field_hints` เดิมต่อยอดเป็น L2 (แปลงให้ translate ได้ก่อน)

---

## 12. Implementation Plan (Deliverable 12)

> หลักการ: **ไม่แก้ทั้งระบบพร้อมกัน** · ทำเป็น Wave · ทุก Wave ผ่าน AGENTS.md S1→S2 + test

| Phase | งาน | Output | Gate |
|---|---|---|---|
| **P1** | อนุมัติมาตรฐานเอกสารนี้ + เลือก Design (A/B/C/Hybrid) | เอกสารอนุมัติ | **ผู้ใช้อนุมัติ** |
| **P2** | สร้าง Validation Helper Library กลาง (`od19_validation` mixin) | mixin กลาง + message templates | unit test |
| **P3** | แก้ **Tier-1 (เงิน/ภาษี)**: advance, cheque, expense, hr_advance, billing_request, etax | server gate + actionable msg | test + demo |
| **P4** | แก้ **Tier-2 (ISO/Purchase/Inventory)** | gate + readiness | test + demo |
| **P5** | **Tier-3 (Sales/Service/Ops)** + Readiness indicator UI | readiness + line status | test + demo |
| **P6** | ข้อความ: แปลงเป็น EN msgid + เติม th.po (ผูก Language Standard) | i18n ครบ | toggle TH/EN pass |
| **P7** | CI Guard + Regression + Manual | CI check + manual อัปเดต | full run |

**Validation Helper (P2) — แนวคิด:**
- `od19.validation.mixin`: `_od19_require(fields, action, section_map)` → เก็บ error หลายรายการ → raise `UserError` แบบ Error Summary
- `section_map`: map field → Tab/Section เพื่อตอบ "Where"
- message template ใช้ msgid (EN) + placeholder (action/problem/section/field)
- non-blocking: `self._od19_warn(...)` → ส่ง notification (ไม่ raise)

**ลำดับงานย่อย (Tier-1 ตัวอย่าง):**
1. `od19_hr_expense_claim`, `od19_hr_advance` (Employee) → Option A
2. `od19_billing_request`, `od19_accounting_cheque` → Option B/C
3. `od19_accounting_advance`, `od19_etax_invoice` → Option C

---

## 13. Test Cases / Acceptance Criteria (Deliverable 13)

ทุก workflow สำคัญต้องมี test ครอบคลุม (TDD) — ตาม OD19 test standard (`@tagged('post_install','-at_install')`)

| # | Test Case | คาดหวัง | ระดับ |
|---|---|---|---|
| T1 | ข้อมูลครบ → ดำเนิน workflow ได้ | state เปลี่ยนสำเร็จ | Unit |
| T2 | Required (A) หาย | Block + ข้อความระบุ field | Unit |
| T3 | Conditional (B) หาย (เช่น petty_cash ไม่มี cash_fund) | Block เฉพาะเงื่อนไข | Unit |
| T4 | Workflow Required (C) หายที่ draft | draft ผ่าน แต่ Submit block | Unit |
| T5 | ข้อมูลผิด format (amount<0, qty=0) | Block + line highlight | Unit |
| T6 | ผู้ใช้ผิด Role กดอนุมัติ | PermissionError / block | Unit |
| T7 | State ไม่ถูกต้อง (กด Post ซ้ำ) | Block + บอก state ปัจจุบัน | Unit |
| T8 | Record สร้างจาก workflow อื่น (billing จาก SO/PO) | gate ทำงานเหมือนกัน | Unit |
| T9 | แก้ข้อมูลหลัง Approval | ต้อง Re-approve (ตามนโยบาย) | Unit |
| T10 | Multiple Missing Fields | Error Summary ครบทุก field | Unit |
| T11 | Permission Error | ข้อความชัด ไม่รั่วข้อมูล | Unit |
| T12 | **Bypass Attempt** (RPC/import ข้าม front-end) | **server gate block** | Unit (สำคัญ) |
| T13 | Regression workflow เดิม | ผ่านเหมือนก่อนแก้ | Integration |
| T14 | ข้อความ validation ปรากฏทั้ง TH และ EN (po ครบ) | 100% ทั้งสองภาษา | Integration |

**Acceptance Criteria (DoD):**
- [ ] ไม่มีปุ่ม state-change ที่ gate เฉพาะ front-end
- [ ] ทุก L4/L5 ตอบครบ What/Where/ToDo
- [ ] 0 ข้อความ validation แบบ generic
- [ ] 0 hardcode ไทยในข้อความ validation (ใช้ msgid + th.po)
- [ ] Form ที่มีหลายบรรทัดมี Readiness indicator
- [ ] test T12 (bypass) ผ่านทุก Tier-1 workflow
- [ ] ผ่าน AGENTS.md S1→S2

---

## 14. Manuals / เอกสารที่ต้อง Update (Deliverable 14)

| เอกสาร | ต้องอัปเดตอะไร |
|---|---|
| `ODOO19_USER_MANUAL_TH.md` | เพิ่มหัวข้อ "ความหมายของ Required/Warning/Error" + Readiness |
| `od19_full_user_guide_20261119.html` | อัปเดตภาพหน้าจอ form ใหม่ + คำอธิบาย gate |
| `od19_hr_expense_portal_user_guide_20261107.md` | อัปเดตขั้นตอน Submit (Required/what-to-do) |
| `od19_hr_expense_advance_user_guide_20261119.html` | อัปเดต Advance workflow + gate |
| `od19_language_standard_20261202.md` | ผูก Validation message เข้า §7 (Notification/Dialog) |
| In-app manual (`od19_user_guide_manual`) | เพิ่ม Help Text (L2) สำหรับ field สำคัญ |
| Tours (`od19_user_guide_tours`) | อัปเดต tour ให้ชี้ Required/gate ใหม่ |
| `od19_validation_matrix_20261202.csv` | อัปเดตสถานะ QUEUE → verified ทุก Wave |

---

## 15. ข้อจำกัด & สิ่งที่ต้องการอนุมัติ

**ข้อจำกัดของ Phase 1 นี้:**
- Deep audit ครอบคลุมโมดูลเงิน/ภาษี; ISO/Purchase/Inventory/Sales อยู่ในคิว Wave 2–3 (มีมาตรฐานพร้อมใช้แล้ว)
- ฟิลด์ใน matrix ที่ระบุ `(QUEUE)` ยังต้องยืนยัน field name จริงกับโค้ดก่อนแก้

**ขออนุมัติ 3 เรื่องก่อนเริ่ม P2:**
1. **หลักการ A–F + Feedback L1–L5** ในเอกสารนี้
2. **Design Direction** — A / B / C / Hybrid (ข้อเสนอ: Hybrid §11)
3. **ลำดับ Wave** — เริ่ม Tier-1 (เงิน/ภาษี) ก่อน

---

## ภาคผนวก A — Full Module Inventory (132 โมดูล)

> ที่มา: [`data/_val_audit_summary.md`](../data/_val_audit_summary.md) (สแกน 2026-12-02)
> คอลัมน์: states = จำนวน state field · constr = `@api.constrains` · raises = `raise UserError/ValidationError` · req = `required=True` · btn = action buttons

| module | states | constr | raises | req | btn | tests | i18n |
|---|---|---|---|---|---|---|---|
| od19_etax_invoice | 5 | 1 | 31 | 19 | 15 | Y | - |
| od19_hr_expense_enhanced | 4 | 6 | 24 | 14 | 14 | Y | - |
| od19_after_sales_reporting | 4 | 0 | 0 | 0 | 0 | Y | - |
| od19_iso_print_control | 3 | 0 | 13 | 16 | 15 | Y | - |
| od19_sales_contract_core | 3 | 7 | 24 | 18 | 9 | Y | - |
| od19_thai_tax_reports | 3 | 0 | 7 | 26 | 7 | Y | - |
| od19_document_sign | 3 | 0 | 6 | 5 | 4 | Y | Y |
| od19_accounting_operational_closure | 3 | 0 | 2 | 0 | 1 | Y | - |
| od19_accounting_cheque | 2 | 3 | 14 | 11 | 14 | Y | - |
| od19_iso_internal_audit | 2 | 2 | 2 | 14 | 11 | Y | - |
| od19_hr_expense_claim | 2 | 3 | 34 | 9 | 8 | Y | Y |
| od19_accounting_doubtful_debt | 2 | 2 | 20 | 31 | 7 | Y | - |
| od19_accounting_petty_cash | 2 | 3 | 5 | 10 | 6 | Y | - |
| od19_asset_loan | 2 | 4 | 10 | 8 | 6 | Y | - |
| od19_internal_issue | 2 | 1 | 6 | 9 | 5 | Y | - |
| od19_meeting_room_booking | 2 | 7 | 4 | 10 | 5 | Y | Y |
| od19_hr_attendance_zkteco | 2 | 0 | 0 | 7 | 3 | Y | - |
| od19_purchase_procurement_core | 2 | 1 | 11 | 4 | 3 | Y | Y |
| od19_inventory_reporting | 2 | 0 | 0 | 0 | 0 | Y | - |
| od19_iso_dar | 0 | 1 | 20 | 7 | 14 | Y | - |
| od19_iso_document_control | 0 | 2 | 18 | 10 | 11 | Y | - |
| od19_billing_request | 1 | 2 | 19 | 8 | 6 | Y | Y |
| od19_hr_advance | 1 | 2 | 21 | 8 | 6 | Y | - |
| od19_accounting_advance | 1 | 2 | 8 | 8 | 4 | Y | - |
| od19_document_pull | 1 | 0 | 12 | 10 | 4 | Y | Y |
| od19_inventory_audit_count | 1 | 2 | 9 | 7 | 6 | Y | - |
| od19_sales_retention | 1 | 2 | 11 | 6 | 5 | Y | - |
| od19_product_return | 1 | 1 | 8 | 7 | 5 | Y | - |
| od19_quality_control | 1 | 1 | 9 | 8 | 6 | Y | - |
| od19_service_warranty | 1 | 0 | 6 | 7 | 6 | Y | - |
| od19_accounting_payment_voucher_reports | 1 | 0 | 6 | 0 | 5 | Y | - |
| od19_asset_disposal | 1 | 1 | 8 | 0 | 5 | Y | - |
| od19_iso_training | 1 | 1 | 1 | 10 | 5 | Y | - |
| od19_transportation | 1 | 0 | 6 | 6 | 5 | Y | - |
| od19_reporting_jasper | 1 | 3 | 20 | 181 | 4 | Y | - |
| od19_service_card | 1 | 0 | 4 | 6 | 4 | Y | - |
| od19_stock_valuation_adjustment | 1 | 0 | 7 | 9 | 4 | Y | - |
| od19_accounting_bring_forward | 1 | 0 | 15 | 3 | 3 | Y | - |
| od19_ta_asset | 1 | 0 | 0 | 5 | 3 | - | - |
| od19_ai_assistant | 1 | 0 | 4 | 4 | 1 | Y | - |
| od19_document_hub | 1 | 0 | 0 | 7 | 1 | Y | Y |
| od19_sales_oca_bridge_workflow | 1 | 0 | 1 | 0 | 1 | Y | Y |
| od19_service_contract | 0 | 0 | 1 | 0 | 2 | Y | Y |
| od19_customer_risk_gate (od19_sales_customer_risk_gate) | 1 | 0 | 5 | 3 | 7 | Y | Y |
| od19_claim_document | 1 | 0 | 2 | 11 | 6 | Y | - |
| od19_inventory_execution_control | 1 | 2 | 3 | 1 | 0 | Y | - |
| od19_sales_billing_evidence | 1 | 1 | 2 | 4 | 0 | Y | - |
| od19_website | 1 | 2 | 2 | 6 | 7 | Y | Y |
| od19_notification_multi_channel | 1 | 0 | 2 | 9 | 1 | Y | - |
| od19_offline_draft | 1 | 0 | 1 | 4 | 0 | Y | - |
| od19_iso_risk / _calibration / _nonconformity | 1 | 0–2 | 0–2 | 8–10 | 9–10 | Y | - |
| od19_iso_management_review / _annual_plan | 1 | 0–2 | 0–2 | 10–11 | 7–8 | Y | - |
| od19_dashboard | 0 | 8 | 34 | 29 | 0 | Y | Y |
| od19_sc_core | 0 | 0 | 7 | 24 | 7 | Y | - |
| od19_accounting_features | 0 | 0 | 8 | 13 | 6 | Y | Y |
| od19_project_timesheet_billing | 0 | 0 | 8 | 0 | 5 | Y | - |
| od19_stock_jasper | 0 | 0 | 19 | 84 | 0 | Y | - |
| od19_purchase_jasper / od19_sale_jasper / od19_sales_services_jasper | 0 | 0 | 4–5 | 25–32 | 0–1 | Y | - |
| od19_approval_center | 0 | 0 | 0 | 8 | 0 | Y | - |
| ... (โมดูลที่เหลือ ~70 รายการดูฉบับเต็ม) | | | | | | | |

> ฉบับเต็มทุกโมดูลอยู่ใน [`data/_val_audit_summary.md`](../data/_val_audit_summary.md)

---

*เอกสารนี้เป็นแบบร่างเพื่อ Review — ยังไม่มีการแก้ไขโค้ดใด ๆ ตามข้อกำหนด (ห้ามแก้จนกว่าจะอนุมัติ)*
