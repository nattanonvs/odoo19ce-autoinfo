# OD19 Language Standard & Terminology Governance (TH/EN)

> **Status:** DRAFT — รอ Review / อนุมัติจากผู้ใช้ก่อนเริ่มแก้ไขจริง
> **Version:** r0 · 2026-12-02
> **Scope:** Odoo 19 CE (AutoInfo) · `custom_addons/od19_*` + OCA overlays
> **Owner:** Odoo Consultant (review), AI Agent (propose/execute หลังอนุมัติ)
> **หลักการใหญ่:** *"แต่ละภาษาต้องสมบูรณ์ในตัวเอง" (Each language must be complete in itself)*
> **Bilingual UI = Exception, not the default.**

---

## 0. บทสรุปผู้บริหาร (Executive Summary)

การตรวจสอบโค้ดปัจจุบัน (2026-12-02) พบ 4 ปัญหาเชิงระบบหลัก:

| # | ปัญหา | หลักฐานเชิงประจักษ์ | ผลกระทบ |
|---|---|---|---|
| A | **Bilingual Label ปนในทุก Label** | `string="X / Y"` **134 จุด ใน 54 ไฟล์** | ทั้งผู้ใช้ TH และ EN เห็นสองภาษาซ้อนกันทุกจุด |
| B | **Hardcode ภาษาไทยใน `name=`/`string=`** | ISO menus, AI assistant, ปุ่ม `ยืนยันส่งบัญชี` | ผู้ใช้ EN เห็นภาษาไทย (ไม่มี msgid ให้แปล) |
| C | **Translation Coverage ต่ำ** | **มี `i18n/th.po` เพียง 24 จาก ~132 โมดูล (~18%)** | ผู้ใช้ TH เห็นอังกฤษในโมดูลที่เหลือ |
| D | **Dynamic Text แปลไม่ได้** | `od19_field_hints` hardcode ไทยใน Python ส่งดิบไป JS | Placeholder/Help เป็นไทยตลอด แม้เลือก EN |

**ข้อสรุป:** ระบบ *ไม่ใช่* ปัญหา "มี/ไม่มีคำแปล" แต่เป็นปัญหา **"ไม่แยกภาษาตาม User Language อย่างสม่ำเสมอ"**
แนวทางแก้คือ **เปลี่ยนจาก Bilingual-Inline → English-as-Source + th.po**, ยกเว้น Bilingual เฉพาะจุดที่เข้าเงื่อนไข (§5)

---

## 1. Current Language Problems (รายละเอียดปัญหา)

### P1 — Bilingual Label แบบ "X / Y" (ปัญหาหลัก)

พบ 134 จุด ใน 54 ไฟล์ ตัวอย่างจริง:

| ไฟล์ | Label ที่พบ |
|---|---|
| `od19_accounting_features/views/account_payment_views.xml` | `ผู้จ่ายเงิน / Payer`, `ผู้รับเงิน / Payee` |
| `od19_accounting_features/wizards/account_clearing_views.xml` | `VAT Clearing (ภ.พ.30)`, `WHT Clearing (ภาษีหัก ณ ที่จ่าย)` |
| `od19_accounting_payment_voucher_reports/views/account_payment_views.xml` | `ค่าธรรมเนียม / Fees`, `หัก ณ ที่จ่าย / Withholding Tax`, `ภาษีมูลค่าเพิ่ม / VAT` |
| `od19_billing_request/views/billing_request_views.xml` | `Submit / ส่งให้บัญชี`, `Create Invoice/Bill / ออกบิล`, `Lines / รายการ` |
| `od19_document_pull/views/account_move_views.xml` | `Source Document / เอกสารต้นทาง`, `Pull Lines from Source / ดึงรายการจากเอกสารต้นทาง` |
| `od19_accounting_features/.../billing_note_document` | `ลูกค้า / Customer:`, `เลขประจำตัวผู้เสียภาษี / Tax ID:`, `สาขา / Branch:` |

**ข้อบกพร่อง:** Label เหล่านี้ถูก hardcode เป็นข้อความเดียว → **ผู้ใช้ทุกภาษาเห็นเหมือนกัน** → Language Selection ไร้ผล 100% ในจุดเหล่านั้น

### P2 — Hardcode ภาษาไทยใน `name=` / `string=` (ไม่มี msgid)

