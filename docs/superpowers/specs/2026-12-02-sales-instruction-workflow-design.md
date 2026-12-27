# เอกสารวิเคราะห์และออกแบบ: Sales Instruction → Inventory/Admin Execution → Billing Instruction

- **วันที่:** 2026-12-02
- **Child spec ID:** W7-SALES-INSTRUCTION (Sales → Inventory → Accounting gateway)
- **โมดูลที่แตะ (แผน):** `od19_delivery_instruction` (**ใหม่**) + เชื่อมกับ `od19_billing_request`, `od19_sales_billing_evidence`, `od19_sales_oca_bridge_workflow`, `od19_sales_project_context` — **ไม่แตะ Odoo core**
- **สถานะ:** Proposed / รอตรวจ — **ยังไม่เริ่มโค้ด** (ตามข้อกำหนดผู้ใช้)
- **ผู้เกี่ยวข้อง:** ฝ่ายขาย · ฝ่ายคลัง/ADMIN · ฝ่ายบัญชี (AR) · จัดซื้อ (นำเข้า) · ไอที
- **Canonical path:** `docs/superpowers/specs/2026-12-02-sales-instruction-workflow-design.md`

---

## 0. บทสรุปผู้บริหาร (Executive Summary)

ข้อกังวลหลักของผู้ใช้คือ กระบวนการจริงของบริษัทมี **"คำสั่งดำเนินงานจาก Sales"** ที่ปัจจุบันส่งด้วยวาจา/โทร/แสตมป์บน SO แล้วให้ ADMIN ตีความเอง — ระบบยังไม่มีเอกสารรองรับ

ผลการตรวจสอบระบบปัจจุบัน (ดู §1) สรุปได้ว่า **แนวคิด A–E ที่ผู้ใช้ต้องการ แยกตามสถานะ "มีอยู่แล้ว/ยังขาด" ดังนี้:**

| แนวคิด | ความหมาย | สถานะในระบบปัจจุบัน | ข้อสรุป |
|---|---|---|---|
| **A. Customer Order** | ใบสั่งซื้อลูกค้า (Quotation → SO) | ✅ มี = `sale.order` (native) | reuse |
| **B. Sales Instruction** (Delivery Instruction) | คำสั่งจาก Sales ไป ADMIN ว่าส่งอะไร/เท่าไร/เมื่อไร/บางส่วน | ❌ **ยังไม่มี** — เป็น **ช่องว่างจริง (the gap)** | **สร้างใหม่ (โมดูลเดียว)** |
| **C. Inventory / Fulfillment Execution** | การหยิบ/ส่งจริงของคลัง | ✅ มี = `stock.picking` (native) + โมดูลคลัง od19 เดิม | reuse + ต่อยอด |
| **D. Billing Instruction** | คำสั่งเปิดบิลจากผู้มีสิทธิ์ไปบัญชี | ✅ **มีแล้ว** = `od19.billing.request` | reuse (ห้ามสร้างซ้ำ) |
| **E. Accounting Execution** | บัญชีออกใบกำกับจากคำสั่ง | ✅ มี = `action_create_invoice()` ใน `od19.billing.request` → `account.move` | reuse |

> **ข้อสรุปสำคัญที่สุด:** สิ่งที่ต้องสร้างใหม่มี **เพียงชั้นเดียว** คือ **Delivery Instruction (B)** ส่วน D/E (Billing Instruction/Accounting Execution) **มีอยู่แล้ว**เป็น `od19.billing_request` และห้ามสร้างซ้ำ — งานนี้จึงเป็นการ **เติมช่องว่าง B + เชื่อม B→C→D** ให้ครบวง ไม่ใช่การรื้อทั้งระบบ

---

## 1. Current Workflow Analysis (วิเคราะห์ระบบปัจจุบัน)

### 1.1 กระบวนการไหลปัจจุบัน (As-Is)

```
[1] Quotation  (sale.order: draft → sent)
        │  ลูกค้ายืนยัน
        ▼
[2] Sales Order (sale.order: state = 'sale')
        │  ← ณ จุดนี้ Odoo สร้าง stock.picking (ใบส่งของ) ให้ "เต็มจำนวนทุกบรรทัด" อัตโนมัติ
        ▼
[3] ADMIN/คลัง เห็นใบส่งของใน Warehouse แล้วหยิบ/ส่ง
        │  (ส่งบางส่วนได้ด้วยกลไก Backorder ของ Odoo)
        ▼
[4] แจ้งบัญชี "เปิดบิล" — ปัจจุบันใช้ mail.activity + พิมพ์ข้อความ/ก๊อปปี้รายการ
        │  (หรือสร้างคำขอผ่าน od19_billing_request ถ้ามีการใช้งาน)
        ▼
[5] บัญชีออกใบกำกับ (account.move) ตาม invoice_policy (order/delivery)
```

### 1.2 องค์ประกอบของระบบที่มีอยู่แล้ว (จาการตรวจโค้ดจริง)

| องค์ประกอบ | โมเดล/กลไก | บทบาทปัจจุบัน |
|---|---|---|
| ใบสั่งขาย | `sale.order`, `sale.order.line` | Customer Order (A) |
| ปริมาณต่อบรรทัด | `qty_delivered`, `qty_to_deliver`, `qty_invoiced`, `qty_to_invoice`, `invoice_status`, `move_ids` (`sale_stock`) | ติดตาม partial ได้ในระดับบรรทัดแล้ว |
| ใบส่งของ | `stock.picking` / `stock.move` (`sale_line_id`, `group_id`) | Inventory Execution (C) + Backorder = ส่งบางส่วน |
| **แสตมป์บน SO** | `od19_sales_confirm_stamp` (`stamp_date`, `stamp_code`, `confirmed_by_id`) | **ร่องรอยของปัญหา**: เป็นเพียงตราพิมพ์ "CONFIRMED" บนรายงาน **ไม่ใช่คำสั่ง** |
| **คำสั่งเปิดบิล** | `od19_billing_request` (`draft→submitted→invoiced`, partial, evidence gate, Billing Queue) | **Billing Instruction (D) + Accounting Execution (E) = มีแล้ว** |
| หลักฐานการวางบิล | `od19_sales_billing_evidence` (`od19.billing.evidence`, `od19_billing_readiness_state`) | Gate ก่อนเปิดบิล |
| Bridge OCA ขาย | `od19_sales_oca_bridge_workflow` (`waiting_approval`, tier validation, bridge `sale_delivery_state`) | อนุมัติ SO + สถานะส่งแบบ OCA |
| ควบคุมงานคลัง | `od19_inventory_execution_control` (backdate, FIFO+Lot, valuation by lot) | **ควบคุม execution — ไม่มีแนวคิด "คำสั่งส่ง"** |
| ใบเบิกสินค้าภายใน | `od19_goods_issue` (บน OCA `stock.request.order`) | เบิก **ภายใน** (ไม่ใช่ส่งลูกค้า) — มี pattern เลขรันต่อแผนกที่ reuse ได้ |
| ขนส่ง/ป้าย/ของแถม | `od19_transportation`, `od19_delivery_label`, `od19_stock_picking_features` | งานคลังปลายน้ำ |

### 1.3 ช่องว่าง (Gap) ที่ชัดเจน

