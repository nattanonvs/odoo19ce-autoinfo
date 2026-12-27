# เอกสารออกแบบ: ความสมบูรณ์ของสายสัมพันธ์เอกสารต้นทาง (Source Lineage Integrity) — ชั้น 1+2

- **วันที่:** 2026-12-17
- **โมดูลที่แก้:** `od19_document_pull` (ศูนย์กลางสายสัมพันธ์เดิม)
- **สถานะ:** รอตรวจสอบ (Draft for review)
- **ผู้เกี่ยวข้อง:** ฝ่ายบัญชี (AR/AP) / คลังสินค้า / จัดซื้อ / ขาย
- **อ้างอิง:** [2026-10-23-od19-document-pull-design.md](2026-10-23-od19-document-pull-design.md)

---

## 1. บทสรุป (Summary)

งานนี้ยกระดับ "สายสัมพันธ์เอกสารต้นทาง" (SO → ใบส่งของ → AR, PO → ใบรับของ → AP) ให้ถูกต้องและตรวจสอบได้ โดย **ไม่จำกัดเสรีภาพของฝ่ายคลัง** ในการสร้างใบรับ/ใบส่งเอง แบ่งเป็น 4 ชั้น แต่รอบนี้ทำ **ชั้น 1+2** ก่อน:

| ชั้น | เนื้อหา | รอบนี้ |
|---|---|---|
| **1** | ความสมบูรณ์ของช่อง "เอกสารต้นทาง" (`origin`) บนใบรับ/ใบส่ง | ✅ ทำ |
| **2** | วิซาร์ด "ผูกเอกสารต้นทาง" ให้ใบรับ/ใบส่งที่สร้างเองผูกกลับเข้า SO/PO | ✅ ทำ |
| 3 | ซิงก์เลขเอกสารต้นทางลง `invoice_origin` ตอนดึงเข้า AR/AP | เฟสถัดไป |
| 4 | ตัวกรอง + รายงานตรวจใบไร้ต้นทาง / กันเบิ้ลยอดด้วย billing summary | เฟสถัดไป |

---

## 2. ปัญหาและความต้องการ (Problem)

### 2.1 ปัญหาที่พบใน Odoo 15

- `stock.picking.origin` ("Source Document") เป็นได้แค่ข้อความที่พนักงานแก้เองได้ จนกลายเป็นเลขที่ไม่เกี่ยวข้องกับ SO/PO
- `sale_id` ใน v15 ผูกผ่าน **Procurement Group** (`related="group_id.sale_id"`) → ใบรับ/ใบส่งที่คลังสร้างเองมี `group_id` ว่าง จึง **ไม่มีลิงก์** กับ SO/PO เลย
- ผลคือ เมื่อบัญชีดึงเอกสารมาเปิดบิล ช่องเอกสารต้นทางว่าง เพราะไม่มีทั้งข้อความและลิงก์

### 2.2 ความต้องการของผู้ใช้ (ยืนยันจากบทสนทนา)

- **R1** ข้อมูลที่เกี่ยวข้องต้องผูกกันเสมอตลอดสาย: `SO → delivery → AR` และ `PO → receipt → AP`
- **R2** ไม่ว่าจะดึงด้วย Sale Order หรือ Delivery เลขที่เอกสารควรปรากฏที่ใบแจ้งหนี้ **ทั้งคู่**
- **R3** ถ้าไม่ขึ้นทั้งคู่ บัญชีต้องดึงเพิ่มเองได้ โดย **ยอดไม่เพี้ยน** (ห้ามซ้ำรายการ/เบิ้ลยอด)
- **R4** รายการที่รับ/ส่งสำเร็จแล้วต้องไม่โผล่ในเอกสาร AR/AP อีก
- **R5** **ห้ามจำกัดสิทธิฝ่ายคลัง** ในการสร้างเอกสารในโมดูล Inventory — ต้องยังคล่องตัว

### 2.3 หลักคิดสำคัญ

