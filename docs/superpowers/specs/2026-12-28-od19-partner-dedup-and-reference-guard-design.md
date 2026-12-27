# เอกสารออกแบบ: ป้องกันข้อมูลซ้ำ + ตรวจความสอดคล้องยอดเงิน (Partner Dedup & Reference Guard)

- **วันที่:** 2026-12-28
- **โมดูลที่เสนอ:**
  - `od19_validation` (ขยายของเดิม — เพิ่ม helper)
  - `od19_partner_dedup` (ใหม่)
  - `od19_reference_guard` (ใหม่)
  - `od19_accounting_consistency` (ใหม่)
- **depends (เสนอ):**
  - `od19_partner_dedup` → `od19_validation`, `od19_partner_thai_fields`, `base`
  - `od19_reference_guard` → `od19_validation`, `base`
  - `od19_accounting_consistency` → `od19_validation`, `account`
- **สถานะ:** รอตรวจสอบ (Draft for review) — ผู้ใช้อนุมัติแนวทาง **B + C** และสั่งเดินหน้า spec + โค้ด
- **ผู้เกี่ยวข้อง:** พนักงานขาย · จัดซื้อ · บัญชี (AP/AR) · ผู้จัดการคู่ค้า (Partner Manager) · ผู้ตรวจสอบภายใน
- **เอกสารอ้างอิง:** [`od19_validation_feedback_standard_20261202.md`](../../od19_validation_feedback_standard_20261202.md) · [`od19_language_standard_20261202.md`](../../od19_language_standard_20261202.md) · `docs/agents/06-quality.md`

---

## 1. บทสรุป (Summary)

ผู้ใช้รายงาน 4 ปัญหา:

1. **สร้าง customer/vendor ซ้ำ** — ไม่มีการเตือนหรือบล็อกเมื่อกรอกคู่ค้าที่มีอยู่แล้ว
2. **ช่องกลุ่ม reference ต่าง ๆ ในทุกฟอร์ม** (เลขผู้เสียภาษี, รหัสสาขา, ทะเบียนบริษัท, ref ภายใน) — กรอกซ้ำได้ ไม่มีมาตรฐานกลาง
3. **ไม่แจ้งเตือนเมื่อกรอกข้อมูลซ้ำ** — ผู้ใช้ไม่รู้ตัวจนกว่าจะเกิดปัญหาปลายน้ำ
4. **ยอดเรียกเก็บ/ยอดชำระ ไม่สอดคล้องกับผลรวมของรายการสุทธิ** — เอกสารผ่านโดยยอดไม่ตรง

เอกสารนี้ออกแบบกลไกแก้ทั้ง 4 ข้อ โดยใช้ **มิดเดิลแวร์ validation กลาง** (`od19.validation.mixin`) ที่มีอยู่แล้ว และขยายเป็น 4 โมดูล โดยยึดหลัก **Prevent > Warn > Report** และ **ทุกข้อความ actionable** (What / Where / What-to-do) ตาม OD19 Validation & Feedback Standard

> **หลักการสูงสุด:** *ตรวจจับที่จุดที่ผู้ใช้กรอก (L1) เตือนก่อนบันทึก (L3) บล็อกที่ประตู workflow (L4/L5) และต้องมีร่องรอยเมื่อ override*

---

## 2. ปัญหาและความต้องการ (Problem)

### 2.1 สภาพปัจจุบัน (ปัญหา)

| # | ปัญหา | ผลกระทบ |
|---|---|---|
| P1 | คู่ค้าซ้ำ (TaxID เดียวกันสร้าง 2 ราย) | ยอดค้างชำระกระจาย 2 รหัส → ตามหนี้ไม่ได้ · ภาษี ภ.พ.30 ผิด |
| P2 | คู่ค้าซ้ำ (TaxID เดียวกันแต่คนละสาขา) ถูกมองเป็นรายเดียว | ที่ถูกคือ "สาขาต่าง = คนละสาขา ห้ามบล็อก" → ต้องการ key ที่แยกสาขา |
| P3 | reference field ทุกฟอร์มไม่มีมาตรฐาน (unique? format?) | กรอกซ้ำ/ผิดรูปแบบ โดยไม่ถูกจับ |
| P4 | ไม่เตือนตอนกรอก (มีแต่ error ตอน save รวม) | ผู้ใช้แก้ช้า เสียเวลา |
| P5 | ยอด `amount_total` ไม่ตรงกับ Σ(subtotal)+ภาษี | เอกสารการเงินไม่ถูกต้อง ตรวจสอบไม่ได้ |
| P6 | ยอดชำระไม่ตรงกับยอดคงเหลือสุทธิ (หลัง WHT) | ตัดชำระผิด ยอดค้างไม่หาย |
| P7 | override ไม่มีร่องรอย (ใคร/เมื่อไร/เพราะอะไร) | ตรวจสอบย้อนหลัง (audit) ไม่ได้ |