| # | ปัญหา | ผลกระทบ | หลักฐานในระบบ |
|---|---|---|---|
| G1 | **ไม่มีเอกสาร "คำสั่งส่งของ" แยกจากใบส่งของ** | Sales ตัดสินใจเชิงพาณิชย์ (ส่งอะไร/เท่าไร/รอบไหน) ไม่ถูกบันทึกเป็นเอกสาร | grep ทั้ง repo ไม่พบโมเดล instruction/delivery instruction ใด ๆ |
| G2 | Odoo สร้างใบส่งของ **เต็มจำนวนทุกบรรทัด** ทันทีที่ยืนยัน SO | ADMIN ต้องตีความเองว่าจะส่งเท่าไร — ขัดหลัก "Availability ≠ Authorization" | พฤติกรรม native `sale_stock` |
| G3 | Sales แก้/สั่งด้วยวาจา/แสตมป์ | Trace ไม่ได้ว่า "ใครสั่ง สั่งเมื่อไร สั่งอะไร" | `od19_sales_confirm_stamp` เป็นแค่ตราพิมพ์ |
| G4 | ไม่มีที่ติดตาม "คำสั่งถึงไหน" แบบรวมศูนย์ | Sales ต้องถาม ADMIN | ไม่มี state/workspace ฝั่งคำสั่งส่ง |
| G5 | ฝั่งบัญชี **แก้แล้ว** (มี Billing Queue) แต่ไม่มี "ต้นน้ำ" ที่ป้อนข้อมูลให้ | บัญชีอาจได้ Billing Request ที่ไม่มีบริบทการส่งที่อ้างอิงได้ | `od19_billing_request` มีอยู่ แต่ยังไม่ผูกกับคำสั่งส่ง |

> **หมายเหตุสำคัญ:** G2 คือเหตุผลที่ผู้ใช้ยืนยันว่า **"Stock Available ไม่ได้แปลว่า Sales อนุญาตให้ส่งแล้ว"** — การมีสินค้า/มีสต็อกต้องเป็น "ข้อมูล" ไม่ใช่ "การอนุมัติ"

### 1.4 หลักการที่ระบบใหม่ต้องยึด (ตามที่ผู้ใช้กำหนด)

- **Availability is information. Delivery Instruction is authorization.**
- ห้ามให้ระบบเดา intent ของ Sales จาก Stock Availability
- Delivery ≠ Billing โดยอัตโนมัติ
- ต้อง Trace กลับไปยัง Sales Order ได้เสมอ

---

## 2. Proposed Workflow (กระบวนการที่เสนอ)

### 2.1 หลักการแยก 5 แนวคิด (A–E)

```
A. CUSTOMER ORDER (sale.order)
   Sales สร้าง/ยืนยัน SO — บันทึกสิ่งที่ "ลูกค้าสั่ง"
        │
        │  Sales ตัดสินใจเชิงพาณิชย์ (ไม่เกี่ยวกับสต็อก)
        ▼
B. SALES / DELIVERY INSTRUCTION (od19.delivery.instruction)   ← ชั้นใหม่ (ช่องว่างที่เติม)
   Sales สร้าง "คำสั่งส่ง" เป็นรอบ ๆ ได้ (partial, หลายรอบ)
   ระบุ: จะส่งบรรทัดใด จำนวนเท่าไร เมื่อไร หมายเหตุ/คำสั่งพิเศษ
        │  (Submitted → Received โดย ADMIN)
        ▼
C. INVENTORY / FULFILLMENT EXECUTION (stock.picking + Backorder)
   ADMIN รับคำสั่ง → เตรียมหยิบ/ส่งตามจำนวนที่สั่ง → ลงผลจริง (Actual)
   ADMIN ไม่ต้องตีความ — ทำงานตาม Instruction
        │  (ส่งเสร็จ → ระบบ trace Actual กลับเข้า Instruction และ SO line)
        │
        │  เมื่อถึงเงื่อนไข Billing (Sales/ผู้มีสิทธิ์ตัดสินใจ)
        ▼
D. BILLING INSTRUCTION (od19.billing.request)                  ← มีอยู่แล้ว (reuse)
   Sales/คลัง สร้างคำขอเปิดบิล อ้างอิง SO/picking + หลักฐาน (partial ได้)
        │  (Submitted → บัญชีรับ)
        ▼
E. ACCOUNTING EXECUTION (account.move)
   บัญชีตรวจ + ออกใบกำกับ/บิล จาก Billing Request
```

### 2.2 ลำดับการทำงานจริง (To-Be) — รวมกรณี Partial หลายรอบ

```
Quotation ─confirm→ Sales Order
                       │
        ┌──────────────┴───────────────────────────────┐
        │  รอบที่ 1                                     │  รอบที่ 2 (ภายหลัง)
        ▼                                               ▼
  Delivery Instruction #1                         Delivery Instruction #2
   • A: 5   (จาก 10)                               • A: 5   (จาก 10)
   • B: 2   (จาก 5)                                • B: 3   (จาก 5)
   • C: ไม่ส่งรอบนี้                                • C: 3   (จาก 3)
        │ submitted → received                          │ submitted → received
        ▼                                               ▼
  stock.picking (Out) #1 → ส่ง 7 รายการ            stock.picking (Out) #2 → ส่งครบ
        │ done                                          │ done
        ▼                                               ▼
  Sales/คลังสร้าง Billing Request (partial)        Billing Request (ส่วนที่เหลือ)
        ▼                                               ▼
  account.move (AR)                                account.move (AR)
```

### 2.3 ประโยชน์เชิงกระบวนการ

| ก่อน (As-Is) | หลัง (To-Be) |
|---|---|
| Sales บอก → ADMIN จำ/ตีความ → ดำเนินการ → บอกบัญชี | Sales สร้าง Structured Instruction → ADMIN Execute → ระบบ Trace Actual |
| ADMIN อ่าน SO แล้วเดาว่าจะส่งอะไร | ADMIN เห็น "คำสั่ง" ชัดเจนว่าต้องทำอะไร |
| บัญชีถูกบอกปากเปล่า | บัญชีได้ Billing Request ที่อ้างอิงได้ใน Billing Queue |
| ตรวจสอบย้อนหลังไม่ได้ | ทุกอย่าง trace ได้ถึง SO line |

---

## 3. Role & Responsibility Matrix (RACI)

| กิจกรรม | Sales | ADMIN/คลัง | บัญชี | ระบบ |
|---|---|---|---|---|
| สร้าง Quotation / ยืนยัน SO | **R/A** | I | – | – |
| ตัดสินใจ "ส่งอะไร/เท่าไร/เมื่อไร" | **R/A** | C | – | – |
| สร้าง Delivery Instruction | **R/A** | I | – | – |
| รับทราบคำสั่ง (Received) | C | **R/A** | – | – |
| เตรียมหยิบ/ส่งจริง (Preparing/Execution) | I | **R/A** | – | – |
| บันทึก Actual ที่ส่ง + Backorder | I | **R/A** | – | **R** (คำนวณ qty) |
| ตัดสินใจเปิดบิล (Billing Instruction) | **R** | C | A | – |
| สร้าง Billing Request | **R** | R | C | – |
| ตรวจสอบ/ออกใบกำกับ | I | I | **R/A** | – |
| ปฏิบัติตาม SoD (แยกหน้าที่) | – | – | – | **บังคับ** |

> A = Accountable, R = Responsible, C = Consulted, I = Informed