- `od19_iso_risk/views/menu.xml` → `name="ความเสี่ยงและโอกาส"`
- `od19_iso_internal_audit/views/menu.xml` → `name="การตรวจสอบภายใน"`
- `od19_iso_nonconformity/views/menu.xml` → `name="ไม่สอดคล้อง / CAPA"`
- `od19_ai_assistant/views/od19_ai_chat_views.xml` → `name="ผู้ช่วย AI"`, `name="ประวัติการสนทนา"`
- `od19_hr_expense_claim/.../od19_expense_claim_views.xml` → ปุ่ม `string="ยืนยันส่งบัญชี"` (ปนกับปุ่ม `Submit` ที่เป็นอังกฤษในฟอร์มเดียวกัน)

**ข้อบกพร่อง:** ข้อความไทยกลายเป็น *msgid* → ไม่มีภาษาอังกฤษให้ fallback → English UI พัง
และโมดูล `od19_iso_*` **จำนวนมากไม่มี `i18n/` เลย**

### P3 — Translation Coverage ต่ำ

- โมดูล custom ทั้งหมด: **~132** (นับจาก `custom_addons/od19_*/__manifest__.py`)
- มี `i18n/th.po`: **24 โมดูล (~18%)**
- ที่เหลือ: msgid อังกฤษล้วน ไม่มีคำแปล → **ผู้ใช้ TH เห็นอังกฤษ**

### P4 — Dynamic / Computed UI Text แปลไม่ได้

`od19_field_hints/models/od19_field_hints.py` hardcode ไทยในค่าคงที่:
```python
PREFIXES = {"example": "ตัวอย่าง:", "hint": "แนะนำ:", "warning": "สำคัญ:"}
AUTO_HINTS = {"char": ("example", "ระบุข้อความ"), ...}
DEFAULT_HINT = ("hint", "ระบุข้อมูล")
```
ส่งดิบผ่าน `session.od19_field_hints` ไป JS → **ไม่มี `_()` → ไม่มีทางแปล** แม้เลือก EN

### P5 — คำศัพท์ไม่สม่ำเสมอ (Same concept, different words)

| Concept | คำที่ใช้ต่างกันในระบบ | ที่พบ |
|---|---|---|
| Expense | `ค่าใช้จ่าย` / `รายจ่าย` | `od19_hr_expense_*` vs ส่วนอื่น |
| Employee Expense | `รายจ่ายพนักงาน` vs `ค่าใช้จ่ายพนักงาน` | th.po บางไฟล์ใช้ "(Legacy)" |
| Requester | `ผู้เบิก` / `ผู้ขอเบิก` / `พนักงาน` | หลายโมดูล |
| Source | `ต้นทาง` / `เอกสารต้นทาง` / `Source` | `od19_document_pull`, `od19_billing_request` |
| Prepare | `เตรียมจ่าย` / `เตรียมรับ` / `Prepare` | `od19_accounting_payment_voucher_reports` |

### P6 — ไม่มีลำดับ (Order) ที่แน่นอนเวลา Bilingual

- บางที่ **ไทยก่อน**: `ผู้จ่ายเงิน / Payer`
- บางที่ **อังกฤษก่อน**: `Submit / ส่งให้บัญชี`, `Lines / รายการ`

→ แม้ยอมให้ Bilingual ก็ยัง "อ่านไม่เป็นระบบ"

---

## 2. Language Design Principles (หลักการออกแบบ)

| # | หลักการ | คำอธิบาย |
|---|---|---|
| **L1** | **Single-Language Default** | แต่ละหน้าจอแสดงภาษาเดียวตาม User Language เต็มรูปแบบ |
| **L2** | **English = Source of Truth** | msgid ทุกตัวเขียนเป็น **อังกฤษ** (ตามมาตรฐาน Odoo/i18n) |
| **L3** | **Thai = Translation Layer** | คำแปลไทยอยู่ใน `i18n/th.po` เท่านั้น ห้าม hardcode |
| **L4** | **Bilingual = Exception** | ใช้สองภาษาเฉพาะจุดที่เข้าเงื่อนไข §5 เท่านั้น |
| **L5** | **No Inline Mixing** | ห้าม `"ไทย / English"` ใน `string=`/`name=` โดยค่าเริ่มต้น |
| **L6** | **One Concept, One Term** | 1 แนวคิด = 1 คำ ต่อ 1 ภาษา (ตาม Dictionary §4) |
| **L7** | **Language-neutral = Allowed** | คำที่เป็นชื่อเฉพาะ/รหัส (เช่น `ภ.พ.30`, `ASL`, ชื่อบริษัท) คงเดิมได้ แต่ต้องมี msgid |
| **L8** | **Report Follows Document Language** | เอกสารพิมพ์ใช้ภาษาตาม `partner.lang`/company lang ไม่ใช่ hardcode |