### 2.2 ความต้องการ (Requirements)

- **R1** ระบุตัวตนคู่ค้าไทยด้วย **`(เลขผู้เสียภาษี 13 หลัก) + (รหัสสาขา 5 หลัก)`** — key เดียวกัน = คู่ค้าซ้ำ, สาขาต่าง = คนละสาขา
- **R2 (Option B)** เมื่อกรอกข้อมูลระบุตัวตน → **เตือนแบบ non-blocking** (onchange) พร้อมลิงก์ไปยังคู่ค้าที่ต้องสงสัย; **บล็อก (constraint)** เมื่อ key ซ้ำเป๊ะ เว้นแต่ผู้ใช้ติ๊ก **"ยืนยันว่าไม่ใช่คู่ค้าซ้ำ"** พร้อมเหตุผล
- **R3 (Option C)** เพิ่มการค้นหาแบบ **fuzzy** (ชื่อ/อีเมล/เบอร์) + คะแนนความคล้าย · **Wizard รวมคู่ค้า** · **หน้าจอคู่ค้าต้องสงสัย (Duplicate Dashboard)**
- **R4** **Reference Registry** กลาง: นิยาม `{model, field, label, unique_scope, format}` ที่เดียว แล้วตรวจอัตโนมัติ
- **R5** ตรวจ **ยอดเอกสาร**: `amount_untaxed == Σ price_subtotal` และ `amount_total == amount_untaxed + amount_tax`
- **R6** ตรวจ **ยอดชำระ ↔ ยอดเรียกเก็บ**: `expected = amount_residual − WHT` เตือนเมื่อไม่ตรง พร้อมระบุเหตุผลที่เป็นไปได้ (ชำระบางส่วน/เกิน/ล่วงหน้า/หัก ณ ที่จ่าย)
- **R7** override ทุกครั้งต้องมี **ร่องรอย**: `by / date / reason` + log
- **R8** ไม่แตะ Odoo core · ข้อความสองภาษา ไทย/อังกฤษ ผ่าน `i18n/*.po` · มี unit test ครบ

---

## 3. ขอบเขต (Scope)

### 3.1 อยู่ในขอบเขต (Phase 1)

| โมดูล | ขอบเขต |
|---|---|
| `od19_validation` (ขยาย) | pure builder: `od19_build_duplicate_error`, `od19_build_mismatch_error` · mixin: `_od19_require_unique`, `_od19_check_arithmetic` |
| `od19_partner_dedup` | ฟิลด์ identity key, onchange warn, constraint block, override audit, suspect finder (fuzzy), merge wizard, duplicate dashboard |
| `od19_reference_guard` | model `od19.reference.rule` (registry) + mixin ตรวจ + seed rule สำหรับ `res.partner` |
| `od19_accounting_consistency` | ตรวจผลรวมบรรทัดบน `account.move` + เตือน `account.payment` ↔ invoice (+WHT) |

### 3.2 เฟส 2 (พิจารณาภายหลัง)

- Fuzzy match ระดับ production (PostgreSQL `pg_trgm` + GIN index) แทน Python similarity
- Dedup สำหรับสินค้า/โครงการ (product/project) ด้วย registry เดียวกัน
- Duplicate Dashboard แบบ aggregate model (1 แถว = 1 กลุ่มซ้ำ) + อนุมัติแบบกลุ่ม (bulk approve)
- e-Tax / ภ.พ.30 reference validation (ISO queue)

### 3.3 นอกขอบเขต (Out of scope)

- Auto-merge อัตโนมัติโดยไม่มีการยืนยันของมนุษย์ (ต้องมีคนยืนยันเสมอ)
- แก้/แทนที่ wizard รวมคู่ค้าของ Odoo core (`base.partner.merge.automatic.wizard`) — เราเรียกใช้ ไม่ดัดแปลง
- การย้าย/แปลงข้อมูลคู่ค้าที่มีอยู่ในฐานข้อมูล (data migration) — เป็นงานแยก

---

## 4. การออกแบบ (Design)

### 4.1 ระดับการตอบกลับ (Feedback Layers) — ย้ำจากมาตรฐาน

