# เอกสารออกแบบ: กองกลางส่วนลดเอกสารต้นทาง (Source Document Discount Allocation)

- **วันที่:** 2026-12-17
- **โมดูลที่เสนอ:** `od19_source_discount_allocation` (ใหม่)
- **depends (เสนอ):** `account`, `purchase`, `stock`, `sale_management`, `od19_document_pull`
- **สถานะ:** รอตรวจสอบ (Draft for review)
- **ผู้เกี่ยวข้อง:** พนักงานบัญชี (AP / AR) · หัวหน้าฝ่ายบัญชี · ผู้ตรวจสอบภายใน
- **ที่มา:** ผู้ใช้ตั้งคำถามว่า เมื่อ **เอกสารต้นทางมีส่วนลด (ส่วนลดเหมา/ท้ายบิล)** แต่ **ไม่ได้เปิดบิลครบทุกรายการ** และ **แยกเปิดเป็นหลายบิลในช่วงวัน/เวลาที่ต่างกัน** — จะทำอย่างไรให้พนักงานบัญชีทำงานสะดวก รวดเร็ว ถูกต้อง เที่ยงธรรม · ผู้ใช้เลือก **แนวทาง C** (เก็บบนเอกสารต้นทาง + ปรับแก้ได้ + มียอดคงเหลือกลาง) จาก mockup `discount-allocation-mockup.html` แล้วสั่งเดินหน้าทั้ง spec และพัฒนา

---

## 1. บทสรุป (Summary)

เพิ่มกลไก **"กองกลางส่วนลด" (Discount Pool)** ที่ผูกกับ **เอกสารต้นทางรากเดียว** (PO / ใบรับของ / SO / ใบส่งของ) เพื่อ:

1. เก็บ **ส่วนลดเหมาท้ายบิล** ของเอกสารต้นทางไว้ที่ต้นทาง (ไม่ได้กระจายมั่วไปบิลใดบิลหนึ่ง)
2. เมื่อ **เปิดบิลบางส่วน** จากต้นทาง → **ปันส่วน (allocate)** ส่วนลดตาม **สัดส่วนมูลค่าที่เปิดจริง** ของบิลนั้น แล้วบันทึกลง **Ledger**
3. บิลปิดยอด (ใบสุดท้ายที่เปิดครบ) → **ดูดเศษ** ให้ยอดปันรวมลงตัว = ส่วนลดเหมาทั้งก้อน (0.00)
4. กระจายส่วนลดที่ปันได้ **ลงเป็นส่วนลดรายบรรทัด** (`od19_doc_discount_amt`) เพื่อให้ **ฐาน VAT / ฐาน WHT ถูกต้อง**
5. แสดง **ยอดคงเหลือกลาง** (remaining) ให้เห็นทั้งบนต้นทางและบนบิล → โปร่งใส ตรวจสอบได้ เที่ยงธรรม

> **หลักการสำคัญ:** ส่วนลด **ไม่หาย** และ **ไม่ถูกหักซ้ำ/เกิน** — ตราบใดที่ยังเปิดบิลไม่ครบ ส่วนลดของรายการที่ยังไม่เปิดจะ **ค้าง** ใน remaining รอปันครั้งถัดไป

---

## 2. ปัญหาและความต้องการ (Problem)

### 2.1 สภาพปัจจุบัน (ปัญหา)

| # | ปัญหา | ผลกระทบ |
|---|---|---|
| P1 | เอกสารต้นทางมีส่วนลดเหมาท้ายบิล แต่เปิดบิลบางส่วน | ระบบไม่รู้ว่าจะตัดส่วนลดเท่าไรให้บิลไหน |
| P2 | แยกเปิดหลายบิล ในวัน/เวลาต่างกัน | ไม่มีใครคุมยอดส่วนลดสะสม → ใบสุดท้ายมักลืม หรือหักซ้ำ |
| P3 | ส่วนลดเหมาถูกใส่ทั้งก้อนในบิลแรก | บิลถัดไปขาดส่วนลด → ภาษีซื้อ/ขายไม่ตรงกับเอกสารจริง |
| P4 | ฐาน VAT คำนวณจากยอดก่อนส่วนลด | ภาษีไม่ถูกต้องตามหลักสรรพากรไทย |
| P5 | ไม่มีหลักฐานการปันส่วน | ตรวจสอบย้อนหลัง (audit) ไม่ได้ |