**หลักการ:**
- Sales = **Commercial Decision / Instruction Owner**
- ADMIN/Inventory = **Fulfillment / Operational Executor**
- Accounting = **Billing / Accounting Control and Execution**
- ADMIN **ไม่ตัดสินใจเอง** จาก Stock Availability
- Accounting **ไม่ต้องถามย้อนกลับ** — เห็นคำสั่งในคิว

---

## 4. Sales Instruction Concept (แนวคิดและเหตุผลการเลือกโซลูชัน)

### 4.1 ทางเลือกที่พิจารณา (Reuse-first ตามที่ผู้ใช้กำหนด)

| ทางเลือก | ใช้ของเดิม | ข้อดี | ข้อเสีย / เหตุที่ **ไม่เลือก** |
|---|---|---|---|
| **Opt.1** ใช้ native `stock.picking` เป็นตัวคำสั่ง | ✅ | ไม่สร้างโมเดล | เบลอ "การอนุมัติ" กับ "การดำเนินการ"; picking ถูกสร้างอัตโนมัติเต็มจำนวน; ADMIN เป็นเจ้าของ ไม่ใช่ Sales; ไม่มีที่เก็บคำสั่งพิเศษ/assignment/priority |
| **Opt.2** ใช้ OCA `stock.request.order` (แบบ `od19_goods_issue`) | ✅ | มี state draft→open→done, สร้าง move ได้, มี pattern เลขรันต่อแผนก | เป็น "คำขอเบิกภายใน" (internal) — ผูกกับ `od19_goods_issue` แล้ว; ไม่ผูกกับ `sale.order.line` โดยธรรมชาติ; reuse จะสร้าง semantic conflict (เบิก vs ส่งลูกค้า) |
| **Opt.3** ใช้ `sale.order` + ฟิลด์บน SO (ต่อยอดแสตมป์) | ✅ | ไม่มีโมเดลใหม่ | ไม่รองรับหลายรอบ; แก้ SO ซ้ำ ๆ ทำลาย SO เป็นเอกสารลูกค้า; trace/audit หลายรอบทำได้ยาก |
| **Opt.4 (เลือกใช้)** โมเดลใหม่ `od19.delivery.instruction` (header+line) ที่ **link กับ `sale.order.line` และสร้าง/ผูก `stock.picking`** | – | เป็นของ Sales, แยกจาก execution, หลายรอบ, partial, audit ครบ, ผูกกับของเดิมทุกชั้น | ต้องสร้างโมดูลใหม่ 1 ตัว (แต่เล็ก — reuse ทุกอย่างที่เหลือ) |

### 4.2 เหตุผลการตัดสินใจ

เลือก **Opt.4** เพราะความต้องการ "คำสั่งของ Sales ที่แยกจากใบส่งของ + หลายรอบ + audit" ไม่สามารถรองรับได้ด้วยของเดิมโดยไม่บิดความหมายของ picking / stock request (ซึ่งจะไปขัดหลัก authorization ≠ execution)

งานนี้ **reuse 100%** ของชั้น C, D, E และ native qty tracking — เพิ่มเฉพาะชั้น B

### 4.3 คอนเซปต์โมเดล (ร่าง)

- **`od19.delivery.instruction`** (header) — เอกสารคำสั่ง 1 ใบ = 1 รอบการส่ง
- **`od19.delivery.instruction.line`** (lines) — 1 บรรทัดต่อ `sale.order.line`
- เอกสารผูกกลับ SO ได้เสมอผ่าน `sale_order_id` และบรรทัดผูกผ่าน `sale_line_id`

*(รายละเอียดฟิลด์ดู §12)*

---

## 5. Delivery vs Billing Flow

### 5.1 หลักการ: Delivery ≠ Billing

ระบบ **ห้าม** ตั้งสมมติฐานว่า "ส่ง = เปิดบิล" ต้องมี **2 แกนอิสระ**:
- **แกน Delivery** = `od19.delivery.instruction` → `stock.picking`
- **แกน Billing** = `od19.billing.request` → `account.move`

และ Sales กำหนด **"เจตนาด้านบิล"** (billing intent) ไว้บนบรรทัดคำสั่ง เพื่อบอกว่าจะเปิดบิลแบบไหน — **แต่ไม่สร้างบิลอัตโนมัติ**

### 5.2 Scenario Matrix (8 กรณีตามที่ผู้ใช้กำหนด)

| # | Scenario | Delivery Instruction | Billing Intent | หมายเหตุระบบ |
|---|---|---|---|---|
| 1 | ส่งทั้งหมด + เปิดบิลทั้งหมด | ส่งครบทุกบรรทัด | bill_on_complete | ปกติ |
| 2 | ส่งบางส่วน + เปิดบิลบางส่วน | partial | bill_on_delivered | partial ทั้ง 2 แกน |
| 3 | ส่งบางส่วน แต่ Billing ต่างออกไป | partial | bill_now / bill_hold | Sales ระบุเจตนาเอง |
| 4 | ส่งหลายรอบ | หลาย Instruction | bill ต่อรอบ หรือรวมรอบ | trace หลายรอบ |
| 5 | สินค้าบางรายการยังมาไม่ครบ | ส่งเฉพาะที่พร้อม | bill_on_complete (hold รายการที่เหลือ) | ดู §7 |
| 6 | นำเข้ารอสินค้า | ยังไม่ส่ง / รอของ | hold | availability = information |
| 7 | นำเข้าได้บางส่วน | ส่งบางส่วน | bill_on_delivered | partial |
| 8 | รอคำสั่ง Sales ก่อนทำต่อ | ส่งบางส่วน แล้วหยุด (On Hold) | hold | Sales เป็นผู้ปลดล็อก |

### 5.3 ฟิลด์ "เจตนาด้านบิล" (Billing Intent) ต่อบรรทัด

| ค่า | ความหมาย |
|---|---|
| `bill_on_delivered` | เปิดบิลเมื่อส่งบรรทัดนี้ (ตามจำนวนที่ส่งจริง) |
| `bill_on_complete` | เปิดบิลเมื่อส่งบรรทัดนี้ครบ |
| `bill_now` | เปิดบิลได้เลย (เช่น วางบิลล่วงหน้า) — **ต้องมีหลักฐาน/สิทธิ์ตาม §5.4** |
| `bill_hold` | ยังไม่เปิดบิล — รอ Sales |

> Billing Intent เป็น **"ข้อมูลเจตนา"** เท่านั้น ไม่ trigger การสร้างบิล — ผู้ใช้ (Sales/บัญชี) ต้องกดสร้าง `od19.billing.request` เอง (คงหลัก "No instruction, no billing")

### 5.4 การเชื่อมกับ `od19_billing_request` (ของเดิม)

- Delivery Instruction **ไม่สร้าง** Billing Request อัตโนมัติ เพื่อกันการ "เดาเจตนา"
- ให้ **ปุ่มอำนวยความสะดวก** "สร้าง Billing Request จากคำสั่งนี้" (prefill บรรทัด/จำนวน/หลักฐานจาก picking ที่ done) — ผู้ใช้ยังต้องกดยืนยัน
- `od19.billing.request` คง guard เดิม (`qty_already_requested`, `remaining_to_bill`) — ไม่แก้ตรรกะการกันเปิดซ้ำ

---

## 6. Partial Delivery Design