| Level | ความหมาย | กลไกใน Odoo | ใช้ที่ |
|---|---|---|---|
| **L1** UI Real-time | แสดงผลทันทีตอนกรอก | `@api.onchange` + `warning` | ตอนกรอก reference/คู่ค้า |
| **L2** Server Gate | ตรวจทุกเส้นทาง (RPC/import) | `@api.constrains` | ข้อมูลซ้ำเป๊ะ, ผลรวมยอด |
| **L3** Warn/Notify | เตือนไม่บล็อก | `_od19_warn()` | คู่ค้าต้องสงสัย, ยอดชำระต่างเล็กน้อย |
| **L4** Validation Error | บล็อกด้วยข้อความ actionable | `raise UserError/ValidationError` | ยอดไม่ตรง, ซ้ำเป๊ะ, รูปแบบผิด |
| **L5** Workflow Blocking | บล็อกที่ปุ่มเปลี่ยน state | `_od19_require()` | ยืนยันเอกสาร |

**Actionable Message Rule:** ทุก L4/L5 ตอบ 3 คำถาม — *ผิดอะไร (What) · ตรงไหน (Where) · ต้องทำอะไร (What-to-do)* · ห้ามใช้ข้อความ generic

### 4.2 ป้องกันคู่ค้าซ้ำ (Partner Dedup) — Option B + C

#### 4.2.1 Identity Key (R1)

```
tax_key = normalize(vat) + "|" + normalize(branch_code)
```

- `normalize(vat)`: เก็บเฉพาะตัวเลข (ตัด `-`, ช่องว่าง) → ต้องได้ 13 หลักจึงถือว่าใช้ได้
- `normalize(branch_code)`: ตัดช่องว่าง → 5 หลัก (`00000` = สำนักงานใหญ่)
- **คู่ค้าที่ `tax_key` เดียวกัน = คู่ค้าซ้ำ** (ต้องยืนยันหรือแก้)
- **`vat` เดียวกันแต่ `branch_code` ต่างกัน = คนละสาขา → ห้ามบล็อก** (แต่ยังเตือนเป็น "suspect" เพื่อความปลอดภัย)

#### 4.2.2 Option B — Warn + Confirm (L1 + L2)

| จังหวะ | กลไก | พฤติกรรม |
|---|---|---|
| กรอก/แก้ vat, branch_code, name, tax_name, email, phone | `@api.onchange` | ถ้าพบ suspect → คืน `warning` (non-blocking) ลิสต์รายการ + ลิงก์ |
| save/create | `@api.constrains("vat","branch_code","od19_dedup_confirmed")` | ถ้า `tax_key` ซ้ำเป๊ะ และยังไม่ติ๊กยืนยัน → `ValidationError` (L4) |
| ติ๊ก "ยืนยันว่าไม่ใช่คู่ค้าซ้ำ" | ฟิลด์ + validate | ต้องกรอกเหตุผล (บังคับ) → บันทึก `by/date` อัตโนมัติ |

#### 4.2.3 Option C — Full Dedup Suite

1. **Fuzzy Suspect Finder** `_od19_dup_find_suspects()` — รวมผู้ต้องสงสัยจาก:
   - `tax_key` ตรง (น้ำหนักสูงสุด)
   - `name_key` (ชื่อ normalize) ตรง หรือ similarity ≥ 0.85
   - `email` ตรง · `phone` ตรง
   - คืนเรียงตามคะแนนความคล้าย (0–100)
2. **Merge Wizard** — ปุ่มบนฟอร์มคู่ค้า → เปิด `base.partner.merge.automatic.wizard` (ของ core) โดย set `partner_ids = [self] + suspects`, `dst_partner_id = self`
3. **Duplicate Dashboard** — action เปิดลิสต์ `res.partner` ที่ `od19_dup_suspect_count > 0` เรียงมาก→น้อย · group by `od19_dup_tax_key` ได้
4. **Override Audit** (R7) — ฟิลด์ `od19_dedup_confirmed_by/date/reason` + log ทุกครั้งที่ยืนยัน

#### 4.2.4 ฟิลด์ใหม่บน `res.partner`

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `od19_dup_tax_key` | Char (compute, store) | index; `vat13\|branch5` |
| `od19_dup_name_key` | Char (compute, store) | index; ชื่อ normalize |
| `od19_dup_suspect_count` | Integer (compute) | จำนวนผู้ต้องสงสัย |
| `od19_dup_risk_label` | Char (compute) | ● ซ้ำแน่ / ⚠ ต้องตรวจ / (ว่าง) |
| `od19_dedup_confirmed` | Boolean | ติ๊กยืนยันไม่ซ้ำ |
| `od19_dedup_confirmed_reason` | Text | บังคับเมื่อติ๊ก |
| `od19_dedup_confirmed_by` | Many2one res.users (readonly) | อัตโนมัติ |
| `od19_dedup_confirmed_date` | Datetime (readonly) | อัตโนมัติ |