### 2.2 ความต้องการ (Requirements)

- **R1** เก็บส่วนลดเหมาที่ **เอกสารต้นทาง** + แสดง **ยอดคงเหลือ** ให้เห็นตลอด
- **R2** ปันส่วนอัตโนมัติตาม **สัดส่วนมูลค่าที่เปิดจริง** เมื่อมีการเปิดบิล
- **R3** บิลปิดยอด **ดูดเศษ** → ยอดปันรวมลงตัว = ส่วนลดเหมา (ต่าง 0.00)
- **R4** กระจายส่วนลดที่ปันได้ **ลงส่วนลดรายบรรทัด** → ฐาน VAT/WHT ถูกต้อง
- **R5** มี **Ledger** บันทึกการปัน (ใคร/เมื่อไร/เท่าไร) เพื่อ audit
- **R6** ปรับแก้/ถอนได้ตราบใดที่ต้นทางและบิลยังแก้ได้ (draft)
- **R7** AP + AR สมมาตรกัน · ไม่แตะ Odoo core · label สองภาษา ไทย/อังกฤษ

---

## 3. ขอบเขต (Scope)

### 3.1 อยู่ในขอบเขต (Phase 1)

| ด้าน | เอกสารต้นทาง | เอกสารปลายทาง |
|---|---|---|
| AP (ซื้อ) | `purchase.order` · `stock.picking` (รับของ) | `account.move` (`in_invoice`) |
| AR (ขาย) | `sale.order` · `stock.picking` (ส่งของ) | `account.move` (`out_invoice`) |

- ปันส่วน **ต่อเอกสารต้นทางรากเดียว** (root source) — ไม่ข้ามคู่ค้า/บริษัท
- ใช้กลไก lineage ที่มีอยู่ใน `od19_document_pull` (`purchase_line_id`, `sale_line_ids`, `od19_source_move_line_id`, `od19_source_picking_id`) เพื่อรู้ว่าบรรทัดใดของบิลมาจากต้นทางไหน
- รองรับส่วนลดเหมาท้ายบิล 1 ก้อนต่อ 1 เอกสารต้นทาง (สกุลเดียวกับเอกสาร)

### 3.2 เฟส 2 (พิจารณาภายหลัง)

- ส่วนลดหลายก้อน/หลายเงื่อนไขต่อเอกสารต้นทาง
- ส่วนลดแบบขั้นบันได (tiered) หรือตามกลุ่มสินค้า
- รายงานสรุปส่วนลดแยกตามต้นทาง/คู่ค้า/งวด
- กระทบใบลดหนี้ (`in_refund`/`out_refund`) ให้หักกลบส่วนลด

### 3.3 นอกขอบเขต (Out of scope)

- ส่วนลดชำระเงินไว (settlement/cash discount) — คนละกลไก
- ส่วนลดจากโปรโมชัน (pricelist) ที่มีผลแล้วตอนสร้างบรรทัด — ถือเป็นส่วนลดรายบรรทัดเดิม
- แก้ไฟล์ core ทุกกรณี
- การ recompute ภาษีเอง — พึ่ง `account.tax` ของ core (ปรับ `discount` ต่อบรรทัดแทน)

---

## 4. หลักการออกแบบ (Design Principles)

1. **ต้นทางเป็นเจ้าของความจริง** — ส่วนลดเหมาเก็บที่ต้นทาง; บิลเป็นเพียง "ผู้รับปันส่วน"
2. **สัดส่วน = มูลค่าที่เปิดจริง ÷ มูลค่าสุทธิต้นทาง** — เที่ยงธรรม ไม่เอนเอียงไปบิลใดบิลหนึ่ง
3. **บิลสุดท้ายดูดเศษ** — ผลรวมต้องลงตัวเป๊ะ 0.00 เสมอ
4. **กระจายลงบรรทัด** — ฐานภาษีถูกต้อง; ไม่ใช้บรรทัดส่วนลดลอย (floating discount line)
5. **Ledger ตรวจสอบได้** — ทุกการปันมีร่องรอย ใคร/เมื่อไร/เท่าไร/บิลไหน
6. **Fail-safe + idempotent** — ปันซ้ำต้องไม่หักซ้ำ; ยอดคงเหลือติดลบไม่ได้
7. **ไม่แตะ core** — ต่อยอดผ่าน inherit + mixin ที่มีอยู่ (Lean & Maintainable)
8. **ไทย–อังกฤษ 2 ภาษา** · ฟิลด์กำหนดเองขึ้นต้น `od19_`

