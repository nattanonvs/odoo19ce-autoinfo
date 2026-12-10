# เนื้อหาคู่มือฉบับปรับปรุง — R6 · คลังสินค้า (Warehouse–Inventory)

> **Deliverable 10 (ส่วนหนึ่ง) ของ 16** · เป็นไปตามเทมเพลต [09_manual_content_template.md](09_manual_content_template.md) (T1 · 22 หัวข้อ)
> **สถานะ:** DRAFT r0 — เขียนจากหลักฐานที่ยืนยันจริง ([verification_log.md](verification_log.md) §R6)
> **วันที่:** 2026-12-03 · **ผู้จัดทำ:** AI Agent (Trae) · **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **ขอบเขตไฟล์นี้:** เฉพาะ Task ของ R6 ที่ **ยืนยันครบ** แล้ว 7 งาน — Task `[NV]` (เบิกวัสดุภายในที่ใช้ร่วมกับ R5) เขียนโครงไว้และจะเติมเมื่อยืนยันรอบถัดไป
> **ครอบครัวธุรกิจ:** D + F (รับของ → จัดเก็บ/ย้าย → เบิกจ่าย/ส่งมอบ → ขนส่ง → คืนสินค้า → ตรวจนับ/ปรับมูลค่า) ตาม [07_proposed_toc.md §5](07_proposed_toc.md) flow D และ F
> **บทบาทอ้างอิง:** `role_warehouse_officer` + `stock.*` · งานที่ใช้ร่วม R5 (`od19_goods_issue`) ใช้ `role_sales_project_officer` [NV-01]

---

## สารบัญไฟล์นี้