### 4.3 Reference Registry (R4) — `od19_reference_guard`

#### 4.3.1 Model `od19.reference.rule`

| ฟิลด์ | ชนิด | ความหมาย |
|---|---|---|
| `name` | Char | ชื่อ rule |
| `model_name` | Char | เช่น `res.partner`, `account.move` |
| `field_name` | Char | ฟิลด์อ้างอิง เช่น `ref`, `company_registry` |
| `label` | Char | ป้ายที่ผู้ใช้เห็น |
| `unique_scope` | Selection | `none` / `global` / `company` / `partner` |
| `format_pattern` | Char | regex (ว่าง = ไม่ตรวจรูปแบบ) |
| `active` | Boolean | เปิด/ปิด rule |

#### 4.3.2 Mixin `od19.reference.mixin`

```python
def _od19_validate_reference_rules(self):
    """ตรวจทุก rule ของ model นี้: format + unique ตาม scope → raise UserError รวม"""
```

- `format`: ถ้ามีค่าและไม่ match regex → error (Where = ฟิลด์)
- `unique`:
  - `global` → ทั้งระบบ
  - `company` → ต่อ `company_id`
  - `partner` → ต่อ `partner_id`/`commercial_partner_id`
- เรียกจาก `@api.constrains` ของโมเดลที่ inherit (Phase 1: `res.partner`)

#### 4.3.3 Seed rules (Phase 1)

| model | field | scope | หมายเหตุ |
|---|---|---|---|
| `res.partner` | `company_registry` | global | ทะเบียนนิติบุคคล |
| `res.partner` | `ref` | company | รหัสภายในต่อบริษัท |
| `res.partner` | `vat` | — | ใช้ dedup แทน (ไม่ตั้ง global เพราะมีสาขา) |

### 4.4 ตรวจความสอดคล้องยอดเงิน (R5, R6) — `od19_accounting_consistency`

#### 4.4.1 ผลรวมบรรทัดบน `account.move` (L4)

```
Σ line.price_subtotal  ==  move.amount_untaxed   (± tolerance 0.005)
move.amount_untaxed + move.amount_tax == move.amount_total
```

- `@api.constrains("line_ids", "amount_untaxed", "amount_total", "amount_tax")` เฉพาะเมื่อ move อยู่ในสถานะที่ยืนยันแล้ว (`posted`) หรือตอน post เพื่อไม่ให้รบกวนตอนกรอก
- ข้อความ actionable: บอกยอดที่คำนวณได้ vs ยอดในเอกสาร + ต่างเท่าไร

#### 4.4.2 ยอดชำระ ↔ ยอดเรียกเก็บ (L3/L4)

```
expected_payment = move.amount_residual − wht_amount
```

- ตอนบันทึก `account.payment` ผูกกับ invoice → ถ้า `payment.amount` ต่างจาก expected เกิน tolerance → warning (L3) พร้อมระบุเหตุผลที่เป็นไปได้
- ใช้ helper `_od19_check_arithmetic` จาก `od19_validation`

### 4.5 Helper ใหม่ใน `od19_validation` (P1)

```python
def od19_build_duplicate_error(action, field_label, value, existing_display, existing_ref=None):
    """Cannot {action} because {field} '{value}' is already used by {existing}.
       Open that record and edit it, or tick 'Confirmed not a duplicate' with a reason, then try again."""

def od19_build_mismatch_error(action, label, expected, actual, section=None, fix=None):
    """Cannot {action} because {label} is {actual} but should be {expected}
       (off by {diff}). Go to {section}, then {fix} and try again."""
```

```python
class Od19ValidationMixin:
    def _od19_require_unique(self, key_fields, action, extra_domain=None, labels=None): ...
    def _od19_check_arithmetic(self, checks, action, tolerance=0.005): ...
```

---

## 5. แผนที่โมดูล (Module Map)

```
od19_validation (เดิม, ขยาย)
  └─ od19_partner_dedup        (B+C)
  └─ od19_reference_guard      (registry)
  └─ od19_accounting_consistency  (+ account)
```