---

## 5. สถาปัตยกรรม (Architecture)

### 5.1 โครงสร้างโมดูล

```
custom_addons/od19_source_discount_allocation/
├── __manifest__.py
├── __init__.py
├── models/
│   ├── __init__.py
│   ├── od19_source_discount_mixin.py     # สัญญากลาง (abstract): source ฝั่ง AP+AR
│   ├── od19_source_discount_allocation.py# Ledger (Transient ไม่ใช่ · เป็น Model ถาวร)
│   ├── purchase_order.py                 # เพิ่มฟิลด์กองกลาง + ปุ่มปันส่วน
│   ├── sale_order.py                     # (สมมาตร AR)
│   ├── stock_picking.py                  # (สมมาตร รับ/ส่งของ)
│   ├── account_move.py                   # ปลายทาง: ปันส่วน + กระจายลงบรรทัด
│   └── account_move_line.py              # od19_doc_discount_amt
├── wizards/
│   ├── od19_source_discount_wizard.py    # กรอก/แก้/ปันส่วน + preview
│   └── od19_source_discount_wizard_line.py
├── views/
│   ├── purchase_order_views.xml
│   ├── sale_order_views.xml
│   ├── stock_picking_views.xml
│   ├── account_move_views.xml
│   └── od19_source_discount_wizard_views.xml
├── security/ir.model.access.csv
├── security/od19_source_discount_security.xml  # (record rules ถ้าจำเป็น)
├── tests/
│   ├── test_allocation_math.py           # สูตรปัน + ดูดเศษ
│   ├── test_allocation_ap.py             # AP: PO → 3 บิล
│   ├── test_allocation_ar.py             # AR: SO → 2 บิล
│   ├── test_allocation_tax_base.py       # ฐาน VAT/WHT ถูกต้อง
│   └── test_allocation_guards.py         # guard/edge cases
└── i18n/th.po
```

### 5.2 จุดเชื่อมกับโมดูลเดิม (ไม่แก้ core)

| จุด | การเชื่อม |
|---|---|
| `od19_document_pull` lineage | อ่าน `purchase_line_id` / `sale_line_ids` / `od19_source_picking_id` เพื่อรู้ว่าบรรทัดบิลมาจากต้นทางไหน + มูลค่าที่เปิดจริง |
| `account.move` (inherited) | เพิ่มปุ่ม "ปันส่วนส่วนลดต้นทาง" บนหัวบิล + ฟิลด์แสดงยอดปัน/คงเหลือ |
| `purchase.order` / `sale.order` / `stock.picking` | เพิ่มฟิลด์กองกลาง + smart button เปิด wizard |
| `account.tax` (core) | ปรับผ่าน `discount` ต่อบรรทัด — ไม่ override การคำนวณภาษี |

---

## 6. โครงสร้างข้อมูล (Data Model)

### 6.1 ฟิลด์กองกลางบน **เอกสารต้นทาง** (mixin: `od19.source.discount.mixin`)

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `od19_src_discount_lumpsum` | Monetary | **แก้ได้** · ส่วนลดเหมาท้ายบิลของต้นทาง (0 = ไม่มี) |
| `od19_src_discount_net` | Monetary (compute) | มูลค่าสุทธิ **ก่อน** ส่วนลด ของทุกบรรทัดที่เปิดบิลได้ (ฐานสัดส่วน) |
| `od19_src_discount_allocated` | Monetary (compute) | ส่วนลดที่ปันไปแล้ว (Σ ของ ledger) |
| `od19_src_discount_remaining` | Monetary (compute) | `lumpsum − allocated` (ไม่ติดลบ) |
| `od19_src_discount_state` | Selection (compute) | `none` / `open` (ยังเปิดไม่ครบ) / `closed` (ปันครบแล้ว) |
| `od19_src_discount_allocation_ids` | One2many `od19.source.discount.allocation` | Ledger |

