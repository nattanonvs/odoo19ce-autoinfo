# เนื้อหาคู่มือฉบับปรับปรุง — R10 · บริการหลังการขาย (After-Sales–Service)

> **Deliverable 10 (ส่วนหนึ่ง) ของ 16** · เป็นไปตามเทมเพลต [09_manual_content_template.md](09_manual_content_template.md) (T1 · 22 หัวข้อ)
> **สถานะ:** DRAFT r0 — เขียนจากหลักฐานที่ยืนยันจริง ([verification_log.md](verification_log.md) §R10)
> **วันที่:** 2026-12-05 · **ผู้จัดทำ:** AI Agent (Trae) · **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **ขอบเขตไฟล์นี้:** Task ของ R10 ตาม [07_proposed_toc.md §R10](07_proposed_toc.md) — 10.1 รับเรื่องบริการ · 10.2 บริการ & สัญญา · 10.3 ประกัน & บัตรบริการ · 10.4 QC · 10.5 เอกสารลงนาม · 10.6 เรียกเก็บค่าบริการ · 10.7 TA (Asset/Service) + After-Sales Reporting
> **ครอบครัวธุรกิจ:** F (บริการหลังการขาย — บริการซ่อมบำรุงตามสัญญา รับประกัน ตรวจคุณภาพ ลงนาม เรียกเก็บ) ตาม [07_proposed_toc.md §3](07_proposed_toc.md)
> **บทบาทอ้างอิง:** R10 ช่างเทคนิค/ฝ่ายบริการ (`role_service_technician` [NV-01]) · งานที่ใช้ร่วม R3 (ขาย) · R6 (คลัง) · R7 (บัญชี–ออกบิล) · R11 (ISO/NC)

---

## สารบัญไฟล์นี้