---

## 3. Translation Rules (กฎการแปล)

| # | กฎ | ตัวอย่าง ถูก / ผิด |
|---|---|---|
| **T1** | เขียน msgid เป็นอังกฤษ แล้วแปลไทยใน `th.po` | ✅ `string="Payer"` + po→`ผู้จ่ายเงิน` · ❌ `string="ผู้จ่ายเงิน / Payer"` |
| **T2** | ห้าม hardcode ไทยใน `string=`/`name=`/`_description`/`help=` | ✅ `name="Risk & Opportunity"` · ❌ `name="ความเสี่ยงและโอกาส"` |
| **T3** | Selection value: label อังกฤษเป็น msgid | ✅ `('draft', 'Draft')` + po→`ฉบับร่าง` · ❌ `('draft', 'ฉบับร่าง')` |
| **T4** | ครอบทุกข้อความที่แสดงผลด้วย `_()` (Python) / `_lt()` (報告) | กันข้อความหลุดการแปล |
| **T5** | ข้อความ Dynamic ส่ง **key/msgid** ไม่ส่งข้อความสำเร็จรูป | แก้ `od19_field_hints` (ดู §9) |
| **T6** | ห้ามวงเล็บสองภาษาใน label เดียว | ✅ `Input VAT` · ❌ `VAT (ภาษีซื้อ)` |
| **T7** | รหัสแบบฟอร์มราชการคงไว้ได้ (เป็นชื่อทางการ) | ✅ `ภ.พ.30`, `ภ.ง.ด.53` |
| **T8** | เอกสารพิมพ์: เนื้อหาภาษาตามบริบทเอกสาร | ใบกำกับภาษีไทย → ไทยเป็นหลัก |

---

## 4. Terminology Standard (พจนานุกรมกลาง — Starter Set)

> โครงสร้างคอลัมน์ตรงตามข้อกำหนด: Canonical EN · Standard TH · Context · Module · Translate per User Lang? · Bilingual? · Reason · Deprecated

### 4.1 Expense / HR

| Canonical EN | Standard TH | Context | Module | Translate? | Bilingual? | Reason | Deprecated |
|---|---|---|---|---|---|---|---|
| Expense Report | ใบเบิกค่าใช้จ่าย | เอกสารขอเบิก | `od19_hr_expense_claim` | Y | N | — | `ใบเบิก`, `Expense Claim`(ไทย) |
| Expense Line | รายการค่าใช้จ่าย | บรรทัดในใบเบิก | `od19_hr_expense_*` | Y | N | — | `รายการเบิก` |
| Expense | ค่าใช้จ่าย | คำรวม | ทุกโมดูล | Y | N | — | `รายจ่าย` (ให้เลิกใช้ในบริบท HR) |
| Advance | เงินทดรอง | เงินสำรองจ่าย | `od19_hr_advance` | Y | N | — | `เงินทดรองจ่าย` |
| Requester | ผู้เบิก | ผู้ยื่นคำขอ | `od19_hr_expense_*` | Y | N | — | `ผู้ขอเบิก` |
| Accounting Review | ตรวจสอบโดยฝ่ายบัญชี | ขั้นตอนอนุมัติ | `od19_hr_expense_claim` | Y | N | — | `ตรวจบัญชี` |
| Reimburse | คืนเงิน | จ่ายคืนพนักงาน | `od19_hr_expense_*` | Y | N | — | `ชดใช้` |

### 4.2 Accounting / Finance