> **หมายเหตุสกุลเงิน:** เก็บเป็น Monetary ตาม `currency_id` ของเอกสารต้นทาง

### 6.2 Ledger: `od19.source.discount.allocation` (Model ถาวร)

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `source_ref` | Reference (required) | ต้นทาง (`purchase.order` / `sale.order` / `stock.picking`) |
| `move_id` | Many2one `account.move` (required) | บิล/ใบแจ้งหนี้ที่รับปันส่วน |
| `partner_id` / `company_id` / `currency_id` | Many2one (related เก็บ) | เพื่อรายงาน/กรอง |
| `source_net` | Monetary | มูลค่าสุทธิต้นทาง ณ เวลาปัน |
| `billed_amount` | Monetary | มูลค่าสุทธิของบรรทัดที่ดึงจากต้นทางเข้า **บิลนี้** |
| `proportion` | Float | `billed_amount / source_net` (0–1, เก็บ 6 ตำแหน่ง) |
| `allocated_amount` | Monetary | ส่วนลดที่ปันให้บิลนี้ |
| `is_final` | Boolean | บิลนี้ปิดยอดและดูดเศษ |
| `state` | Selection | `draft` / `applied` / `cancelled` (ตาม state ของ move) |
| `note` | Char | เหตุผล/หมายเหตุ (ผู้ใช้กรอกได้) |
| `allocated_at` | Datetime | เวลาปัน (default now) |
| `allocated_by` | Many2one `res.users` | ผู้ปัน (default ผู้ใช้ปัจจุบัน) |

**Constraints:**
- `UNIQUE(source_ref, move_id)` — 1 บิลรับปันส่วนได้ครั้งเดียวต่อ 1 ต้นทาง (idempotent)
- `allocated_amount >= 0`

### 6.3 ฟิลด์ปลายทางบน `account.move`

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `od19_src_discount_ids` | One2many `od19.source.discount.allocation` (inverse `move_id`) | บรรทัดปันของบิลนี้ |
| `od19_src_discount_total` | Monetary (compute) | Σ allocated ของบิลนี้ = ส่วนลดรวมที่บิลนี้ได้รับ |
| `od19_src_discount_source_ref` | Reference (compute) | ต้นทางราก (จากบรรทัดที่ดึงมา) |
| `od19_src_discount_remaining` | Monetary (compute/related) | ยอดคงเหลือกลางของต้นทาง (โชว์บนบิล) |

### 6.4 ฟิลด์รายบรรทัดบน `account.move.line`

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `od19_doc_discount_amt` | Monetary | ส่วนลดเอกสารที่กระจายลงบรรทัดนี้ (สำหรับแสดง/ตรวจสอบ) |
| `od19_doc_discount_base` | Monetary | มูลค่าบรรทัดก่อนหักส่วนลดเอกสาร (เดิม) |

---

## 7. สูตรและอัลกอริทึม (Allocation Algorithm)

### 7.1 สูตรหลัก

```
source_net  = Σ ( มูลค่าสุทธิของทุกบรรทัดต้นทางที่เปิดบิลได้ )
billed_amt  = Σ ( มูลค่าสุทธิของบรรทัดต้นทางที่ดึงเข้า "บิลนี้" )
proportion  = billed_amt / source_net            # 0..1
allocated   = round( lumpsum × proportion , 2 )

# บิลใบสุดท้าย (เปิดครบทุกบรรทัดที่เหลือของต้นทาง):
allocated(last) = lumpsum − Σ allocated(บิลก่อนหน้า)   # ดูดเศษ → รวมลงตัว 0.00
```

### 7.2 กระจายลงบรรทัด (ภายในบิลเดียว)

```
line_share(line) = allocated × ( line_net / billed_amt )
# บรรทัดสุดท้ายในบิลดูดเศษ:
line_share(last) = allocated − Σ line_share(บรรทัดก่อนหน้า)
```

จากนั้นปรับ **ส่วนลดรายบรรทัด** ให้ subtotal = เดิม − `line_share`:

```
gross            = price_unit × quantity
subtotal_before  = gross × (1 − discount_เดิม/100)
subtotal_after   = subtotal_before − line_share
discount_ใหม่     = 100 × (1 − subtotal_after / gross)      # clamp 0..100
```