| Task ID | ชื่องาน | สถานะ | โมดูล |
|---|---|---|---|
| [T-R10-RECEIVE](#t-r10-receive) | เปิด/รับเรื่องงานบริการ (Service Ticket) | Verified | `od19_helpdesk_extension` |
| [T-R10-CONTRACT](#t-r10-contract) | จัดการสัญญาบริการ + ต่ออายุ/แจ้งเตือน (Service Contract) | Verified | `od19_service_contract` |
| [T-R10-WARRANTY](#t-r10-warranty) | รับแจ้งเคลมประกัน + สร้าง Repair Order (Warranty / RMA) | Verified | `od19_service_warranty` |
| [T-R10-SERVICE-CARD](#t-r10-service-card) | บัตรบริการ + PM ตามรอบ + SLA (Service Card) | Verified | `od19_service_card` |
| [T-R10-QC](#t-r10-qc) | ตรวจสอบคุณภาพ (QC Inspection) | Verified | `od19_quality_control` |
| [T-R10-DOC-SIGN](#t-r10-doc-sign) | ส่งเอกสารลงนามอิเล็กทรอนิกส์ (Document Signing) | Verified | `od19_document_sign` |
| [T-R10-BILLING](#t-r10-billing) | ขอเปิดบิลค่าบริการ AR/AP (Billing Request) | Verified | `od19_billing_request` |
| [T-R10-TA-ASSET](#t-r10-ta-asset) | ทะเบียนเครื่องจักร/ถัง (TA Asset Register) | Verified | `od19_ta_asset` |
| [T-R10-TA-SERVICE](#t-r10-ta-service) | งานบริการระบบ ATG (TA Service) | Verified | `od19_ta_service` |
| [T-R10-KPI](#t-r10-kpi) | Dashboard/KPI บริการหลังการขาย (After-Sales Reporting) | Verified | `od19_after_sales_reporting` |

> **หมายเหตุเส้นทางเมนู (สำคัญ — ยืนยันจาก DB `ir_ui_menu`):** OD19 จัดกลุ่มเมนูใหม่ตอน runtime โดย `od19_ui_defaults` และโมดูล Service Center ทำให้แอปบริการกระจายอยู่หลายแอปดังนี้
> - **Helpdesk (434)** เป็นแอพระดับบน → `Internal Helpdesk (472) → Internal Tickets (473) / My Internal Tickets (474)`
> - **Sales / การขาย (193)** → `After-Sales (956, "บริการหลังการขาย")` → `Sales Services (475) → Service Tickets (476) / My Service Tickets (477)` · `After-Sales Reporting (720) → After-Sales Dashboard (727) · Service Tickets (721) · Warranty Claims (722) · Service Cards (723) · Product Returns (724) · Quality Control (725) · Customer Satisfaction (726)`
> - **Accounting / การบัญชี (132)** → `Customers (134) → Service Contracts (926, "สัญญาบริการ")`
> - **Inventory / คลังสินค้า (237)** → `Products (249) → Service Cards (391) · QC Inspections (390)`
> - **Repairs / ซ่อมแซม (417)** → `Warranty Claims (427)`
> - **Signing (711)** แอพระดับบน → `Documents (712) / Templates (713)`
> - **Billing Requests / คำขอเปิดบิล (929)** แอพระดับบน → `All Requests (930) / Billing Queue (931)`
> - **TA Asset Register (1024)** แอพระดับบน → `Plants & Tanks (1025) → Tanks (1026)` · `ATG Equipment (1027)` · `Service (1029) → Service Tickets (1030) / My Service Tickets (1031)` · `TA Companies (1028)`
>
> **หมายเหตุ (นอกขอบเขต):** แอพระดับบน **TA Service (1038)** พร้อมเมนูย่อย `Equipment Register (1039) / Service Requests (1042) / Equipment Categories (1045)` **ไม่ได้**มาจากโมดูล `od19_ta_asset`/`od19_ta_service` ของ R10 — มาจากตระกูล **Service Center (`od19_sc_*`)** ซึ่งอยู่ในขอบเขต R9 §9.7 ([NV-R10-07](#t-r10-nv))
>
> **หมายเหตุโมดูล:** ป้ายปุ่ม/ป้ายสถานะของ **core/OCA** (`helpdesk_mgmt`, `contract`, `repair`, `stock`) ที่ฝังใน OCA — ยังไม่ยืนยันป้ายที่แสดงจริงบนหน้าจอ (ติด `[NV-R10-*]` ตาม R-09) ส่วนปุ่มที่ OD19 ประกาศ `string=` เองยืนยันจาก source view ได้

---

<a id="t-r10-receive"></a>
# T-R10-RECEIVE · เปิด/รับเรื่องงานบริการ (Service Ticket)

> บทบาท: R10 · กระบวนการ: 10.1 รับเรื่องบริการ · โมดูล: `od19_helpdesk_extension` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R3 มอบงานขาย → R10 รับเรื่อง · R1 เปิดตั๋วภายใน)

## 1. ชื่อกระบวนการ
เปิด/รับเรื่องงานบริการลูกค้าและมอบหมายช่าง/ทีม (Service Ticket / Helpdesk Ticket)

## 2. วัตถุประสงค์
รับแจ้งปัญหา/คำขอบริการจากลูกค้าเป็น **ตั๋วบริการ (`helpdesk.ticket`)** ระบุ **ประเภทบริการ (Service Type)** ทรัพย์สินที่เกี่ยวข้อง (สินค้า/Lot) และช่างผู้รับผิดชอบ เพื่อติดตามงานซ่อม/ติดตั้ง/บำรุงรักษา และส่งต่อเป็น **ค่าบริการ (Service Cost)** ให้เรียกเก็บได้

## 3. ผู้ใช้งานเป้าหมาย
- **R10 เจ้าหน้าที่บริการลูกค้า / Dispatcher** — ผู้เปิดตั๋วและมอบหมาย
- **R10 ช่างเทคนิค (Technician)** — ผู้รับงานและปิดงาน
- **หัวหน้าทีมบริการ / Service Manager** — ผู้ดูแลทีม (Teams)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo (ยืนยันจาก source `helpdesk_security.xml`): `group_internal_helpdesk` (ทีม IT ภายใน) · `group_sales_service` (ทีมบริการลูกค้า)
- เงื่อนไขสิทธิ์: ฟิลด์ **Service Information** และปุ่ม **Create Invoice** แสดงเฉพาะ `is_customer_service = True` (ทีม `team_type = customer_service`) — record rule ตามทีม/บริษัท [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ทีม (Team)** ที่ตั้ง **Team Type** เป็น `customer_service` (Customer Sales Services) หรือ `internal` (Internal IT Helpdesk)
- (ถ้าเรียกเก็บ) มี **สัญญา/ใบสั่งขาย** อ้างอิง และสินค้า/บริการในระบบ
- มี **ผู้ติดต่อลูกค้า (`res.partner`)** ในฐานข้อมูล

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ชื่อเรื่อง/อาการ (Name/Description) | ลูกค้า/ผู้แจ้ง | ใช่ |
| ลูกค้า (Partner) | R3 / `res.partner` | ใช่ |
| ประเภทบริการ (Service Type) | ผู้รับเรื่อง | ไม่ |
| สินค้า/เลข Lot (Product / Lot) | R3 / `stock` | ไม่ |
| ใบสั่งขาย (Sale Order) | R3 / `sale` | ไม่ |
| ช่างผู้รับผิดชอบ (Technician) | ทีมบริการ | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- งานบริการลูกค้า: `Sales / การขาย (193) → After-Sales / บริการหลังการขาย (956) → Sales Services (475) → Service Tickets (476)`
- งานของฉัน: `… → Sales Services → My Service Tickets (477)`
- ตั๋ว IT ภายใน: `Helpdesk (434) → Internal Helpdesk (472) → Internal Tickets (473)` · `… → My Internal Tickets (474)`

> **ยืนยันจาก DB:** `sale.sale_menu_root` (193) → After-Sales (956, seq 36) → Sales Services (475, seq 1) → Service Tickets (476) / My Service Tickets (477) · Helpdesk (434) → Internal Helpdesk (472) → Internal Tickets (473) / My Internal Tickets (474)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Sales → After-Sales → Sales Services → Service Tickets` แล้วกด **New**
2. กรอก **เรื่อง (Name)** และรายละเอียดอาการ (Description) เลือก **ลูกค้า (Partner)**
3. เลือก **ทีม (Team)** ที่เป็นทีมบริการลูกค้า → ระบบตั้ง `is_customer_service = True` และแสดงกลุ่ม **Service Information**
4. เลือก **Service Type** (Repair / Installation / Maintenance / Warranty / Inspection / Other)
5. ผูกทรัพย์สิน: **Product**, **Lot/Serial**, **Sale Order** (ถ้ามี)
6. กำหนด **Technician** (โดเมนกรองพนักงานแผนกชื่อมีคำว่า *service*)
7. (ถ้าต้องออกบิล) กรอก **Service Cost** แล้วกด **Create Invoice** → ระบบสร้างใบแจ้งหนี้ลูกค้า (`invoice_origin` = เลขตั๋ว)
8. บันทึก แล้วใช้ **Stage** ของ helpdesk เดินสถานะจนปิดงาน

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา (โมดูล) | ค่า/รูปแบบ |
|---|---|---|---|
| `team_type` | Team Type | `od19_helpdesk_extension` | Selection: internal / customer_service (related จาก Team) |
| `service_type` | Service Type | `od19_helpdesk_extension` | Selection: repair / installation / maintenance / warranty / inspection / other |
| `product_id` | Product | `od19_helpdesk_extension` | M2O `product.product` |
| `lot_id` | Lot/Serial Number | `od19_helpdesk_extension` | M2O `stock.lot` |
| `technician_id` | Technician | `od19_helpdesk_extension` | M2O `res.partner` (domain: แผนกมีคำ "service") |
| `planned_date` | Planned Date | `od19_helpdesk_extension` | Date |
| `sale_order_id` | Sale Order | `od19_helpdesk_extension` | M2O `sale.order` |
| `total_cost` | Service Cost | `od19_helpdesk_extension` | Monetary |
| `resolution` | Resolution | `od19_helpdesk_extension` | Html (แท็บ Resolution) |
| `invoice_id` | Invoice | `od19_helpdesk_extension` | M2O `account.move` (readonly · เติมเมื่อออกบิล) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `name` (เรื่อง) | บังคับ (core helpdesk) | ชื่อตั๋ว |
| `partner_id` (ลูกค้า) | แนะนำ | จำเป็นถ้าจะออกบิล |
| `service_type`, `product_id`, `lot_id`, `technician_id` | ทางเลือก | ใช้ติดตามงาน/ทรัพย์สิน |
| `total_cost` | ทางเลือก | ใช้เป็นยอดค่าบริการก่อนออกบิล |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Create Invoice (OD19 string) | เรียก `action_create_invoice` — สร้าง `out_invoice` (ต้นทาง = เลขตั๋ว) | เกิด `account.move` และเติม `invoice_id` |
| Stage ต่าง ๆ (OCA `helpdesk_mgmt`) | เลื่อนสถานะตั๋ว | เปลี่ยน `stage_id` / ตั๋วปิด [NV-R10-01] |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง | สถานะ |
|---|---|---|
| สิทธิ์/ฟิลด์บริการ | ฟิลด์ Service Information ซ่อนเมื่อ `is_customer_service = False` (ไม่ขึ้น error) | Verified (source) |
| Stage/ป้ายปุ่มช่วยเหลือ | ป้ายปุ่ม OCA ที่แสดงจริง | [NV-R10-01] |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ตั๋วบริการที่บันทึกพร้อมประเภทบริการ/ทรัพย์สิน/ช่าง · (ถ้าออกบิล) ใบแจ้งหนี้ลูกค้าที่อ้างเลขตั๋ว · พร้อมส่งต่องานช่าง (T-R10-SERVICE-CARD) หรือออกบิล (T-R10-BILLING)

## 14. สถานะที่เกิดขึ้น (Status/State)
สถานะตั๋วใช้ **Stage (OCA helpdesk_mgmt)** — ไม่ใช่ Selection state ของ OD19 (ป้าย stage จริง [NV-R10-01])
`is_customer_service` (compute, store) = True เมื่อ `team_type = customer_service`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R10-SERVICE-CARD (บันทึกบัตรบริการ/PM) · T-R10-BILLING (เรียกเก็บ) · T-R10-TA-SERVICE (งาน TA)
Related Role: R3 (ขาย — แจ้งปัญหา/ออก SO), R1 (ตั๋ว IT ภายใน)

## 16. กรณีปกติ (Happy Path)
เปิดตั๋วในทีม Sales Services → เลือก Service Type = Repair → ผูก Product/Lot/SO → กำหนด Technician → งานเสร็จ → ใส่ Service Cost → Create Invoice → ใบแจ้งหนี้เกิด

## 17. กรณีพิเศษ (Exception Path)
- **ทีมเป็น IT ภายใน:** ฟิลด์ Service Information และปุ่ม Create Invoice ถูกซ่อน → ใช้เป็นตั๋ว IT ไม่มีค่าบริการ
- **ไม่มี Sale Order:** ยังออกบิลค่าแรง/ค่าบริการได้ (ไม่บังคับ SO) — แต่ `total_cost`/สินค้าต้องกรอก
- **ออกบิลซ้ำ:** ปุ่ม Create Invoice ยังกดได้ — ระบบไม่กันซ้ำที่ระดับตั๋ว (ดู §19)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| ไม่เห็นฟิลด์ Service Information | ทีมไม่ได้ตั้ง `team_type = customer_service` | เลือกทีมบริการลูกค้า หรือแก้ Team Type |
| Technician ไม่มีให้เลือก | พนักงานไม่ได้ผูกแผนกที่มีคำ "service" | ตั้ง `hr.employee.department_id` ให้แผนกตรงโดเมน |
| Create Invoice ไม่ขึ้น | `is_customer_service = False` | เลือกทีมบริการลูกค้า |

## 19. ข้อควรระวัง
- `action_create_invoice` ไม่มี guard กันออกบิลซ้ำที่ระดับตั๋ว — ตรวจ `invoice_id` ก่อนกดซ้ำ
- สถานะตั๋วเป็น Stage ของ OCA ไม่ใช่ state ของ OD19 — อย่าสับสนกับ Service Card/Warranty ที่มี state เอง

## 20. Internal Control
- **SoD:** ผู้เปิดตั๋ว (dispatcher) ควรต่างจากผู้ออกบิล (บัญชี) — ในทางปฏิบัติระบบไม่บังคับ (แจ้งเตือน)
- **หลักฐาน:** ตั๋ว + invoice_id เป็นร่องรอยการเรียกเก็บ — audit ได้จาก Chatter
- **จุดตรวจสอบ:** ฟิลด์ Service Cost ต้องตรงกับใบแจ้งหนี้

## 21. Related Tasks
see: [T-R10-SERVICE-CARD](#t-r10-service-card) · next: [T-R10-CONTRACT](#t-r10-contract) · [T-R10-BILLING](#t-r10-billing) · shared: R1 (ตั๋วภายใน), R3 (SO)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-contract"></a>
# T-R10-CONTRACT · จัดการสัญญาบริการ + ต่ออายุ/แจ้งเตือน (Service Contract)

> บทบาท: R10 · กระบวนการ: 10.2 บริการ & สัญญา · โมดูล: `od19_service_contract` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R3/บัญชี ดูแลสัญญาขาย · R10 ดูแลบริการรายงวด)

## 1. ชื่อกระบวนการ
สร้าง/จัดการสัญญาบริการ (AMC) และการต่ออายุ/แจ้งเตือนอัตโนมัติ (Service Contract Renewal)

## 2. วัตถุประสงค์
ผูก **สัญญาบริการ (Service Contract)** กับลูกค้าเพื่อให้บริการบำรุงรักษารายงวด/เรียกเก็บเป็นรอบ และควบคุมรอบต่ออายุ (auto-renew) พร้อมแจ้งเตือนล่วงหน้าก่อนหมดอายุโดยอัตโนมัติ

## 3. ผู้ใช้งานเป้าหมาย
- **R10 ผู้ดูแลสัญญาบริการ / Service Manager**
- **R7 บัญชีลูกหนี้** — ผู้รับช่วงวางบิลตามสัญญา (`account.group_account_invoice`)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo: `account.group_account_invoice` (เห็นเมนู Service Contracts) · `base.group_user` (ปุ่ม Renew)
- เงื่อนไขสิทธิ์: เมนูวางใต้ `account.menu_finance_receivables` [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล OCA `contract` ติดตั้งแล้ว
- มี **บรรทัดสัญญาที่มีวันที่ (dated contract lines)** — จำเป็นสำหรับการต่ออายุ
- ตั้งค่าบริษัท/ลูกค้าแล้ว

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า (Partner) | `res.partner` | ใช่ |
| บรรทัดสัญญา + ช่วงวันที่ (date_start/date_end) | R10/บัญชี | ใช่ (สำหรับต่ออายุ) |
| รอบต่ออายุ (เดือน) / แจ้งเตือนล่วงหน้า (วัน) | นโยบายบริษัท | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Accounting / การบัญชี (132) → Customers / ลูกค้า (134) → Service Contracts / สัญญาบริการ (926)`

> **ยืนยันจาก DB:** id 926 parent 134, label en "Service Contracts" / th "สัญญาบริการ" · ฟิลเตอร์ "Service Contracts" ใน search view (`is_service_contract = True`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Accounting → Customers → Service Contracts` แล้วกด **New** (context เติม `is_service_contract=True`, `contract_type='sale'`)
2. กรอก **ลูกค้า (Partner)** และเพิ่ม **บรรทัดสัญญา** พร้อมวันที่เริ่ม/สิ้นสุด
3. เปิดแท็บ **Service** ติ๊ก **Service Contract** (`is_service_contract`), ตั้ง **Auto Renew**, **Renewal Interval (Months)**, **Renewal Notice (Days)**
4. ผูกอุปกรณ์ที่ครอบคลุมใน **Covered Equipment** (`warranty_lot_ids`) และดู **Service Cards (PM)** ในแท็บเดียว
5. บันทึก — ระบบคำนวณ **Expiring Soon** (`is_expiring_soon`)
6. เมื่อใกล้หมดอายุ กด **Renew Contract** เพื่อต่ออายุ (ขยาย `date_end` ของบรรทัดสัญญา)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `is_service_contract` | Service Contract / สัญญาบริการ | `od19_service_contract` | Boolean |
| `auto_renew` | Auto Renew / ต่ออายุอัตโนมัติ | `od19_service_contract` | Boolean |
| `renewal_interval_months` | Renewal Interval (Months) / รอบต่ออายุ (เดือน) | `od19_service_contract` | Integer · default 12 |
| `renewal_notice_days` | Renewal Notice (Days) / แจ้งเตือนล่วงหน้า (วัน) | `od19_service_contract` | Integer · default 30 |
| `is_expiring_soon` | Expiring Soon / ใกล้ครบกำหนด | `od19_service_contract` | Boolean (compute) |
| `warranty_lot_ids` | Covered Equipment | `od19_service_contract` | M2m `stock.lot` |
| `service_card_ids` | Service Cards (PM) | `od19_service_contract` | O2m `od19.service.card` |
| `service_card_count` | Service Cards (stat) | `od19_service_contract` | Integer (compute) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| บรรทัดสัญญาที่มีวันที่ | บังคับ (สำหรับต่ออายุ) | ถ้าไม่มี ระบบบล็อกตอน Renew |
| `auto_renew` | ทางเลือก | เปิดเพื่อให้ cron ต่ออายุอัตโนมัติ |
| `renewal_interval_months`, `renewal_notice_days` | ทางเลือก | มีค่า default |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Renew Contract (OD19 string) | เรียก `action_renew` — ขยาย `date_end` ของบรรทัดสัญญา | ต่ออายุสัญญา 1 รอบ (มี confirm dialog "Renew this contract for another term?") |
| Service Cards (stat button) | เรียก `action_view_service_cards` | เปิดรายการบัตรบริการของสัญญา |
| Print/Preview (OCA contract) | พิมพ์/ดูตัวอย่างสัญญา | [NV-R10-02] |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| กด Renew ทั้งที่ไม่มีบรรทัดที่มีวันที่ | "Cannot renew a contract without dated contract lines." | Verified |
| Cron ต่ออายุ (รายวัน) | สร้าง `mail.activity` เมื่อเข้าเงื่อนไขแจ้งเตือน — summary "Service contract %s expires soon" | Verified |
| ข้อความ note ของกิจกรรม | "Contract %(name)s will expire on %(date)s (%(days)s day(s) left)..." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
สัญญาบริการที่ผูกอุปกรณ์/บัตรบริการ · ต่ออายุสำเร็จเมื่อครบกำหนด · กิจกรรมแจ้งเตือน (activity) ก่อนหมดอายุ · พร้อมให้วางบิลรายงวด

## 14. สถานะที่เกิดขึ้น (Status/State)
ใช้สถานะบรรทัดสัญญาของ OCA `contract` (วันที่เริ่ม/สิ้นสุด) — ไม่มี state ของ OD19 · `is_expiring_soon` เป็นสัญญาณเตือน (compute)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (วางบิลรายงวดตามสัญญา) · T-R10-SERVICE-CARD (PM ตามรอบ)
Related Role: R3 (สัญญาขาย core), R11 (ISO — ประกันคุณภาพบริการ)

## 16. กรณีปกติ (Happy Path)
สร้างสัญญา → ผูกลูกค้า + บรรทัดมีวันที่ → ตั้ง auto_renew=12 เดือน, notice=30 วัน → cron แจ้งเตือนก่อนหมดอายุ → กด Renew Contract → สัญญาต่ออายุ

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีบรรทัดมีวันที่:** กด Renew → บล็อก "Cannot renew a contract without dated contract lines."
- **ลูกค้าไม่ต่อ:** ปิดสัญญา/ปล่อยหมดอายุ (ระบบแจ้งเตือนเท่านั้น ไม่บังคับต่อ)
- **Renew Dialog:** ต้องยืนยันใน dialog "Renew this contract for another term?"

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| กด Renew แล้วขึ้น error | ไม่มีบรรทัดสัญญาที่มีวันที่ | เพิ่มบรรทัด + วันที่ก่อน |
| ไม่เห็นเมนู Service Contracts | ไม่มีสิทธิ์ `group_account_invoice` | ขอสิทธิ์บัญชีลูกหนี้ |
| ไม่มีกิจกรรมแจ้งเตือน | `renewal_notice_days` มากเกินช่วง หรือ cron ไม่รัน | ปรับวันแจ้งเตือน / ตรวจ cron |

## 19. ข้อควรระวัง
- `auto_renew` ทำงานผ่าน cron รายวัน — อย่าตั้งรอบซ้ำซ้อน
- การต่ออายุขยาย `date_end` ของบรรทัด — ตรวจรอบให้ตรงกับที่ตกลงลูกค้า

## 20. Internal Control
- **SoD:** ผู้ตั้งราคา/เงื่อนไขสัญญา ควรต่างจากผู้อนุมัติต่ออายุ (ในทางปฏิบัติระบบไม่บังคับ)
- **หลักฐาน:** กิจกรรมแจ้งเตือน + ประวัติต่ออายุใน Chatter = ร่องรอยการบริหารสัญญา
- **จุดตรวจสอบ:** อุปกรณ์ที่ครอบคลุม (`warranty_lot_ids`) ต้องตรงกับที่ระบุในสัญญากระดาษ

## 21. Related Tasks
see: [T-R10-SERVICE-CARD](#t-r10-service-card) · [T-R10-WARRANTY](#t-r10-warranty) · prev: [T-R10-RECEIVE](#t-r10-receive) · next: [T-R10-BILLING](#t-r10-billing)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-warranty"></a>
# T-R10-WARRANTY · รับแจ้งเคลมประกัน + สร้าง Repair Order (Warranty / RMA)

> บทบาท: R10 · กระบวนการ: 10.3 ประกัน & การรับประกัน · โมดูล: `od19_service_warranty` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R6 คลัง — ของคืน · R11 ISO — NC)

## 1. ชื่อกระบวนการ
รับเคลม/คืนสินค้าตามประกัน (Warranty Claim / RMA) และส่งต่องานซ่อม (Repair Order)

## 2. วัตถุประสงค์
บันทึกคำร้องเคลมจากลูกค้า ตรวจสอบ **สถานะประกันตามเลข Lot/Serial** แล้วส่งต่อไปยัง **Repair Order** เพื่อซ่อม/เปลี่ยน และปิดงานพร้อมบันทึกวิธีแก้ (Resolution)

## 3. ผู้ใช้งานเป้าหมาย
- **R10 เจ้าหน้าที่รับเคลม / Customer Service**
- **R10 ช่างซ่อม (ผู้รับ Repair Order)**
- **หัวหน้าบริการ** — ผู้อนุมัติ/ปฏิเสธเคลม

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo: อ้างตามโมดูล (`od19_service_warranty`) — [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล OCA `repair`, `product_expiry`, `stock` ติดตั้งแล้ว
- สินค้ามีการตั้ง **Warranty Duration / Warranty Type** บน `product.template`
- (ถ้ามี) เลข **Lot/Serial** ที่มี `warranty_start_date`

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า (Partner) | `res.partner` | ใช่ |
| สินค้า (Product) | `product.product` | ใช่ |
| เลข Lot/Serial | `stock.lot` | ไม่ |
| อาการ/ปัญหา (Problem Description) | ลูกค้า | ใช่ |
| ประเภทเคลม (Claim Type) | ผู้รับเคลม | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Repairs / ซ่อมแซม (417) → Warranty Claims (427)`

> **ยืนยันจาก DB:** id 427 parent 417 (seq 11) · ฟิลเตอร์/การจัดกลุ่มตาม Customer/Product/Type/Status ใน search view

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Repairs → Warranty Claims` กด **New**
2. เลือก **ลูกค้า (Partner)**, **สินค้า (Product)**, **เลข Lot/Serial** และ **Claim Type** (Warranty / RMA / Repair)
3. ระบบคำนวณ **Under Warranty** อัตโนมัติจากช่วงประกันของ Lot (ถ้ามี Lot) — ถ้าไม่มี Lot กรอก **Warranty Start Date** เอง
4. กรอก **Problem Description** (บังคับ)
5. กด **Confirm** → สถานะเป็น Confirmed
6. กด **Start** เมื่อเริ่มดำเนินการ → สถานะ In Progress
7. (ถ้าต้องซ่อม) กด **Create Repair Order** → เกิด `repair.order` ผูกกลับที่ `repair_order_id`
8. กด **Done** พร้อมกรอก **Resolution Notes** เพื่อปิดงาน (หรือ **Reject** ถ้าไม่อยู่ในประกัน/ไม่รับเคลม)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Claim Reference | `od19_service_warranty` | Char (default "/" · sequence) |
| `partner_id` | Customer | `od19_service_warranty` | M2O `res.partner` |
| `product_id` | Product | `od19_service_warranty` | M2O `product.product` |
| `lot_id` | Lot/Serial Number | `od19_service_warranty` | M2O `stock.lot` |
| `claim_type` | Claim Type | `od19_service_warranty` | Selection: warranty / rma / repair |
| `description` | Problem Description | `od19_service_warranty` | Text · **บังคับ** |
| `under_warranty` | Under Warranty | `od19_service_warranty` | Boolean (compute, store) |
| `warranty_start_date` | Warranty Start Date | `od19_service_warranty` | Date |
| `repair_order_id` | Repair Order | `od19_service_warranty` | M2O `repair.order` |
| `resolution` | Resolution Notes | `od19_service_warranty` | Text |
| `state` | Status | `od19_service_warranty` | Selection: draft/confirmed/in_progress/done/rejected/cancelled |

### 9.1 Field ประกันบน `stock.lot` (`od19_service_warranty`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `warranty_start_date` | Warranty Start Date | Date |
| `warranty_end_date` | Warranty End Date | Date (compute, store) |
| `warranty_status` | Warranty Status | Selection: none / active / expired (compute, store) |

### 9.2 Field ประกันบน `product.template`
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `warranty_duration` | Warranty Duration (days) | Integer |
| `warranty_type` | Warranty Type | Selection: none / days / months / years |

> **ตัวคูณ (`_get_warranty_days`):** days ×1 · months ×30 · years ×365

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `description` | บังคับ | ต้องกรอกก่อน Confirm |
| `product_id` | แนะนำ | จำเป็นต่อการคำนวณประกัน/สร้าง Repair |
| `warranty_start_date` | ทางเลือก | ซ่อนเมื่อเลือก Lot ที่มี `warranty_start_date` อยู่แล้ว |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (OD19 string) | `action_confirm` | draft → confirmed |
| Start | `action_start` | confirmed → in_progress |
| Done | `action_done` | in_progress → done |
| Reject | `action_reject` | draft/confirmed/in_progress → rejected |
| Cancel | `action_cancel` | → cancelled |
| Create Repair Order | `action_create_repair_order` | สร้าง `repair.order` และผูก `repair_order_id` |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Confirm ตั๋วที่ไม่ใช่ draft | "Only draft claims can be confirmed." | Verified |
| Start ตั๋วที่ไม่ใช่ confirmed | "Only confirmed claims can be started." | Verified |
| Done ตั๋วที่ไม่ใช่ in_progress | "Only in-progress claims can be completed." | Verified |
| Reject สถานะต้องห้าม | "Cannot reject a %s claim." | Verified |
| Cancel สถานะต้องห้าม | "Cannot cancel a %s claim." | Verified |
| สร้าง Repair ตั๋วสถานะต้องห้าม | "Cannot create a repair order for a %s claim." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำร้องเคลมที่ปิดพร้อม Resolution · (ถ้าซ่อม) Repair Order ที่เชื่อมโยง · สถานะประกัน Lot อัปเดต (active/expired) · ข้อมูลป้อน KPI Warranty (T-R10-KPI)

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Confirmed → In Progress → Done` (หรือ `Rejected` / `Cancelled`)
การอัปเดตสถานะที่อนุญาต: Confirm เฉพาะ draft · Start เฉพาะ confirmed · Done เฉพาะ in_progress · Reject draft/confirmed/in_progress · Cancel ยกเว้น done/rejected/cancelled

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R10 ช่างซ่อม (Repair Order) · R6 (รับของคืน) · R11 (NC ถ้าพบปัญหาคุณภาพ)
Related Role: R3 (ขาย), R7 (บัญชี — เคลม/ออกใบลดหนี้ถ้ามี)

## 16. กรณีปกติ (Happy Path)
เปิดเคลม → เลือก Lot ที่ยัง active → ตรวจ Under Warranty = True → Confirm → Start → Create Repair Order → Done + Resolution

## 17. กรณีพิเศษ (Exception Path)
- **หมดประกัน:** `under_warranty = False` — ยังเปิดเคลมได้ แต่ควรพิจารณาเรียกเก็บค่าซ่อม
- **Reject เคลม:** กด Reject ได้จาก draft/confirmed/in_progress → แล้วแต่กรณี
- **กด Done ข้ามขั้น:** ระบบบล็อก "Only in-progress claims can be completed."
- **ยกเลิกหลังปิด:** บล็อก "Cannot cancel a %s claim."

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Under Warranty ไม่ติ๊ก | Lot ไม่มี warranty_start_date หรือสินค้าไม่ได้ตั้ง warranty | ตั้ง warranty บน product.template / ระบุวันเริ่ม |
| Start ไม่ได้ | สถานะยังเป็น draft | กด Confirm ก่อน |
| Create Repair Order ไม่ขึ้น | มี repair_order_id แล้ว หรือสถานะต้องห้าม | ตรวจสอบปุ่ม/สถานะ |

## 19. ข้อควรระวัง
- ต้องเลือก Lot ให้ถูก — การคำนวณประกันอิง Lot
- `warranty_start_date` บนฟอร์มจะถูกซ่อนเมื่อ Lot มีค่าแล้ว (กันบันทึกทับ)

## 20. Internal Control
- **SoD:** ผู้รับเคลม ควรต่างจากผู้อนุมัติ Reject/Done (ในทางปฏิบัติระบบไม่บังคับ)
- **หลักฐาน:** Resolution Notes + Repair Order = ร่องรอยการแก้ปัญหา
- **จุดตรวจสอบ:** Under Warranty ต้องสอดคล้องกับวันที่ส่งมอบจริง

## 21. Related Tasks
see: [T-R10-SERVICE-CARD](#t-r10-service-card) · next: [T-R10-QC](#t-r10-qc) · prev: [T-R10-RECEIVE](#t-r10-receive)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-service-card"></a>
# T-R10-SERVICE-CARD · บัตรบริการ + PM ตามรอบ + SLA (Service Card)

> บทบาท: R10 · กระบวนการ: 10.3 ประกัน & การรับประกัน (บัตรบริการ) · โมดูล: `od19_service_card` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5/โครงการ — อ้าง SO · R6 — อ้าง Lot)

## 1. ชื่อกระบวนการ
บันทึกบัตรบริการ (Service Card) พร้อมรอบ PM ถัดไปและการติดตาม SLA

## 2. วัตถุประสงค์
บันทึกงานบริการที่ให้ลูกค้าแต่ละครั้ง กำหนด **รอบบริการถัดไป (Next Service)** ตามช่วงวัน และติดตาม **SLA** (กำหนดส่ง/เกินกำหนด) เพื่อไม่ให้หลุดรอบ PM/AMC

## 3. ผู้ใช้งานเป้าหมาย
- **R10 ช่างเทคนิค / ผู้ให้บริการ**
- **หัวหน้าทีมบริการ (Service Team)** — ผู้ดูแล SLA

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo: อ้างตามโมดูล — [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีสินค้า/บริการที่ตั้ง **Default Service Interval (days)** (ถ้าต้องการคำนวณรอบถัดไป) — ฟิลด์บน `product.template`
- มี **แผนกบริการ (`hr.department`)** สำหรับ **Service Team**
- (ถ้าผูกสัญญา) มี Service Contract (T-R10-CONTRACT)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า (Partner) | `res.partner` | ใช่ |
| สินค้า (Product) | `product.product` | ใช่ |
| เลข Lot/Serial | `stock.lot` | ไม่ |
| วันที่ให้บริการ (Service Date) | ผู้ให้บริการ | ใช่ |
| ช่วงบริการ (Service Interval) | นโยบาย/สินค้า | ไม่ |
| SLA (hours) | นโยบายบริษัท | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Inventory / คลังสินค้า (237) → Products / สินค้า (249) → Service Cards (391)`

> **ยืนยันจาก DB:** id 391 parent 249 (seq 50) · action "Service Cards" (list,form)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Products → Service Cards` กด **New**
2. เลือก **Customer**, **Product**, **Lot/Serial** (ถ้ามี), **Service Date**
3. เลือก **Service Type** (Preventive / Corrective / Inspection / Installation / Other) และ **Service Team**
4. กรอก **Service Interval (days)** → ระบบคำนวณ **Next Service Date** ให้อัตโนมัติ
5. (ถ้าตั้ง SLA) กรอก **SLA (hours)** → ระบบคำนวณ **SLA Deadline** และ **SLA Breached**
6. กรอกเวลาเริ่ม/สิ้นสุด (**Start Time / End Time**) → ระบบคำนวณ **Duration**
7. กด **Confirm** → เมื่อทำเสร็จกด **Done** (หรือ **Cancel**)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Service Card No. | `od19_service_card` | Char (sequence) |
| `partner_id` | Customer | `od19_service_card` | M2O `res.partner` |
| `product_id` | Product | `od19_service_card` | M2O `product.product` |
| `lot_id` | Lot/Serial Number | `od19_service_card` | M2O `stock.lot` |
| `service_date` | Service Date | `od19_service_card` | Date (default today) |
| `service_type` | Service Type | `od19_service_card` | Selection: preventive/corrective/inspection/installation/other |
| `service_interval` | Service Interval (days) | `od19_service_card` | Integer |
| `next_service_date` | Next Service Date | `od19_service_card` | Date (compute, store = service_date + interval) |
| `technician_id` | Technician | `od19_service_card` | M2O `res.partner` |
| `team_id` | Service Team | `od19_service_card` | M2O `hr.department` |
| `sla_hours` | SLA (hours) | `od19_service_card` | Float |
| `sla_deadline` | SLA Deadline | `od19_service_card` | Datetime (compute, store) |
| `is_sla_breached` | SLA Breached | `od19_service_card` | Boolean (compute, store) |
| `start_time` / `end_time` | Start Time / End Time | `od19_service_card` | Datetime |
| `duration` | Duration | `od19_service_card` | Float (compute, store) |
| `sale_order_id` | Sale Order | `od19_service_card` | M2O `sale.order` |
| `contract_id` | Service Contract | `od19_service_card` (จาก `od19_service_contract`) | M2O `contract.contract` |
| `state` | Status | `od19_service_card` | Selection: draft/confirmed/done/cancelled |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `partner_id`, `product_id`, `service_date` | แนะนำ | ข้อมูลหลักของบัตรบริการ |
| `service_interval` | ทางเลือก | ถ้ากรอกจะได้ Next Service Date |
| `sla_hours` | ทางเลือก | ถ้ากรอกจะได้ SLA Deadline/Breached |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (OD19 string) | `action_confirm` | draft → confirmed |
| Done | `action_done` | confirmed → done |
| Cancel | `action_cancel` | → cancelled (ยกเว้น done/cancelled) |
| Reset to Draft | `action_reset_to_draft` | cancelled → draft |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Confirm บัตรที่ไม่ใช่ draft | "Only draft service cards can be confirmed." | Verified |
| Done บัตรที่ไม่ใช่ confirmed | "Only confirmed service cards can be marked done." | Verified |
| Cancel บัตรที่ done | "Cannot cancel a done service card." | Verified |
| Reset บัตรที่ done | "Cannot reset a done service card to draft." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
บัตรบริการที่บันทึกพร้อมรอบ PM ถัดไปและสถานะ SLA · เป็นข้อมูลป้อน KPI Service Cards (T-R10-KPI) และเป็นตัวขับการนัดหมาย PM ครั้งถัดไป

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Confirmed → Done` (หรือ `Cancelled` → reset ได้เป็น `Draft`)
ป้าย statusbar: draft, confirmed, done

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R10-QC (ตรวจคุณภาพงาน) · R11 (CSAT/ISO) · R7 (ออกบิลถ้ามีค่าใช้จ่าย)
Related Role: R5 (โครงการ — อ้าง SO), R6 (คลัง — Lot)

## 16. กรณีปกติ (Happy Path)
สร้างบัตร → กรอก interval → ได้ Next Service Date → ให้บริการ → กรอก Start/End Time → Confirm → Done

## 17. กรณีพิเศษ (Exception Path)
- **เกิน SLA:** `is_sla_breached = True` — บันทึกไว้เพื่อวิเคราะห์ (ไม่บล็อกการบันทึก)
- **ยกเลิกบัตรที่ทำเสร็จ:** บล็อก "Cannot cancel a done service card."
- **reset บัตรที่ done:** บล็อก "Cannot reset a done service card to draft."

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Next Service Date ว่าง | ไม่ได้กรอก service_interval | กรอกช่วงวันบริการ |
| SLA Breached ไม่เปลี่ยน | ไม่ได้กรอก sla_hours | กรอก SLA (hours) |
| Confirm ไม่ขึ้น | สถานะไม่ใช่ draft | ตรวจสถานะบัตร |

## 19. ข้อควรระวัง
- `next_service_date` คำนวณจาก `service_date + service_interval` — แก้ interval จะกระทบรอบถัดไป
- อย่า Cancel บัตรที่ Done แล้ว — ระบบบล็อก

## 20. Internal Control
- **SoD:** ผู้ให้บริการ ควรต่างจากผู้ตรวจรับคุณภาพ (QC) — ในทางปฏิบัติระบบไม่บังคับ
- **หลักฐาน:** บัตรบริการ + เวลา Start/End = ร่องรอยการให้บริการจริง
- **จุดตรวจสอบ:** SLA Breached เพื่อทบทวนประสิทธิภาพทีม

## 21. Related Tasks
see: [T-R10-CONTRACT](#t-r10-contract) · [T-R10-QC](#t-r10-qc) · prev: [T-R10-WARRANTY](#t-r10-warranty) · next: [T-R10-KPI](#t-r10-kpi)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-qc"></a>
# T-R10-QC · ตรวจสอบคุณภาพ (QC Inspection)

> บทบาท: R10 · กระบวนการ: 10.4 ตรวจสอบคุณภาพ (QC) · โมดูล: `od19_quality_control` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R6 คลัง — อ้าง Transfer · R11 ISO — NC)

## 1. ชื่อกระบวนการ
ตรวจสอบคุณภาพสินค้า/งาน (Incoming / Outgoing / In-Process) และสั่ง NC เมื่อไม่ผ่าน

## 2. วัตถุประสงค์
บันทึกผลการตรวจคุณภาพพร้อมจำนวนทดสอบ/ผ่าน/ไม่ผ่าน และรายละเอียดพารามิเตอร์ เพื่อยืนยันคุณภาพก่อนรับเข้า/ส่งมอบ และยก **ความไม่สอดคล้อง (Nonconformity)** ให้ R11 ดำเนินการต่อ

## 3. ผู้ใช้งานเป้าหมาย
- **R10 เจ้าหน้าที่ QC / Inspector**
- **หัวหน้าคุณภาพ** — ผู้ตัดสินผ่าน/ไม่ผ่าน
- **R11 ISO** — ผู้รับ NC ไปแก้ไข (DAR)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo: อ้างตามโมดูล — [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล `stock`, `product`, `od19_iso_nonconformity` ติดตั้งแล้ว
- (ถ้าตรวจตามใบรับ-ส่ง) มี `stock.picking` สถานะที่เกี่ยวข้อง
- มีผู้ตรวจ (Inspector) ในระบบ

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ประเภทการตรวจ (Inspection Type) | ผู้ตรวจ | ใช่ |
| สินค้า (Product) | `product.product` | ใช่ |
| ใบรับ-ส่ง (Transfer) | R6 / `stock.picking` | ไม่ |
| จำนวนทดสอบ/ผ่าน (Qty Tested/Accepted) | ผู้ตรวจ | ใช่ |
| พารามิเตอร์ตรวจ (Lines) | มาตรฐานงาน | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Inventory / คลังสินค้า (237) → Products / สินค้า (249) → QC Inspections (390)`

> **ยืนยันจาก DB:** id 390 parent 249 (seq 60) · action "QC Inspections" (list,form) · ปุ่มดู QC จาก `stock.picking` (`action_view_qc_inspections`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Inventory → Products → QC Inspections` กด **New**
2. เลือก **Inspection Type** (Incoming / Outgoing / In-Process), **Product**, (ถ้ามี) **Transfer** และ **Lot/Serial**
3. กรอก **Quantity Tested** และ **Quantity Accepted** → ระบบคำนวณ **Quantity Rejected**
4. เพิ่ม **Inspection Lines**: **Parameter**, **Expected Value**, **Actual Value**, **Notes** → ระบบคำนวณ **Result** ต่อบรรทัด
5. กด **Start** → สถานะ In Progress
6. กด **Pass** (ผ่าน) หรือ **Fail** (ไม่ผ่าน)
7. ถ้า **Fail** → กด **Create Nonconformity** เพื่อยก NC ให้ R11

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Inspection No. | `od19_quality_control` | Char (sequence) |
| `inspection_type` | Inspection Type | `od19_quality_control` | Selection: incoming/outgoing/in_process |
| `partner_id` | Partner | `od19_quality_control` | M2O `res.partner` |
| `picking_id` | Transfer | `od19_quality_control` | M2O `stock.picking` |
| `product_id` | Product | `od19_quality_control` | M2O `product.product` |
| `lot_id` | Lot/Serial Number | `od19_quality_control` | M2O `stock.lot` |
| `qty_tested` | Quantity Tested | `od19_quality_control` | Float · default 1.0 |
| `qty_accepted` | Quantity Accepted | `od19_quality_control` | Float · default 0.0 |
| `qty_rejected` | Quantity Rejected | `od19_quality_control` | Float (compute, store) |
| `result` | Result | `od19_quality_control` | Selection: pass / fail (compute, store) |
| `nc_id` | Nonconformity | `od19_quality_control` | M2O `od19.iso.nonconformity` |
| `state` | Status | `od19_quality_control` | Selection: draft/in_progress/passed/failed/cancelled |
| `line_ids` | Inspection Lines | `od19_quality_control` | O2m `od19.qc.inspection.line` |

### 9.1 Field ของบรรทัดตรวจ (`od19.qc.inspection.line`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `parameter` | Parameter | Char · **บังคับ** |
| `expected_value` | Expected Value | Char |
| `actual_value` | Actual Value | Char |
| `result` | Result | Selection (compute, store) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `qty_tested` | บังคับเชิงตรรกะ | ต้อง ≥ 0 |
| `line_ids.parameter` | บังคับ (ต่อบรรทัด) | ชื่อพารามิเตอร์ตรวจ |
| `picking_id`, `lot_id` | ทางเลือก | ใช้เชื่อมโยงกับคลัง/ทรัพย์สิน |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Start | `action_start` | draft → in_progress |
| Pass | `action_pass` | → passed (ถ้า result = pass) |
| Fail | `action_fail` | → failed |
| Cancel | `action_cancel` | → cancelled (ยกเว้น completed) |
| Create Nonconformity | `action_create_nonconformity` | สร้าง `od19.iso.nonconformity` และผูก `nc_id` |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| จำนวนทดสอบติดลบ | "Quantity Tested cannot be negative." | Verified |
| จำนวนผ่านติดลบ | "Quantity Accepted cannot be negative." | Verified |
| จำนวนผ่าน > ทดสอบ | "Quantity Accepted cannot exceed Quantity Tested." | Verified |
| Start สถานะไม่ใช่ draft | "Only draft inspections can be started." | Verified |
| Pass เงื่อนไขไม่ครบ | "Cannot pass this inspection." / "Inspection result is Fail. Cannot mark as Passed." | Verified |
| Fail เงื่อนไขไม่ครบ | "Cannot fail this inspection." | Verified |
| Cancel ที่ completed | "Cannot cancel a completed inspection." | Verified |
| สร้าง NC ตอนไม่ fail | "Only failed inspections can raise a nonconformity." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ผลตรวจที่บันทึก (Passed/Failed) · (ถ้า Fail) NC ที่ส่งให้ R11 · ข้อมูลป้อน KPI Quality Control (T-R10-KPI)

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → In Progress → Passed` หรือ `→ Failed` (หรือ `Cancelled`)
ป้าย statusbar: draft, in_progress, passed · `result` = pass/fail

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R11 ISO (ดำเนินการ NC/DAR) · R6 (กักของ/คืน) · T-R10-SERVICE-CARD (แก้ไขงาน)
Related Role: R6 (คลัง), R11 (ISO)

## 16. กรณีปกติ (Happy Path)
เปิดการตรวจ → กรอกจำนวน + บรรทัดตรวจ → Start → Pass → เป็น Passed

## 17. กรณีพิเศษ (Exception Path)
- **ไม่ผ่าน:** Fail → Failed → **Create Nonconformity** → NC ผูกกับ `nc_id`
- **จำนวนผ่านเกินทดสอบ:** บล็อก "Quantity Accepted cannot exceed Quantity Tested."
- **ยกเลิกหลังปิด:** บล็อก "Cannot cancel a completed inspection."

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Pass ไม่ได้ | result เป็น Fail หรือสถานะไม่ถูก | ตรวจบรรทัด/ผลรวม |
| Create Nonconformity ไม่ขึ้น | ยังไม่ Fail หรือมี nc_id แล้ว | กด Fail ก่อน |
| Pass/Fail ไม่ขึ้น | สถานะไม่ใช่ draft/in_progress | กด Start ก่อน |

## 19. ข้อควรระวัง
- `qty_rejected` คำนวณอัตโนมัติ (ทดสอบ − ผ่าน) — อย่ากรอกซ้ำ
- บรรทัดตรวจต้องมี `parameter` (บังคับ)

## 20. Internal Control
- **SoD:** ผู้ตรวจ (QC) ควรต่างจากผู้ผลิต/ส่งมอบ — ในทางปฏิบัติระบบไม่บังคับ
- **หลักฐาน:** ใบตรวจ + NC = ร่องรอยคุณภาพ
- **จุดตรวจสอบ:** อัตราผ่าน (pass rate) ต่อพารามิเตอร์

## 21. Related Tasks
see: [T-R10-WARRANTY](#t-r10-warranty) · [T-R10-SERVICE-CARD](#t-r10-service-card) · prev: [T-R10-SERVICE-CARD](#t-r10-service-card) · next: [T-R10-DOC-SIGN](#t-r10-doc-sign)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-doc-sign"></a>
# T-R10-DOC-SIGN · ส่งเอกสารลงนามอิเล็กทรอนิกส์ (Document Signing)

> บทบาท: R10 · กระบวนการ: 10.5 เอกสารลงนาม · โมดูล: `od19_document_sign` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R3/R7 — เอกสารยืนยัน · ลูกค้า/คู่ค้าลงนามผ่าน Portal)

## 1. ชื่อกระบวนการ
สร้างเอกสารจากเทมเพลต ส่งให้ผู้ลงนามตามลำดับ และติดตามการลงนาม/ปฏิเสธ

## 2. วัตถุประสงค์
ส่งเอกสาร (เช่น ใบเสนอราคา/สัญญา/ใบรับงาน) ให้ผู้ลงนามหลายคนลงนามตามลำดับผ่านลิงก์ Portal และติดตามสถานะ (ส่งแล้ว/ลงนามแล้ว/ปฏิเสธ/หมดอายุ) พร้อมประทับลายเซ็น

## 3. ผู้ใช้งานเป้าหมาย
- **R10 ผู้จัดทำเอกสาร / เจ้าหน้าที่**
- **ผู้จัดการลงนาม (Manager)** — ผู้ดูแลเทมเพลต
- **ผู้ลงนาม (Signer)** — ลูกค้า/หัวหน้า (ผ่าน Portal)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo (ยืนยันจาก source `od19_document_sign_security.xml`): `group_od19_document_sign_user` (ใช้ Documents) · `group_od19_document_sign_manager` (ใช้ Templates)
- เงื่อนไขสิทธิ์: เมนู Templates เฉพาะ manager [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล `mail`, `portal` ติดตั้งแล้ว
- มี **เทมเพลต (`od19.document.template`)** พร้อม **Roles** และ (ถ้ามี) ผู้ลงนามเริ่มต้น
- ผู้ลงนามทุกคนมี **อีเมล (email)** ในระบบ

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| เทมเพลตเอกสาร (Template) | `od19.document.template` | ใช่ |
| ผู้ลงนาม + อีเมล (Signers) | `res.partner` | ใช่ |
| เนื้อหาเอกสาร (Content) | เทมเพลต/ผู้จัดทำ | ไม่ |
| กำหนดส่งลงนาม (Signing Deadline) | ผู้จัดทำ | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Signing (711) → Documents (712)` · เทมเพลต: `Signing → Templates (713)`

> **ยืนยันจาก DB:** Signing (711) เป็นแอพระดับบน · Documents (712, seq 10) / Templates (713, seq 20)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Signing → Documents` กด **New**
2. เลือก **Template** (บังคับ) — ระบบดึงเนื้อหา/ผู้ลงนามตาม Role
3. กรอก **Reference**, **Main Contact**, **Responsible**, **Signing Deadline**
4. ตรวจ/แก้ **Content** (body_html) และเพิ่ม/ปรับ **Signers** (ลำดับ sequence, ชื่อ Role, ผู้ลงนาม/อีเมล)
5. กด **Send for Signature** → ระบบตรวจผู้ลงนาม + ส่งอีเมลลิงก์ลงนาม
6. ติดตามสถานะ: **Resend** (ส่งซ้ำ) หรือ **Mark Expired** (หมดอายุ)
7. เมื่อลงนามครบ สถานะเป็น Signed — กด **Print** เพื่อพิมพ์ หรือ **Reset to Draft** เพื่อเริ่มใหม่

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Number | `od19_document_sign` | Char (sequence, readonly) |
| `template_id` | Template | `od19_document_sign` | M2O `od19.document.template` · **บังคับ** |
| `reference` | Reference / External reference | `od19_document_sign` | Char |
| `partner_id` | Main Contact | `od19_document_sign` | M2O `res.partner` |
| `date_deadline` | Signing Deadline | `od19_document_sign` | Date |
| `body_html` | Document Content | `od19_document_sign` | Html |
| `signer_ids` | Signers | `od19_document_sign` | O2m `od19.document.signer` |
| `signer_count` | Signer Count | `od19_document_sign` | Integer (compute) |
| `signed_signer_count` | Signed | `od19_document_sign` | Integer (compute) |
| `current_signer_id` | Next Signer | `od19_document_sign` | M2O `res.partner` |
| `state` | Status | `od19_document_sign` | Selection: draft/sent/signed/refused/expired |
| `user_id` | Responsible | `od19_document_sign` | M2O `res.users` |

### 9.1 Field ผู้ลงนาม (`od19.document.signer`)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `role_name` | Role | Char |
| `partner_id` | Signer | M2O `res.partner` |
| `email` | Email | Char (related) |
| `sequence` | Sequence | Integer · default 10 |
| `state` | Signer Status | Selection: draft/sent/signed/refused |
| `access_token` | Security Token | Char |
| `access_url` | Access URL | Char (compute "/my/documents/sign/%s") |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `template_id` | บังคับ | ต้องเลือกเทมเพลต |
| ผู้ลงนาม ≥ 1 คน + email | บังคับ (ตอน Send) | ระบบบล็อกถ้าไม่มี |
| `date_deadline` | ทางเลือก | ใช้กับ cron หมดอายุ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Send for Signature | `action_send` | draft → sent · ส่งอีเมลลิงก์ให้ผู้ลงนาม |
| Resend | `action_resend` | ส่งอีเมลซ้ำ (state = sent) |
| Mark Expired | `action_expire` | sent → expired |
| Reset to Draft | `action_reset_draft` | signed/refused/expired → draft |
| Print | report `action_report_od19_document` | พิมพ์เอกสาร |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| กด Send โดยไม่มีผู้ลงนาม | "Please add at least one signer before sending the document." | Verified |
| ผู้ลงนามไม่มีผู้ติดต่อ | "Every signer must have a contact defined." | Verified |
| ผู้ลงนามไม่มีอีเมล | "Every signer must have an email address defined." | Verified |
| ลงนามซ้ำ | "This document was already signed." | Verified |
| ลงนามเอกสารที่ไม่เปิดให้ลง | "This document is not open for signature." | Verified |
| ป้ายปุ่มที่แสดงจริง | ป้ายปุ่ม OD19 ฝัง `string=` ใน view | [NV-R10-06] |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
เอกสารสถานะ sent/signed · ลายเซ็นผู้ลงนามแต่ละคน · เอกสารพร้อมพิมพ์ · ลิงก์ Portal (`/my/documents/<id>`)

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Sent → Signed` (หรือ `Refused` / `Expired`)
ป้าย statusbar: draft, sent, signed · สถานะผู้ลงนาม: draft/sent/signed/refused

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R3/R7 (ใช้เอกสารที่ลงนามเป็นหลักฐาน) · T-R10-BILLING (ใช้เอกสารยืนยันก่อนออกบิล)
Related Role: R7 (บัญชี), ลูกค้า (Portal)

## 16. กรณีปกติ (Happy Path)
สร้างเอกสารจากเทมเพลต → ตรวจผู้ลงนาม/เนื้อหา → Send → ผู้ลงนามลงนามตามลำดับ → Signed → Print

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีผู้ลงนาม/อีเมล:** บล็อกตาม §12 → เพิ่มผู้ลงนาม/อีเมล
- **ผู้ลงนามปฏิเสธ:** สถานะผู้ลงนาม = refused (กรอก refusal_reason)
- **หมดเขต:** cron ตั้ง expired
- **เริ่มใหม่:** Reset to Draft จาก signed/refused/expired

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Send ไม่ได้ | ไม่มีผู้ลงนาม หรือไม่มีอีเมล | เพิ่มผู้ลงนาม + อีเมล |
| ไม่ได้รับอีเมล | ผู้ลงนามไม่มีอีเมล/อีเมลผิด | ตรวจ `res.partner.email` |
| ลิงก์ใช้ไม่ได้ | token หมดอายุ/เอกสารถูก reset | ส่งใหม่ (Resend) |

## 19. ข้อควรระวัง
- ต้องมีอีเมลผู้ลงนามจริง — ลิงก์ผูกกับ security token
- Templates ใช้ได้เฉพาะ manager — ผู้ใช้ทั่วไปแก้ไม่ได้

## 20. Internal Control
- **SoD:** ผู้จัดทำเทมเพลต (manager) ควรต่างจากผู้ส่ง/ผู้ลงนาม
- **หลักฐาน:** ลายเซ็น + signed_on + signed_by = ร่องรอยการลงนาม (audit)
- **จุดตรวจสอบ:** เนื้อหาเอกสารต้องตรงเวอร์ชันที่ตกลง

## 21. Related Tasks
see: [T-R10-BILLING](#t-r10-billing) · prev: [T-R10-QC](#t-r10-qc) · next: [T-R10-BILLING](#t-r10-billing)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | <รอ Content Owner> |

---

<a id="t-r10-billing"></a>
# T-R10-BILLING · ขอเปิดบิลค่าบริการ AR/AP (Billing Request)

> บาทบาท: R10 · กระบวนการ: 10.6 เรียกเก็บค่าบริการ · โมดูล: `od19_billing_request` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R3 ขาย — AR · R4/R6 จัดซื้อ–คลัง — AP · R7 บัญชี — ผู้ออกเอกสาร)

## 1. ชื่อกระบวนการ
ขอเปิดบิลค่าบริการ/สินค้า (AR ลูกหนี้ / AP เจ้าหนี้) แล้วให้บัญชีออกใบแจ้งหนี้/บิล

## 2. วัตถุประสงค์
ให้หน่วยงานธุรกิจ (ฝ่ายขาย/โครงการ/บริการ) **"ดึง" บรรทัดต้นทาง** (SO/PO/ใบรับ-ส่ง) มายื่น **คำขอเปิดบิล** แล้วส่งให้บัญชีออกใบแจ้งหนี้ (AR) หรือบิลผู้ขาย (AP) พร้อมหลักฐาน โดยรักษา **ร่องรอย (traceability)** ระหว่างคำขอ–เอกสารปลายทางแบบ 1:1

## 3. ผู้ใช้งานเป้าหมาย
- **R10 ผู้ขอเปิดบิล / ฝ่ายบริการ** — ผู้ยื่นคำขอ (requester)
- **R7 บัญชี** — ผู้ออกใบแจ้งหนี้/บิล (accounting)
- **หัวหน้าแผนก/ผู้มีอำนาจ** — ผู้ดูแลต้นฉบับ/นโยบาย

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo (ยืนยันจาก source `od19_billing_request_security.xml`): `group_od19_billing_requester` (ผู้ขอ) · `group_od19_billing_accounting` (บัญชี — คิวรอออกบิล)
- เงื่อนไขสิทธิ์: เมนู Billing Queue เฉพาะ accounting [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล `sale_management, purchase, stock, account, hr, od19_sales_billing_evidence, od19_document_pull` ติดตั้งแล้ว
- มี **เอกสารต้นทาง**: AR → Sale Order (sale) / Delivery (done) · AP → Purchase Order (purchase/done) / Receipt (done)
- มี **นโยบายบริษัท**: AR ต้องมีหลักฐานยืนยัน / AP ต้องมีต้นฉบับจริง (ถ้าเปิด)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ทิศทาง (AR/AP) | ผู้ขอ | ใช่ |
| เอกสารต้นทาง (Origin) | SO/PO/Transfer | ใช่ (เพื่อดึงบรรทัด) |
| บรรทัด (Lines) | ดึงจากต้นทาง/กรอกเอง | ใช่ (≥1 บรรทัด) |
| หลักฐาน (Evidence) | `od19.billing.evidence` | AR บังคับ (ถ้าเปิดนโยบาย) / AP บังคับตอนออกบิล |
| ต้นฉบับจริง (AP) | บัญชี | AP บังคับ (ถ้าเปิดนโยบาย) |

## 7. เส้นทางเมนู (Menu Path)
- ทั้งหมด: `Billing Requests / คำขอเปิดบิล (929) → All Requests / คำขอทั้งหมด (930)`
- คิวบัญชี: `Billing Requests → Billing Queue / คิวรอออกบิล (931)` (เฉพาะ accounting)

> **ยืนยันจาก DB:** Billing Requests (929) แอพระดับบน · All Requests (930) / Billing Queue (931) · queue action domain `[('state','=','submitted')]` จัดกลุ่มตาม direction

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Billing Requests → All Requests` กด **New**
2. เลือก **Direction** (AR - ลูกหนี้ / AP - เจ้าหนี้) — ระบบตั้ง **Target Document Type** (out_invoice/in_invoice)
3. เลือก **Origin** (SO/PO/Transfer) → ระบบเติม **Partner** และสร้างเลขที่จาก Transfer ถ้าเป็น Transfer (`WH/IA/IN/00008` → `BRI/AP/WII/00008`)
4. กด **Pull Lines / ดึงรายการ** เพื่อดึงบรรทัดที่ยังไม่ถูกใช้ (ตัด cross-request dedup อัตโนมัติ) หรือเพิ่มบรรทัดเองในแท็บ **Lines**
5. (AR) เลือก/ตรวจ **AR Billing Mode** (Direct / Two Step) — ระบบเติมจาก SO → Partner → Company
6. แนบ **Evidence / หลักฐาน** และกดยืนยันความถูกต้อง (กรณี AR จำเป็นถ้าเปิดนโยบาย)
7. กด **Submit / ส่งให้บัญชี** → ระบบแจ้งเตือนบัญชี (activity) และรอออกบิล
8. R7 (บัญชี): ไปที่ **Billing Queue** → เปิดคำขอ → กด **Create Invoice/Bill / ออกบิล** → เกิดเอกสารปลายทาง + สถานะ Invoiced
   - (AP) ต้องติ๊ก **AP Original / ต้นฉบับจริง** และมีหลักฐานก่อน
9. ถ้าตีกลับ กด **Reject / ตีกลับ** (กรอก reject_reason) — ผู้ขอ **Reset to Draft** แล้วแก้ไข

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | Number / เลขที่คำขอ | `od19_billing_request` | Char (sequence · readonly) |
| `direction` | Direction / ทิศทาง | `od19_billing_request` | Selection: ar (AR - ลูกหนี้ / Customer) / ap (AP - เจ้าหนี้ / Vendor) |
| `state` | Status / สถานะ | `od19_billing_request` | Selection: draft/submitted/invoiced/rejected/cancelled |
| `date_request` | Request Date / วันที่แจ้ง | `od19_billing_request` | Date · default today |
| `requested_by_id` | Requested By / ผู้แจ้ง | `od19_billing_request` | M2O `res.users` · default user |
| `department_id` | Department / แผนก | `od19_billing_request` | M2O `hr.department` (compute, store) |
| `origin_ref` | Origin / เอกสารต้นทาง | `od19_billing_request` | Reference (SO/PO/Transfer) |
| `partner_id` | Partner / คู่ค้า | `od19_billing_request` | M2O `res.partner` (compute, store) |
| `ar_billing_mode` | AR Billing Mode / โหมดวางบิล AR | `od19_billing_request` | Selection: direct / two_step |
| `target_move_id` | Target Invoice/Bill / เอกสารปลายทาง | `od19_billing_request` | M2O `account.move` (readonly) |
| `evidence_ok` | Evidence Ready | `od19_billing_request` | Boolean (compute) |
| `original_received` | AP Original / ต้นฉบับจริง | `od19_billing_request` | Boolean |
| `line_ids` | Lines / รายการ | `od19_billing_request` | O2m `od19.billing.request.line` |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `direction` | บังคับ | default ar |
| `line_ids` (≥1) | บังคับ | ตอน Submit และตอน Create |
| `partner_id` | บังคับ | ตอน Create (ออกเอกสาร) |
| หลักฐาน/ต้นฉบับ | ตามนโยบายบริษัท | เปิด/ปิดได้ที่ระดับ company |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Submit / ส่งให้บัญชี | `action_submit` | draft → submitted · แจ้งบัญชี (activity) |
| Reject / ตีกลับ | `action_reject` | submitted → rejected |
| Reset to Draft | `action_reset_draft` | rejected/cancelled → draft |
| Cancel | `action_cancel` | → cancelled (ยกเว้น invoiced) |
| Create Invoice/Bill / ออกบิล | `action_create_invoice` | สร้าง `account.move` (lock FOR UPDATE) → invoiced |
| Pull Lines / ดึงรายการ | wizard `od19_action_open_pull_wizard` | ดึงบรรทัดต้นทาง |
| Manage Source / จัดการต้นทาง | wizard `od19_action_open_remove_wizard` | ถอดบรรทัดที่ผูกไว้ |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Submit สถานะไม่ใช่ draft | "Only a draft request can be submitted (state: %s)." | Verified |
| ไม่มีบรรทัดตอน Submit | "Add at least one line before submitting." | Verified |
| Reject สถานะไม่ใช่ submitted | "Only a submitted request can be rejected." | Verified |
| Reset จากสถานะต้องห้าม | "Only rejected/cancelled requests can be reset." | Verified |
| Cancel ตอน invoiced | "An invoiced request cannot be cancelled." | Verified |
| ออกบิลสถานะไม่ใช่ submitted | "Only a submitted request can be billed (state: %s)." | Verified |
| มีเอกสารปลายทางแล้ว | "This request already has a target document." | Verified |
| ไม่มีบรรทัดตอนออกเอกสาร | "Add at least one line before creating the document." | Verified |
| ไม่มี partner | "Please set the partner before creating the document." | Verified |
| AR ไม่มีหลักฐานยืนยัน | "AR requires at least one verified evidence (delivery note / customer PO / service report) before submitting." | Verified |
| AP ไม่มีหลักฐานยืนยัน | "AP requires at least one verified evidence (vendor tax invoice / invoice) before creating the bill." | Verified |
| AP ไม่ได้ติ๊กต้นฉบับ | "ยังไม่ได้รับต้นฉบับเอกสาร — กรุณาระบุ 'รับต้นฉบับจริงแล้ว' ก่อนออกบิล" | Verified |
| จำนวนบรรทัดไม่ตรง | "Created document has %(move)s line(s) but the request has %(request)s line(s); aborting to keep traceability." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำขอเปิดบิลสถานะ invoiced · `account.move` (ใบแจ้งหนี้/บิล) ที่ผูกบรรทัด→บรรทัดต้นทาง · ร่องรอย 1:1 (คำขอ = เลขที่ใน `invoice_origin`/`ref`)

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Submitted → Invoiced` (หรือ `Rejected` → reset `Draft` · `Cancelled`)
ป้าย statusbar: draft, submitted, invoiced

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 (ยืนยัน/ส่งใบแจ้งหนี้ให้ลูกค้า หรือจ่ายบิลผู้ขาย) · R3 (ติดตามการรับชำระ)
Related Role: R7 (บัญชี), R3 (ขาย AR), R4/R6 (จัดซื้อ–คลัง AP)

## 16. กรณีปกติ (Happy Path)
เปิดคำขอ AR → เลือก SO → Pull Lines → แนบหลักฐานยืนยัน → Submit → บัญชี Create Invoice → Invoiced

## 17. กรณีพิเศษ (Exception Path)
- **บรรทัดถูกใช้แล้ว:** Pull จะไม่ดึงบรรทัดที่คำขอ active อื่นถืออยู่ (cross-request dedup)
- **AR ไม่มีหลักฐาน:** บล็อกตอน Submit (ถ้าเปิดนโยบาย)
- **AP ไม่มีต้นฉบับ:** บล็อกตอนออกบิล "ยังไม่ได้รับต้นฉบับเอกสาร…"
- **เอกสารถูกตีกลับ:** Reject → Reset to Draft → แก้ไข → Submit ใหม่
- **ยกเลิกหลังออกบิล:** บล็อก "An invoiced request cannot be cancelled."

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Submit ไม่ได้ | ไม่มีบรรทัด/หลักฐาน | เพิ่มบรรทัด + แนบหลักฐานยืนยัน |
| Pull ไม่มีบรรทัด | บรรทัดถูกดึงไปแล้ว/สถานะต้นทางไม่ถูก | ตรวจเอกสารต้นทาง (sale/done) |
| ออกบิลไม่ได้ | partner ว่าง / ไม่ติ๊กต้นฉบับ (AP) | ตั้ง partner + ติ๊ก AP Original |
| เลขที่ซ้ำ | เปิดจาก Transfer เดิม | ระบบเติม -2/-3 อัตโนมัติ |

## 19. ข้อควรระวัง
- 1 คำขอ = 1 เอกสารปลายทาง (มี lock กันซ้ำ) — อย่าเปิดคำขอซ้ำจากต้นทางเดียวกัน
- เลขคำขอที่เปิดจาก Transfer จะสะท้อนเลข Transfer — ตรวจให้ตรงก่อนวางบิล

## 20. Internal Control
- **SoD:** ผู้ขอ (requester) ต้องต่างจากผู้ออกบิล (accounting) — แยกกลุ่มสิทธิ์ชัดเจน
- **หลักฐาน:** Evidence + AP Original + ร่องรอยบรรทัด→เอกสาร = ร่องรอยตรวจสอบครบ
- **จุดตรวจสอบ:** จำนวนบรรทัดในเอกสารปลายทางต้องเท่ากับคำขอ (ระบบ abort ถ้าไม่ตรง)

## 21. Related Tasks
see: [T-R10-DOC-SIGN](#t-r10-doc-sign) · [T-R10-RECEIVE](#t-r10-receive) · prev: [T-R10-DOC-SIGN](#t-r10-doc-sign) · next: [T-R10-TA-ASSET](#t-r10-ta-asset)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | รอ Content Owner |

---

<a id="t-r10-ta-asset"></a>
# T-R10-TA-ASSET · ทะเบียนเครื่องจักร/ถัง (TA Asset Register)

> บทบาท: R10 · กระบวนการ: 10.7 TA (Asset/Service) `[NEW]` · โมดูล: `od19_ta_asset` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 โครงการ — Job · R3 ขาย — เจ้าของไซต์)

## 1. ชื่อกระบวนการ
ขึ้นทะเบียนไซต์ (Plant) ถัง (Tank) และอุปกรณ์ ATG (Equipment) ไว้ในทะเบียนเครื่องจักรลูกค้า

## 2. วัตถุประสงค์
สร้าง **ทะเบียนทรัพย์สินของลูกค้า (Plant/Tank/Equipment)** เพื่อใช้อ้างอิงงานบริการ/PM/แคลิเบรชัน และติดตามวงจรชีวิตอุปกรณ์ ATG (ติดตั้ง/เปลี่ยน/ปลด) ผูกกับโครงการและเจ้าของไซต์

## 3. ผู้ใช้งานเป้าหมาย
- **R10 เจ้าหน้าที่ทะเบียน / วิศวกรบริการ**
- **R5 ผู้จัดการโครงการ** — ผู้ผูก Job

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo (ยืนยันจาก source `od19_ta_security.xml`): `group_od19_ta_user`
- เงื่อนไขสิทธิ์: แอป TA Asset Register จำกัด `group_od19_ta_user` [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล `base, mail, maintenance, project` ติดตั้งแล้ว
- มี **เจ้าของไซต์ (`res.partner`)** และ (ถ้ามี) **โครงการ (project.project)** สำหรับ Job

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ชื่อ/รหัสไซต์ (Plant Name/Code) | ลูกค้า | ใช่ |
| เจ้าของ (Owner) | `res.partner` | ใช่ |
| ถัง (Tag/Area) | หน้างาน | ไม่ |
| อุปกรณ์ ATG + โมเดล | หน้างาน | ไม่ |
| โครงการ (Job) | R5 / `project.project` | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- `TA Asset Register (1024) → Plants & Tanks / … (1025) → Tanks (1026)`
- `TA Asset Register → ATG Equipment (1027)`
- `TA Asset Register → TA Companies (1028)`

> **ยืนยันจาก DB:** TA Asset Register (1024) แอพระดับบน · Plants & Tanks (1025, seq10) → Tanks (1026, seq20) · ATG Equipment (1027, seq30) · TA Companies (1028, seq40)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `TA Asset Register → Plants & Tanks` กด **New** เพื่อสร้าง **Plant**
2. กรอก **Plant Name**, **Plant Code** (unique), **Owner**, ที่อยู่/จังหวัด
3. (ถ้ามี) กรอกข้อมูลเทคนิค: **Inventory Software / Interface Type / System Version / Aliases**
4. เปิด **Tanks** เพื่อเพิ่มถัง: **Tank Tag** (unique ต่อ Plant), **Area** (Movement/Offsite/Lorry/C-COT/Utility/Other), **Tank Type**, **Product**, **Height**, **Has Stilling Well**
5. ไปที่ `TA Asset Register → ATG Equipment` เพิ่มอุปกรณ์: ติ๊ก **TA / ATG Equipment**, ผูก **Plant/Tank**, **Model Code**, **Source**, **ATG Status**, ตัวเลือก (Pressure/Alarm Relay/Analog Out/SIL …)
6. (ถ้ามี) ผูก **Source Job (project.project)** และ Job No.
7. บันทึก — ดูจำนวนถัง/อุปกรณ์จากปุ่มสถิติ

## 9. Field ที่ต้องกรอก
### 9.1 `od19.ta.plant`
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `name` | Plant Name | Char · **บังคับ** |
| `code` | Plant Code | Char · **บังคับ** · unique |
| `partner_id` | Owner | M2O `res.partner` |
| `province`, `street` | Province / Site Address | Char |
| `latitude`, `longitude` | Latitude / Longitude | Float |
| `access_requirements` | Access Requirements | Text |
| `inventory_software`, `interface_type`, `system_version` | … | Char |
| `aliases` | Aliases | Text |
| `merged_into_id` | Merged Into | M2O `od19.ta.plant` |
| `tank_ids` / `equipment_ids` | Tanks / Equipment | O2m |

### 9.2 `od19.ta.tank`
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `name` | Tank | Char (compute = plant.code/tag) |
| `tag` | Tank Tag | Char · **บังคับ** · unique ต่อ Plant |
| `plant_id` | Plant | M2O `od19.ta.plant` · **บังคับ** (cascade) |
| `area` | Area | Selection: movement/offsite/lorry/c_cot/utility/other |
| `tank_type`, `product` | Tank Type / Product | Char |
| `height_mm` | Height (mm) | Float |
| `has_stilling_well` | Has Stilling Well | Boolean |

### 9.3 `maintenance.equipment` (ส่วนขยาย TA)
| Field | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_ta_is_ta` | TA / ATG Equipment | Boolean |
| `od19_ta_plant_id` | Plant | M2O `od19.ta.plant` |
| `od19_ta_tank_id` | Tank | M2O `od19.ta.tank` |
| `od19_ta_source` | Source | Selection: supplied / third_party |
| `od19_ta_state` | ATG Status | Selection: in_service / spare / repair / scrapped |
| `od19_ta_function` | Function | Char |
| `od19_ta_model_code` | Model Code | Char |
| `od19_ta_install_date` / `od19_ta_removal_date` | Install Date / Removal Date | Date |
| `od19_ta_replaces_id` / `od19_ta_replaced_by_ids` | Replaces / Replaced By | M2O / O2m |
| `od19_ta_job_id` / `od19_ta_job_no` | Source Job / Job No. | M2O `project.project` / Char |
| `od19_ta_test_date` | Factory Test Date | Date |
| `od19_ta_opt_pressure`, `od19_ta_opt_alarm_relay`, `od19_ta_opt_analog_out`, `od19_ta_opt_sil_relay`, `od19_ta_opt_sil_4_20` | Option: Pressure / Alarm Relay / Analog Output / SIL Relay / SIL 4-20 mA | Boolean |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19.ta.plant.name`, `code` | บังคับ | code unique |
| `od19.ta.tank.tag`, `plant_id` | บังคับ | tag unique ต่อ Plant |
| ฟิลด์เทคนิค/ตัวเลือก (Options) | ทางเลือก | ใช้เก็บสเปกสินค้า |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Tanks (stat) | `action_view_tanks` (บน Plant) | เปิดรายการถังของไซต์ |
| Equipment (stat) | `action_view_equipment` (บน Plant) | เปิดรายการอุปกรณ์ของไซต์ |

> ป้ายปุ่ม/stat button จริงบนหน้าจอ [NV-R10-05]

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Plant Code ซ้ำ | "Plant code must be unique." | Verified |
| Tank Tag ซ้ำในไซต์ | "Tank tag must be unique within a plant." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ทะเบียน Plant/Tank/Equipment ที่สมบูรณ์ · พร้อมผูกกับงานบริการ TA (T-R10-TA-SERVICE) และประวัติ PM/แคลิเบรชัน

## 14. สถานะที่เกิดขึ้น (Status/State)
Equipment มี **ATG Status** (`od19_ta_state`): `in_service → spare → repair → scrapped` · Plant/Tank ไม่มี state (ใช้ `active`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R10-TA-SERVICE (เปิดงานบริการ TA) · R5 (Job)
Related Role: R5 (โครงการ), R3 (เจ้าของไซต์)

## 16. กรณีปกติ (Happy Path)
สร้าง Plant → เพิ่ม Tanks → เพิ่ม ATG Equipment ผูก Plant/Tank → ผูก Job → บันทึก

## 17. กรณีพิเศษ (Exception Path)
- **รหัสไซต์ซ้ำ:** บล็อก "Plant code must be unique."
- **Tag ถังซ้ำ:** บล็อก "Tank tag must be unique within a plant."
- **เปลี่ยนถัง/ย้ายอุปกรณ์:** ใช้ onchange ล้าง Tank ที่ไม่ตรง Plant
- **รวมไซต์ซ้ำ:** ใช้ `merged_into_id` ชี้ไปไซต์ปลายทาง

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| บันทึกไม่ได้ (code/tag ซ้ำ) | รหัส/แท็กไม่ unique | เปลี่ยนรหัส/แท็ก |
| Equipment เลือก Tank ไม่ได้ | domain ผูก Plant | เลือก Plant ให้ตรงก่อน |

## 19. ข้อควรระวัง
- `code` และ `tag` มี constraint unique — ตรวจก่อนบันทึกจำนวนมาก
- การลบ Plant จะ cascade ไปยัง Tanks (`ondelete=cascade`)

## 20. Internal Control
- **SoD:** ผู้ขึ้นทะเบียน ควรต่างจากผู้ตรวจสอบทรัพย์สิน — ในทางปฏิบัติระบบไม่บังคับ
- **หลักฐาน:** ประวัติ Replaces/Replaced By = ร่องรอยการเปลี่ยนอุปกรณ์
- **จุดตรวจสอบ:** เลข Plant/Tank ต้องตรงกับเอกสารหน้างาน

## 21. Related Tasks
see: [T-R10-TA-SERVICE](#t-r10-ta-service) · prev: [T-R10-BILLING](#t-r10-billing) · next: [T-R10-KPI](#t-r10-kpi)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | รอ Content Owner |

---

<a id="t-r10-ta-service"></a>
# T-R10-TA-SERVICE · งานบริการระบบ ATG (TA Service)

> บทบาท: R10 · กระบวนการ: 10.7 TA (Asset/Service) `[NEW]` · โมดูล: `od19_ta_service` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R10 ทีมบริการ · อิง `helpdesk.ticket`)

## 1. ชื่อกระบวนการ
เปิด/บันทึกงานบริการระบบ ATG (PM/CM/ติดตั้ง/แคลิเบรชัน/ตรวจสอบ) ผูกกับทะเบียน TA

## 2. วัตถุประสงค์
ใช้ **ตั๋วบริการ (`helpdesk.ticket`)** เป็นฐานบันทึกงานบริการหน้างานของระบบ ATG โดยผูกกับ **Plant/Tank/Equipment** ในทะเบียน TA พร้อมระบุ **ประเภทงาน (Job Type)** วันที่ทำงาน และสรุปงาน

## 3. ผู้ใช้งานเป้าหมาย
- **R10 ช่างเทคนิค ATG / วิศวกรบริการ**
- **หัวหน้าทีมบริการ TA** — ผู้ตรวจงาน

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo (ยืนยันจาก source `od19_ta_service_security.xml`): `group_od19_ta_service`
- เงื่อนไขสิทธิ์: เมนู Service อยู่ใต้แอป TA Asset Register [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโมดูล `od19_ta_asset`, `helpdesk_mgmt` ติดตั้งแล้ว
- มี **Plant/Equipment** ในทะเบียน TA (T-R10-TA-ASSET)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ไซต์ (TA Plant) | ทะเบียน TA | ใช่ |
| อุปกรณ์ ATG (Equipment) | ทะเบียน TA | ไม่ |
| ถัง (Tank) | ทะเบียน TA | ไม่ |
| ประเภทงาน (Job Type) | ผู้รับงาน | ไม่ |
| วันที่ทำงาน + สรุปงาน | ผู้ปฏิบัติงาน | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`TA Asset Register (1024) → Service (1029) → Service Tickets (1030)` · `… → My Service Tickets (1031)`

> **ยืนยันจาก DB:** Service (1029, seq 35) ใต้ TA Asset Register (1024) · Service Tickets (1030, seq10) / My Service Tickets (1031, seq20) · action กรอง `od19_ta_is_ta = True`

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `TA Asset Register → Service → Service Tickets` กด **New**
2. เลือก **TA Plant** → ระบบดึงเจ้าของ (Partner) ให้อัตโนมัติถ้ายังว่าง
3. เลือก **TA Tank** และ/หรือ **ATG Equipment** (onchange เติม Plant/เจ้าของให้)
4. เลือก **Job Type** (Preventive (PM) / Corrective (CM) / Installation / Calibration / Inspection / Event)
5. กรอก **Work Date** และ **Work Summary**
6. บันทึกและเดิน **Stage** ของ helpdesk จนปิดงาน

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_ta_plant_id` | TA Plant | `od19_ta_service` | M2O `od19.ta.plant` |
| `od19_ta_tank_id` | TA Tank | `od19_ta_service` | M2O `od19.ta.tank` (domain ตาม Plant) |
| `od19_ta_equipment_id` | ATG Equipment | `od19_ta_service` | M2O `maintenance.equipment` (domain ตาม Plant) |
| `od19_ta_is_ta` | TA Service | `od19_ta_service` | Boolean (compute, store) |
| `od19_ta_job_type` | Job Type | `od19_ta_service` | Selection: pm/cm/installation/calibration/inspection/event |
| `od19_ta_work_date` | Work Date | `od19_ta_service` | Date |
| `od19_ta_work_summary` | Work Summary | `od19_ta_service` | Html |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_ta_plant_id` | แนะนำ | กำหนด `od19_ta_is_ta = True` |
| `od19_ta_tank_id`, `od19_ta_equipment_id`, `od19_ta_job_type`, `od19_ta_work_date`, `od19_ta_work_summary` | ทางเลือก | ใช้ติดตามงาน |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Stage ต่าง ๆ (OCA `helpdesk_mgmt`) | เลื่อนสถานะตั๋ว | เปลี่ยน `stage_id` / ปิดงาน [NV-R10-01] |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง | สถานะ |
|---|---|---|
| เปลี่ยน Plant → ล้าง Tank/Equipment ที่ไม่ตรง | onchange ล้างค่าอัตโนมัติ (ไม่ขึ้น error) | Verified (source) |
| ป้ายปุ่ม/Stage จริง | OCA helpdesk | [NV-R10-01] |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ตั๋วงานบริการ TA ที่ผูก Plant/Tank/Equipment · สรุปงาน + วันที่ · พร้อมป้อนประวัติ PM ต่ออุปกรณ์/ไซต์

## 14. สถานะที่เกิดขึ้น (Status/State)
ใช้ **Stage** ของ OCA helpdesk (ไม่ใช่ state ของ OD19) · `od19_ta_is_ta = True` เมื่อมี Plant

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R10 (บันทึกผล/ปิดงาน) · R11 (Calibration/ISO ถ้ามี) · T-R10-KPI (KPI งานบริการ)
Related Role: R5 (Job), R11 (สอบเทียบ)

## 16. กรณีปกติ (Happy Path)
เปิดงานใน Service → เลือก Plant → เลือก Tank/Equipment → Job Type = pm → บันทึก Work Date/Summary → ปิดงาน

## 17. กรณีพิเศษ (Exception Path)
- **Equipment ไม่ตรง Plant:** onchange ล้างค่าให้อัตโนมัติ → เลือกใหม่
- **งานแคลิเบรชัน:** ใช้ Job Type = calibration และส่งต่อ R11 (ISO calibration)
- **ตั๋วที่ไม่ผูก Plant:** ไม่นับเป็น TA (`od19_ta_is_ta = False`)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| Ticket ไม่โผล่ใน Service Tickets | ไม่ได้ผูก Plant (`od19_ta_is_ta=False`) | เลือก TA Plant |
| เลือก Equipment ไม่ได้ | domain ผูก Plant | เลือก Plant ก่อน |

## 19. ข้อควรระวัง
- ใช้ `helpdesk.ticket` ร่วมกับงานบริการลูกค้า (T-R10-RECEIVE) — แยกด้วย `team_type` และ `od19_ta_is_ta`
- อย่าสับสนกับแอป **TA Service (1038)** ที่มาจาก Service Center (คนละขอบเขต)

## 20. Internal Control
- **SoD:** ผู้ทำงาน ควรต่างจากผู้ตรวจรับงาน (stage ปิด)
- **หลักฐาน:** Work Summary + วันที่ = ร่องรอยงานภาคสนาม
- **จุดตรวจสอบ:** ความถี่ PM ต้องตรงแผนต่ออุปกรณ์

## 21. Related Tasks
see: [T-R10-TA-ASSET](#t-r10-ta-asset) · [T-R10-RECEIVE](#t-r10-receive) · prev: [T-R10-TA-ASSET](#t-r10-ta-asset) · next: [T-R10-KPI](#t-r10-kpi)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | รอ Content Owner |

---

<a id="t-r10-kpi"></a>
# T-R10-KPI · Dashboard/KPI บริการหลังการขาย (After-Sales Reporting)

> บทบาท: R10 · กระบวนการ: After-Sales Reporting (ครอบคลุม 10.1–10.7) · โมดูล: `od19_after_sales_reporting` · สถานะ: **Verified**
> ป้ายกำกับ: อ่านเท่านั้น (read-only) — รวม KPI ข้ามโมดูลบริการ

## 1. ชื่อกระบวนการ
ดู Dashboard/KPI บริการหลังการขาย (Tickets / Warranty / Service Cards / Returns / QC / CSAT)

## 2. วัตถุประสงค์
รวม KPI บริการหลังการขายเป็น **มุมมอง read-only** (pivot/graph/list) เพื่อติดตามปริมาณงานบริการ การรับประกัน SLA อัตราผ่าน QC และความพึงพอใจ

## 3. ผู้ใช้งานเป้าหมาย
- **หัวหน้าทีมบริการ / Service Manager**
- **R12 ผู้บริหาร** — ผู้ดูภาพรวม
- **R11 ISO** — ผู้ดู CSAT/QC

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_service_technician` [NV-01]
- กลุ่ม Odoo: สิทธิ์อ่านของแต่ละโมดูลต้นทาง (`od19_after_sales_reporting`) [NV-R10-04]

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ติดตั้งโมดูลต้นทางครบ (helpdesk_ext, service_warranty, service_card, product_return, quality_control, iso_customer_satisfaction, dashboard, sale)
- มีข้อมูลจริงในแต่ละโมดูล (ไม่มีข้อมูล → มุมมองว่าง)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| (ไม่ต้องกรอก) | - | - |

> โมเดลเป็น SQL View (`_auto = False`) — ระบบดึงข้อมูลอัตโนมัติ

## 7. เส้นทางเมนู (Menu Path)
`Sales / การขาย (193) → After-Sales / บริการหลังการขาย (956) → After-Sales Reporting (720)`
→ `After-Sales Dashboard (727)` · `Service Tickets (721)` · `Warranty Claims (722)` · `Service Cards (723)` · `Product Returns (724)` · `Quality Control (725)` · `Customer Satisfaction (726)`

> **ยืนยันจาก DB:** After-Sales (956) → After-Sales Reporting (720) → 7 รายการย่อยตาม id 727/721/722/723/724/725/726

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Sales → After-Sales → After-Sales Reporting`
2. เลือกมุมมองที่ต้องการ (เช่น Service Cards / Quality Control / Customer Satisfaction)
3. สลับมุมมอง **Pivot / Graph / List** เพื่อวิเคราะห์
4. ใช้ Group By (Status, Type, Product, Inspector …) และ filter ตามที่มุมมองเปิดไว้
5. (Dashboard) เปิด **After-Sales Dashboard** เพื่อดูภาพรวม

## 9. Field ที่ต้องกรอก
> เป็น read-only — ไม่มีฟิลด์ให้กรอก (มุมมอง KPI)

| มุมมอง (Model) | Field หลัก |
|---|---|
| `od19.report.after.sales.ticket` | `team_id`, `team_type`, `service_type`, `stage_id`, `closed`, `ticket_count` |
| `od19.report.after.sales.warranty.claim` | `claim_type`, `state`, `under_warranty`, `claim_count`, `avg_turnaround_days` |
| `od19.report.after.sales.service.card` | `service_type`, `state`, `team_id`, `card_count`, `sla_breach_count`, `due_count`, `overdue_count` |
| `od19.report.after.sales.product.return` | `reason`, `state`, `return_count`, `total_quantity`, `total_refund_amount` |
| `od19.report.after.sales.qc.inspection` | `inspection_type`, `state`, `result`, `inspection_count`, `pass_count`, `fail_count`, `nc_count`, `pass_rate` |
| `od19.report.after.sales.csat.period` | `period`, `survey_count`, `completed_count`, `avg_score`, `avg_csat` |

## 10. Field บังคับและ Field ทางเลือก
> ไม่มี (read-only)

## 11. ความหมายของ Button และ Action
| Action | การทำงาน | ผลที่เกิด |
|---|---|---|
| เปิด action KPI แต่ละตัว | เปิดมุมมอง pivot,graph,list | แสดง KPI (อ่านเท่านั้น) |

## 12. Validation ที่ระบบตรวจสอบ
> ไม่มี validation (view อ่านเท่านั้น) — โมเดลเป็น SQL View รีเฟรชตอน `init`

## 13. ผลลัพธ์หลังดำเนินการ (Output)
มุมมอง KPI ที่วิเคราะห์/ส่งออกได้ (pivot/graph) ต่อหัวข้อบริการหลังการขาย

## 14. สถานะที่เกิดขึ้น (Status/State)
> ไม่มี state (มุมมองวิเคราะห์)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R12 (รายงานผู้บริหาร) · R11 (ทบทวน ISO/CSAT)
Related Role: R12, R11

## 16. กรณีปกติ (Happy Path)
ไปที่ After-Sales Reporting → เลือก QC KPI → Pivot by inspection_type/state → เห็น pass_rate

## 17. กรณีพิเศษ (Exception Path)
- **ไม่เห็นข้อมูล:** ไม่มีข้อมูลในโมดูลต้นทาง หรือสิทธิ์อ่านไม่พอ
- **ยอดไม่ตรง:** view คำนวณ ณ ตอนรัน — ตรวจข้อมูลต้นทาง

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| มุมมองว่าง | ไม่มีข้อมูลต้นทาง | บันทึกข้อมูลในโมดูลต้นทาง |
| เลขไม่ตรง | ข้อมูลต้นทางเพิ่งแก้ | รีเฟรชมุมมอง |

## 19. ข้อควรระวัง
- เป็น **read-only** — แก้ไขที่ต้นทางเท่านั้น
- `avg_turnaround_days` ของ warranty คำนวณจาก `write_date - create_date` ของเคสที่ done — เป็นค่าประมาณ

## 20. Internal Control
- **SoD:** ไม่เกี่ยว (read-only)
- **หลักฐาน:** มุมมอง KPI เป็นรายงานเพื่อการตัดสินใจ
- **จุดตรวจสอบ:** CSAT และ SLA Breach เพื่อทบทวนคุณภาพบริการ

## 21. Related Tasks
see: ทุก Task R10 (10.1–10.7) · prev: [T-R10-TA-SERVICE](#t-r10-ta-service)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-05 | AI Agent (Trae) | ฉบับร่างแรก | รอ Content Owner |

---

<a id="t-r10-nv"></a>
## NV (ประเด็นที่ยังต้องยืนยัน) — R10

| ID | ประเด็น | สถานะ | หลักฐาน/ที่มา |
|---|---|---|---|
| NV-R10-01 | ป้ายปุ่ม/Stage ของ OCA `helpdesk_mgmt` ที่แสดงจริงบนหน้าจอ | เปิด | OCA module — ต้องยืนยันป้ายจริง (T-R10-RECEIVE §11, T-R10-TA-SERVICE §11) |
| NV-R10-02 | ป้ายปุ่ม Print/Preview + Dialog ของ OCA `contract` ที่แสดงจริง | เปิด | OCA module — ต้องยืนยันป้ายจริง (T-R10-CONTRACT §11) |
| NV-R10-03 | ป้ายปุ่ม/สถานะจริงของ core `repair.order` (จาก Create Repair Order) | เปิด | core module — ต้องยืนยันป้ายจริง (T-R10-WARRANTY §11, §14) |
| NV-R10-04 | สิทธิ์/record rule ของกลุ่ม `group_od19_document_sign_*`, `group_od19_ta_*`, `group_od19_billing_*`, `group_od19_ta_service` | เปิด | source ระบุกลุ่มอ้างอิง — ต้องยืนยัน record rule (หลาย Task §4) |
| NV-R10-05 | ป้าย Stat button (Tanks/Equipment/Service Cards) ที่แสดงจริง | เปิด | ฝัง `string` ใน view — ต้องยืนยันหน้าจอ (T-R10-TA-ASSET §11) |
| NV-R10-06 | ป้ายปุ่ม "Send for Signature / Resend / Mark Expired" ที่แสดงจริง | เปิด | ฝัง `string` ใน view — ต้องยืนยันหน้าจอ (T-R10-DOC-SIGN §11, §12) |
| NV-R10-07 | แอป **TA Service (1038)** + เมนูย่อย (Equipment Register/Service Requests/Equipment Categories) มาจากโมดูลใด (Service Center `od19_sc_*`) | เปิด | ยืนยันจาก DB menu 1038/1039/1042/1045 — ต้องยืนยันโมดูลต้นทาง (นอกขอบเขต R10) |
| NV-R10-08 | เนื้อหา **After-Sales Dashboard (727)** ว่ามาจาก `od19_dashboard` (dashboard content) ใด | เปิด | DB menu 727 — ต้องยืนยัน dashboard definition (T-R10-KPI §7) |