| Canonical EN | Standard TH | Context | Module | Translate? | Bilingual? | Reason | Deprecated |
|---|---|---|---|---|---|---|---|
| Payer | ผู้จ่ายเงิน | ผู้จ่ายในเอกสาร | `od19_accounting_features` | Y | N | — | — |
| Payee | ผู้รับเงิน | ผู้รับในเอกสาร | `od19_accounting_features` | Y | N | — | — |
| Payment | การจ่ายเงิน | — | accounting | Y | N | — | — |
| Receipt | การรับเงิน | — | accounting | Y | N | — | — |
| Prepare Payment | เตรียมจ่าย | คิวงานจ่าย | `..._voucher_reports` | Y | N | — | `เตรียมการจ่าย` |
| Prepare Receipt | เตรียมรับ | คิวงานรับ | `..._voucher_reports` | Y | N | — | `เตรียมการรับ` |
| Withholding Tax (WHT) | ภาษีหัก ณ ที่จ่าย | — | accounting | Y | **Y**¹ | ราชการ/ฎหมาย | `หัก ณ ที่จ่าย` (ใน EN UI) |
| Value Added Tax (VAT) | ภาษีมูลค่าเพิ่ม | — | accounting | Y | **Y**¹ | ราชการ/ฎหมาย | — |
| Output VAT | ภาษีขาย | — | `od19_accounting_features` | Y | N | — | — |
| Input VAT | ภาษีซื้อ | — | `od19_accounting_features` | Y | N | — | — |
| VAT Return (P.P.30) | ภ.พ.30 | แบบแสดงภาษี | `od19_accounting_features` | **N** | **Y** | ชื่อแบบราชการ | — |
| WHT Certificate (P.N.D.53) | ภ.ง.ด.53 | หนังสือรับรองหัก ณ ที่จ่าย | accounting | **N** | **Y** | ชื่อแบบราชการ | — |
| Journal | สมุดรายวัน | — | accounting | Y | N | — | — |
| Petty Cash | เงินสดย่อย | — | `od19_accounting_petty_cash` | Y | N | — | — |
| Doubtful Debt | หนี้สงสัยจะสูญ | — | `od19_accounting_doubtful_debt` | Y | N | — | — |
| Bad Debt Write-off | ตัดหนี้สูญ | — | `od19_accounting_doubtful_debt` | Y | N | — | — |
| Bring Forward | ยกมา | ยอดยกมา | `od19_accounting_bring_forward` | Y | N | — | `ยกยอดมา` |
| Source Document | เอกสารต้นทาง | — | `od19_document_pull` | Y | N | — | `ต้นทาง` |
| Payment Voucher | ใบสำคัญจ่าย | — | `..._voucher_reports` | Y | N | — | — |

> ¹ Bilingual เฉพาะเมื่อ label ปรากฏในบริบทที่ตีความผิดมีผลทางภาษี — ดู §5/§6

### 4.3 System / Technical / ISO

| Canonical EN | Standard TH | Context | Module | Translate? | Bilingual? | Reason | Deprecated |
|---|---|---|---|---|---|---|---|
| Document Hub | ศูนย์เอกสาร | — | `od19_document_hub` | Y | N | — | — |
| Billing Request | ใบขอวางบิล | — | `od19_billing_request` | Y | N | — | `ใบสั่งออกบิล` |
| Nonconformity | ความไม่สอดคล้อง | ISO 9001 | `od19_iso_nonconformity` | Y | N | — | `ไม่สอดคล้อง` |
| Corrective Action (CAPA) | การแก้ไข/ป้องกัน | ISO | `od19_iso_nonconformity` | Y | **Y**² | คำเทคนิค ISO | — |
| Risk & Opportunity | ความเสี่ยงและโอกาส | ISO | `od19_iso_risk` | Y | N | — | `ความเสี่ยง/โอกาส` |
| Management Review | การทบทวนของฝ่ายบริหาร | ISO | `od19_iso_management_review` | Y | N | — | `การทบทวนระบบจัดการ` |
| Supplier Quality | คุณภาพผู้จำหน่าย | ISO | `od19_iso_supplier_quality` | Y | N | — | — |
| Approved Supplier List (ASL) | รายชื่อผู้จำหน่ายที่อนุมัติ | ISO | `od19_iso_supplier_quality` | Y | **Y**² | คำย่อเทคนิค | — |
| Calibration | การสอบเทียบ | ISO | `od19_iso_calibration` | Y | N | — | — |
| Field Hint | คำแนะนำช่องกรอก | UI | `od19_field_hints` | Y | N | — | — |

> ² Bilingual เฉพาะคำย่อเทคนิคที่ผู้ใช้คุ้นกับอังกฤษ — ดู §5

---

## 5. Bilingual Exception Rules (เมื่อใดอนุญาตให้สองภาษา)

ใช้สองภาษาได้ **เฉพาะ** เมื่อเข้าเงื่อนไขอย่างน้อย 1 ข้อ:

| Code | เงื่อนไข | ตัวอย่าง |
|---|---|---|
| **E1** | ชื่อแบบฟอร์ม/เอกสารราชการตามกฎหมาย | `ภ.พ.30`, `ภ.ง.ด.53`, `ภ.ง.ด.54` |
| **E2** | คำเทคนิคสากลที่แปลไทยแล้วคลาดเคลื่อน/เข้าใจยาก | `CAPA`, `ASL`, `FIFO`, `Reconciliation` |
| **E3** | ข้อมูลสำคัญทางบัญชี/การเงิน ที่ตีความผิดมีผล Workflow | WHT / VAT ในบริบทเอกสารจ่าย |
| **E4** | เอกสารควบคุม ISO (Controlled Document) ที่ต้องอ้างเลข/ชื่อมาตรฐาน | เอกสารคุณภาพ ISO |

**ข้อบังคับเมื่อใช้ Bilingual:**
1. ต้องระบุ **Reason (E1–E4)** ใน Dictionary เสมอ
2. รูปแบบมาตรฐาน: **`Thai (English)`** หรือ **`English (Thai)`** — เลือกตาม "ภาษาแม่ของผู้อ่าน" ของหน้านั้น แล้วใช้ให้สม่ำเสมอ
3. จำกัด **ไม่เกิน 1 รูปแบบ Bilingual ต่อ 1 label**
4. **ห้าม** ทำ bilingual ที่ Field ทั่วไป / Amount / Date / Status (ดู §6)

---

## 6. Accounting / Sensitive Field Rules

| กลุ่ม | กฎ | ตัวอย่าง |
|---|---|---|
| **จำนวนเงิน / Monetary** | ห้าม Bilingual เด็ดขาด | ✅ `Amount` · ❌ `จำนวนเงิน / Amount` |
| **วันที่ / Date** | ห้าม Bilingual | ✅ `Date` · ❌ `วันที่ / Date` |
| **Status / State** | ภาษาเดียว | ✅ `Draft` · ❌ `ฉบับร่าง / Draft` |
| **ภาษี / ภาษีหัก ณ ที่จ่าย** | Bilingual ได้ตาม E1/E3 | `Withholding Tax (ภาษีหัก ณ ที่จ่าย)` |
| **ชื่อบัญชี CoA** | ไทยเป็นหลัก, map ตาม v15 | ใช้ตาม Master Data ที่ map ไว้ |
| **เอกสารพิมพ์ (ใบกำกับภาษี/หนังสือรับรอง)** | ภาษาตามกฎหมายไทย → ไทยเป็นหลัก, ชื่อบริษัทอังกฤษได้ | ใบกำกับภาษี |
| **Audit / Ledger report** | ภาษาเดียวตาม document lang, ห้าม bilingual inline | AR/AP Card, Ledger |

---

## 7. UI Naming Convention

| องค์ประกอบ | Convention | ตัวอย่าง ถูก | ตัวอย่าง ผิด |
|---|---|---|---|
| **Menu / Submenu** | Title Case (EN) · ไทยธรรมชาติ | `Prepare Payments` / `เตรียมจ่าย` | `prepare payments` |
| **Form Title** | Noun Phrase เอกพจน์ | `Expense Claim` | `Expense Claims` (สำหรับ list) |
| **Field Label** | Noun Phrase, ห้ามมี `/` | `Payer` | `ผู้จ่ายเงิน / Payer` |
| **Button** | Verb-first, สั้น | `Submit`, `Send for Accounting` | `Accounting / Send` |
| **Tab / Page** | Noun Phrase | `Withholding Tax` | `หัก ณ ที่จ่าย / WHT` |
| **Status / State** | คำเดียว | `Approved` | `Approved / อนุมัติ` |
| **Selection Value** | EN msgid → po | `('draft','Draft')` | `('draft','ฉบับร่าง')` |
| **Tooltip / Help** | ประโยคเต็ม, EN msgid → po | `Select the journal to use` | hardcode ไทย |
| **Validation / Warning / Error** | ประโยคชัดเจน, มี `_()` | `Analytic account is required.` | `ต้องระบุ / Required` |
| **Notification / Dialog** | สุภาพ, ไม่ bilingual | `Sent for accounting review.` | `ส่งแล้ว / Sent` |
| **Report terminology** | ตาม Dictionary §4.2 | `Payment Voucher` | `Payment / ใบสำคัญ` |