### 6.1 นิยามปริมาณ (ตรวจกับ Data Model จริงแล้ว)

> ผู้ใช้กำหนดให้ "ตรวจสอบความหมายของแต่ละ Quantity กับ Data Model จริงก่อน Implementation" — ผลการตรวจสอบ:

| ปริมาณ | ความหมาย | ที่มาในระบบ (verified) | สูตร |
|---|---|---|---|
| **Ordered Quantity** | จำนวนที่ลูกค้าสั่ง | `sale.order.line.product_uom_qty` | – |
| **Instruction Quantity** | จำนวนที่ "คำสั่งรอบนี้" ให้ส่ง | ฟิลด์ใหม่ `od19.delivery.instruction.line.qty_instructed` | – |
| **Previously Instructed Quantity** | จำนวนที่เคยสั่งส่งไปแล้วในรอบก่อน ๆ | compute จาก instruction line อื่น (state active) | `Σ qty_instructed` ของ instruction ก่อนหน้า |
| **Delivered Quantity** | จำนวนที่ส่งจริงแล้ว | `sale.order.line.qty_delivered` (**native**, compute จาก stock moves) | – |
| **Remaining Quantity** | จำนวนที่ยังเหลือให้สั่งส่งได้ | compute | `product_uom_qty − previously_instructed − qty_instructed` (รอบนี้) |
| **To-Deliver (native)** | ยังต้องส่ง (อ้างอิง) | `sale.order.line.qty_to_deliver` (**native** = `product_uom_qty − qty_delivered`) | – |

> **ข้อจำกัดที่ต้องระวัง:** `qty_delivered` (native) นับตามที่ **ส่งจริง** ส่วน `previously_instructed` นับตามที่ **สั่ง** — ทั้งสองไม่เท่ากันได้ (สั่งแล้วยังไม่ส่ง) จึงต้องแยกฟิลด์ชัดเจน **ห้ามใช้แทนกัน**

### 6.2 ตัวอย่าง (ตามโจทย์ผู้ใช้ — illustrative)

SO: A=10, B=5, C=3

| รอบ | Instruction | A | B | C |
|---|---|---|---|---|
| #1 | (จาก 10/5/3) | 5 | 2 | 0 |
| #2 | (remaining 5/3/3) | 5 | 3 | 3 |
| **รวม** | | 10 | 5 | 3 ✅ |

- หลัง #1: remaining = A:5, B:3, C:3
- ระบบ **บล็อก** หากกรอกเกิน remaining (ดู §9)

### 6.3 จำนวนมากกว่า 1 Delivery ต่อ 1 SO

- 1 SO → N Delivery Instruction (หลายรอบ) → N `stock.picking` (ผ่าน Backorder mechanism)
- ทุก instruction trace กลับ SO เดียวกันได้

---

## 7. Imported Goods Scenario (กรณีสินค้านำเข้า)

### 7.1 หลักการ

> **"Availability is information. Delivery Instruction is authorization."**

- การที่สินค้ามาถึง/มีสต็อก **ไม่** แปลว่าระบบได้รับคำสั่งให้ส่ง
- ระบบแสดง **Supply Readiness** เป็นข้อมูลประกอบ (read-only) ให้ Sales/ADMIN เห็น **แต่ไม่ใช้เป็นตัวตัดสินใจแทน Sales**

### 7.2 Supply Readiness (ข้อมูลประกอบ)

แสดงบน Instruction line และ SO line (compute, read-only):

| ฟิลด์ (ร่าง) | ความหมาย | ที่มา |
|---|---|---|
| `od19_supply_on_hand_qty` | สต็อกพร้อมใช้ | `stock.quant` (available) |
| `od19_supply_incoming_qty` | จำนวนที่กำลังเข้า (จัดซื้อ/นำเข้า) | incoming `stock.picking`/PO ที่ผูก SO (procurement group) |
| `od19_supply_expected_date` | วันที่คาดว่าของจะถึง | scheduled date ของ incoming picking / PO line |

### 7.3 พฤติกรรม (Business Rule)

| สถานการณ์ | ระบบทำอะไร |
|---|---|
| สต็อกพร้อม ≥ ที่จะสั่ง | แสดงข้อมูล "พร้อม" — Sales ยังต้องกดสั่งเอง |
| สต็อกไม่พอ / ของยังไม่ถึง | **เตือน (soft warning)** ตอน Submit — ไม่บล็อก (Sales override ได้) |
| นำเข้าได้บางส่วน | Sales สั่งบางส่วนได้ตามที่พร้อม + เก็บส่วนที่เหลือเป็น remaining |
| ต้องการบังคับห้ามสั่งเกินสต็อก | เปิด Business Rule (configurable) ให้เป็น hard block — **ค่าเริ่มต้น = soft warn** |

> **ค่าเริ่มต้น (default) = เตือนเท่านั้น** เพราะหลักการคือ Availability เป็นข้อมูล ไม่ใช่ข้อห้ามเชิงพาณิชย์ (Sales อาจส่งของที่ยังไม่ถึงได้ตามข้อตกลงกับลูกค้า)

### 7.4 การผูกกับฝั่งจัดซื้อ

- ใช้ `od19_purchase_procurement_core` (มีอยู่) และ procurement group ของ `sale_stock` เพื่อเชื่อม incoming supply กับ SO line
- ไม่สร้างกลไก procurement ใหม่ — แค่อ่านสถานะมาแสดง

---

## 8. State / Transition Design

### 8.1 States (กระชับ — ตามหลัก "อย่าเพิ่ม state เกินจำเป็น")

| State | ความหมาย | ใครทำให้เกิด | หมายเหตุ |
|---|---|---|---|
| `draft` | Sales กำลังร่างคำสั่ง | Sales | แก้ได้อิสระ |
| `submitted` | Sales ส่งคำสั่งให้ ADMIN แล้ว | Sales | ล็อกจำนวน (ดู §10) |
| `received` | ADMIN รับทราบคำสั่ง | ADMIN | บันทึกผู้รับ/เวลา |
| `in_progress` | กำลังเตรียม/หยิบ/ส่ง | ADMIN | derived จาก picking state |
| `partially_completed` | ส่งเสร็จบางบรรทัด/บางส่วน | ระบบ (เมื่อ picking done บางส่วน) | ยังมี remaining |
| `completed` | ส่งครบตามคำสั่ง | ระบบ / ADMIN | ปิดรอบ |
| `on_hold` | พักคำสั่ง (รอของ/รอลูกค้า/รอคำสั่งเพิ่ม) | Sales/ADMIN | เหตุผลบังคับ |
| `cancelled` | ยกเลิกคำสั่ง | Sales | เหตุผลบังคับ + เก็บประวัติ |

> **ตัดออกโดยเจตนา:** "Preparing" / "Ready" (ตามที่ผู้ใช้ยกตัวอย่าง) **ไม่แยกเป็น state ของ instruction** เพราะซ้ำซ้อนกับ `stock.picking.state` — แสดงเป็น derived/read-only จาก picking แทน เพื่อไม่เพิ่ม state โดยไม่มีประโยชน์
> **คงไว้:** `received` เพราะผู้ใช้ต้องการ trace "ใครรับคำสั่ง" แต่ใช้ฟิลด์ `received_by_id`/`received_at` + การเปลี่ยน state (มีร่องรอยอยู่ดี)

### 8.2 Transitions