> ปัญหา v15 ที่ว่า "พนักงานแก้ `origin` จนต้นทางหาย" **หมดไปเชิงโครงสร้างแล้วใน Odoo 19** เพราะกลไกดึง (`od19_document_pull`) ค้นหาเอกสารต้นทางด้วย **partner + state** ไม่ได้ค้นด้วยข้อความ `origin` อีกต่อไป
>
> ดังนั้นคุณค่าที่เหลือของ `origin` ใน v19 คือ **ป้ายแสดงผล/รายงาน** เท่านั้น → งานนี้จึงมุ่งที่ "ทำให้ป้ายนี้เชื่อถือได้ + เพิ่มทางผูกต้นทางให้ใบที่สร้างเอง" โดยไม่แตะ flow การสร้างเอกสาร

---

## 3. ขอบเขต (Scope)

### 3.1 ในขอบเขต (รอบนี้ = ชั้น 1+2)

- ความสมบูรณ์ของ `origin` บน `stock.picking` (เติมอัตโนมัติ + ล็อกเมื่อมีการผูกจริง + ฟิลด์แสดงต้นทางเชิงสัมพันธ์)
- วิซาร์ดผูกต้นทาง (`od19.picking.assign.source`) ให้ใบรับ/ใบส่งที่สร้างเองผูกเข้า SO/PO

### 3.2 นอกขอบเขต (เฟสถัดไป)

- ชั้น 3: เขียน `invoice_origin` ฝั่ง `account.move` ตอนดึง (แก้ช่องโหว่ G2)
- ชั้น 4: รายงาน/ฟิลเตอร์กันเบิ้ล + ใช้ `od19_ar_ap_billing_summary` ตรวจยอด
- การแก้ Odoo core ทุกกรณี
- การห้ามฝ่ายคลังสร้างเอกสาร (ไม่ทำ ตาม R5)

---

## 4. ข้อเท็จจริงจาก Odoo 19 (ฐานของดีไซน์)

ตรวจจากซอร์สจริงในเรพอ (ยืนยันแล้ว):