**การผูก Validation message เข้ากับมาตรฐานกลาง** (ดู [`od19_validation_feedback_standard_20261202.md`](./od19_validation_feedback_standard_20261202.md) §8):

ข้อความ Validation / Warning / Error (L3–L5) ต้อง

1. เป็น **EN msgid** ผ่าน `_()` เสมอ แล้วแปลใน `i18n/th.po` (ห้าม hardcode · ห้าม bilingual inline)
2. ตอบครบ **What is wrong? · Where? · What should I do?** (Actionable Message Rule §8.2) และลงท้ายด้วย "แล้วลองอีกครั้ง"
3. ห้ามใช้ข้อความ generic: `"ข้อมูลไม่ครบ"` · `"Invalid Data"` · `"Validation Error"` · `"Please select a journal."`
4. ใช้ Helper กลาง `od19.validation.mixin` (`_od19_require()` / `_od19_warn()`) เพื่อให้ข้อความและ section map สม่ำเสมอทั้งระบบ

> เทมเพลต EN (msgid): `Cannot {action} because {problem}. Go to {Section} › {Field}, then {fix} and try again.`

---

## 8. Translation Dictionary Structure

### 8.1 รูปแบบไฟล์ (แนะนำ)

เก็บเป็น **ไฟล์กลางที่ version-control** ใน Git (อิงแนวทาง `od19_oca_th_translations/sources/`):

```
docs/
  od19_language_standard_20261202.md   ← เอกสารนี้ (Governance)
  od19_terminology.csv                 ← พจนานุกรมกลาง (machine-readable)
```

**คอลัมน์ `od19_terminology.csv`:**

| Column | ความหมาย | ตัวอย่าง |
|---|---|---|
| `term_id` | รหัสคำ (กันซ้ำ) | `EXP-001` |
| `canonical_en` | คำอังกฤษมาตรฐาน (msgid) | `Expense Report` |
| `standard_th` | คำแปลไทยมาตรฐาน | `ใบเบิกค่าใช้จ่าย` |
| `context` | บริบท/ความหมาย | `เอกสารขอเบิก` |
| `modules` | โมดูลที่ใช้ (`;`) | `od19_hr_expense_claim` |
| `translate` | แปลตาม User Language? `Y/N` | `Y` |
| `bilingual` | ต้องสองภาษา? `Y/N` | `N` |
| `bilingual_rule` | เหตุผล ถ้า `Y` (E1–E4) | `` |
| `deprecated` | คำเก่าที่เลิกใช้ (`;`) | `ใบเบิก` |

### 8.2 Governance ของ Dictionary

1. **Single source** — ทุกโมดูลอ้างพจนานุกรมเดียวกัน (ห้ามตั้งคำเอง)
2. **Change via PR** — เพิ่ม/แก้คำ ต้องอัปเดต CSV พร้อมโค้ด (ตาม wiring convention)
3. **Review gate** — งานบัญชี/กฎหมาย ต้องให้ผู้ใช้ (Consultant) ยืนยันคำก่อน apply
4. **Optional (Phase 6)** — CI check ตรวจว่าไม่มี pattern ` / ` ใน `string=`/`name=` เกินที่อนุญาต

---

## 9. รายการที่ควรแก้ไข (Prioritized Fix List)

| Prio | รายการ | ขอบเขต | หลักฐาน |
|---|---|---|---|
| **P0** | แปลง Bilingual `X / Y` → EN msgid + `th.po` | 54 ไฟล์ / 134 จุด | §1 P1/P6 |
| **P0** | แก้ Hardcode ไทย → EN msgid | `od19_iso_*` menus, `od19_ai_assistant`, ปุ่มใน `od19_hr_expense_claim` | §1 P2 |
| **P1** | เพิ่ม `i18n/th.po` ให้โมดูลที่ขาด | ~108 โมดูล (ปัจจุบันมี 24) | §1 P3 |
| **P1** | ทำ `od19_field_hints` ให้แปลได้ (ส่ง key + `_()`) | 1 โมดูล | §1 P4 |
| **P1** | รวมคำศัพท์ตาม Dictionary (Expense/Accounting ก่อน) | ตาม §4 | §1 P5 |
| **P2** | Report/Billing Note terminology | `od19_accounting_features` (billing_note_document) | §1 P1 |
| **P2** | เพิ่ม CI guard กัน ` / ` และ hardcode ไทย | repo-level | §8.2 |