| Task ID | ชื่องาน | สถานะ | โมดูล |
|---|---|---|---|
| [T-R6-RECEIPT](#t-r6-receipt) | รับสินค้าตามใบสั่งซื้อ (Goods Receipt) | Verified | `od19_stock_picking_features`, `od19_inventory_execution_control` |
| [T-R6-TRANSFER](#t-r6-transfer) | จัดเก็บ & ย้ายสินค้าระหว่างคลัง + ประเมิน FIFO (Putaway & Transfer) | Verified | `stock`, `od19_stock_fifo`, `od19_inventory_execution_control` |
| [T-R6-ISSUE](#t-r6-issue) | เบิกจ่าย & ส่งมอบสินค้า (Goods Issue & Delivery) | Verified | `od19_goods_issue`, `od19_delivery_label` |
| [T-R6-TRANSPORT](#t-r6-transport) | จัดการขนส่งและบันทึกการส่งมอบ (Transportation) | Verified | `od19_transportation` |
| [T-R6-RETURN](#t-r6-return) | รับคืนสินค้าและประมวลผล (Product Return / RMA) | Verified | `od19_product_return` |
| [T-R6-COUNT](#t-r6-count) | ตรวจนับสต็อก (Inventory Audit Count) | Verified | `od19_inventory_audit_count`, `od19_inventory_reporting` |
| [T-R6-REVALUE](#t-r6-revalue) | ปรับปรุงมูลค่าสต็อก + FIFO/BF (Stock Valuation Adjustment) | Verified | `od19_stock_valuation_adjustment`, `od19_stock_fifo` |
| [T-R6-MATERIAL](#t-r6-material) | เบิกวัสดุภายใน (Internal Material Request) `[SHARED→R5]` | [NV] | `stock_request`, `od19_goods_issue` |

> **หมายเหตุเส้นทางเมนู (สำคัญ):** แอป **Inventory / คลังสินค้า** (id 237) ถูกจัดกลุ่มใหม่ตอน runtime โดย `od19_ui_defaults` โครงจริงที่ยืนยันจาก DB:
> `Inventory → Operations (238)` → `Transfers (239)` → `Receipts (259) / Deliveries (260) / Internal (261)` · `Adjustments (240)` → `Physical Inventory (254) / Scrap (253) / Landed Costs (738)` · `Procurement (241)`
> `Inventory → Products (249)` → รวมเมนูจัดการสต็อกและงานกำหนดเอง: `Products (264)`, `Product Variants (265)`, `Transportation (414)`, `Valuation Adjustments (392)`, `Valuation by Lot (480)`, `Audit Counts (481)`, `Lots / Serial Numbers (252)`
> `Inventory → FIFO Valuation / มูลค่า FIFO (641)` → `Records (642) / As-Of (643) / BF Revaluation (644)`
> `Inventory → Reporting (250)` → `Stock (266)`, `Stock Reports (J-Report OD15) (812)`, `Inventory Accuracy (304)`, `Movement Backlog (303)`
>
> **หมายเหตุโมดูล Odoo 19 (สำคัญ):** Odoo 19 **ยกเลิกโมเดล `stock.valuation.layer`** แล้ว — โค้ดของ OD19 จึงคำนวณมูลค่าจาก `stock.move` (`is_in`/`is_out`/`value`) โดยตรง (`od19_stock_fifo`) และใช้ `env.get('stock.valuation.layer')` เป็น guard ในโมดูลที่ยังอ้างถึง
>
> **หมายเหตุ Goods Issue:** เมนู **ใบเบิกสินค้า / Goods Issue (734)** อยู่ใต้แอปแยก **Stock Requests (728)** ไม่ได้อยู่ใต้ Inventory · `Inventory → Products → Transportation (414)` เป็นของ `od19_transportation`

---

<a id="t-r6-receipt"></a>
# T-R6-RECEIPT · รับสินค้าตามใบสั่งซื้อ (Goods Receipt)

> บทบาท: R6 · กระบวนการ: 6.1 รับสินค้า · โมดูล: `od19_stock_picking_features`, `od19_inventory_execution_control` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R4 ออกใบสั่งซื้อ → R6 รับของ)

## 1. ชื่อกระบวนการ
รับสินค้าตามใบสั่งซื้อและตรวจสอบสินค้า (Goods Receipt)

## 2. วัตถุประสงค์
รับสินค้าที่ผู้ขายส่งมอบตาม **ใบสั่งซื้อ (Purchase Order)** เข้าคลัง บันทึกจำนวนที่รับจริง กำกับ **เอกสารอ้างอิง (Reference Document)** และสายลงนามผู้ขาย/หัวหน้าแผนก เพื่อให้สต็อกและต้นทุนถูกต้อง และพร้อมส่งต่อให้ R7 ตั้งหนี้ผู้ขาย

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลังสินค้า** — ผู้รับของและตรวจสอบจำนวน
- **หัวหน้าคลัง / ผู้จัดการสต็อก** — ผู้อนุมัติการรับย้อนหลัง (Backdate)
- **R4 ฝ่ายจัดซื้อ** — ผู้ติดตามการส่งมอบ (handoff)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: `stock.group_stock_user` (ผู้ใช้คลัง) · `stock.group_stock_manager` (ผู้จัดการ — จำเป็นสำหรับ **Backdate**)
- เงื่อนไขสิทธิ์: การตั้ง **Backdate** บังคับกลุ่ม `stock.group_stock_manager` (ดู §12)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ใบสั่งซื้อ (Purchase Order)** สถานะยืนยันแล้วพร้อมของที่รอรับ (R4)
- มี **ประเภทการดำเนินการ (Operation Type)** แบบ `incoming` (Receipts) พร้อมกำหนด **ตำแหน่งต้นทาง/ปลายทางเริ่มต้น (default source/destination location)**
- สินค้าที่จะรับเป็น **Storable** (`is_storable = True` ถ้าต้องการ FIFO)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ใบสั่งซื้อ (Purchase Order) | R4 / `purchase` | ใช่ |
| จำนวนที่รับจริง | ผู้รับของ | ใช่ |
| เอกสารอ้างอิง (Reference Document) | ใบส่งของผู้ขาย / เลข PO | ไม่ (ระบบดึงจาก `origin`) |
| บรรทัดเพิ่มเติม (Additional Lines) | ผู้รับของ | ไม่ |
| วันที่รับย้อนหลัง (Backdate) | ผู้จัดการคลัง | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Inventory (คลังสินค้า) → Operations (การปฏิบัติการ) → Transfers (โอน) → Receipts (การรับสินค้า)`

> **ยืนยันจาก DB:** Transfers id 239 · Receipts id 259 (server action 431) · ใต้แอป Inventory root id 237

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Operations → Transfers → Receipts` แล้วเปิดเอกสารรับที่ระบบสร้างจาก PO (บรรทัดสินค้ามาจาก PO อัตโนมัติ)
2. ตรวจ **Reference Document / เอกสารอ้างอิง** (`od19_reference_document`) — ระบบดึงจาก `origin` ของการรับ
3. ตรวจสายลงนาม **Salesperson / พนักงานขาย** (`od19_sale_user_id`) และ **Department Manager / หัวหน้าแผนก** (`od19_dept_manager_id`) — ระบบเติมจากโครงการ/ผู้ขายอัตโนมัติ (ดู §12)
4. กรอกจำนวนที่รับจริงในแท็บ Operations (Quantity / จำนวน)
5. (ถ้าต้องการ) เพิ่มบรรทัดพิมพ์เพิ่มเติมใน **Additional Lines / บรรทัดเพิ่มเติม** (`od19_additional_line_ids`) — กรอก **Description / คำอธิบาย**, **Quantity / จำนวน**, **Unit of Measure / หน่วยนับ**, **Sequence / ลำดับ**
6. (ถ้าจำเป็นต้องรับย้อนหลัง) ใส่ **Backdate** — เฉพาะผู้จัดการคลัง (ดู §12)
7. กด **Validate / ยืนยัน** — ระบบบันทึกสต็อกเข้าและ (กรณี real-time valuation) ลงบัญชีตามวันที่ของ move
8. ตรวจว่า **Execution State** เปลี่ยนเป็น `Done` และ **Flow Class** = `Receipt`

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา (โมดูล) | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_flow_class` | Flow Class | `od19_inventory_execution_control` | Selection (compute): Receipt · Delivery · Transfer · Return |
| `od19_execution_state` | Execution State | `od19_inventory_execution_control` | Selection (compute): Waiting · Ready · Done · Exception |
| `od19_reference_document` | Reference Document | `od19_inventory_execution_control` | Char (compute, store) = `origin` |
| `od19_sale_user_id` | Salesperson / พนักงานขาย | `od19_stock_picking_features` | M2O `res.users` (tracking) |
| `od19_dept_manager_id` | Department Manager / หัวหน้าแผนก | `od19_stock_picking_features` | M2O `res.users` (tracking) |
| `od19_additional_line_ids` | Additional Lines / บรรทัดเพิ่มเติม | `od19_stock_picking_features` | O2m `od19.stock.picking.additional.line` |
| `backdate_date` | Backdate | `od19_inventory_execution_control` | Date (เฉพาะผู้จัดการคลัง) |

### 9.1 Field ของบรรทัดเพิ่มเติม (`od19.stock.picking.additional.line`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `name` | Description / คำอธิบาย | Char · **บังคับ** |
| `quantity` | Quantity / จำนวน | Float · default 1.0 |
| `product_uom_id` | Unit of Measure / หน่วยนับ | M2O `uom.uom` |
| `sequence` | Sequence / ลำดับ | Integer · default 10 |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_additional_line_ids[].name` | บังคับ (ต่อบรรทัด) | ชื่อบรรทัดพิมพ์เพิ่มเติม |
| `od19_sale_user_id`, `od19_dept_manager_id` | ทางเลือก | ระบบเติมอัตโนมัติถ้าตรวจพบโครงการ/ผู้ขาย |
| `backdate_date` | ทางเลือก | เฉพาะผู้จัดการคลัง · ต้องไม่เป็นอนาคตและไม่ตกในงวดบัญชีที่ปิด |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Validate / ยืนยัน (core) | ยืนยันการรับสินค้า | สต็อกเข้า · `od19_execution_state` = Done · ลงบัญชีตามวันที่ move |
| Additional Line (add) | เพิ่มบรรทัดพิมพ์เพิ่มเติม | สร้าง `od19.stock.picking.additional.line` |

> ป้ายปุ่ม Validate ของ core `stock.picking` — **[NV-R6-01]** ให้ยืนยันป้ายที่แสดงจริงบนหน้าจอ (ตาม R-09)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ตั้ง Backdate โดยไม่ใช่ผู้จัดการคลัง (picking) | "Only inventory managers are allowed to backdate stock operations." | Verified |
| ตั้ง Backdate โดยไม่ใช่ผู้จัดการคลัง (move) | "Only inventory managers are allowed to backdate stock moves." | Verified |
| Backdate เป็นวันอนาคต | "Backdate %(date)s cannot be in the future." | Verified |
| Backdate ตกในงวดบัญชีที่ปิด | "Backdate %(date)s falls on or before the locked accounting date %(lock)s. The accounting period is closed." | Verified |

> **สายลงนามอัตโนมัติ:** ไม่มี ValidationError — ระบบเติม `od19_sale_user_id` จากพนักงานขายของใบสั่งขาย (`sale_id` หรือ `origin` ตรงกับ `sale.order.name`) และ `od19_dept_manager_id` จาก `hr.department.manager_id.user_id` ของพนักงานขายนั้น ใน `create()`/`write()` และ onchange

## 13. ผลลัพธ์หลังดำเนินการ (Output)
การรับสินค้าสถานะ Done · สต็อกเข้าคลังตามจำนวนจริง · บันทึก Flow Class = Receipt และ Execution State = Done · มีเอกสารอ้างอิง + สายลงนาม + บรรทัดเพิ่มเติม (ถ้ามี) ครบ · พร้อมให้ R7 ตั้งหนี้ผู้ขาย

## 14. สถานะที่เกิดขึ้น (Status/State)
- **Execution State** (`od19_execution_state`, compute จาก `state`): `Waiting → Ready → Done` (หรือ `Exception` เมื่อ `state = cancel`)
- **Flow Class** (`od19_flow_class`) = `Receipt` เมื่อ `picking_type_code = incoming`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (ตั้งหนี้ผู้ขาย / วางบิล) · T-R6-TRANSFER (จัดเก็บเข้าตำแหน่ง)
Related Role: R4 (จัดซื้อ — ติดตามการส่งมอบ), R7 (บัญชี)

## 16. กรณีปกติ (Happy Path)
เปิด Receipt จาก PO → ตรวจเอกสารอ้างอิง/สายลงนาม → กรอกจำนวนรับจริง → Validate → Execution State = Done → สต็อกเข้า → ส่งต่อวางบิล

## 17. กรณีพิเศษ (Exception Path)
- **รับไม่ครบ/เกิน:** รับตามจำนวนจริง ระบบούν backorder ให้อัตโนมัติ
- **ไม่มีสิทธิ์ตั้ง Backdate:** ระบบบล็อก "Only inventory managers are allowed to backdate stock operations." → ให้ผู้จัดการคลังเป็นผู้ตั้ง
- **Backdate ตกงวดที่ปิด:** ระบบบล็อก "…The accounting period is closed." → ใช้วันปัจจุบัน
- **ยกเลิกการรับ:** ยกเลิกที่เอกสารรับ → Execution State = `Exception`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| ตั้ง Backdate ไม่ได้ | ผู้ใช้ไม่มีกลุ่ม `stock.group_stock_manager` | ให้ผู้จัดการคลังตั้ง หรือขอสิทธิ์ |
| "Backdate … cannot be in the future." | เลือกวันอนาคต | เปลี่ยนเป็นวันปัจจุบัน/อดีต |
| "…The accounting period is closed." | งวดบัญชีถูกล็อก | ใช้วันที่ยังไม่ปิดงวด |
| จำนวนสต็อกไม่ตรง | กรอกจำนวนรับไม่ตรงของจริง | แก้จำนวนในแท็บ Operations ก่อน Validate |

## 19. ข้อควรระวัง
- **Backdate ต้องไม่ชนงวดบัญชีที่ปิด** — ระบบเทียบกับ `hard_lock_date` / `fiscalyear_lock_date` / `period_lock_date` ของบริษัท (ใช้ค่าที่ใหม่ที่สุด)
- **บรรทัดเพิ่มเติมเป็นเพียงบรรทัดพิมพ์** ไม่กระทบสต็อก — อย่าใช้แทนการรับสินค้าจริง
- การรับที่สร้างจาก `purchase_stock` อัตโนมัติ ไม่มี DEPT (เป็นการรับ ไม่ใช่การส่ง) — ระบบจึงไม่บังคับ DEPT ฝั่งรับ

## 20. Internal Control
- **การควบคุม:** เฉพาะผู้จัดการคลังตั้ง Backdate ได้ (SoD) · Backdate ถูกตรวจซ้ำตอน `_action_done()` กันการบายพาสงวดที่ล็อกภายหลัง
- **หลักฐาน:** เอกสารรับ + เอกสารอ้างอิง + ประวัติการแก้ (tracking `od19_sale_user_id`/`od19_dept_manager_id`)
- **SoD:** การรับของ (ผู้ใช้คลัง) แยกจากการอนุมัติรับย้อนหลัง (ผู้จัดการคลัง)

## 21. Related Tasks
- prev: R4 §4.4 (ติดตามการส่งมอบ) · next: T-R6-TRANSFER · shared: R7 (วางบิลผู้ขาย)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_stock_picking_features` + `od19_inventory_execution_control` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-transfer"></a>
# T-R6-TRANSFER · จัดเก็บ & ย้ายสินค้าระหว่างคลัง + ประเมิน FIFO (Putaway & Internal Transfer)

> บทบาท: R6 · กระบวนการ: 6.2 จัดเก็บ & ย้ายสินค้า · โมดูล: `stock`, `od19_stock_fifo`, `od19_inventory_execution_control` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R6 ย้ายของ → R7 ดูมูลค่า)

## 1. ชื่อกระบวนการ
จัดเก็บและย้ายสินค้าระหว่างตำแหน่ง/คลัง + ประเมินมูลค่า FIFO (Putaway & Internal Transfer)

## 2. วัตถุประสงค์
ย้ายสินค้าระหว่าง **ตำแหน่งจัดเก็บ (Location)** ภายในคลังหรือข้ามคลัง และ **ประเมินมูลค่าสต็อคตามวิธี FIFO** ณ วันที่กำหนด เพื่อให้ตำแหน่งจัดเก็บถูกต้องและทราบต้นทุน/มูลค่าคงเหลือรายสินค้า (และรายล็อต)

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลังสินค้า** — ผู้ย้ายของ
- **ผู้จัดการคลัง/บัญชีต้นทุน** — ผู้ดูรายงาน FIFO

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: `stock.group_stock_user` · เมนู FIFO/Valuation by Lot เปิดให้ผู้ใช้คลังอ่าน
- เงื่อนไขสิทธิ์: การคำนวณ FIFO ใช้บริการ `od19.stock.fifo.service`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ตำแหน่งจัดเก็บ (`stock.location`)** ต้นทาง/ปลายทาง (usage `internal`)
- สินค้าที่ใช้ FIFO ต้องตั้ง **Costing Method = FIFO** และ **Tracking = Lot/Serial** (บังคับ — ดู §12)
- มีการรับสินค้าเข้าแล้ว (T-R6-RECEIPT) เพื่อให้มี move ให้ประเมิน

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ตำแหน่งต้นทาง/ปลายทาง | master data `stock.location` | ใช่ |
| จำนวน/ล็อตที่ย้าย | ผู้ย้ายของ | ใช่ |
| วันที่ประเมิน FIFO (As-Of) | ผู้ใช้ | ใช่ (สำหรับ wizard As-Of) |

## 7. เส้นทางเมนู (Menu Path)
- **ย้ายภายใน:** `Inventory → Operations → Transfers → Internal (ภายใน)`
- **ประเมิน FIFO รายวัน:** `Inventory → FIFO Valuation / มูลค่า FIFO → FIFO As-Of / ประเมิน FIFO ณ วันที่`
- **ปรับมูลค่ายกมา (BF):** `Inventory → FIFO Valuation / มูลค่า FIFO → BF Revaluation / ปรับมูลค่ายกมา`
- **บันทึก FIFO:** `Inventory → FIFO Valuation / มูลค่า FIFO → FIFO Valuation Records / บันทึกมูลค่า FIFO`
- **มูลค่าตามล็อต:** `Inventory → Products → Valuation by Lot`

> **ยืนยันจาก DB:** Internal id 261 (server action 433) · FIFO Valuation id 641 · Records 642 · As-Of 643 · BF Revaluation 644 · Valuation by Lot 480

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. **ย้ายภายใน:** ไปที่ `Inventory → Operations → Transfers → Internal` → New → เลือกสินค้า/ล็อต, ตำแหน่งต้นทาง–ปลายทาง, จำนวน → Validate
2. **ประเมิน FIFO:** ไปที่ `Inventory → FIFO Valuation → FIFO As-Of` → ระบุ **As Of Date / ณ วันที่** เลือก **Products / สินค้า** (เว้นว่าง = ทุกสินค้า) → กดปุ่มคำนวณ
3. ตรวจผลลัพธ์ที่ได้เป็นรายการ **Quantity / จำนวน**, **Unit Cost / ต้นทุนต่อหน่วย**, **Total Value / มูลค่ารวม**
4. **ปรับมูลค่ายกมา (ถ้าจำเป็น):** ไปที่ `BF Revaluation` → เลือกสินค้า + วันที่ → ระบบเติม **Current Value / มูลค่าปัจจุบัน** และ **Current Quantity / จำนวนปัจจุบัน** → กรอก **New Value / มูลค่าใหม่** → ระบบคำนวณ **Difference / ผลต่าง** ให้
5. กดปุ่มสร้าง Journal Entry ของการปรับมูลค่า → ระบบสร้างและลงบัญชีรายการ (ดู §11)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_as_of_date` | As Of Date / ณ วันที่ | `od19.stock.fifo.asof` | Date · default วันนี้ |
| `od19_product_ids` | Products / สินค้า | `od19.stock.fifo.asof` | M2M `product.product` (เว้นว่าง = ทุกสินค้า storable) |
| `od19_product_id` | Product / สินค้า | `od19.stock.bf.revaluation` | M2O (domain: `type=consu`, `is_storable=True`) |
| `od19_revaluation_date` | Revaluation Date / วันที่ปรับมูลค่า | `od19.stock.bf.revaluation` | Date |
| `od19_new_value` | New Value / มูลค่าใหม่ | `od19.stock.bf.revaluation` | Float (Account) |
| `od19_journal_id` | Journal / สมุด | `od19.stock.bf.revaluation` | M2O `account.journal` (domain: `type=general`) |

### 9.1 ฟิลด์บันทึก FIFO (`od19.stock.fifo`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_product_id` | Product / สินค้า | M2O `product.product` (required) |
| `od19_date` | Valuation Date / วันที่ประเมิน | Date (required) |
| `od19_quantity` | Quantity / จำนวน | Float |
| `od19_unit_cost` | Unit Cost / ต้นทุนต่อหน่วย | Float (Account) |
| `od19_total_value` | Total Value / มูลค่ารวม | Float (Account) |

### 9.2 ฟิลด์รายงานมูลค่าตามล็อต (`od19.stock.valuation.by.lot` — SQL view)
| Field | คำแปล (TH) | หมายเหตุ |
|---|---|---|
| `product_id` / `categ_id` / `lot_id` | Product / Category / Lot/Serial | readonly |
| `quantity` / `unit_cost` / `total_value` | Quantity / Unit Cost / Total Value | readonly |
| `cost_method` | Costing Method | Standard Price · Average Cost · FIFO |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_as_of_date` | บังคับ | wizard ตรวจและแจ้งถ้าว่าง |
| `od19_product_ids` | ทางเลือก | เว้นว่าง = ทุกสินค้า storable |
| `od19_product_id` (BF) | บังคับ | จำกัดเฉพาะสินค้า storable |
| `od19_new_value` (BF) | บังคับ | ถ้าว่างหรือเท่าเดิม ระบบไม่ทำรายการ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Validate / ยืนยัน (core) | ยืนยันการย้ายภายใน | สต็อกย้ายตำแหน่ง |
| ปุ่มคำนวณใน FIFO As-Of (`action_compute_fifo`) | คำนวณ FIFO ณ วันที่ | เปิด list `od19.stock.fifo.asof.line` |
| สร้าง Journal Entry (`action_apply_revaluation`) | ปรับมูลค่ายกมา (BF) | อัปเดต `standard_price` + สร้าง/ลงบัญชี Journal Entry |

> ป้ายปุ่มของ wizard FIFO/BF — **[NV-R6-02]** ให้ยืนยันป้ายจริงบนหน้าจอ

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| สินค้า FIFO แต่ไม่ได้ตั้ง Tracking Lot/Serial | "Product '%s' uses FIFO costing. FIFO valuation requires lot or serial tracking; please set 'Track Lots' or 'Track Serial Numbers' on the product." | Verified |
| Wizard As-Of ไม่เลือกวันที่ | "Please select an as-of date." | Verified |
| Wizard As-Of ไม่พบสินค้า | "No products found to compute FIFO valuation for." | Verified |
| BF: ไม่กรอก New Value | "Please specify the new BF value." | Verified |
| BF: มูลค่าใหม่เท่าเดิม | "The new value is the same as the current value. No revaluation is needed." | Verified |
| BF: ไม่มีบัญชี Inventory Valuation | "No inventory valuation account is configured on the product category %s. Please configure it before revaluing." | Verified |
| BF: ไม่มีบัญชี Stock Revaluation ของบริษัท | "No stock revaluation account is configured on the company %s. Please set it in Settings > Inventory > Stock Revaluation Account." | Verified |
| BF: ไม่พบ general journal | "No general journal found. Please create a miscellaneous journal." | Verified |

> **ตัวช่วย:** `od19_tracking_required` (compute store) = True พร้อมเหตุผล "FIFO costing requires lot or serial tracking." เมื่อสินค้าตั้ง FIFO

## 13. ผลลัพธ์หลังดำเนินการ (Output)
สินค้าย้ายตำแหน่งถูกต้อง · รายงาน FIFO ณ วันที่ (และรายล็อต) แสดงจำนวน/ต้นทุนต่อหน่วย/มูลค่ารวม · กรณี BF มีการอัปเดต `standard_price` และ Journal Entry ของผลต่าง

## 14. สถานะที่เกิดขึ้น (Status/State)
- การย้ายภายในใช้สถานะ core `stock.picking` (`Waiting → Ready → Done`)
- FIFO/BF เป็นรายงาน/wizard ไม่มี statusbar เอกสาร — BF สร้าง Journal Entry (state = posted)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (บัญชี–ต้นทุน ตรวจมูลค่าสต็อก) · รายงาน Stock Reports (J-Report OD15)
Related Role: R7

## 16. กรณีปกติ (Happy Path)
ย้ายของภายใน → Validate → สต็อกย้ายตำแหน่ง → ประเมิน FIFO ณ วันสิ้นเดือน → ตรวจมูลค่ารวม

## 17. กรณีพิเศษ (Exception Path)
- **สินค้า FIFO แต่ไม่ตั้ง Tracking:** บันทึกสินค้าไม่ผ่าน → ตั้ง Track Lots/Serial ก่อน
- **As-Of ไม่เลือกวัน:** ระบบเตือน "Please select an as-of date."
- **BF ไม่มีบัญชีปรับมูลค่า:** ไปตั้งที่บริษัท (`od19_stock_revaluation_account_id`) ตามข้อความระบบ
- **ไม่มีสิทธิ์ตั้ง Backdate ตอน Validate ย้าย:** ดู §12 ของ [T-R6-RECEIPT](#t-r6-receipt)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "…FIFO valuation requires lot or serial tracking…" | สินค้า FIFO แต่ Tracking = None | ตั้ง Track Lots/Serial |
| "No stock revaluation account is configured…" | ไม่ได้ตั้งบัญชีปรับมูลค่ายกมาที่บริษัท | ตั้งที่ Settings → Inventory → Stock Revaluation Account |
| "The new value is the same as the current value…" | มูลค่าใหม่ = มูลค่าปัจจุบัน | ตรวจผลต่างก่อนบันทึก |
| ไม่พบผลลัพธ์ FIFO | ยังไม่มี move ที่ done | ตรวจว่ามีการรับ/ย้ายที่ Validate แล้ว |

## 19. ข้อควรระวัง
- **FIFO ต้องมี Lot/Serial เท่านั้น** — ห้ามใช้ FIFO กับสินค้าที่ไม่ติดตามล็อต
- Odoo 19 ไม่มี `stock.valuation.layer` — อย่าอ้างคอลัมน์ของโมเดลนั้นในรายงาน
- `standard_price` และ `property_cost_method` เป็น **company-dependent** — มูลค่าต่างกันตามบริษัท

## 20. Internal Control
- **การควบคุม:** บังคับ Lot tracking กับ FIFO (constraint) · BF Revaluation ต้องมีบัญชีคู่ที่ตั้งไว้และสร้าง Journal Entry เป็นหลักฐาน
- **หลักฐาน:** Journal Entry ของ BF · รายงาน FIFO/มูลค่าตามล็อต
- **SoD:** การปรับมูลค่า (BF) ควรอยู่ในความรับผิดชอบบัญชีต้นทุน ไม่ใช่ผู้ย้ายของ

## 21. Related Tasks
- prev: T-R6-RECEIPT · next: T-R6-ISSUE · related: T-R6-REVALUE · shared: R7 (มูลค่าสต็อก)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_stock_fifo` + `od19_inventory_execution_control` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-issue"></a>
# T-R6-ISSUE · เบิกจ่าย & ส่งมอบสินค้า (Goods Issue & Delivery)

> บทบาท: R6 · กระบวนการ: 6.3 เบิกจ่ายสินค้า · โมดูล: `od19_goods_issue`, `od19_delivery_label` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5/R3 ขอเบิก → R6 จ่ายของ) · `[SoD]` (แยกการเบิก/จ่าย)

## 1. ชื่อกระบวนการ
เบิกจ่ายสินค้าตามใบเบิกและส่งมอบ (Goods Issue & Delivery)

## 2. วัตถุประสงค์
จ่ายสินค้าตาม **ใบเบิก (Goods Issue / ใบเบิกสินค้า)** ที่แผนก/โครงการขออนุมัติแล้ว และจัดทำ **ใบปะหน้าสินค้ารอส่ง (FM-PU-12)** พร้อม **รหัสแผนก (DEPT)** และเหตุผลการส่ง เพื่อให้การส่งมอบมีหลักฐานและอ้างอิงได้

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลังสินค้า** — ผู้จ่ายของและพิมพ์ใบปะหน้า
- **R5 เจ้าหน้าที่โครงการ / R3 ฝ่ายขาย** — ผู้ขอเบิก (handoff ผ่านใบเบิก)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: `stock.group_stock_user` · การขอเบิกใช้กลุ่มของ `stock_request`
- เงื่อนไขสิทธิ์: มี `od19_department_rule.xml` (ir.rule ตามแผนก) ใน `od19_goods_issue`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ใบเบิก (Goods Issue)** ที่ขอและอนุมัติแล้ว (จาก R5 `od19_goods_issue` / `stock_request.order`)
- พนักงานผู้จ่ายมี **แผนกพร้อมรหัส (`hr.department.code`)** — เพราะระบบเติม DEPT จากแผนกผู้ใช้
- ประเภทการดำเนินการแบบ `outgoing` (Deliveries) พร้อม default locations

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ใบเบิกสินค้า (Goods Issue) | R5 / `stock_request.order` → `stock.picking` | ใช่ |
| รหัสแผนก (DEPT) | `hr.department.code` / auto | ใช่ (ฝั่งส่ง) |
| เหตุผลการส่ง | ผู้จ่ายของ | ไม่ (default = ส่งมอบสินค้า) |
| ผู้ติดต่อ/เบอร์ติดต่อสำหรับจัดส่ง | ใบสั่งขาย / ผู้ติดต่อ (auto) | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- **จ่าย/ส่งมอบ:** `Inventory → Operations → Transfers → Deliveries (การจัดส่ง)`
- **ขอ/ดูใบเบิก:** `Stock Requests → Operations → ใบเบิกสินค้า / Goods Issue`
- **จัดการประเภทการเบิก:** `Stock Requests → Master Data → ประเภทการเบิก / Issue Types`

> **ยืนยันจาก DB:** Deliveries id 260 (server action 432) · Goods Issue id 734 (action 1022) · Issue Types id 735 · ใต้ Stock Requests root id 728

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. **ฝั่งขอเบิก (R5/R3):** เปิด `Stock Requests → Operations → ใบเบิกสินค้า / Goods Issue` → New → ระบบเติม **แผนกที่ขอเบิก / Requesting Department** และ **ผู้ขอเบิก / Requested By (Employee)** จากพนักงานของผู้ใช้ → เลือก **ประเภทการเบิก / Issue Type**, **งาน/โครงการ / Job**, กรอก **เหตุผลการเบิก / Issue Reason** → บันทึก (ระบบออกรหัส `GI/<DEPT>/#####`)
2. **ฝั่งจ่ายของ (R6):** ไปที่ `Inventory → Operations → Transfers → Deliveries` → เปิดเอกสารส่งที่สร้างจากใบเบิก
3. กรอก/ตรวจ **DEPT (Department Code)** — ระบบเติมจากรหัสแผนกของผู้ใช้ (ต้องตรงกับรหัสที่มีใน `hr.department`)
4. ติ๊ก **เหตุผลการส่ง** ที่ถูกต้อง (สามารถเลือกได้หลายข้อ — ระบบจะรวมเป็นข้อความ)
5. ตรวจ **ผู้ติดต่อ / เบอร์ติดต่อ** (ระบบเติมจากใบสั่งขาย/ผู้ติดต่อให้ถ้าว่าง)
6. ตรวจ **Project / โครงการ** บนเอกสาร (ระบบเติมจาก `sale.order.od19_project_id` ให้ถ้าว่าง)
7. ตรวจว่าเอกสารอ้างอิงชื่อขึ้นต้นด้วย `WH/<DEPT>/OUT/00001`
8. กด **Validate / ยืนยัน** → พิมพ์ใบปะหน้า **FM-PU-12** (ถ้าต้องการ)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_department_code` | DEPT | `od19_delivery_label` | Char · บังคับฝั่งส่ง · ต้องตรงกับ `hr.department.code` |
| `od19_reason_claim` | สินค้าเคลม | `od19_delivery_label` | Boolean |
| `od19_reason_return` | สินค้าส่งคืน | `od19_delivery_label` | Boolean |
| `od19_reason_damaged` | สินค้าชำรุด | `od19_delivery_label` | Boolean |
| `od19_reason_under_warranty` | สินค้าอยู่ในประกัน | `od19_delivery_label` | Boolean |
| `od19_reason_delivery` | ส่งมอบสินค้า | `od19_delivery_label` | Boolean · default True |
| `od19_reason_important_document` | เอกสารสำคัญ | `od19_delivery_label` | Boolean |
| `od19_delivery_reason_display` | เหตุผลการส่ง | `od19_delivery_label` | Char (compute store · รวมเหตุผลที่ติ๊ก) |
| `od19_contact_name` | ผู้ติดต่อ | `od19_delivery_label` | Char |
| `od19_contact_phone` | เบอร์ติดต่อ | `od19_delivery_label` | Char |
| `project_id` | Project / โครงการ | core `project_stock` | M2O `project.project` (auto จาก SO) |

### 9.1 Field ใบเบิก (`stock.request.order` — `od19_goods_issue`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_issue_type_id` | ประเภทการเบิก / Issue Type | M2O `od19.goods.issue.type` (tracking) |
| `department_id` | แผนกที่ขอเบิก / Requesting Department | M2O `hr.department` (compute store) |
| `od19_employee_id` | ผู้ขอเบิก / Requested By (Employee) | M2O `hr.employee` (compute store) |
| `od19_job_id` | งาน/โครงการ / Job | M2O `project.project` (tracking) |
| `od19_reason` | เหตุผลการเบิก / Issue Reason | Text (tracking) |

### 9.2 Field บนใบส่งที่ดึงจากใบเบิก (`stock.picking` — `od19_goods_issue`)
| Field | คำแปล (TH) | หมายเหตุ |
|---|---|---|
| `od19_goods_issue_reason` | เหตุผลการเบิก / Issue Reason | compute store · dึงจาก order |
| `od19_goods_issue_department_id` | แผนกที่ขอเบิก / Requesting Department | compute store · ดึงจาก order |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_department_code` | บังคับ (ฝั่งส่ง) | ที่ระดับโมเดลไม่ `required` (กันปัญหา schema กับข้อมูลเดิม) แต่บังคับผ่าน constraint + UI |
| `od19_reason_delivery` | มีค่า default | เหตุผลเริ่มต้น = ส่งมอบสินค้า |
| `od19_contact_name` / `_phone` | ทางเลือก | เติมอัตโนมัติจากผู้ติดต่อ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Validate / ยืนยัน (core) | ยืนยันการส่งมอบ | สต็อกออก · เอกสาร Done |
| Action ขอเบิกของ `stock_request` | ยื่น/อนุมัติใบเบิก | สร้าง picking สำหรับจ่าย |

> ป้ายปุ่มของ OCA `stock_request` และ core delivery — **[NV-R6-03]**

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| เอกสารส่ง (`outgoing`) ไม่มี DEPT | "DEPT (Department Code) is required on the delivery order." | Verified |
| DEPT ไม่ตรงกับรหัสแผนกใด ๆ | "Department code '%(code)s' is not valid. Please select a code that exists on a department (e.g. IA, BA, TA, DES, FA)." | Verified |

> **การจัดรูปแบบชื่อเอกสาร:** `_format_name_with_department` แปลง `WH/OUT/00001` → `WH/IA/OUT/00001` (ถ้ามีรหัสแผนกเดิม segment ที่ 2 ระบบแทนที่ให้ ไม่ซ้ำ) · เฉพาะ picking ที่ยังไม่ Done/Cancel
> **การเบิก:** `GI/<dept_code>/#####` (padding 5) แยกลำดับตามแผนก (fallback `GEN`) — ผ่าน `_od19_get_goods_issue_sequence`

## 13. ผลลัพธ์หลังดำเนินการ (Output)
การส่งมอบสถานะ Done · ชื่อเอกสารมี DEPT (`WH/<DEPT>/OUT/…`) · ใบปะหน้า FM-PU-12 มี CODE / Customer / Project / DEPT / เหตุผล / ผู้ติดต่อ ครบ
ใบเบิกมีรหัส `GI/<DEPT>/#####` และมีเหตุผล/แผนก/พนักงาน/งาน ผูกครบ

## 14. สถานะที่เกิดขึ้น (Status/State)
- การส่งใช้สถานะ core `stock.picking` (`Waiting → Ready → Done`)
- ใบเบิก (`stock.request.order`) ใช้สถานะของ OCA `stock_request` — **[NV-R6-03]**

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R6-TRANSPORT (ขนส่ง–ส่งมอบ) · R7 (วางบิล/รับรู้รายได้)
Related Role: R5 (โครงการ), R3 (ขาย), R7 (บัญชี)

## 16. กรณีปกติ (Happy Path)
ขอเบิก (แผนก/งาน/เหตุผล) → R6 เปิด Deliveries → DEPT ถูกเติม → ติ๊กเหตุผล → Validate → พิมพ์ FM-PU-12 → ส่งของ

## 17. กรณีพิเศษ (Exception Path)
- **ไม่กรอก DEPT (เอกสารส่ง):** ระบบบล็อก "DEPT (Department Code) is required on the delivery order."
- **กรอก DEPT ผิด:** ระบบบล็อก "Department code '%(code)s' is not valid…" → ไปตรวจรหัสแผนกใน `hr.department`
- **ชื่อเอกสารไม่มี DEPT:** ระบบจัดรูปแบบให้ใหม่ตอน save/แก้ DEPT (เฉพาะที่ยังไม่ Done)
- **ผู้ใช้ไม่มีรหัสแผนก:** ระบบเติม DEPT ไม่ได้ → กรอกเองตามรหัสที่มี

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "DEPT (Department Code) is required on the delivery order." | ไม่มีค่า DEPT บนเอกสารส่ง | กรอก DEPT ให้ตรงกับรหัสแผนก |
| "Department code '..' is not valid…" | รหัสไม่ตรงกับ `hr.department.code` | ใช้รหัสที่กำหนดไว้ (IA, BA, TA, DES, FA) |
| เหตุผลการส่งว่าง | ไม่ได้ติ๊กเหตุผล | ติ๊กอย่างน้อยหนึ่งข้อ |
| ใบเบิกไม่ขึ้นรหัส GI/… | ไม่มีแผนกให้ resolve | ตรวจแผนกของพนักงานผู้ขอเบิก |

## 19. ข้อควรระวัง
- **DEPT บังคับเฉพาะฝั่งส่ง (outgoing)** — การรับ/ย้ายภายในระบบไม่บังคับ
- **อย่าใช้ Project 2 ฟิลด์ซ้ำ** — ระบบใช้ `project_id` มาตรฐานของ core `project_stock` (ไม่ประกาศฟิลด์ซ้ำ)
- รหัส DEPT ต้องมีใน `hr.department.code` ก่อน จึงจะผ่านการตรวจ

## 20. Internal Control
- **การควบคุม:** บังคับ DEPT + ตรวจความถูกต้องของรหัสแผนก (constraint) · เหตุผลการส่งถูกบันทึกเป็นหลักฐาน
- **หลักฐาน:** ใบปะหน้า FM-PU-12 · ใบเบิก `GI/<DEPT>/#####`
- **SoD:** ผู้ขอเบิก (R5/R3) แยกจากผู้จ่ายของ (R6)

## 21. Related Tasks
- prev: T-R6-RECEIPT · next: T-R6-TRANSPORT · shared: R5 §5.4 (เบิกวัสดุ), T-R6-MATERIAL

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_goods_issue` + `od19_delivery_label` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-transport"></a>
# T-R6-TRANSPORT · จัดการขนส่งและบันทึกการส่งมอบ (Transportation)

> บาทบาท: R6 · กระบวนการ: 6.4 ขนส่ง · โมดูล: `od19_transportation` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (ยืนยันใบขนส่งต้องผ่าน Tier Validation เมื่อมีค่าใช้จ่าย)

## 1. ชื่อกระบวนการ
จัดการใบขนส่งและบันทึกการส่งมอบ (Transport Order Management)

## 2. วัตถุประสงค์
วางแผนการขนส่ง (ยานพาหนะ/พนักงานขับ/เส้นทาง/ค่าใช้จ่าย) ผูกกับใบโอนสินค้า (Transfers) และติดตามสถานะจนถึงส่งมอบ โดยมีการอนุมัติผ่าน **Tier Validation** เมื่อค่าใช้จ่ายเกินเกณฑ์

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่ขนส่ง/คลัง** — ผู้สร้างใบขนส่ง
- **ผู้อนุมัติ (Tier Validation)** — ผู้อนุมัติใบขนส่งที่เกินเกณฑ์ค่าใช้จ่าย

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: ใช้ `base_tier_validation` (ผู้อนุมัติตาม tier definition ของบริษัท)
- เงื่อนไขสิทธิ์: ใบขนส่งที่ค่าใช้จ่ายเกินเกณฑ์ต้องได้รับการ validate ก่อนยืนยัน

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ยานพาหนะ (`fleet.vehicle`)** และ **พนักงานขับ (`hr.employee`)**
- มี **เส้นทาง (`od19.transport.route`)** ถ้าต้องการเลือกเส้นทางสำเร็จรูป
- มี **Transfer (stock.picking)** ที่จะผูกกับการขนส่ง

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ยานพาหนะ / พนักงานขับ | `fleet`, `hr` | ใช่ (ตอน Confirm) |
| เส้นทาง (Route) | `od19.transport.route` | ไม่ |
| ต้นทาง/ปลายทาง | ผู้ใช้ | ใช่ |
| ค่าใช้จ่ายขนส่ง | ผู้ใช้ | ไม่ (มีผลต่อการอนุมัติ) |
| ใบโอน (Transfers) ที่ผูก | `stock.picking` | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Inventory → Products → Transportation`

- **ใบขนส่ง:** `Inventory → Products → Transportation → Transport Orders`
- **เส้นทาง:** `Inventory → Products → Transportation → Transport Routes`

> **ยืนยันจาก DB:** Transportation id 414 · Transport Orders 415 (action 668) · Transport Routes 416 (action 669)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Products → Transportation → Transport Orders` → New
2. เลือก **Vehicle / ยานพาหนะ**, **Driver / พนักงานขับ**, (ถ้ามี) **Route / เส้นทาง**
3. กรอก **Origin / ต้นทาง** และ **Destination / ปลายทาง** (บังคับ) · **Distance (km) / ระยะทาง** · **Transport Cost / ค่าใช้จ่ายขนส่ง**
4. เลือก **Transfers / ใบโอน** ที่จะผูก (M2M) — ตั้ง **Departure Time / Arrival Time** ถ้าทราบ
5. กด **Confirm** — ถ้าค่าใช้จ่ายเกินเกณฑ์ ระบบจะเปลี่ยนเป็น **Waiting Approval** และสร้างคำขอ validate
6. ผู้อนุมัติทำการ Validate → กด **Confirm อีกครั้ง** เพื่อยืนยัน
7. กดปุ่ม **เริ่มขนส่ง (Start Transit)** → ระบบตั้ง `departure_time` → สถานะ In Transit
8. กดปุ่ม **ส่งมอบ (Deliver)** → ระบบตั้ง `arrival_time` → สถานะ Delivered

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `date` | Date | `od19.transport.order` | Date · default วันนี้ · required |
| `vehicle_id` | Vehicle | `od19.transport.order` | M2O `fleet.vehicle` |
| `driver_id` | Driver | `od19.transport.order` | M2O `hr.employee` |
| `route_id` | Route | `od19.transport.order` | M2O `od19.transport.route` |
| `origin_location` | Origin | `od19.transport.order` | Char · required |
| `destination_location` | Destination | `od19.transport.order` | Char · required |
| `distance_km` | Distance (km) | `od19.transport.order` | Float |
| `transport_cost` | Transport Cost | `od19.transport.order` | Monetary |
| `picking_ids` | Transfers | `od19.transport.order` | M2M `stock.picking` (rel `od19_transport_order_picking_rel`) |
| `departure_time` / `arrival_time` | Departure / Arrival Time | `od19.transport.order` | Datetime |

### 9.1 เส้นทาง (`od19.transport.route`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `name` | Route Name | Char · required |
| `code` | Code | Char |
| `origin` / `destination` | Origin / Destination | Char · required |
| `distance_km` / `estimated_hours` | Distance (km) / Estimated Hours | Float |
| `active` | Active | Boolean (default True) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `vehicle_id` | บังคับ (ตอน Confirm) | ถ้าว่าง ระบบบล็อก |
| `driver_id` | บังคับ (ตอน Confirm) | ถ้าว่าง ระบบบล็อก |
| `origin_location` / `destination_location` | บังคับ | ระดับโมเดล required |
| `route_id` / `transport_cost` | ทางเลือก | ค่าใช้จ่ายมีผลต่อ tier |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (`action_confirm`) | ยืนยันใบขนส่ง | ถ้าเกินเกณฑ์ → Waiting Approval + ขอ validate · ไม่งั้น → Confirmed |
| Start Transit (`action_start_transit`) | เริ่มขนส่ง | state = In Transit · ตั้ง `departure_time` |
| Deliver (`action_deliver`) | บันทึกส่งมอบ | state = Delivered · ตั้ง `arrival_time` |
| Cancel (`action_cancel`) | ยกเลิก | state = Cancelled (ยกเว้น Delivered) |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Confirm โดยไม่มี Vehicle | "Please specify a vehicle." | Verified |
| Confirm โดยไม่มี Driver | "Please specify a driver." | Verified |
| Confirm ขณะรอ Tier Validation | "This transport order is waiting for tier validation before it can be confirmed." | Verified |
| Start Transit ขณะไม่ใช่ Confirmed | "Only confirmed orders can start transit." | Verified |
| Deliver ขณะไม่ใช่ In Transit | "Only in-transit orders can be delivered." | Verified |
| Cancel ใบที่ Delivered แล้ว | "Delivered orders cannot be cancelled." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบขนส่งที่มีสถานะครบเส้นทาง (Confirmed → In Transit → Delivered) · ผูกกับใบโอน · มีเวลาออก–ถึงจริง · มีค่าใช้จ่ายและ (ถ้าเกินเกณฑ์) ประวัติการอนุมัติ

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Waiting Approval → Confirmed → In Transit → Delivered` (หรือ `Cancelled`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (บันทึกค่าใช้จ่ายขนส่ง) · ปิดงานส่งมอบ
Related Role: R7

## 16. กรณีปกติ (Happy Path)
New → เลือก Vehicle/Driver → กรอกต้นทาง/ปลายทาง/ค่าใช้จ่าย → Confirm → Start Transit → Deliver

## 17. กรณีพิเศษ (Exception Path)
- **ค่าใช้จ่ายเกินเกณฑ์:** Confirm จะพาไป Waiting Approval → ต้องรอผู้อนุมัติ validate ก่อน → กด Confirm อีกครั้ง
- **ไม่มี Vehicle/Driver:** ระบบเตือนให้กรอกก่อน Confirm
- **ยกเลิกใบที่ส่งแล้ว:** ระบบไม่อนุญาต ("Delivered orders cannot be cancelled.")

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "This transport order is waiting for tier validation…" | ค่าใช้จ่ายเกินเกณฑ์และยังไม่ validate | ให้ผู้อนุมัติ validate ก่อนกด Confirm อีกครั้ง |
| "Please specify a vehicle."/"…driver." | ไม่ได้เลือก | เลือก Vehicle/Driver |
| "Only in-transit orders can be delivered." | กด Deliver ก่อน Start Transit | กด Start Transit ก่อน |

## 19. ข้อควรระวัง
- **ลำดับสถานะตายตัว** — ยืนยัน → เริ่มขนส่ง → ส่งมอบ เท่านั้น
- **Tier Validation ตรวจจากค่าใช้จ่าย** — ถ้าแก้ค่าใช้จ่ายหลังยืนยัน อาจกระทบการ validate
- ใบที่ Delivered แล้วยกเลิกไม่ได้

## 20. Internal Control
- **การควบคุม:** Tier Validation (อนุมัติเมื่อค่าใช้จ่ายเกินเกณฑ์) · สถานะบังคับลำดับ (state machine)
- **หลักฐาน:** ใบขนส่ง + เวลาออก/ถึงจริง + ประวัติการอนุมัติ (tier)
- **SoD:** ผู้อนุมัติใบขนส่งควรเป็นคนละคนกับผู้สร้าง

## 21. Related Tasks
- prev: T-R6-ISSUE · shared: R7 (ค่าใช้จ่ายขนส่ง)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_transportation` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-return"></a>
# T-R6-RETURN · รับคืนสินค้าและประมวลผล (Product Return / RMA)

> บทบาท: R6 · กระบวนการ: 6.5 คืนสินค้า · โมดูล: `od19_product_return` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R10 หลังการขาย/R3 ขาย → R6 รับคืน) · `[SoD]` (อนุมัติคืน/คืนเงิน)

## 1. ชื่อกระบวนการ
รับคืนสินค้าจากลูกค้าและประมวลผล (Product Return / RMA)

## 2. วัตถุประสงค์
บันทึกคำขอคืนสินค้า ระบุเหตุผล ตรวจ/อนุมัติ รับของคืนเข้าคลัง (สร้างใบรับ) และออก **ใบลดหนี้ (Credit Note / Refund)** ให้ลูกค้า พร้อมประวัติตามสถานะ

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลัง/บริการ** — ผู้รับคืนของ
- **R10 ฝ่ายหลังการขาย** — ผู้เปิด RMA (handoff)
- **ผู้อนุมัติ** — ผู้อนุมัติการคืน/คืนเงิน

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บาทบาท: `role_warehouse_officer` / `role_after_sales`
- กลุ่ม Odoo: อ้าง `stock`, `sale`, `account`
- เงื่อนไขสิทธิ์: โมดูลพึ่ง `od19_service_warranty` + `od19_delivery_label`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ลูกค้า (`res.partner`)** และ **สินค้า** ที่จะรับคืน
- (ถ้าจะคืนเงิน) มี **ใบแจ้งหนี้ (`account.move`)** หรือระบุ **Refund Amount**
- มี **ประเภทการดำเนินการ `incoming`** พร้อม default locations (สำหรับรับของคืน)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า | `res.partner` | ใช่ |
| สินค้า + จำนวน | ผู้เปิด RMA | ใช่ |
| เหตุผลการคืน | ผู้เปิด RMA | ใช่ |
| Serial/Lot | ถ้าเป็นสินค้าติดตามล็อต | ไม่ |
| ใบสั่งขาย / ใบแจ้งหนี้ | `sale.order` / `account.move` | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`After-Sales (บริการหลังการขาย, ใต้ Sales) → After-Sales Reporting → Product Returns`

> **ยืนยันจาก DB:** After-Sales id 956 (parent 193 Sales) · After-Sales Reporting 720 · Product Returns 724 (action 1010)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `After-Sales → After-Sales Reporting → Product Returns` → New
2. เลือก **Customer / ลูกค้า**, **Product / สินค้า**, **Serial/Lot** (ถ้ามี), กรอก **Quantity / จำนวน** (default 1)
3. เลือก **Reason / เหตุผล** (6 ตัวเลือก) และกรอกคำอธิบายถ้าจำเป็น
4. (ถ้ามี) ผูก **Sales Order** / **Invoice** / **Warranty Claim** และระบุ **Return Date / วันที่คืน**
5. กด **Confirm** → สถานะ Confirmed
6. กด **Approve** → สถานะ Approved
7. กด **Return** (รับของคืน) → ระบบสร้าง **ใบรับสินค้า (incoming picking)** → สถานะ Returned
8. กด **Refund** → ระบบสร้าง **ใบลดหนี้ (Credit Note)** ให้ลูกค้า → สถานะ Refunded
9. (ถ้าไม่ผ่าน) กด **Reject** → เปิด wizard กรอก **Rejection Reason / เหตุผลการปฏิเสธ** → สถานะ Rejected

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `partner_id` | Customer | `od19.product.return` | M2O `res.partner` · required |
| `product_id` | Product | `od19.product.return` | M2O `product.product` · required |
| `lot_id` | Serial/Lot | `od19.product.return` | M2O `stock.lot` (domain ตามสินค้า) |
| `quantity` | Quantity | `od19.product.return` | Float · default 1 · required |
| `uom_id` | Unit of Measure | `od19.product.return` | related `product_id.uom_id` (readonly) |
| `reason` | Reason | `od19.product.return` | Selection: Defective/สินค้าชำรุด · Wrong Product/สินค้าผิด · Damaged in Transit/สินค้าชำรุดระหว่างขนส่ง · Not as Described/ไม่ตรงตามรายละเอียด · Warranty Claim/เคลมประกัน · Other/อื่นๆ |
| `sale_order_id` | Sales Order | `od19.product.return` | M2O `sale.order` |
| `invoice_id` | Invoice | `od19.product.return` | M2O `account.move` (out_invoice) |
| `warranty_claim_id` | Warranty Claim | `od19.product.return` | M2O `od19.warranty.claim` |
| `return_date` | Return Date | `od19.product.return` | Date · default วันนี้ · required |
| `refund_amount` | Refund Amount | `od19.product.return` | Monetary |
| `rejection_reason` | Rejection Reason | `od19.product.return` | Text (จาก wizard) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `partner_id` / `product_id` / `quantity` / `reason` / `return_date` | บังคับ | ระดับโมเดล |
| `refund_amount` | ทางเลือก | ถ้าไม่กรอก ระบบใช้ราคาจากบรรทัดใบแจ้งหนี้ที่ตรงสินค้า |
| `rejection_reason` | บังคับ (ใน wizard) | เฉพาะตอน Reject |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (`action_confirm`) | ยืนยันคำขอคืน | Draft → Confirmed |
| Approve (`action_approve`) | อนุมัติ | Confirmed → Approved |
| Return (`action_return`) | รับของคืน | สร้าง incoming `stock.picking` → Returned |
| Refund (`action_refund`) | ออกใบลดหนี้ | สร้าง `account.move` (out_refund) → Refunded |
| Reject (`action_reject`) | เปิด wizard ปฏิเสธ | (หลังกรอก) → Rejected |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| จำนวน ≤ 0 | "Quantity must be greater than zero." | Verified |
| Confirm ขณะไม่ใช่ Draft | "Only draft returns can be confirmed." | Verified |
| Approve ขณะไม่ใช่ Confirmed | "Only confirmed returns can be approved." | Verified |
| Reject ใบที่ Returned/Refunded/Rejected แล้ว | "A %s return cannot be rejected." | Verified |
| Return ขณะไม่ใช่ Approved | "Only approved returns can be received." | Verified |
| Refund ขณะไม่ใช่ Returned/Approved | "Only returned or approved returns can be refunded." | Verified |
| ไม่มีประเภทการดำเนินการ `incoming` | "No incoming operation type is configured for company %s, so the returned goods cannot be received." | Verified |
| ประเภทการรับขาด default location | "The incoming operation type %s is missing its default source or destination location." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำขอคืนที่มีสถานะครบ · ใบรับสินค้าคืนเข้าคลัง (เมื่อกด Return) · ใบลดหนี้ (เมื่อกด Refund) · เหตุผล/หลักฐานครบ

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Confirmed → Approved → Returned → Refunded` (หรือ `Rejected`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (ออกใบลดหนี้/ปรับปรุงบัญชี) · T-R6-COUNT (ถ้าต้องปรับสต็อก)
Related Role: R10 (หลังการขาย), R3 (ขาย), R7 (บัญชี)

## 16. กรณีปกติ (Happy Path)
New → กรอกลูกค้า/สินค้า/จำนวน/เหตุผล → Confirm → Approve → Return (ได้ใบรับของคืน) → Refund (ได้ใบลดหนี้)

## 17. กรณีพิเศษ (Exception Path)
- **จำนวน ≤ 0:** ระบบบล็อก "Quantity must be greater than zero."
- **กด Approve ก่อน Confirm:** ระบบบล็อกตามสถานะ
- **ปฏิเสธคำขอ:** กด Reject → กรอกเหตุผล → Rejected
- **รับของคืนไม่ได้:** ไม่มี operation type `incoming` → ระบบแจ้งให้ตั้งค่าก่อน
- **คืนเงินซ้ำ:** ถ้ามี `refund_move_id` แล้ว ระบบเปิดใบเดิมแทน (idempotent)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only confirmed returns can be approved." | กดเรียงผิดลำดับ | กด Confirm ก่อน Approve |
| "Only approved returns can be received." | ยังไม่อนุมัติ | กด Approve ก่อน Return |
| "No incoming operation type is configured…" | ไม่มี operation type รับของ | ตั้งค่า Operation Type incoming |
| "A rejected return cannot be rejected." | กด Reject ซ้ำ | — |

## 19. ข้อควรระวัง
- **ลำดับสถานะตายตัว** — Draft → Confirmed → Approved → Returned → Refunded
- **ห้ามปฏิเสธใบที่รับของ/คืนเงินแล้ว**
- ตรวจ **Serial/Lot** ให้ตรงสินค้าที่คืนจริง

## 20. Internal Control
- **การควบคุม:** อนุมัติการคืน (Approve) แยกจากผู้เปิดคำขอ · บังคับเหตุผล (reason) และจำนวน > 0
- **หลักฐาน:** เอกสารคืน + ใบรับของคืน (picking) + ใบลดหนี้ (credit note)
- **SoD:** ผู้เปิด RMA ≠ ผู้อนุมัติ ≠ ผู้ออกใบลดหนี้ (บัญชี)

## 21. Related Tasks
- prev: T-R6-ISSUE · related: T-R6-COUNT (ปรับสต็อก), R10 (หลังการขาย) · shared: R7 (ใบลดหนี้)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_product_return` + `reject_wizard` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-count"></a>
# T-R6-COUNT · ตรวจนับสต็อก (Inventory Audit Count)

> บาทบาท: R6 · กระบวนการ: 6.6 ตรวจนับ & ปรับปรุงสต็อก · โมดูล: `od19_inventory_audit_count`, `od19_inventory_reporting` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (ผู้อนุมัติปรับสต็อกต้องเป็นผู้จัดการคลัง)

## 1. ชื่อกระบวนการ
ตรวจนับสต็อกและอนุมัติปรับปรุง (Inventory Audit Count)

## 2. วัตถุประสงค์
บันทึกการนับสินค้าจริงเทียบกับจำนวนในระบบ (System Qty) ตรวจผลต่าง (Variance) ผ่านการอนุมัติ แล้วปรับปรุงสต็อก (quant) ให้ตรง พร้อมรายงานความแม่นยำ (Inventory Accuracy) และงานค้าง (Movement Backlog)

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลัง** — ผู้ตั้งรอบนับ/นับ/ส่งขออนุมัติ
- **ผู้จัดการคลัง** — ผู้อนุมัติปรับปรุงสต็อก (`stock.group_stock_manager`)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: `stock.group_stock_user` (ผู้ตรวจนับ) · `stock.group_stock_manager` (**บังคับ** ตอนสร้างปรับปรุง — SoD)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ตำแหน่งจัดเก็บ (`stock.location`)** ที่จะนับ
- มี **Quant (`stock.quant`)** ของสินค้าในตำแหน่งนั้น

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ตำแหน่งจัดเก็บ | `stock.location` | ใช่ |
| บรรทัดนับ (Count Line) + จำนวนนับจริง | ผู้ตรวจนับ | ใช่ (≥1 บรรทัด) |
| Quant ที่จะนับ | ระบบ (เลือกจาก quant) | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
- **ตรวจนับ:** `Inventory → Products → Audit Counts`
- **รายงานความแม่นยำ:** `Inventory → Reporting → Inventory Accuracy`
- **งานค้าง (Movement Backlog):** `Inventory → Reporting → Movement Backlog`

> **ยืนยันจาก DB:** Audit Counts id 481 (action 737) · Inventory Accuracy id 304 (action 515) · Movement Backlog id 303 (action 514)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Products → Audit Counts` → New → ระบุ **Name / ชื่อ** และ **Location / ตำแหน่ง**
2. เพิ่ม **Line / บรรทัดนับ** → เลือก **Quant** (ระบบดึง **Product** และ **System Qty** ให้) → กรอก **Counted Qty / จำนวนนับจริง**
3. ระบบคำนวณ **Variance Qty / ผลต่าง** ให้อัตโนมัติ (Counted − System)
4. กด **Mark as Counted** (สถานะต้องเป็น Scheduled และมีบรรทัดอย่างน้อย 1)
5. กด **Submit for Approval** → สถานะ Pending Approval
6. **ผู้จัดการคลัง** กด **Create Adjustment** → ระบบตั้งจำนวนใน quant = จำนวนนับจริง และเรียก `action_apply_inventory` (ลงบัญชีตามวิธีของหมวดสินค้า) → สถานะ Adjusted + บันทึก **Approved By**
7. กด **Mark as Reviewed** → สถานะ Reviewed
8. (ถ้าจำเป็น) กด **Cancel** ได้เมื่อยังไม่ Adjusted/Reviewed · และ **Reset to Scheduled** ได้เมื่อ Cancelled

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Name | `od19.stock.count.session` | Char · required |
| `location_id` | Location | `od19.stock.count.session` | M2O `stock.location` · required |
| `line_ids` | Line | `od19.stock.count.session` | O2m `od19.stock.count.line` |
| `variance_count` | Variances | `od19.stock.count.session` | Integer (compute) |
| `approved_by` | Approved By | `od19.stock.count.session` | M2O `res.users` (readonly) |
| `quant_id` | Quant | `od19.stock.count.line` | M2O `stock.quant` · required |
| `product_id` | Product | `od19.stock.count.line` | related `quant_id.product_id` (store) |
| `system_qty` | System Qty | `od19.stock.count.line` | Float (readonly · auto) |
| `counted_qty` | Counted Qty | `od19.stock.count.line` | Float · required |
| `variance_qty` | Variance Qty | `od19.stock.count.line` | Float (compute store) |

### 9.1 รายงาน (SQL view)
| Model | Field หลัก |
|---|---|
| `od19.report.inventory.accuracy` | `session_id` · `location_id` · `state` · `line_count` · `variance_line_count` · `total_variance_qty` |
| `od19.report.inventory.movement.backlog` | `picking_id` · `flow_class` · `execution_state` · `reference_document` |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `location_id` | บังคับ | ต้องตรงกับตำแหน่งของ quant ในบรรทัด |
| `line_ids` | บังคับ (≥1 ก่อน mark counted) | ระบบเตือนถ้าไม่มี |
| `counted_qty` | บังคับ | ต้องกรอกทุกบรรทัดที่จะนับ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Mark as Counted (`action_mark_counted`) | ปิดการนับ | Scheduled → Counted |
| Submit for Approval (`action_submit_for_approval`) | ส่งขออนุมัติ | Counted → Pending Approval |
| Create Adjustment (`action_create_adjustment`) | อนุมัติ+ปรับสต็อก | Pending Approval → Adjusted · ตั้ง quant = counted |
| Mark as Reviewed (`action_mark_reviewed`) | ทบทวน | Adjusted → Reviewed |
| Cancel (`action_cancel`) | ยกเลิก | → Cancelled |
| Reset to Scheduled (`action_reset_to_scheduled`) | เริ่มใหม่ | Cancelled → Scheduled |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Mark Counted ขณะไม่ใช่ Scheduled | "Only scheduled count sessions can be marked as counted." | Verified |
| ไม่มีบรรทัดก่อน Mark Counted | "Please add at least one count line before marking as counted." | Verified |
| Submit ขณะไม่ใช่ Counted | "Only counted sessions can be submitted for approval." | Verified |
| Create Adjustment ขณะไม่ใช่ Pending Approval | "Adjustments can only be created for sessions pending approval." | Verified |
| Create Adjustment โดยไม่ใช่ผู้จัดการคลัง | "Only inventory managers can approve count adjustments." | Verified |
| Mark Reviewed ขณะไม่ใช่ Adjusted | "Only adjusted sessions can be marked as reviewed." | Verified |
| Cancel ขณะ Adjusted/Reviewed | "Adjusted or reviewed sessions cannot be cancelled." | Verified |
| Reset ขณะไม่ใช่ Cancelled | "Only cancelled sessions can be reset to scheduled." | Verified |
| Quant ต่างตำแหน่งกับ session | "Count line quant must belong to the same location as the session." | Verified |
| Quant ซ้ำในรอบเดียว | "A quant can only be counted once within the same session." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
รอบตรวจนับที่สถานะ Reviewed · สต็อกใน quant ถูกปรับให้ตรงจำนวนนับจริง (และลงบัญชีถ้า real-time) · มีผู้อนุมัติ (Approved By) บันทึกไว้ · รายงาน Inventory Accuracy / Movement Backlog ทำงาน

## 14. สถานะที่เกิดขึ้น (Status/State)
`Scheduled → Counted → Pending Approval → Adjusted → Reviewed` (หรือ `Cancelled` → reset กลับ `Scheduled`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (ปรับปรุงบัญชีมูลค่าสต็อก ถ้าจำเป็น) · T-R6-REVALUE
Related Role: R7

## 16. กรณีปกติ (Happy Path)
New → ใส่บรรทัดนับ → Mark Counted → Submit → ผู้จัดการคลัง Create Adjustment → Mark Reviewed

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีบรรทัด:** ระบบเตือน "Please add at least one count line…"
- **ผู้ใช้นับไม่มีสิทธิ์ผู้จัดการ:** Create Adjustment ถูกบล็อก → ให้ผู้จัดการคลังทำ
- **Quant ต่างตำแหน่ง/ซ้ำ:** ระบบขึ้น ValidationError ตาม §12
- **ต้องแก้หลัง Adjusted/Reviewed:** ยกเลิกไม่ได้ → ต้องตั้งรอบใหม่

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only inventory managers can approve count adjustments." | ผู้ใช้ไม่มี `stock.group_stock_manager` | ให้ผู้จัดการคลังอนุมัติ |
| "…quant must belong to the same location…" | เลือก quant คนละตำแหน่ง | เลือก quant ที่อยู่ตำแหน่งเดียวกับ session |
| "A quant can only be counted once…" | นับ quant ซ้ำ | รวมเป็นบรรทัดเดียว |
| "Adjusted or reviewed sessions cannot be cancelled." | พยายามยกเลิกรอบที่ปรับแล้ว | ปล่อยไว้ หรือสร้างรอบใหม่ |

## 19. ข้อควรระวัง
- **SoD ชัดเจน** — ผู้นับ ≠ ผู้อนุมัติปรับสต็อก
- ห้าม**นับซ้ำ** quant เดียวในรอบเดียว
- การปรับสต็อกกระทบ **valuation/บัญชี** ทันที (ผ่าน `action_apply_inventory`)

## 20. Internal Control
- **การควบคุม:** ต้องเป็นผู้จัดการคลังจึงอนุมัติปรับสต็อก · บันทึก Approved By · บังคับบรรทัด + ความสอดคล้องตำแหน่ง
- **หลักฐาน:** รอบตรวจนับ + Variance + ผู้อนุมัติ · รายงาน Inventory Accuracy
- **SoD:** ผู้บันทึกการนับ แยกจากผู้อนุมัติ

## 21. Related Tasks
- related: T-R6-REVALUE (ปรับมูลค่า) · T-R6-TRANSFER (ย้ายของ) · shared: R7 (บัญชี)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_inventory_audit_count` + `od19_inventory_reporting` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-revalue"></a>
# T-R6-REVALUE · ปรับปรุงมูลค่าสต็อก (Stock Valuation Adjustment)

> บาทบาท: R6 · กระบวนการ: 6.6 ตรวจนับ & ปรับปรุงสต็อก · โมดูล: `od19_stock_valuation_adjustment` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (ผู้อนุมัติต้องเป็นผู้จัดการคลัง)

## 1. ชื่อกระบวนการ
ปรับปรุงมูลค่าสต็อก (Stock Valuation Adjustment)

## 2. วัตถุประสงค์
ปรับ **มูลค่าต่อหน่วย (standard price)** ของสินค้า (Price Change / Write-Up / Write-Down) พร้อม **audit trail** และลง **Journal Entry** เมื่อหมวดสินค้าใช้บัญชีแบบ real-time

## 3. ผู้ใช้งานเป้าหมาย
- **R6 เจ้าหน้าที่คลัง/บัญชีต้นทุน** — ผู้สร้างคำขอปรับมูลค่า
- **ผู้จัดการคลัง** — ผู้อนุมัติ (`stock.group_stock_manager`)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_warehouse_officer`
- กลุ่ม Odoo: `stock.group_stock_manager` (**บังคับ** ตอนอนุมัติ — SoD)
- เงื่อนไขสิทธิ์: ต้องมี **Stock Valuation Account** ที่หมวดสินค้า และ **Stock Valuation Adjustment Account** ที่บริษัท (เฉพาะกรณี real-time)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีสินค้า + บริษัท (ค่าเริ่มต้นจากผู้ใช้)
- (ถ้าลงบัญชี) หมวดสินค้าตั้ง **Valuation = Real Time** + มี `property_stock_valuation_account_id`
- ตั้ง **Stock Valuation Adjustment Account** ที่บริษัท (`od19_stock_valuation_adjustment_account_id`)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| สินค้า + จำนวน | ผู้สร้าง | ใช่ |
| ประเภทการปรับ (Price/W-Up/W-Down) | ผู้สร้าง | ใช่ (default Price Change) |
| มูลค่าใหม่ต่อหน่วย | ผู้สร้าง | ใช่ |
| เหตุผล (Reason) | ผู้สร้าง | ใช่ |
| วันที่ปรับ | ผู้สร้าง | ใช่ (default วันนี้) |

## 7. เส้นทางเมนู (Menu Path)
`Inventory → Products → Valuation Adjustments`

> **ยืนยันจาก DB:** Valuation Adjustments id 392 (action 647)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Products → Valuation Adjustments` → New
2. เลือก **Adjustment Type / ประเภท** (Price Change / Write-Up / Write-Down)
3. เลือก **Product / สินค้า** → ระบบดึง **Current Value / มูลค่าปัจจุบัน** (`standard_price`) และหมวดให้
4. กรอก **Quantity / จำนวน**, **New Value / มูลค่าใหม่**, **Adjustment Date**, **Reason** → ระบบคำนวณ **Total Adjustment** = (New − Current) × Quantity
5. กด **Confirm** (สถานะต้องเป็น Draft และต้องมี New Value)
6. **ผู้จัดการคลัง** กด **Approve** → อัปเดต `standard_price` (กรณี Price Change) + สร้าง audit line + (ถ้า real-time) สร้าง Journal Entry → สถานะ Done + บันทึก **Approved By**
7. (ถ้าจำเป็น) กด **Cancel** ได้เมื่อยัง Draft/Confirmed/Done (Done จะ reverse บัญชี/มูลค่าเดิม) · และ **Reset to Draft** เมื่อ Cancelled

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `adjustment_type` | Adjustment Type | `od19.stock.valuation.adjustment` | Selection: Price Change · Write-Up · Write-Down |
| `product_id` | Product | `od19.stock.valuation.adjustment` | M2O `product.product` · required |
| `quantity` | Quantity | `od19.stock.valuation.adjustment` | Float · default 1 · required |
| `current_value` | Current Value | `od19.stock.valuation.adjustment` | Float (compute store) |
| `new_value` | New Value | `od19.stock.valuation.adjustment` | Float (required เพื่อ confirm) |
| `total_adjustment` | Total Adjustment | `od19.stock.valuation.adjustment` | Float (compute store) |
| `adjustment_date` | Adjustment Date | `od19.stock.valuation.adjustment` | Date · default วันนี้ · required |
| `reason` | Reason | `od19.stock.valuation.adjustment` | Text · required |
| `journal_id` | Journal | `od19.stock.valuation.adjustment` | M2O `account.journal` (type general) |
| `stock_valuation_account_id` | Stock Valuation Account | `od19.stock.valuation.adjustment` | M2O (compute store จากหมวดสินค้า) |
| `adjustment_account_id` | Valuation Adjustment Account | `od19.stock.valuation.adjustment` | M2O (default จากบริษัท) |
| `approved_by` | Approved By | `od19.stock.valuation.adjustment` | M2O `res.users` (readonly) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `product_id` / `quantity` / `reason` / `adjustment_date` | บังคับ | ระดับโมเดล |
| `new_value` | บังคับ (ตอน Confirm) | ถ้าว่าง ระบบบล็อก |
| `journal_id` | ทางเลือก | default = general journal แรกของบริษัท |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (`action_confirm`) | ยืนยันคำขอ | Draft → Confirmed |
| Approve (`action_approve`) | อนุมัติ (ผู้จัดการคลัง) | Confirmed → Done · อัปเดต standard_price · audit line · Journal Entry (ถ้า real-time) |
| Cancel (`action_cancel`) | ยกเลิก | → Cancelled (Done = reverse) |
| Reset to Draft (`action_reset_to_draft`) | เริ่มใหม่ | Cancelled → Draft |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Confirm ขณะไม่ใช่ Draft | "Only draft adjustments can be confirmed." | Verified |
| Confirm ไม่มี New Value | "Please specify the new value." | Verified |
| Approve โดยไม่ใช่ผู้จัดการคลัง | "Only inventory managers can approve stock valuation adjustments." | Verified |
| Approve ขณะไม่ใช่ Confirmed | "Only confirmed adjustments can be approved." | Verified |
| Cancel ขณะไม่ใช่ Draft/Confirmed/Done | "Only draft, confirmed or done adjustments can be cancelled." | Verified |
| Reset ขณะไม่ใช่ Cancelled | "Only cancelled adjustments can be reset to draft." | Verified |
| ไม่มีบัญชี Valuation ที่หมวดสินค้า (ตอนสร้างบัญชี) | "No stock valuation account is configured on the product category %s." | Verified |
| ไม่มีบัญชี Adjustment ที่บริษัท (ตอนสร้างบัญชี) | "Please configure a Stock Valuation Adjustment Account on the company settings." | Verified |

> **หมายเหตุ Odoo 19:** การสร้าง `stock.valuation.layer` ถูก guard ด้วย `env.get(...)` — เป็น no-op บน Odoo 19 (โมเดลถูกยกเลิก)

## 13. ผลลัพธ์หลังดำเนินการ (Output)
การปรับมูลค่าสถานะ Done · `standard_price` อัปเดต (Price Change) · audit line (`od19.stock.valuation.adjustment.line`) · Journal Entry (ถ้า real-time)

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Confirmed → Done` (หรือ `Cancelled` → reset `Draft`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (ตรวจ Journal Entry/รายงานมูลค่าสต็อก)
Related Role: R7

## 16. กรณีปกติ (Happy Path)
New → เลือกสินค้า/ประเภท → กรอก New Value → Confirm → ผู้จัดการคลัง Approve → standard_price + Journal Entry ถูกสร้าง

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มี New Value:** ระบบบล็อก "Please specify the new value."
- **ผู้ใช้อนุมัติไม่มีสิทธิ์:** "Only inventory managers can approve stock valuation adjustments."
- **ไม่มีบัญชี Adjustment ที่บริษัท:** ไปตั้งที่ Settings ตามข้อความระบบ
- **ยกเลิกหลังอนุมัติ:** Done → Cancel จะ reverse บัญชี/มูลค่าเดิม

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only inventory managers can approve stock valuation adjustments." | ผู้ใช้ไม่มี `stock.group_stock_manager` | ให้ผู้จัดการคลังอนุมัติ |
| "Please configure a Stock Valuation Adjustment Account…" | ไม่ตั้งบัญชีที่บริษัท | ตั้งที่ Settings → Inventory |
| "No stock valuation account is configured on the product category…" | หมวดสินค้าไม่มีบัญชี valuation | ตั้งที่หมวดสินค้า |
| ไม่มี Journal Entry | หมวดไม่ใช่ real-time | ตรวจ `property_valuation` ของหมวด |

## 19. ข้อควรระวัง
- **SoD ชัดเจน** — ผู้อนุมัติต้องเป็นผู้จัดการคลัง (อัปเดตราคา + ลงบัญชี)
- Journal Entry สร้าง**เฉพาะ**หมวดที่ใช้ real-time — ถ้าไม่ใช่ จะไม่มีรายการบัญชี
- การ Cancel ใบ Done จะ reverse — ระวังค่า standard_price ย้อนกลับ

## 20. Internal Control
- **การควบคุม:** ต้องเป็นผู้จัดการคลังอนุมัติ · มี audit trail ครบ (old/new value, user, เวลา) · ผูก Journal Entry
- **หลักฐาน:** เอกสารปรับมูลค่า + audit line + Journal Entry
- **SoD:** ผู้สร้าง แยกจากผู้อนุมัติ

## 21. Related Tasks
- related: T-R6-COUNT (ปรับจำนวน), T-R6-TRANSFER (FIFO/BF) · shared: R7 (บัญชี)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_stock_valuation_adjustment` + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r6-material"></a>
# T-R6-MATERIAL · เบิกวัสดุภายใน (Internal Material Request) `[SHARED→R5]`

> บาทบาท: R6 (มุมรับ–จ่ายของ) · กระบวนการ: 6.7 เบิกวัสดุภายใน · โมดูล: `stock_request`, `od19_goods_issue` · สถานะ: **[NV]**
> ป้ายกำกับ: `[SHARED]` (R5 เปิดใบเบิก → R6 จ่าย) · `[SoD]`

## 1. ชื่อกระบวนการ
เบิกวัสดุภายในผ่านใบเบิก (Internal Material / Goods Issue Request)

## 2. วัตถุประสงค์
ให้พนักงาน/โครงการขอกเบิกวัสดุภายในผ่านระบบ **Stock Request** ที่มีชั้นเอกสาร **ใบเบิกสินค้า (Goods Issue)** ของ OD19 เพื่ออนุมัติ จ่ายของ และอ้างอิงกับงาน/โครงการ

## 3–22. โครงหัวข้อ (รอการยืนยัน)

> **สถานะ [NV]:** Task นี้เป็นจุดตัดข้าม Role ระหว่าง R5 (T-R5-MATERIAL — ผู้ขอเบิก/โครงการ) และ R6 (ผู้จ่ายของ) · รายละเอียด **ฝั่งผู้ขอเบิก** เขียนไว้แล้วที่ [T-R5-MATERIAL](10_r5_project.md#t-r5-material) (ยืนยันจากแหล่งเดียวกัน) · **ฝั่งจ่ายของ (R6)** ใช้ฟลว์เดียวกับ [T-R6-ISSUE](#t-r6-issue)
>
> ประเด็นที่ต้องยืนยันเพิ่มก่อนเขียนครบ 22 หัวข้อ:
> - [NV-R6-04] ป้ายปุ่ม/สถานะจริงของ OCA `stock.request` / `stock.request.order` ที่แสดงบนหน้าจอ
> - [NV-R6-05] สิทธิ์/record rule ของ `od19_department_rule.xml` (ใครเห็นใบเบิกของแผนกใด)
> - [NV-R6-06] เส้นทาง "จ่ายของ" ที่แน่นอนว่าใช้ฟลว์ Goods Issue → picking ใด (ชื่อ picking type)
> - [NV-R6-07] โครงรายงานใบเบิก (`report/goods_issue_report.xml`) ที่พิมพ์จริง

## เส้นทางเมนู (เบื้องต้น — ยืนยันจาก DB)
`Stock Requests → Operations → ใบเบิกสินค้า / Goods Issue` (id 734) · `Stock Requests → Operations → Stock Request Orders` (id 730) · `Stock Requests → Master Data → ประเภทการเบิก / Issue Types` (id 735)

## Related Tasks
- shared: [T-R5-MATERIAL](10_r5_project.md#t-r5-material) (ฝั่งผู้ขอเบิก) · related: [T-R6-ISSUE](#t-r6-issue)

## Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | โครงร่าง + รายการ [NV] (รอการยืนยันจากหน้าจอ/record rule) | รอกำหนด Content Owner |

---

## Revision Information (ไฟล์)

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก — R6 ครบ 7 Task (RECEIPT/TRANSFER/ISSUE/TRANSPORT/RETURN/COUNT/REVALUE) + โครง MATERIAL `[NV]` · ยืนยันจาก source 10 โมดูลคลัง + DB menu 60+ รายการ + `ir_model_fields` 33 ฟิลด์ |