| From → To | Action | ผู้มีสิทธิ์ | Side effect |
|---|---|---|---|
| `draft → submitted` | `action_submit()` | Sales | validate (§9), สร้าง activity แจ้ง ADMIN, ล็อก qty |
| `submitted → received` | `action_receive()` | ADMIN | บันทึก `received_by_id`, `received_at` |
| `received → in_progress` | `action_start()` / auto | ADMIN | เตรียม picking/move |
| `in_progress → partially_completed` | auto (picking partial done) | ระบบ | คำนวณ actual/remaining |
| `in_progress/partially → completed` | auto หรือ `action_complete()` | ระบบ/ADMIN | ปิดรอบ |
| ใด ๆ → `on_hold` | `action_hold(reason)` | Sales/ADMIN | เหตุผลบังคับ |
| `on_hold → received/in_progress` | `action_resume()` | Sales | ปลดล็อก |
| `draft/submitted/received → cancelled` | `action_cancel(reason)` | Sales | เหตุผลบังคับ |
| `cancelled → draft` | `action_reset_draft()` | Sales | เมื่อยังไม่เริ่ม execute |

> การเปลี่ยน state ทั้งหมดมี `mail.thread` tracking + audit log (§10)

---

## 9. Validation Matrix (เมทริกซ์การตรวจสอบ)

หลักการ: **Workflow Required** — ปล่อยว่างได้ตอน Draft แต่ต้องครบก่อน Submit

| ข้อมูล | Draft | Submit | หมายเหตุ / ข้อความแจ้ง |
|---|---|---|---|
| Sales Order | บังคับ | บังคับ | เลือก SO (state = sale/confirmed) |
| Customer | auto จาก SO | – | related |
| Instruction Date | auto (วันนี้) | – | – |
| Requested Delivery Date | ว่างได้ | **บังคับ** | ต้องระบุวันต้องการส่ง |
| อย่างน้อย 1 บรรทัดที่ `qty_instructed > 0` | ว่างได้ | **บังคับ** | "ต้องมีรายการที่สั่งส่งอย่างน้อย 1 รายการ" |
| `qty_instructed > 0` ต่อบรรทัด | บังคับเมื่อมีบรรทัด | บังคับ | – |
| `qty_instructed ≤ remaining` | v | v | "จำนวนเกินยอดคงเหลือ (เหลือ X)" |
| Responsible Salesperson | auto (SO) | – | – |
| Assigned ADMIN | ว่างได้ | ว่างได้ (assign ทีหลังได้) | ถ้ามี → แจ้งตรง |
| Delivery Address/Contact | default จาก SO | ว่างได้ | override ได้ |
| Remark / Delivery Instruction | ว่างได้ | ว่างได้ | – |
| Cancellation / Hold reason | – | – | บังคับ**เฉพาะ**ตอน cancel/hold |
| จำนวนเกิน supply (นำเข้า) | – | **soft warn** (default) | เตือนแต่ไม่บล็อก (§7.3) |

### 9.1 Guards (เชิงเทคนิค)

1. `qty_instructed ≥ 0` และถ้า `> 0` ต้องมี `sale_line_id`
2. `previously_instructed + qty_instructed ≤ product_uom_qty` (ระดับ SO line)
3. ห้ามสร้าง instruction จาก SO ที่ยังไม่ยืนยัน
4. ห้ามแก้ `qty_instructed` เมื่อ state ≥ `submitted` (ต้อง revise/cancel — ดู §10)
5. ต้องมี line ที่ `qty_instructed > 0` อย่างน้อย 1 บรรทัดก่อน submit
6. product ที่ไม่ใช่ storable (service) → ต้องมี `delivery` policy ที่เหมาะสม หรือ flag ว่าส่งเป็น service (ไม่ผ่าน picking)

---

## 10. Audit Trail Design

### 10.1 ฟิลด์ร่องรอย (Traceability) ที่ต้องตอบได้

| คำถาม | กลไก |
|---|---|
| ใครเป็นผู้สั่ง | `create_uid` + `salesperson_id` |
| สั่งเมื่อใด | `create_date` + `instruction_date` |
| สั่งอะไร / จำนวนเท่าใด | `line_ids` + `qty_instructed` |
| ใครรับคำสั่ง | `received_by_id` + `received_at` |
| ดำเนินการถึงไหน | `state` + linked `stock.picking.state` |
| ส่งจริงเท่าใด | `sale.order.line.qty_delivered` + actual ต่อ line |
| คงเหลือเท่าใด | `remaining_qty` (compute) |
| มีการแก้ไขคำสั่งหรือไม่ / แก้จำนวนอะไร | **revision log** (ดู §10.2) |
| มี Billing Instruction หรือไม่ / บัญชีถึงไหน | link `od19.billing.request` + its state |

### 10.2 กลไก Audit

1. **`mail.thread` + `tracking=True`** บนทุกฟิลด์สำคัญ (state, qty, dates, responsible, billing_intent) → ได้ `mail.tracking.value` อัตโนมัติ
2. **Revision (ของเดิม):** ใช้ OCA `base_revision` / `sale_order_revision` (มีอยู่และถูก bridge ผ่าน `od19_sales_oca_bridge_workflow`) หรือ snapshot แบบเดียวกับ `od19.sc.revision` — เก็บ "previous instruction"
3. **Change Log model (ร่าง):** `od19.delivery.instruction.change` เก็บ (instruction_id, user, datetime, field, old→new, reason) สำหรับการแก้จำนวน/ยกเลิก — เฉพาะเมื่อจำเป็นต้องมี reason

### 10.3 Control: การแก้ไขหลัง ADMIN เริ่มดำเนินการแล้ว

> ผู้ใช้ระบุ: "ต้องออกแบบ Control ให้ชัดเจนว่าจะแก้ไขได้หรือไม่ หรือต้อง Cancel / Revise Instruction เดิม"

**ข้อกำหนด (เสนอ):**

| ช่วง state | แก้ `qty_instructed` | วิธี |
|---|---|---|
| `draft` | ✅ แก้ได้อิสระ | – |
| `submitted` | ❌ แก้ไม่ได้ | ต้อง **Revise**: `action_cancel()` คำสั่งเดิม → สร้าง instruction ใหม่ (trace "previous") |
| `received` / `in_progress` | ❌ แก้ไม่ได้ | ต้อง **Cancel หรือ Revise** (พร้อมเหตุผล) — ระบบเก็บประวัติทั้งสองใบ |
| `partially_completed` | ❌ แก้ไม่ได้ | สร้าง **instruction รอบใหม่** สำหรับส่วนที่เหลือ |
| `completed` / `cancelled` | 🔒 ล็อกถาวร | อ่านได้อย่างเดียว |

- **Revise** = สร้างคำสั่งใหม่ที่ link `previous_instruction_id` เพื่อรักษาสาย trace
- ทุกการ cancel/revise มี `reason` บังคับ + ลง `mail.thread`
- **ค่าเริ่มต้น:** หลัง `received` ห้ามแก้จำนวนเด็ดขาด (กัน ADMIN งง/ของออกผิด) — ต้อง Revise เท่านั้น

---

## 11. UI/UX Mockup (ภาพร่างหน้าจอ)

> เป้าหมาย: Sales ไม่ต้องออกจาก SO ไปสร้างข้อมูลซ้ำหลายหน้าจอ; ADMIN มี Workspace ของตนเอง; บัญชีมีคิว