---

## 10. Migration / Refactoring Plan (แบ่งเฟส — Review คำก่อนใช้จริง)

> **หลักการ:** ไม่แก้ทั้งระบบในครั้งเดียว · แต่ละ Phase ต้อง **Review คำศัพท์ → Test บน `odoo19_pdev` → ผ่าน AGENTS.md S1/S2** ก่อนไปเฟสถัดไป

### Phase 0 — Governance Approval (งานนี้)
- Deliverable: เอกสารนี้ + `od19_terminology.csv` (starter)
- **Gate:** ผู้ใช้อนุมัติหลักการ + พจนานุกรมชุดแรก → ค่อยเริ่มแก้โค้ด

### Phase 1 — Build Glossary (Pilot: Accounting + Expense)
- ขยาย `od19_terminology.csv` ให้ครบโดเมนบัญชี/ค่าใช้จ่าย
- **Review gate:** ผู้ใช้ยืนยันคำทุกคำ
- ไม่แตะโค้ด

### Phase 2 — De-bilingualize Core Accounting modules
- เป้าหมาย: `od19_accounting_*`, `od19_billing_request`, `od19_document_pull`, `..._voucher_reports`
- แปลง `string="X / Y"` → `string="X"` + เพิ่ม `th.po`
- Test: toggle TH/EN บน `pdev` → ยืนยันแต่ละภาษาสมบูรณ์ในตัวเอง

### Phase 3 — Fix Hardcoded Thai (Menus/Dialogs)
- `od19_iso_*` (menus), `od19_ai_assistant`, ปุ่ม hardcode
- เปลี่ยนเป็น EN msgid + `th.po`

### Phase 4 — Translation Coverage Expansion
- เพิ่ม `th.po` ให้โมดูลที่เหลือ (~108) ตามลำดับการใช้งานจริง
- ใช้ `--i18n-export`/`--i18n-import` ของ Odoo ช่วย generate แล้วเติมคำตาม Dictionary

### Phase 5 — Dynamic Text (od19_field_hints)
- Refactor ให้ส่ง key (`example.char`, `hint.many2one` ฯลฯ) → JS เรียก `_t()` / map ผ่าน po
- คง UX เดิม (Liquid Glass placeholder)

### Phase 6 — Reports, CI Guard & Lock-in
- Report/Billing Note terminology ให้ตรง Dictionary
- เพิ่ม CI check: ห้าม ` / ` ใน `string=`/`name=` (เว้น allowlist E1–E4)
- ล็อก Dictionary เป็นบรรทัดฐานถาวร

### Definition of Done (ทุก Phase)
- [ ] ไม่มี pattern `" / "` ใน `string=`/`name=` นอก allowlist
- [ ] ไม่มี hardcode ไทยใน `string=`/`name=`/`python display`
- [ ] ทุกข้อความแสดงผลมี `_()` / `_lt()` หรือ key
- [ ] Toggle TH ⇄ EN แล้วได้ 100% สมบูรณ์ทั้งสองภาษา
- [ ] Terminology ตรงตาม `od19_terminology.csv`
- [ ] ผ่าน AGENTS.md delivery pipeline (S1 → S2 → S3)

---

## ภาคผนวก ก. นิยามคำสำคัญ

| คำ | ความหมาย |
|---|---|
| **msgid** | ข้อความต้นทาง (ควรเป็นอังกฤษ) ในไฟล์ `.po` |
| **msgstr** | คำแปลในไฟล์ `.po` |
| **Bilingual Inline** | การฝังสองภาษาในข้อความเดียว เช่น `ไทย / English` |
| **Source Language** | ภาษาต้นทางของ msgid (กำหนด = อังกฤษ) |
| **Coverage** | สัดส่วนโมดูล/ข้อความที่มีคำแปลครบ |

## ภาคผนวก ข. Allowlist รหัสราชการ (E1)

`ภ.พ.01`, `ภ.พ.30`, `ภ.ง.ด.1`, `ภ.ง.ด.3`, `ภ.ง.ด.53`, `ภ.ง.ด.54`, `ภ.ส.40` — คงรูปเดิมได้ทั้ง TH/EN

---

*เอกสารนี้เป็นแบบร่างเพื่อ Review — ยังไม่มีการแก้ไขโค้ดหรือการแปลใด ๆ ตามข้อกำหนด*