| โมดูล | depends | ไฟล์หลัก |
|---|---|---|
| `od19_validation` | `base` | `models/od19_validation_mixin.py`, `tests/test_validation.py` |
| `od19_partner_dedup` | `od19_validation`, `od19_partner_thai_fields`, `base` | `models/res_partner.py`, `wizard/*`, `views/*`, `tests/*` |
| `od19_reference_guard` | `od19_validation`, `base` | `models/od19_reference_rule.py`, `models/od19_reference_mixin.py`, `data/*`, `tests/*` |
| `od19_accounting_consistency` | `od19_validation`, `account` | `models/account_move.py`, `models/account_payment.py`, `tests/*` |

---

## 6. เกณฑ์ยอมรับและเมทริกซ์เทสต์ (Acceptance & Test Matrix)

| # | สถานการณ์ | คาดหวัง | Level |
|---|---|---|---|
| T1 | สร้างคู่ค้า 2 ราย vat+branch เดียวกัน (ไม่ติ๊กยืนยัน) | บล็อก + ข้อความ actionable | L4 |
| T2 | สร้างคู่ค้า vat เดียว แต่ branch ต่าง | ผ่าน (คนละสาขา) | L3 warn |
| T3 | ติ๊กยืนยัน + เหตุผล แล้วสร้างซ้ำ | ผ่าน + เก็บ by/date/reason | L2 |
| T4 | ติ๊กยืนยันแต่ไม่กรอกเหตุผล | บล็อก (ต้องมีเหตุผล) | L4 |
| T5 | onchange กรอก vat ซ้ำ | คืน warning (non-blocking) + suspect | L1 |
| T6 | fuzzy: ชื่อคล้าย ≥ 0.85 | ปรากฏใน suspects + score | L1 |
| T7 | rule `company_registry` global ซ้ำ | บล็อก | L4 |
| T8 | rule `ref` company-scope: ซ้ำข้ามบริษัท | ผ่าน | L2 |
| T9 | `amount_total` ≠ untaxed+tax | บล็อกตอน post | L4 |
| T10 | Σ(subtotal) ≠ untaxed | บล็อกตอน post | L4 |
| T11 | ยอดชำระ ≠ residual−WHT | เตือน (L3) พร้อมเหตุผล | L3 |
| T12 | bypass: เขียนผ่าน RPC/`create` ตรง ๆ | ถูกบล็อกที่ constrains | L2 |
| T13 | ข้อความ TH/EN toggle ผ่าน | passthrough ทั้งคู่ | i18n |
| T14 | helper pure functions (unit) | ผ่านทุก assertion | unit |

---

## 7. การส่งมอบ (Delivery)

ตาม `docs/agents/04-delivery.md` — S1: test ผ่าน → `-u` `odoo19_pdev` + `odoo19_hist` → deploy release → restart `8070` → verify → commit (แยกโดเมน) · S2: +24 ชม. push · S3: +24 ชม. PR → รออนุมัติ merge · S4: +7 วัน cleanup

- **AGENT_ID:** `trae-od19_partner_dedup`
- **worktree:** `C:\odoo-dev\od19_pdd` · **branch:** `feature/od19_partner_dedup`
- commit แยกโดเมน: (1) validation helper, (2) partner dedup, (3) reference guard, (4) accounting consistency

---

## 8. ความเสี่ยง (Risks)

| # | ความเสี่ยง | แนวทางลด |
|---|---|---|
| R1 | dedup บล็อกคู่ค้าจริงที่มีสาขาเดียวกันแต่ต่างนิติบุคคล | ใช้ `tax_key` รวม branch; บังคับยืนยัน+เหตุผลเมื่อ override |
| R2 | onchange warn รบกวน (ยิงทุกครั้งที่แก้) | ยิงเฉพาะเมื่อพบ suspect จริง; ใช้ warning ไม่ใช่ error |
| R3 | fuzzy ใน Python ช้าบนฐานข้อมูลใหญ่ | จำกัด limit + เตรียมย้าย `pg_trgm` เฟส 2 |
| R4 | constrains บน `account.move` รบกวนตอนกรอก | ตรวจเฉพาะ `posted`/ตอน post |
| R5 | ข้อมูลเดิมมีคู่ค้าซ้ำอยู่แล้ว → error ค้าง | ใช้ L3 warn สำหรับข้อมูลเดิม; L4 เฉพาะ create/แก้ใหม่ |

---

## 9. ภาคผนวก: ลำดับยอดเงินไทย

```
Gross (ก่อนหัก) → ส่วนลดการค้า → ยอดหลังส่วนลด → amount_untaxed
→ + VAT (7%) → amount_total
→ − WHT (หัก ณ ที่จ่าย) → ยอดสุทธิที่ต้องชำระ
```