| # | ข้อเท็จจริง | ที่มา |
|---|---|---|
| F1 | `stock.picking.origin = fields.Char('Source Document', index='trigram')` — แก้ได้ ไม่มีล็อกที่ระดับโมเดล | [stock_picking.py#L555-L557](file:///c:/odoo-dev/odoo19/addons/stock/models/stock_picking.py#L555-L557) |
| F2 | core ล็อก `origin` ใน view เฉพาะเมื่อ `state in ['cancel','done']` | [stock_picking_views.xml#L256](file:///c:/odoo-dev/odoo19/addons/stock/views/stock_picking_views.xml#L256) |
| F3 | core เติม `origin` ให้อัตโนมัติเมื่อสร้างจาก PO (`'origin': self.order_id.name`) และจาก SO | [purchase_order_line.py#L307](file:///c:/odoo-dev/odoo19/addons/purchase_stock/models/purchase_order_line.py#L307) |
| F4 | `stock.picking.sale_id` = compute+store+**inverse** (`_compute_sale_id` / `_set_sale_id`) → ผูกได้จริง และเรียก `move_ids._reassign_sale_lines(so)` เพื่อผูก moves เข้ากับ SO line ให้เอง | [stock.py#L190-L222](file:///c:/odoo-dev/odoo19/addons/sale_stock/models/stock.py#L190-L222) |
| F5 | `stock.picking.purchase_id` = related `move_ids.purchase_line_id.order_id` (readonly, ไม่มี inverse) | [stock.py#L13-L14](file:///c:/odoo-dev/odoo19/addons/purchase_stock/models/stock.py#L13-L14) |
| F6 | กลไกดึงเข้า AR/AP ค้นเอกสารต้นทางด้วย **partner + state** (ไม่ใช้ `origin`) → ข้อความเพี้ยนไม่กระทบการวางบิล | [od19_document_pull_wizard.py#L74-L115](file:///c:/odoo-dev/odoo19/custom_addons/od19_document_pull/wizards/od19_document_pull_wizard.py#L74-L115) |
| F7 | `_od19_pull_apply` **ไม่ได้** เขียน `invoice_origin` (ช่องโหว่ G2 — เฟสถัดไป) | [account_move.py#L173-L217](file:///c:/odoo-dev/odoo19/custom_addons/od19_document_pull/models/account_move.py#L173-L217) |

**นัยสำคัญ**: ชั้น 1+2 ทำงานบน *ลิงก์เชิงสัมพันธ์* (sale_id / purchase_line_id) ไม่ใช่บนข้อความ → สอดคล้องหลักการ "ความจริงอยู่ที่ลิงก์ ป้ายเป็นแค่การแสดงผล"

---

## 5. หลักการออกแบบ (Design Principles)

1. **ไม่แตะ Odoo core** — ต่อเติมด้วย `_inherit` + view inherit เท่านั้น
2. **ใบที่ผูกอยู่แล้วเท่านั้นที่ถูกล็อก** — ใบที่คลังสร้างเองไม่มีต้นทาง → แก้/สร้างได้อิสระ 100% (R5)
3. **ใช้ inverse ที่ core ให้มา** — ผูก SO ผ่าน `sale_id` เพื่อให้ `_reassign_sale_lines` จัดการ moves ให้เอง
4. **อ่านได้ก่อนแก้** — เพิ่มวิซาร์ดแบบ opt-in คลังกดเมื่อต้องการผูก ไม่บังคับ
5. **ไม่รบกวนค่าที่ผู้ใช้ตั้งใจกรอก** — เติม `origin` เฉพาะเมื่อว่าง
6. **สองภาษา ไทย/อังกฤษ** ตามธรรมเนียมโครงการ

---

## 6. สถาปัตยกรรม (Architecture)

แก้ในโมดูลเดิม `od19_document_pull` (ไม่สร้างโมดูลใหม่) เพราะเป็นศูนย์กลางสายสัมพันธ์อยู่แล้ว และ `depends` มี `purchase_stock` + `sale_management` ครบ

```
custom_addons/od19_document_pull/
├── models/
│   ├── stock_picking.py            # [ใหม่] ชั้น 1 — origin integrity + computed source
│   └── __init__.py                 # [แก้] import stock_picking
├── wizards/
│   ├── od19_picking_assign_source.py         # [ใหม่] ชั้น 2 — วิซาร์ดผูกต้นทาง
│   └── od19_picking_assign_source_views.xml  # [ใหม่] ฟอร์มวิซาร์ด
├── views/
│   └── stock_picking_views.xml     # [ใหม่] ล็อก origin + ปุ่มผูกต้นทาง
├── security/ir.model.access.csv    # [แก้] สิทธิ์โมเดลวิซาร์ด
├── tests/
│   └── test_source_lineage.py      # [ใหม่]
└── __manifest__.py                 # [แก้] เพิ่ม data + version
```

---

## 7. โครงสร้างข้อมูล (Data Model)

### 7.1 ฟิลด์ใหม่บน `stock.picking`

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `od19_source_document` | Char (compute, store) | ต้นทางเชิงสัมพันธ์ที่เชื่อถือได้: ชื่อ SO/PO (ว่างถ้าไม่มีต้นทาง) — ใช้รายงาน/ตัวกรอง ไม่ผูกกับข้อความ `origin` |
| `od19_has_source` | Boolean (compute) | True เมื่อ `sale_id or purchase_id` — ใช้เป็นเงื่อนไข readonly ใน view |

> **ไม่สร้างฟิลด์เก็บใหม่ที่ซ้ำกับ `origin`** — `origin` ยังเป็นฟิลด์แสดงผลหลักที่ core ใช้; `od19_source_document` เป็น "ความจริงเชิงสัมพันธ์" สำหรับอ้างอิง

### 7.2 วิซาร์ด `od19.picking.assign.source` (Transient)

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `picking_id` | Many2one `stock.picking` | ใบเป้าหมาย |
| `allowed_source_type` | Selection (compute) | incoming → Purchase Order; outgoing → Sale Order |
| `source_id` | Many2one (dynamic `source_model`) | เอกสารต้นทาง; domain = partner เดียวกัน + state ถูกต้อง |
| `line_ids` | One2many `od19.picking.assign.source.line` | จับคู่ move ↔ บรรทัดต้นทาง (แสดงผล/ปรับได้) |
| `note` | Html | คำเตือนการทำงาน |

### 7.3 วิซาร์ดบรรทัด `od19.picking.assign.source.line` (Transient)

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `wizard_id` | Many2one | ผูกวิซาร์ด |
| `move_id` | Many2one `stock.move` | move ปลายทาง |
| `product_id` | Many2one `product.product` | readonly |
| `qty` | Float | จำนวน |
| `source_line_id` | Many2one (dynamic) | บรรทัด SO/PO ที่จับคู่ (auto-match ด้วย product) |

---

## 8. ส่วนติดต่อผู้ใช้ (UI)

### 8.1 ฟอร์มใบรับ/ใบส่ง (`stock.picking`)

- **ล็อก `origin`**: เพิ่ม `readonly` ใน view เฉพาะเมื่อ `od19_has_source` → `readonly="state in ['cancel','done'] or od19_has_source"`
  - ใบที่คลังสร้างเอง (ไม่มีต้นทาง) → ยังแก้ได้อิสระ
- **แสดงต้นทางเชิงสัมพันธ์**: เพิ่มฟิลด์ `od19_source_document` แบบ `optional="hide"` ใกล้ `origin` เพื่อให้เห็น "ความจริง"
- **ปุ่ม** `ผูกเอกสารต้นทาง / Assign Source`:
  - แสดงเฉพาะ `state not in ('done','cancel')` และยังไม่มีต้นทาง (`not od19_has_source`)
  - เปิดวิซาร์ด (target=new)

### 8.2 วิซาร์ดผูกต้นทาง

- เลือกชนิด (จาก `allowed_source_type`) → เลือกเอกสารต้นทาง (domain partner+state)
- ตารางจับคู่ move ↔ บรรทัดต้นทาง (auto-match ด้วย product)
- ปุ่ม `ผูกต้นทาง / Assign` → เรียก `action_assign`

---

## 9. ลำดับการทำงาน (Data Flow)

### 9.1 ชั้น 1 — origin integrity (passive)

```
สร้างใบรับ/ใบส่งจาก SO/PO (core)
→ core เติม origin = ชื่อ SO/PO (F3)
→ od19_source_document (compute) = ชื่อ SO/PO จากลิงก์จริง
→ od19_has_source = True → ช่อง origin ถูกล็อกในฟอร์ม (แก้ไม่ได้)
```

### 9.2 ชั้น 2 — ผูกต้นทาง (active / opt-in)

```
คลังสร้างใบส่งเอง (ไม่มี sale_id) → work สุด → ต้องการผูกกับ SO
→ กด "ผูกเอกสารต้นทาง"
→ เลือก SO (partner เดียวกัน) → จับคู่ move ↔ SO line (auto ด้วย product)
→ กด "ผูกต้นทาง"
→ action_assign:
   outgoing: picking.sale_id = so
             (core inverse _set_sale_id → move_ids._reassign_sale_lines(so) → ผูก move ↔ sale_line_id)
   incoming: move.purchase_line_id = po_line (จับคู่ตาม product)
   เติม picking.origin เฉพาะเมื่อว่าง (ไม่ทับค่าที่มี)
→ กลับเข้าฟอร์ม: od19_has_source = True, origin ล็อก, ลิงก์พร้อมให้ดึงเข้า AR/AP
```

---

## 10. กติกาและการป้องกัน (Guards / Edge Cases)

| กรณี | การจัดการ |
|---|---|
| ใบที่คลังสร้างเอง ไม่มีต้นทาง | ไม่แตะเลย — `origin` แก้ได้, ปุ่มผูกโผล่ให้กดถ้าต้องการ (R5) |
| ใบที่ผูกแล้ว พนักงานพยายามแก้ `origin` | ล็อกในฟอร์ม (ชั้น 1) |
| `origin` มีค่าอยู่แล้วตอนผูก | **ไม่ทับ** — เติมเฉพาะเมื่อว่าง |
| ใบ `done`/`cancel` แล้ว | ซ่อนปุ่มผูก (คลังควรผูกก่อนปิดงาน) |
| เปลี่ยน partner ของใบ | domain ของเอกสารต้นทางกรองตาม partner ปัจจุบัน |
| ไม่มี SO/PO ที่ตรง partner | วิซาร์ดแสดงตารางว่าง + ข้อความอธิบาย |
| ใบรับหลายรอบต่อ PO 1 ใบ | ผูกได้ (ระดับ move ↔ po_line) |
| ของตีกลับ/คืน | จับคู่ไม่ครบ → ปล่อย move ที่ไม่ตรงไว้ (ไม่ error) |
| `sale_id` ตั้งให้ SO ที่ไม่ตรง partner | raise `UserError` (ตรวจ partner ให้ตรง) |

---

## 11. แผนการทดสอบ (Testing)

`tests/test_source_lineage.py`:

1. **ชั้น 1**
   - ใบส่งที่สร้างจาก SO → `od19_has_source = True`, `od19_source_document = SO name`
   - ใบที่สร้างเอง → `od19_has_source = False`
   - (view) เงื่อนไข readonly ตรง — ตรวจด้วย `fields_view_get`/arch ว่า contain condition
2. **ชั้น 2**
   - สร้างใบส่งเอง + ผูก SO → `picking.sale_id = so`, `move.sale_line_id` ถูกตั้ง, `origin` ถูกเติม
   - ผูกแล้ว `origin` มีค่าเดิม → ไม่ถูกทับ
   - ผูก SO ที่ partner ไม่ตรง → `UserError`
   - ผูก PO (incoming) → `move.purchase_line_id` ถูกตั้ง
   - ใบ done → เปิดวิซาร์ดไม่ได้
3. **การเชื่อมกับกลไกเดิม**
   - หลังผูกแล้ว ดึงเข้าใบแจ้งหนี้ผ่าน Sale Order ได้ (และผ่าน picking ได้) → ไม่มีบรรทัดซ้ำ

**เกณฑ์ผ่าน**: 0 failed / 0 error บน DB ทดสอบของ agent

---

## 12. การแบ่งเฟส (Phasing)

| เฟส | เนื้อหา |
|---|---|
| **รอบนี้** | ชั้น 1 (origin integrity) + ชั้น 2 (assign source wizard) + เทสต์ |
| ถัดไป | ชั้น 3 (sync `invoice_origin`) + ชั้น 4 (รายงาน/กันเบิ้ล) |

---

## 13. ความเสี่ยง (Risks)

| ความเสี่ยง | ระดับ | การบรรเทา |
|---|---|---|
| ล็อก `origin` กว้างเกินไป → รบกวนงานคลัง | กลาง | ล็อกเฉพาะเมื่อ `od19_has_source` — ใบ manual ไม่กระทบ |
| ตั้ง `sale_id` บนใบ `done` ทำ move เพี้ยน | กลาง | ซ่อนปุ่มเมื่อ `done`/`cancel`; ตรวจ partner ก่อนผูก |
| จับคู่ move ↔ SO line ผิดเมื่อสินค้าซ้ำ | กลาง | auto-match ด้วย product; ให้ผู้ใช้เห็นตารางก่อนยืนยัน |
| `origin` ที่มีอยู่ถูกทับ | ต่ำ | เติมเฉพาะเมื่อว่าง |
| ขัดหลัก "ไม่แตะ core" | ต่ำ | ใช้ `_inherit` + view inherit เท่านั้น |

---

## 14. การตัดสินใจที่รอผู้ใช้ยืนยัน (Open Decisions)

- **O1** ที่อยู่ของงาน: ต่อใน `od19_document_pull` (ตามเอกสารนี้) หรือแยกโมดูลใหม่ `od19_source_lineage`?
- **O2** ระดับการล็อก `origin`: ล็อกใน view อย่างเดียว (เบา) หรือเพิ่ม guard ระดับ `write()` ด้วย (หนักกว่า กันการ import)?
- **O3** ใบ `done` แล้ว ควรอนุญาตให้ผูกต้นทางย้อนหลังหรือไม่ (ค่าเริ่มต้นในเอกสารนี้: **ไม่อนุญาต**)?