→ ฐาน VAT/WHT ของ core จะคิดจาก `subtotal_after` โดยอัตโนมัติ (ไม่ต้อง override ภาษี)

### 7.3 ตัวอย่างยืนยัน (จาก mockup)

| บิล | มูลค่าที่เปิด | สัดส่วน | ส่วนลดที่ปัน | หมายเหตุ |
|---|---|---|---|---|
| บิล 1 | 40,000 | 0.40 | 2,400 | |
| บิล 2 | 35,000 | 0.35 | 2,100 | |
| บิล 3 (ปิดยอด) | 25,000 | 0.25 | **1,500** (ดูดเศษ) | รวม = 6,000 พอดี |
| **รวม** | **100,000** | **1.00** | **6,000** | ต่าง 0.00 |

---

## 8. ส่วนติดต่อผู้ใช้ (UI)

### 8.1 บนเอกสารต้นทาง (PO / SO / picking)

- เพิ่ม **กลุ่ม "ส่วนลดเอกสารต้นทาง / Source Discount"**:
  - `ส่วนลดเหมา` (แก้ได้ เมื่อเอกสารยัง editable)
  - `ปันไปแล้ว` / `คงเหลือ` / `สถานะ` (readonly)
  - **Smart button:** "กองกลางส่วนลด (N)" → เปิด wizard/ledger

### 8.2 บนบิล (`account.move`)

- เพิ่ม **กลุ่ม readonly** แสดง: `ส่วนลดต้นทางที่ได้รับ`, `ต้นทาง`, `คงเหลือกลาง`
- **ปุ่ม:** "ปันส่วนส่วนลดต้นทาง / Allocate Source Discount" (visible เมื่อมีต้นทางผูกอยู่และบิลยัง draft)
- แสดง `od19_doc_discount_amt` ในคอลัมน์บรรทัด (optional column, ซ่อนเป็นค่าเริ่มต้น)

### 8.3 Wizard `od19.source.discount.wizard`

- **Header:** `ปันส่วน / Allocate` · `ยกเลิก / Cancel`
- **สรุป:** ต้นทาง · ส่วนลดเหมา · ปันไปแล้ว · คงเหลือ
- **ตาราง preview:** ทุกบรรทัดที่ดึงจากต้นทาง + มูลค่าที่เปิด + ส่วนลดจะได้รับ (คำนวณสด)
- **ตัวเลือก:** ปรับ `ส่วนลดเหมา` (ถ้าต้นทาง editable) · หมายเหตุ
- กดยืนยัน → สร้าง/อัปเดต ledger + กระจายลงบรรทัด + recompute บิล

---

## 9. กติกาและการป้องกัน (Guards / Edge Cases)

| กรณี | การจัดการ |
|---|---|
| ปันซ้ำบิลเดิม | ใช้ UNIQUE(source_ref, move_id) → อัปเดตของเดิม (idempotent) ไม่หักซ้ำ |
| ยอดremaining ติดลบ | ไม่ให้ปันเกิน remaining (ยกเว้นดูดเศษบิลปิดยอด) → raise `UserError` |
| บิลยังไม่ draft | ปุ่มปันส่วนไม่แสดง / raise (แก้ได้เฉพาะ draft) |
| ต้นทางไม่มีบรรทัดเปิดบิล | `source_net = 0` → ไม่ปัน (raise เตือน) |
| ไม่มีส่วนลดเหมา | ไม่มีอะไรให้ปัน → ปุ่มแจ้ง "ไม่มีส่วนลด" |
| บิลปิดยอดแต่ยอดรวมไม่ลงตัว | ดูดเศษที่บรรทัดสุดท้าย → ยอดรวม 0.00 เสมอ |
| บรรทัดที่ดึงมาถูกถอน (remove) | recompute ledger: ถ้าบิลไม่ปิดยอดแล้ว → คืนส่วนลดเข้า remaining |
| หลายสกุลเงิน | ปันเฉพาะสกุลเดียวกับต้นทาง; ตรวจ mismatch → raise |
| บิลถูกยกเลิก (cancel) | ledger → `cancelled`, คืนยอดเข้า remaining |
| ต้นทางถูกยกเลิก/ส่งคืน | ไม่ให้ปันใหม่; ledger เดิมคงไว้เพื่อ audit |