### 11.1 บนหน้ารูปแบบ Sale Order (แท็บใหม่ "Delivery & Billing")

```
┌─ SO2026-00012 · บริษัท ก. · ฿1,250,000 ─────────────────── [Quotation][Confirm] ─┐
│ [Order Lines] [Delivery & Billing] [Other Info]                                   │
├──────────────────────────────────────────────────────────────────────────────────┤
│ สถานะรวม:  Order ✅  →  Delivery 🔵 ส่งบางส่วน (7/18)  →  Billing ⚪ ยังไม่เปิดบิล │
├── Delivery Instructions ──────────────────────────────────────────────────────[+ สร้างคำสั่ง]─┐
│ เลขที่          │ วันที่สั่ง │ กำหนดส่ง │ ผู้สั่ง  │ ผู้รับ │ สถานะ            │ ส่งจริง  │ Actions │
│ DI/2026/0007    │ 01/12     │ 05/12    │ Sales ก │ คลัง ข│ 🟠 Partially Done │ 7/18    │ [ดู]    │
│ DI/2026/0008    │ (ร่าง)    │ –        │ Sales ก │ –     │ ⚪ Draft          │ –       │ [แก้]   │
├── Fulfillment Overview (ระดับบรรทัด) ──────────────────────────────────────────────────────┤
│ สินค้า │ สั่ง │ สั่งส่งแล้ว │ ส่งจริง │ คงเหลือ │ Billing Intent │ Billing Status        │
│ A      │ 10   │ 10          │ 5       │ 0        │ bill_on_complete│ ⚪ ยังไม่เปิดบิล        │
│ B      │ 5    │ 5           │ 2       │ 0        │ bill_on_delivered│ 🔵 มี Billing Request │
│ C      │ 3    │ 0           │ 0       │ 3        │ bill_hold       │ ⚪ –                  │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

### 11.2 หน้าจอ Delivery Instruction (Sales)

```
┌─ DI/2026/0007 ───────────────────────────────────── [Submit] [Cancel] [Hold] ─┐
│ Sales Order: SO2026-00012 ▼   Customer: บริษัท ก.   สถานะ: 🟠 Partially Done    │
│ Instruction Date: 01/12   Requested Delivery Date*: 05/12   Priority: High ▼    │
│ Salesperson: Sales ก        Assigned Admin: คลัง ข        จัดส่งที่: ที่อยู่ ▼   │
├── Lines ────────────────────────────────────────────────────────────────────────┤
│ สินค้า │ สั่ง │ สั่งไปแล้ว │ สั่งรอบนี้* │ ส่งจริง │ คงเหลือ │ Billing Intent      │
│ A      │ 10   │ 5           │ 5          │ 5       │ 0        │ bill_on_complete ▼  │
│ B      │ 5    │ 2           │ 3          │ 2       │ 0        │ bill_on_delivered ▼ │
│ C      │ 3    │ 0           │ 3          │ 0       │ 0        │ bill_hold ▼         │
├── Supply Readiness (ข้อมูลเท่านั้น) ──────────────────────────────────────────────┤
│ A: พร้อม 12  B: พร้อม 4 ⚠️  C: รอของเข้า (คาด 08/12)                               │
├── Instructions ──────────────────────────────────────────────────────────────────┤
│ Delivery Instruction: ส่ง B ก่อน 2 ชิ้น, ที่เหลือรอ                                                        │
│ Billing Instruction : เปิดบิล A เมื่อส่งครบ                                                                 │
│ Remark: ลูกค้าเร่งงานหน้างาน                                                                                │
│ [แนบเอกสาร] [ข้อความ log…]                                                     │
└───────────────────────────────────────────────────────────────────────────────────┘
```

### 11.3 ADMIN / Inventory Workspace — "Delivery Instruction Queue"

```
┌─ คลังสินค้า ▸ คำสั่งส่งของ (Delivery Instruction Queue) ────────────────────────┐
│ [รอรับ (Submitted)] [กำลังทำ (In Progress)] [พัก (On Hold)] [ทั้งหมด]            │
│ Filters: Assigned to me · Priority: High · กำหนดส่ง ≤ วันนี้                     │
├─── Kanban / List ────────────────────────────────────────────────────────────────┤
│ ▸ DI/2026/0007   SO2026-00012   บริษัท ก.   กำหนด 05/12   🔴 High   [รับคำสั่ง]   │
│   A ×5 · B ×3 · C ×3            ผู้สั่ง: Sales ก                                  │
│ ▸ DI/2026/0005   SO2026-00009   บริษัท ค.   กำหนด 04/12   ⚪ Normal [กำลังทำ]     │
└───────────────────────────────────────────────────────────────────────────────────┘
```

- เมื่อกด "รับคำสั่ง" → state = received → กด "เริ่มดำเนินการ" → ระบบช่วยเตรียม picking/move ตามจำนวนที่สั่ง
- ADMIN เห็นชัดว่า "Sales สั่งอะไร" ไม่ต้องตีความ

### 11.4 Accounting — Billing Work Queue (ของเดิม `od19_billing_request`)

- คงไว้ตามเดิม (มี Billing Queue อยู่แล้วที่เมนู Billing Requests ▸ Billing Queue)
- เพิ่มคอลัมน์อ้างอิง "Delivery Instruction" เพื่อให้เห็นบริบทการส่งประกอบ (optional column)

> **หมายเหตุ:** Mockup นี้เป็น text wireframe ระดับแนวคิด — หากต้องการภาพ graphic จริง (Liquid Glass ตามสไตล์ที่ชอบ) จะจัดทำให้ในขั้นถัดไปก่อนเริ่มโค้ด

---

## 12. Data Model Impact (ผลกระทบต่อโครงสร้างข้อมูล)

### 12.1 โมเดลใหม่ (ทั้งหมดอยู่ในโมดูล `od19_delivery_instruction`)

**`od19.delivery.instruction`** (header) — `_inherit = ['mail.thread','mail.activity.mixin']` (+ revision mixin ถ้าใช้)

| กลุ่ม | ฟิลด์ | ชนิด |
|---|---|---|
| เอกสาร | `name` (sequence), `state`, `instruction_date`, `requested_delivery_date` | Char/Selection/Date |
| ต้นทาง | `sale_order_id` (M2O sale.order), `partner_id` (related), `company_id`, `currency_id`, `project_id` (od19_project_id) | – |
| ผู้รับผิดชอบ | `salesperson_id` (res.users), `assigned_admin_id` (res.users), `received_by_id`, `received_at` | – |
| การส่ง | `delivery_address_id`/`partner_shipping_id`, `delivery_contact`, `delivery_note` (Text), `billing_note` (Text), `remark` | – |
| จัดลำดับ | `priority` (Selection low/normal/high) | – |
| เอกสารแนบ | `attachment_ids` (M2M ir.attachment) | – |
| หลายรอบ | `previous_instruction_id` (M2O self), `next_instruction_ids` (O2M) | – |
| ผลลัพธ์ | `picking_ids` (M2M/O2M stock.picking), `billing_request_ids` (O2M od19.billing.request) | – |
| ยกเลิก | `cancel_reason`, `hold_reason` | Text |

**`od19.delivery.instruction.line`**

| ฟิลด์ | ชนิด | หมายเหตุ |
|---|---|---|
| `instruction_id` | M2O (required, cascade) | – |
| `sale_line_id` | M2O sale.order.line (required) | ลิงก์บรรทัด SO |
| `product_id`, `product_uom_id` | related | – |
| `ordered_qty` | related `sale_line_id.product_uom_qty` | Ordered |
| `qty_instructed` | Float (required) | Instruction (รอบนี้) |
| `qty_prev_instructed` | Float compute | Previously Instructed |
| `qty_delivered` | related `sale_line_id.qty_delivered` | Delivered (actual) |
| `qty_remaining` | Float compute | Ordered − prev − instructed |
| `billing_intent` | Selection | bill_on_delivered/on_complete/now/hold |
| `picking_id` / `move_id` | M2O | execution artifact |
| `note` | Char | หมายเหตุต่อบรรทัด |

**`od19.delivery.instruction.change`** (optional audit) — (instruction_id, user_id, datetime, field, old_value, new_value, reason)

### 12.2 โมเดลที่ขยาย (Extension)

| โมเดล | เพิ่ม | เหตุผล |
|---|---|---|
| `sale.order` | `od19_delivery_instruction_ids` (O2M), `od19_delivery_summary_state` (compute), `od19_billing_summary_state` (compute) | แสดงภาพรวมบน SO (§11.1) |
| `sale.order.line` | `od19_instructed_qty` (compute), `od19_remaining_to_instruct` (compute) | Fulfillment overview |
| `stock.picking` | `od19_instruction_id` (M2O) | trace ใบส่งของ ↔ คำสั่ง |
| `od19.billing.request` | `od19_delivery_instruction_id` (M2O, optional) | ให้บัญชีเห็นบริบทการส่ง |
| `res.company` | `od19_di_allow_over_stock` (Boolean, default False), `od19_di_require_assign_admin` (Boolean) | business rules |

### 12.3 ผลกระทบ / ข้อควรระวัง

- **ไม่แตะ Odoo core** ทั้งหมดเป็น inherit + โมเดลใหม่
- **ไม่แก้ `product_uom_qty` ของ SO** — เพื่อรักษา Customer Order เดิม (Instruction ควบคุม "การส่ง" ไม่ใช่ "การสั่ง")
- **ค่า `qty_delivered` เป็นของ native** — อย่า override การคำนวณ
- ต้องระวัง performance ของ compute `qty_prev_instructed` (aggregate ข้าม instruction) — ใช้ `read_group`/SQL ตามแนวทางโปรเจกต์

---

## 13. Existing Odoo Function ที่ Reuse ได้

| ฟังก์ชันของเดิม | นำมาใช้กับ | วิธีใช้ |
|---|---|---|
| `sale.order` / `sale.order.line` + `product_uom_qty` | Customer Order (A) | อ้างอิงตรง |
| `qty_delivered` / `qty_to_deliver` / `qty_invoiced` / `qty_to_invoice` (`sale_stock`) | คำนวณ Delivered/Remaining | related/compute |
| `stock.picking` + **Backorder** | Inventory Execution (C) + partial | instruction ขับการสร้าง/ปล่อย picking |
| procurement group (`sale_stock`) | ผูก picking ↔ SO line | reuse |
| **`od19.billing.request`** | Billing Instruction (D) + Accounting Execution (E) | link + ปุ่มสร้างจากคำสั่ง |
| `od19_sales_billing_evidence` | evidence gate ก่อนเปิดบิล | reuse ทั้งหมด |
| OCA `base_revision` / `sale_order_revision` (bridge แล้ว) | Revision/ประวัติคำสั่ง | reuse |
| OCA `base_tier_validation` (bridge แล้ว) | (ทางเลือก) อนุมัติคำสั่งมูลค่าสูง | reuse ถ้าต้องการ |
| `od19_document_pull` (mixin+wizard) | ดึงบรรทัดจาก SO | reuse pattern |
| `od19_goods_issue` sequence-per-department | เลขรัน `DI/<dept>/00001` | reuse pattern (`_od19_get_*_sequence`) |
| `od19_stock_picking_features` / `od19_delivery_label` / `od19_transportation` | งานคลัง/ขนส่งปลายน้ำ | ใช้งานร่วมได้ ไม่ต้องแก้ |
| `mail.activity` | แจ้งเตือน ADMIN/บัญชี | วิธีเดิมของโปรเจกต์ |

**สรุป:** งานใหม่ใช้ของเดิมเป็นส่วนใหญ่ — เพิ่มเฉพาะชั้น B และการเชื่อม B→C, B→D

---

## 14. Customization ที่จำเป็นจริง (Minimal Build)

### 14.1 โมดูลเดียว: `od19_delivery_instruction` (ใหม่)

| ไฟล์ | เนื้อหา |
|---|---|
| `__manifest__.py` | depends: `sale_management`, `stock`, `sale_stock`, `od19_sales_project_context`, `od19_billing_request` (для link), `od19_sales_oca_bridge_workflow` (revision/tier ถ้าใช้) |
| `models/delivery_instruction.py` | โมเดลหลัก + flow + validation |
| `models/delivery_instruction_line.py` | บรรทัด + compute qty + guards |
| `models/sale_order.py` | O2M + summary states |
| `models/stock_picking.py` | `od19_instruction_id` |
| `wizards/*` | wizard สร้างคำสั่งจาก SO (ดึงบรรทัดที่มี remaining) |
| `views/*.xml` | form/tree/kanban + SO tab + ADMIN workspace + menus |
| `security/*` | กลุ่ม `group_di_sales`, `group_di_admin` + record rules (ตามแผนก/ผู้รับผิดชอบ) |
| `data/*.xml` | sequence (per dept), activity type, mail templates |
| `report/*` | (ทางเลือก) ใบสั่งส่งของ (Delivery Instruction slip) |
| `tests/*` | TDD: partial guards, state transitions, audit, SO link |
| `i18n/th.po` | คำแปลไทย |

### 14.2 Customization นอกโมดูลนี้ (แก้เล็กน้อย)

| ไฟล์/โมดูล | การเปลี่ยนแปลง |
|---|---|
| `od19_billing_request` | + 1 ฟิลด์ `od19_delivery_instruction_id` (optional) + ปุ่ม prefill (แก้เล็ก) |
| `od19_ui_defaults` (เมนู) | เพิ่มเมนู ADMIN workspace ให้อยู่ใต้รากเมนูขาย/คลังที่เหมาะสม (รากเดียวตามหลัก symmetry) |

### 14.3 สิ่งที่ **ไม่ต้องทำ** (ชัดเจน)

- ❌ ไม่สร้าง Billing model ใหม่ (มีอยู่)
- ❌ ไม่แตะ core, ไม่แก้ `_compute_qty_delivered`
- ❌ ไม่ทำ auto-billing / auto-invoice
- ❌ ไม่ทำระบบอนุมัติหลายชั้นใหม่ (reuse tier validation ถ้าต้องการ)
- ❌ ไม่แทน picking ด้วยระบบใหม่ (reuse)

---

## 15. Risk / Internal Control Analysis

| # | ความเสี่ยง | ระดับ | การควบคุม / บรรเทา |
|---|---|---|---|
| R1 | ADMIN ส่งของโดยไม่มีคำสั่ง (ข้าม instruction) | สูง | บังคับ picking ที่ผูก instruction; รายงาน picking ที่ไม่มี instruction (control report) |
| R2 | Sales สั่งเกินยอดสั่งซื้อ (over-instruction) | กลาง | Guard `prev_instructed + instructed ≤ ordered` (§9.1) |
| R3 | Sales แก้จำนวนหลัง ADMIN เริ่มทำ → ของออกผิด | สูง | ล็อก qty หลัง submit/received; บังคับ Revise + reason (§10.3) |
| R4 | เปิดบิลก่อนส่งของ กระทบความรับผิด VAT | สูง | คง evidence gate ใน `od19_billing_request`; Billing Intent `bill_now` ต้องมีสิทธิ์; เตือนเมื่อไม่มีใบส่งของ |
| R5 | SoD ถูกทำลาย (คนเดียวสั่ง+ส่ง+เปิดบิล) | สูง | แยกกลุ่มสิทธิ์ Sales/ADMIN/Accounting + record rules; ไม่มีกลุ่มเดียวทำครบ |
| R6 | นำเข้า: สั่งส่งของที่ยังไม่มี/ไม่ถึง | กลาง | Supply Readiness (ข้อมูล) + soft warn; เปิด hard block ได้ถ้าต้องการ (§7) |
| R7 | Instruction ซ้อนกันหลายรอบสับสน | กลาง | `previous_instruction_id` + per-round view + remaining ที่คำนวณชัดเจน |
| R8 | Duplicate/ลืมปิดคำสั่ง | กลาง | state machine + activity + queue aging report |
| R9 | Trace ขาดตอน (instruction ↔ picking ↔ invoice) | กลาง | link fields + mail.thread + control report end-to-end |
| R10 | Performance compute qty ข้าม instruction | ต่ำ-กลาง | ใช้ read_group/SQL; index `sale_line_id`, `state` |
| R11 | กระทบ SO ที่ยืนยันแล้ว/งานที่รันอยู่ | ต่ำ | เป็นโมดูลเพิ่ม (additive) ไม่แก้ฟิลด์ native; ทดสอบบน DB ทดสอบก่อน |
| R12 | บัญชีได้ Billing Request ไม่มีบริบท | ต่ำ | เพิ่มคอลัมน์/link Delivery Instruction ในคิวบัญชี |

### 15.1 Control Reports ที่ควรมี

- Delivery Instruction vs SO line (Ordered/Instructed/Delivered/Remaining)
- Picking ที่ไม่มี Instruction (Ideal vs Actual gap)
- Billing Request ที่ไม่มี Delivery ที่อ้างอิง
- Aging ของ Instruction ที่ค้างในแต่ละ state

---

## 16. ประเด็นที่ต้องยืนยันก่อน Implementation (Open Decisions)

| # | ประเด็น | ตัวเลือก | ข้อเสนอเริ่มต้น |
|---|---|---|---|
| D1 | ชื่อโมเดล/ชื่อที่ผู้ใช้เรียก | "Sales Instruction" vs "Delivery Instruction" vs อื่น | **Delivery Instruction** (`od19.delivery.instruction`) — สื่อการส่งชัด แต่ยังเป็น "คำสั่งของ Sales" |
| D2 | Server Action การสร้าง picking: instruction สร้าง picking เอง หรือปล่อยให้ native สร้างแล้วปรับจำนวน | (ก) instruction-controlled (ข) native+backorder | **(ข) native + backorder** เพื่อลดการแตะกลไก core ให้มากสุด (instruction เป็น "ผู้กำกับจำนวน") |
| D3 | หลัง `received` ห้ามแก้เลย หรือ Revise เท่านั้น | แก้ได้/แก้ไม่ได้ | **Revise เท่านั้น** (ปลอดภัยกว่า) |
| D4 | สั่งเกินสต็อก (นำเข้า) = warn หรือ block | soft/hard | **soft warn (default)** เปิด hard block ได้ |
| D5 | ต้องมีอนุมัติ (tier) สำหรับคำสั่งมูลค่าสูงหรือไม่ | มี/ไม่มี | เริมด้วย **ไม่มี** (reuse tier validation ได้ภายหลัง) |
| D6 | Billing Intent = ข้อมูลเท่านั้น หรือ trigger ได้ | info/trigger | **info เท่านั้น** — ผู้ใช้กดสร้าง Billing Request เอง |
| D7 | ต้องมีใบพิมพ์ "ใบสั่งส่งของ" หรือไม่ | มี/ไม่มี | พิจารณา (มี slip ช่วยหน้างาน) |
| D8 | โมดูลเดียว vs ต่อยอดจาก `od19_sales_oca_bridge_workflow` | แยก/รวม | **โมดูลใหม่แยก** (ตามแนวทาง 1 โมดูล = 1 โดเมนของโปรเจกต์) |

---

## 17. Acceptance Criteria (เกณฑ์ยอมรับเมื่อเริ่มสร้างจริง)

1. Sales สร้าง Delivery Instruction จาก SO ได้ โดยดึงบรรทัดที่มี remaining (ไม่พิมพ์เอง)
2. 1 SO สร้างได้หลาย Instruction (หลายรอบ) และ trace กลับ SO ได้เสมอ
3. ระบบบล็อกการสั่งเกิน remaining + แจ้งยอดคงเหลือชัดเจน
4. ADMIN เห็น Workspace และทำตามคำสั่งได้ โดยไม่ต้องตีความ Stock Availability
5. รองรับ Partial Delivery และ Backorder โดยไม่แก้ SO line
6. Delivery ≠ Billing — บิลถูกสร้างผ่าน `od19.billing_request` เท่านั้น (ไม่ auto)
7. Audit ครบ: ใครสั่ง/สั่งเมื่อไร/สั่งอะไร/ใครรับ/ส่งจริงเท่าไร/แก้ไขอะไร (มี reason)
8. หลัง received แก้จำนวนไม่ได้ (ต้อง Revise/Cancel)
9. SoD: Sales/ADMIN/Accounting แยกกลุ่มสิทธิ์ชัดเจน
10. ไม่แตะ Odoo core; เทสต์ผ่าน (0 failed, 0 error)

---

## 18. Traceability & Governance

- **Design source of truth:** เอกสารนี้
- **ยังไม่เริ่มโค้ด** — รอผู้ใช้ยืนยัน §16 (Open Decisions) และตรวจ Mockup (§11)
- เมื่ออนุมัติ: ลงทะเบียน spec ID `W7-SALES-INSTRUCTION` ใน `docs/superpowers/programs/odoo19-enterprise/backlog/domain-spec-index.md` แล้วจึงจัดทำ implementation plan คู่กันใน `docs/superpowers/plans/`
- ปฏิบัติตาม `AGENTS.md` (lease, agent-id, worktree, delivery pipeline) อย่างเคร่งครัด

---

## ภาคผนวก: แผนที่ A–E → โมดูล (สรุปตอบคำถามผู้ใช้)

```
A. Customer Order .............. sale.order (native)                              [มีแล้ว]
B. Sales Instruction ........... od19.delivery.instruction (ใหม่) ← ช่องว่างจริง   [สร้างใหม่]
C. Inventory Execution ......... stock.picking + backorder + od19 คลังเดิม          [มีแล้ว]
D. Billing Instruction ......... od19.billing.request                              [มีแล้ว]
E. Accounting Execution ........ od19.billing.request.action_create_invoice()      [มีแล้ว]
```