---

## 10. แผนการทดสอบ (Testing)

### 10.1 Unit / Integration (รันบน DB ทดสอบส่วนตัว)

- `test_allocation_math.py`: สูตรปันตรงตาม §7.1; ดูดเศษบิลปิดยอด → รวม = lumpsum เป๊ะ; กระจายลงบรรทัดรวม = allocated
- `test_allocation_ap.py`: PO 3 บรรทัด net 100,000 · ส่วนลด 6,000 → เปิด 3 บิล (40k/35k/25k) → allocated = 2,400/2,100/1,500
- `test_allocation_ar.py`: SO 2 บิล → ปันถูก + ฐานขายถูก
- `test_allocation_tax_base.py`: หลังปัน → `price_subtotal` และภาษี ของบรรทัด = ยอดหลังหักส่วนลด
- `test_allocation_guards.py`: ปันซ้ำ idempotent · เกิน remaining · ถอนบรรทัดคืนยอด · บิล cancel คืนยอด · ต้นทาง net=0

### 10.2 เกณฑ์ผ่าน

- ครอบคลุม AP+AR × (เต็ม/บางส่วน/ปิดยอด) × guards · **0 failed / 0 error**
- ไม่มี warning ใน log (รวม access rules ของ Transient/Model ใหม่)
- รันผ่านบน DB ทดสอบของ agent (พอร์ต 8081–8099, `odoo19_t_trae-<worktree>`)

---

## 11. การแบ่งเฟส (Phasing)

| เฟส | เนื้อหา | ผลลัพธ์ |
|---|---|---|
| **1** | ฟิลด์กองกลางบนต้นทาง · Ledger · ปันส่วนอัตโนมัติ + ดูดเศษ · กระจายลงบรรทัด · wizard · AP+AR · เทสต์ + guards | ใช้งานได้ครบตาม R1–R7 |
| **2** | ส่วนลดหลายก้อน/ขั้นบันได · กระทบใบลดหนี้ · รายงานสรุป | ความยืดหยุ่นเพิ่ม |

---

## 12. การตัดสินใจที่ยืนยันแล้ว (Resolved Decisions)

- **D1** จุดจัดเก็บ = **บนเอกสารต้นทาง** + ปรับแก้ได้ + มียอดคงเหลือกลาง (**แนวทาง C** — ผู้ใช้เลือกจาก mockup 2026-12-17)
- **D2** การแสดงบนบิล = **กระจายเป็นส่วนลดรายบรรทัด** (ผู้ใช้ยืนยัน)
- **D3** รองรับทั้ง **AP และ AR** + ต้นทาง **ใบสั่งซื้อ/ใบรับของ/ใบส่งของ** (ผู้ใช้ยืนยัน)
- **D4** ปันส่วนตาม **สัดส่วนมูลค่าที่เปิดจริง** + บิลปิดยอดดูดเศษ
- **D5** ต่อยอดกลไก lineage ของ `od19_document_pull` — ไม่แตะ core

---

## 13. ความเสี่ยง (Risks)

| ความเสี่ยง | ระดับ | การบรรเทา |
|---|---|---|
| ปรับ `discount` ต่อบรรทัดทับส่วนลดเดิมของผู้ใช้ | กลาง | เก็บ `od19_doc_discount_base` · คำนวณจาก subtotal เดิม + เทสต์ปัก |
| ปันซ้ำเมื่อแก้บิลไปมา | สูง | UNIQUE(source_ref, move_id) + idempotent + เทสต์ |
| ถอนบรรทัดแล้วเศษค้าง | กลาง | recompute ledger ใหม่ทั้งชุดต่อต้นทาง + เทสต์ |
| หลายสกุลเงินปันมั่ว | กลาง | ตรวจสกุลตรง + raise |
| ผู้ใช้สับสน "ส่วนลดเหมา vs ส่วนลดรายบรรทัด" | ต่ำ | label สองภาษา + help text + แสดง remaining ชัด |
| Odoo core เปลี่ยนการคิดภาษี | กลาง | ใช้ API สาธารณะ (ปรับ `discount`) + เทสต์ปัก |
