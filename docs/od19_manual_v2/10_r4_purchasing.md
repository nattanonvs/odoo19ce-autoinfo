# เนื้อหาคู่มือฉบับปรับปรุง — R4 · ฝ่ายจัดซื้อ (Purchasing)

> **Deliverable 10 (ส่วนหนึ่ง) ของ 16** · เป็นไปตามเทมเพลต [09_manual_content_template.md](09_manual_content_template.md) (T1 · 22 หัวข้อ)
> **สถานะ:** DRAFT r0 — เขียนจากหลักฐานที่ยืนยันจริง ([verification_log.md](verification_log.md) §R4)
> **วันที่:** 2026-12-03 · **ผู้จัดทำ:** AI Agent (Trae) · **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **ขอบเขตไฟล์นี้:** เฉพาะ Task ของ R4 ที่ **ยืนยันครบ** แล้ว 9 งาน — Task `[NV]` ที่เหลือ (สร้างผู้ขาย, เปรียบเทียบราคาหลายผู้ขาย) จะเขียนเมื่อยืนยันรอบถัดไป
> **ครอบครัวธุรกิจ:** C (จัดซื้อ–รับของ–จ่ายผู้ขาย) ตาม [07_proposed_toc.md §5](07_proposed_toc.md)

---

## สารบัญไฟล์นี้

| Task ID | ชื่องาน | สถานะ | โมดูล |
|---|---|---|---|
| [T-R4-PR](#t-r4-pr) | ตรวจ/อนุมัติคำขอซื้อ (Purchase Request) | Verified | `od19_purchase_request_extend` |
| [T-R4-RFQ](#t-r4-rfq) | จัดทำใบขอราคา (RFQ) | Verified | `purchase` |
| [T-R4-APPROVAL](#t-r4-approval) | ขออนุมัติใบสั่งซื้อ (Manager / Director) `[SoD]` | Verified | `od19_purchase_procurement_core` |
| [T-R4-PO](#t-r4-po) | สร้าง/ยืนยันใบสั่งซื้อ + ลำดับเอกสาร | Verified | `purchase`, `od19_purchase_document_sequence` |
| [T-R4-REVISION](#t-r4-revision) | แก้ไขใบสั่งซื้อ (Create Revision) | Verified | `od19_purchase_revision` |
| [T-R4-TERMS](#t-r4-terms) | ตั้งเงื่อนไขการซื้อ (Purchase Terms) | Verified | `od19_purchase_terms` |
| [T-R4-DISCOUNT](#t-r4-discount) | ส่วนลดทางการค้า (Trade Discount) | Verified | `od19_purchase_wizards` |
| [T-R4-BILL](#t-r4-bill) | สร้างใบวางบิลผู้ขาย (Create Bill) `[SHARED→R7]` | Verified | `od19_purchase_wizards` |
| [T-R4-REPORT](#t-r4-report) | รายงานจัดซื้อ (Jasper OD15) | Verified | `od19_purchase_jasper` |

> **หมายเหตุเส้นทางเมนู:** แอป **Purchase (สั่งซื้อ)** มีรากเมนู id 278 · แอป **Purchase Requests (คำขอซื้อ)** เป็นรากเมนูแยก id 458 (มาจาก OCA `purchase_request`) — จึงมีรายการ "Purchase Requests" ปรากฏ **สองที่** (ดู T-R4-PR §7)
> **หมายเหตุความสอดคล้องภาษา:** ระบบมีทั้งป้ายที่แปลผ่าน `th.po` (msgid อังกฤษ) และป้ายที่ **ฝังคำไทยไว้ใน source โดยตรง** (`string="ไทย / English"`) — ระบุไว้เพื่อให้ตรงกับที่ผู้ใช้เห็นจริง (ตาม [08 Dictionary §6](08_terminology_dictionary.md))

---

<a id="t-r4-pr"></a>
# T-R4-PR · ตรวจและอนุมัติคำขอซื้อ (Purchase Request)

> บทบาท: R4 (ผู้ขอ) + R2 (ผู้อนุมัติ) · กระบวนการ: 4.1 ตรวจสอบคำขอซื้อ (PR) · โมดูล: `od19_purchase_request_extend` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R4 ขอ, R2 อนุมัติ) · `[SoD]` (ผู้ขอ ≠ ผู้อนุมัติ)

## 1. ชื่อกระบวนการ
ตรวจและอนุมัติคำขอซื้อ (Purchase Request Approval)

## 2. วัตถุประสงค์
ควบคุมการขอซื้อให้มีเหตุผลและความเร่งด่วนที่ชัดเจน — คำขอที่ตั้งความเร่งด่วน **ด่วน / ด่วนพิเศษ** ต้องระบุเหตุผลในการขอซื้อก่อนส่งอนุมัติ ระบบจะแจ้งเตือนผู้อนุมัติและผู้ขอผ่าน multi-channel notification

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้จัดทำ/ตรวจคำขอซื้อ
- **R2/หัวหน้างาน** — ผู้อนุมัติคำขอซื้อ `[SoD]`
- **ผู้ขอ (พนักงาน/หน่วยงาน)** — ผู้สร้างคำขอต้นทาง

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_purchase_exec` · กลุ่ม Odoo: `purchase_request.group_purchase_request_user` (ผู้ใช้) · `...group_purchase_request_manager` (ผู้อนุมัติ)
- ระบบเพิ่ม **ir.rule** 2 ข้อ: ผู้อนุมัติที่ถูกมอบหมาย (`assigned_to`) เห็น/แก้เฉพาะคำขอที่มอบหมายให้ตน
- ฟิลด์ `od19_priority`, `od19_request_reason`, `od19_budget_year` ใช้ `tracking=True` (บันทึกการเปลี่ยนแปลง)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ผู้ใช้ผูกกับพนักงาน (`hr.employee`) ที่มีหน่วยงาน — ระบบจะเติม `department_id` ให้อัตโนมัติ
- มีหน่วยงาน (`hr.department`) พร้อมรหัส/lำดับเอกสาร (ดู T-R4-PO §7)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| รายการสินค้า/บริการที่ขอซื้อ | ผู้ขอ | ใช่ |
| ความเร่งด่วน (`od19_priority`) | ผู้ขอ | ใช่ (default = ปกติ) |
| เหตุผลในการขอซื้อ (`od19_request_reason`) | ผู้ขอ | ใช่เมื่อด่วน/ด่วนพิเศษ |
| หน่วยงาน/ปีงบประมาณ | ระบบเติม/ผู้ใช้ | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- **ผ่านแอป Purchase:** `Purchase (สั่งซื้อ) → Orders (คำสั่ง) → Purchase Requests (คำขอซื้อ)`
- **ผ่านแอป Purchase Requests:** `Purchase Requests (คำขอซื้อ) → Purchase Requests (คำขอซื้อ)`
- **รายการบรรทัด:** `... → Purchase Request Lines (รายการคำขอซื้อ)` (id 461 / 462)

> **ยืนยันจาก DB:** `Purchase Requests` id 741 (ใต้ 279 Orders, seq 10) · `Purchase Request Lines` id 461 · และรากแยก `Purchase Requests` id 458 → 459 → 460/462

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดคำขอซื้อ → แท็บ **Thai Info** ตรวจ/กรอก: **ความเร่งด่วน / Priority** · **หน่วยงานที่ขอ / Requesting Department** · **ปีงบประมาณ / Budget Year** · **แหล่งที่มาจากแจ้งปัญหา / Source Issue**
2. ถ้าเลือกความเร่งด่วน **ด่วน / Urgent** หรือ **ด่วนพิเศษ / Emergency** → กรอก **เหตุผลในการขอซื้อ / Request Reason** (บังคับตาม §12)
3. เพิ่มรายการบรรทัด (Purchase Request Lines) — แต่ละบรรทัดกรอก **เหตุผลรายการ / Line Justification** · **Asset ที่เกี่ยวข้อง / Related Asset** (ถ้ามี)
4. กด **ส่งขออนุมัติ** (button_to_approve) → ระบบแจ้งเตือนผู้อนุมัติ
5. ผู้อนุมัติตรวจ → กด **อนุมัติ** (approved) หรือ **ปฏิเสธ** (rejected) → ระบบแจ้งเตือนผู้ขอ

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_priority` | ความเร่งด่วน / Priority | Selection: ปกติ / Normal · ด่วน / Urgent · ด่วนพิเศษ / Emergency |
| `od19_request_reason` | เหตุผลในการขอซื้อ / Request Reason | Text |
| `department_id` | หน่วยงานที่ขอ / Requesting Department | M2O `hr.department` (compute, store, readonly=False) |
| `od19_budget_year` | ปีงบประมาณ / Budget Year | Char (default = ปี ค.ศ.+543) |
| `od19_issue_id` | แหล่งที่มาจากแจ้งปัญหา / Source Issue | M2O `helpdesk.ticket` (ondelete=set null) |
| `od19_justification_required` | ต้องระบุเหตุผล | Boolean (compute) |
| `od19_justification` (line) | เหตุผลรายการ / Line Justification | Text |
| `od19_asset_id` (line) | Asset ที่เกี่ยวข้อง / Related Asset | M2O `account.asset` |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_priority` | บังคับ | default = `normal` (ปกติ) |
| `od19_request_reason` | บังคับ **ตามเงื่อนไข** | บังคับเมื่อ priority = urgent/emergency (ตรวจตอนกดส่งอนุมัติ) |
| `department_id` | ทางเลือก | ระบบเติมจากหน่วยงานของพนักงาน |
| `od19_budget_year` | ทางเลือก | default เติมให้ |
| `od19_issue_id` | ทางเลือก | ใช้เมื่อคำขอมาจากตั๋วแจ้งปัญหา |
| `od19_justification`, `od19_asset_id` (line) | ทางเลือก | — |

## 11. ความหมายของ Button และ Action
| Button | เมธอด | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| ส่งขออนุมัติ | `button_to_approve` | ตรวจเหตุผลแล้วส่งอนุมัติ | state → to_approve + แจ้งเตือนผู้อนุมัติ |
| อนุมัติ | `button_approved` | ผู้อนุมัติกดอนุมัติ | state → approved + แจ้งเตือนผู้ขอ |
| ปฏิเสธ | `button_rejected` | ผู้อนุมัติกดปฏิเสธ | state → rejected + แจ้งเตือนผู้ขอ |

> ป้ายปุ่มจริงมาจาก OCA `purchase_request` / `purchase_request_tier_validation` — **[NV]** ให้ยืนยันป้ายที่แสดงจริงบนหน้าจอ (ตาม R-09)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| กดส่งอนุมัติ เมื่อ priority = ด่วน/ด่วนพิเศษ แต่ไม่กรอก Request Reason | "กรุณาระบุเหตุผลในการขอซื้อ (Request Reason) สำหรับคำขอที่มีความเร่งด่วน Urgent หรือ Emergency" | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำขอซื้อที่ผ่านการอนุมัติ (state = approved) พร้อมเหตุผล/ความเร่งด่วนครบ เพื่อส่งต่อไปจัดทำ RFQ/PO

## 14. สถานะที่เกิดขึ้น (Status/State)
Workflow มาจาก OCA `purchase_request`: `draft` → `to_approve` → `approved` / `rejected` · ระดับ Task นี้ควบคุม 3 ปุ่ม (ส่งอนุมัติ/อนุมัติ/ปฏิเสธ) — **[NV]** ยืนยันป้าย statusbar จริงบนหน้าจอ

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-RFQ (จัดทำใบขอราคาจากคำขอที่อนุมัติ) · T-R4-PO (กรณีซื้อตรง)

## 16. กรณีปกติ (Happy Path)
สร้างคำขอ (priority = ปกติ) → เพิ่มรายการ → ส่งขออนุมัติ → ผู้อนุมัติอนุมัติ → ส่งต่อ RFQ/PO

## 17. กรณีพิเศษ (Exception Path)
- **คำขอด่วน:** ต้องกรอกเหตุผลก่อนส่งอนุมัติ (มิฉะนั้นถูกบล็อก)
- **คำขอถูกปฏิเสธ:** ผู้ขอแก้ไข/สร้างใหม่ตามเหตุผลที่ผู้อนุมัติให้
- **ไม่เห็นคำขอของทีม:** ตรวจ ir.rule (assigned_to) — ผู้อนุมัติเห็นเฉพาะที่มอบหมายให้ตน

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "กรุณาระบุเหตุผลในการขอซื้อ (Request Reason) สำหรับคำขอที่มีความเร่งด่วน Urgent หรือ Emergency" | ตั้งด่วน/ด่วนพิเศษแต่ไม่กรอกเหตุผล | กรอก **เหตุผลในการขอซื้อ / Request Reason** |
| ส่งอนุมัติไม่ได้ | ไม่มีสิทธิ์/สถานะไม่ถูก | ตรวจสิทธิ์ผู้ใช้ + สถานะคำขอ |

## 19. ข้อควรระวัง
- ผู้ขอไม่ควรอนุมัติคำขอของตนเอง (`[SoD]`) — ระบบใช้ `assigned_to` แยกผู้รับผิดชอบ
- เหตุผลในการขอซื้อเป็นหลักฐานควบคุมภายใน — อย่าละเลยเมื่อเป็นคำขอด่วน

## 20. Internal Control
- **การควบคุม:** เงื่อนไขเหตุผลสำหรับคำขอด่วน + มอบหมายผู้อนุมัติ (`assigned_to`) + ir.rule
- **หลักฐาน:** `tracking=True` (priority/reason/budget_year) + ข้อความแจ้งเตือนการอนุมัติ/ปฏิเสธ
- **SoD:** ผู้ขอ ≠ ผู้อนุมัติ (แยกผ่าน assigned_to)

## 21. Related Tasks
- next: T-R4-RFQ · shared: R2 อนุมัติ · related: T-R1-HELPDESK (แหล่งที่มา Source Issue)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `purchase_request.py` + ir.rule 2 ข้อ) | รอกำหนด Content Owner |

---

<a id="t-r4-rfq"></a>
# T-R4-RFQ · จัดทำใบขอราคา (RFQ)

> บทบาท: R4 · กระบวนการ: 4.2 สอบราคา & เปรียบเทียบผู้ขาย · โมดูล: `purchase` (core) · สถานะ: **Verified**
> ป้ายกำกับ: — (core flow)

## 1. ชื่อกระบวนการ
จัดทำใบขอราคา (Requests for Quotation)

## 2. วัตถุประสงค์
สร้างเอกสารขอราคาจากผู้ขายรายเดียวหรือหลายราย เพื่อเปรียบเทียบราคาก่อนตัดสินใจออกใบสั่งซื้อ

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้จัดทำ RFQ
- **R2/ผู้จัดการจัดซื้อ** — ผู้ตรวจสอบและอนุมัติ (ดู T-R4-APPROVAL)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_purchase_exec`
- กลุ่ม Odoo: `purchase.group_purchase_user` (จัดทำ RFQ) · `purchase.group_purchase_manager` (ผู้จัดการ)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีผู้ขาย (`res.partner`) ที่เป็น vendor
- มีสินค้า/บริการที่ต้องการขอราคา (หรือกรอกเป็นรายการอิสระ)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ผู้ขาย | ฝ่ายจัดซื้อ | ใช่ |
| รายการสินค้า/บริการ + จำนวน | ความต้องการซื้อ | ใช่ |
| เงื่อนไขการชำระเงิน | ผู้ขาย/บริษัท | ตามดีล |

## 7. เส้นทางเมนู (Menu Path)
`Purchase (สั่งซื้อ) → Orders (คำสั่ง) → Requests for Quotation (ใบขอเสนอราคา)`

> **ยืนยันจาก DB:** `Requests for Quotation` id 290 (parent 279 Orders, seq 0)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่เมนู Requests for Quotation → กด **สร้าง**
2. เลือก **ผู้ขาย (Vendor)** · ใส่วันที่ · เงื่อนไขการชำระเงิน
3. เพิ่มรายการ: เลือกสินค้า · จำนวน · ราคาต่อหน่วย
4. กด **ส่งทางอีเมล (Send by Email)** เพื่อส่ง RFQ ให้ผู้ขาย
5. เมื่อผู้ขายตอบกลับ → บันทึก/ปรับราคา → กด **ยืนยันคำสั่งซื้อ (Confirm Order)** (ต้องผ่านการอนุมัติก่อน — ดู T-R4-APPROVAL)
6. **เปรียบเทียบผู้ขาย:** สร้าง RFQ หลายใบต่อสินค้าเดียวกัน แล้วเปิดมุมมอง **Purchase → Reporting** หรือใช้ปุ่มเทียบราคา (core)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `partner_id` | ผู้ขาย | M2O `res.partner` (vendor) |
| `date_order` | วันที่เอกสาร | Datetime |
| `payment_term_id` | เงื่อนไขการชำระเงิน | M2O `account.payment.term` |
| `order_line` | รายการ | O2M — สินค้า/จำนวน/ราคา |
| `currency_id` | สกุลเงิน | M2O |
| `partner_ref` | เลขที่อ้างอิงผู้ขาย | Char |

> ฟิลด์ core ของ purchase — **[NV]** ป้ายที่แสดงจริงตามภาษา (ตาม R-09)

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `partner_id` | บังคับ | ผู้ขาย |
| รายการ (`order_line`) | บังคับ (มีอย่างน้อย 1) | — |
| `date_order` | บังคับ (default วันนี้) | — |
| เงื่อนไขการชำระเงิน | ทางเลือก | ดึงจากผู้ขาย/บริษัท |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| สร้าง (New) | เปิด RFQ ใหม่ | state = draft |
| ส่งทางอีเมล (Send by Email) | ส่ง RFQ ให้ผู้ขาย | บันทึกการส่ง (mail) |
| ยืนยันคำสั่งซื้อ (Confirm Order) | ยืนยันเป็น PO | ตรวจการอนุมัติก่อน (ดู T-R4-APPROVAL) |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง | สถานะ |
|---|---|---|
| ยืนยันโดยยังไม่อนุมัติ | "Every purchase order must be approved before confirmation." | Verified (จาก `od19_purchase_procurement_core` — ดู T-R4-APPROVAL §12) |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
RFQ ที่ส่งให้ผู้ขายแล้ว และ/หรือ PO หลังยืนยัน

## 14. สถานะที่เกิดขึ้น (Status/State)
`draft` (Draft RFQ) → `sent` (Sent to vendor) → `purchase` (Purchase Order) — ค่า core ของ `purchase.order.state`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-APPROVAL (ขออนุมัติก่อนยืนยัน) → T-R4-PO (ใบสั่งซื้อ)

## 16. กรณีปกติ (Happy Path)
สร้าง RFQ → เลือกผู้ขาย+รายการ → ส่งผู้ขาย → บันทึกข้อเสนอราคา → ขออนุมัติ → ยืนยัน PO

## 17. กรณีพิเศษ (Exception Path)
- **ผู้ขายหลายราย:** สร้าง RFQ แยกต่อราย แล้วเปรียบเทียบราคา
- **ลูกค้าศัตรู:** ตรวจรายชื่อผู้ขายเป็น vendor ที่อนุมัติ (ตามนโยบายผู้ขาย ISO)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| ยืนยันไม่ได้ | ยังไม่อนุมัติ | ขออนุมัติผู้จัดการ/ผู้อำนวยการก่อน (T-R4-APPROVAL) |
| ไม่มีราคา | ไม่ได้กรอกราคาต่อหน่วย | กรอกราคา หรือผูก Vendor Pricelist |

## 19. ข้อควรระวัง
- ราคาที่ขอจากผู้ขายควรบันทึกเป็นหลักฐานก่อนยืนยัน
- ตรวจว่าผู้ขายเป็นรายที่อยู่ในรายการที่อนุมัติ (vendor management)

## 20. Internal Control
- **การควบคุม:** RFQ ต้องผ่านการอนุมัติก่อนยืนยันเป็น PO
- **หลักฐาน:** เอกสาร RFQ + ประวัติการส่ง + ราคาที่ตกลง
- SoD: ผู้อนุมัติ ≠ ผู้จัดทำ RFQ

## 21. Related Tasks
- prev: T-R4-PR · next: T-R4-APPROVAL · related: T-R4-PO

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (core `purchase` + cross-ref approval gate) | รอกำหนด Content Owner |

---

<a id="t-r4-approval"></a>
# T-R4-APPROVAL · ขออนุมัติใบสั่งซื้อ (Manager / Director)

> บทบาท: R4 (ผู้ขอ) + R2 (ผู้อนุมัติ) · กระบวนการ: 4.3 จัดทำใบสั่งซื้อ · โมดูล: `od19_purchase_procurement_core` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (ผู้ขอ ≠ ผู้อนุมัติ) · `[SHARED]` (R2 อนุมัติ)

## 1. ชื่อกระบวนการ
ขออนุมัติใบสั่งซื้อภายใน (Purchase Order Approval Gate)

## 2. วัตถุประสงค์
บังคับให้ใบสั่งซื้อผ่านการอนุมัติ **สองระดับ** ตามมูลค่า — ผู้จัดการจัดซื้ออนุมัติได้ตามปกติ แต่ถ้ายอดรวม **≥ เกณฑ์ผู้อำนวยการ** ต้องมี **Purchase Director** อนุมัติเท่านั้น

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้ขอยื่นอนุมัติ
- **R2/ผู้จัดการจัดซื้อ (Purchase Manager)** — อนุมัติยอดปกติ
- **ผู้อำนวยการจัดซื้อ (Purchase Director)** — อนุมัติยอดที่เกินเกณฑ์ `[SoD]`

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `purchase.group_purchase_manager` (ผู้จัดการ) · `od19_purchase_procurement_core.group_purchase_director` ("Purchase Director" — implied `purchase.group_purchase_manager`)
- ฟิลด์ `od19_approval_state` / `od19_approval_level` เป็น **protected** — เปลี่ยนสถานะได้เฉพาะผ่านปุ่มอนุมัติ (context `od19_allow_approval_state_write`)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ตั้งค่า **เกณฑ์อนุมัติผู้อำนวยการ (Director Approval Threshold)** ที่ `Configuration → Settings → Purchase` (default `100,000.00`)
- มีผู้ใช้กลุ่ม Purchase Director อย่างน้อย 1 คน

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ใบสั่งซื้อ (RFQ/PO) | T-R4-RFQ | ใช่ |
| ยอดรวม (amount_total) | ระบบคำนวณ | ใช่ |
| เกณฑ์ผู้อำนวยการ | ตั้งค่าบริษัท | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
- **ขออนุมัติ:** เปิดใบสั่งซื้อ → ปุ่ม **Submit** (บน header)
- **ตั้งค่าเกณฑ์:** `Purchase (สั่งซื้อ) → Configuration (การกำหนดค่า) → Settings (การตั้งค่า) → Purchase`

> **ยืนยันจาก DB:** `Settings` id 292 (parent 281 Configuration)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดใบสั่งซื้อ (state = draft/sent) → กดปุ่ม **Submit**
2. ระบบตั้ง `od19_approval_state = submitted` และคำนวณ `od19_approval_level` (manager/director)
3. ผู้อนุมัติ (Manager หรือ Director ตามยอด) กดปุ่ม **Approve** → `od19_approval_state = approved`
4. จึงจะกด **Confirm Order** ได้

> ปุ่ม **Submit / Approve** แสดงเฉพาะตามเงื่อนไข state/groups — **[NV]** ยืนยันป้ายจริงบนหน้าจอ

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_approval_state` | Approval State | Selection: Draft · Submitted · Approved (protected) |
| `od19_approval_level` | Required Approval Level | Selection: Manager · Director (compute) |
| `od19_entry_mode` | Entry Mode | Selection: Purchase Requisition · Direct Purchase Order (compute) |
| `od19_budget_warning_count` | Budget Warning Count | Integer (compute) |
| `od19_budget_warning_summary` | Budget Warning Summary | Text (compute) |
| `od19_po_director_approval_threshold` (บริษัท) | Director Approval Threshold | Monetary (default 100,000.00) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_approval_state` | บังคับ (default draft) | เปลี่ยนผ่านปุ่มเท่านั้น |
| `od19_approval_level` | compute | director เมื่อ amount_total ≥ threshold |
| ฟิลด์ budget warning | compute | แสดงเตือนเมื่อรายการอ้างโครงการไม่มีโครงการ |

## 11. ความหมายของ Button และ Action
| Button | เมธอด | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| Submit | `action_od19_submit_for_approval` | ส่งขออนุมัติ (เฉพาะ draft) | state → submitted |
| Approve | `action_od19_approve` | อนุมัติ (ตรวจกลุ่มตาม level) | state → approved |
| Confirm Order | `button_confirm` | ยืนยัน PO | สงวนสิทธิ์จนกว่า approved |

> ปุ่ม Confirm Order ของ core จะถูก **ซ่อน/บล็อก** จนกว่า `od19_approval_state = approved` (invisible เมื่อ state != draft หรือ approval != approved)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| แก้ `od19_approval_state` ตรง (ไม่ผ่านปุ่ม) | "Approval state can only be changed through the approval actions." | Verified |
| Submit เมื่อไม่ใช่ draft | "Only draft documents can be submitted for approval." | Verified |
| Approve เมื่อไม่ใช่ submitted | "Only submitted documents can be approved." | Verified |
| Approve ยอดเกินเกณฑ์ แต่ไม่มีสิทธิ์ Director | "This purchase order totals {amount}, which is at or above the director approval threshold of {threshold}. Only a Purchase Director can approve it." | Verified |
| Approve ยอดปกติ แต่ไม่ใช่ Manager | "Only purchase managers can approve this purchase order." | Verified |
| Confirm ก่อน approved | "Every purchase order must be approved before confirmation." | Verified |
| Manager approve PO ที่ยังไม่ผ่าน procurement approval | "This purchase order needs a fresh procurement approval before manager approval." | Verified |
| แก้ไข materially หลังยืนยัน (unlock) | "Confirmed purchase orders cannot be materially edited after unlock. Create a change through a new procurement review flow instead." | Verified |
| รายการอ้างโครงการแต่ไม่ระบุโครงการ (line) | "Project-linked procurement lines must reference a project." | Verified |

> หมายเหตุ: ฟิลด์ materially-blocked ประกอบด้วย `company_id`, `currency_id`, `date_order`, `dest_address_id`, `fiscal_position_id`, `order_line`, `partner_id`, `partner_ref`, `payment_term_id`, `requisition_id` — เมื่อแก้จะรีเซ็ตการอนุมัติกลับเป็น draft อัตโนมัติ

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบสั่งซื้อที่ `od19_approval_state = approved` พร้อมยืนยันเป็น PO

## 14. สถานะที่เกิดขึ้น (Status/State)
`od19_approval_state`: **draft → submitted → approved** · ระดับที่ต้องอนุมัติ: `od19_approval_level` = manager / director

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-PO (ยืนยันใบสั่งซื้อ) · หลังยืนยัน → T-R6 (รับของ) → T-R4-BILL

## 16. กรณีปกติ (Happy Path)
Submit → Manager approve (ยอด < เกณฑ์) → Confirm Order

## 17. กรณีพิเศษ (Exception Path)
- **ยอดเกินเกณฑ์:** Manager อนุมัติไม่ได้ → ต้องให้ Director อนุมัติ
- **แก้ไขหลังอนุมัติ:** ระบบรีเซ็ต `od19_approval_state` กลับเป็น draft → ต้องยื่นอนุมัติใหม่
- **แก้ไขหลังยืนยัน (unlock):** ถูกบล็อกด้วย error — ต้องทำผ่าน procurement review flow ใหม่

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only a Purchase Director can approve it." | ยอด ≥ เกณฑ์ + ผู้อนุมัติไม่ใช่ Director | ให้ Director อนุมัติ |
| "Only purchase managers can approve this purchase order." | ไม่มีกลุ่ม Manager | ขอสิทธิ์ Manager |
| "Every purchase order must be approved before confirmation." | กด Confirm ก่อนอนุมัติ | ยื่นอนุมัติก่อน |
| "Approval state can only be changed through the approval actions." | พยายามแก้ state โดยตรง | ใช้ปุ่ม Submit/Approve |

## 19. ข้อควรระวัง
- การแก้ไขฟิลด์สำคัญ (ผู้ขาย/รายการ/เงื่อนไขชำระ) จะ **รีเซ็ตการอนุมัติ** — ต้องยื่นใหม่
- ผู้ขอไม่ควรอนุมัติใบของตนเอง (`[SoD]`)

## 20. Internal Control
- **การควบคุม:** อนุมัติ 2 ระดับตามเกณฑ์มูลค่า + protected approval state + บล็อกการแก้หลังยืนยัน
- **หลักฐาน:** `tracking=True` (approval_state) + เกณฑ์บริษัท + access error เมื่อสิทธิ์ไม่พอ
- **SoD:** ผู้ขอ ≠ ผู้อนุมัติ · Manager ≠ Director (สำหรับยอดเกินเกณฑ์)

## 21. Related Tasks
- prev: T-R4-RFQ · next: T-R4-PO · related: T-R4-REVISION

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยัน error messages verbatim จาก `purchase_order.py`) | รอกำหนด Content Owner |

---

<a id="t-r4-po"></a>
# T-R4-PO · สร้าง/ยืนยันใบสั่งซื้อ + ลำดับเอกสาร

> บทบาท: R4 · กระบวนการ: 4.3 จัดทำใบสั่งซื้อ (PO) · โมดูล: `purchase`, `od19_purchase_document_sequence` · สถานะ: **Verified**
> ป้ายกำกับ: — (core + od19 sequence)

## 1. ชื่อกระบวนการ
สร้างและยืนยันใบสั่งซื้อ พร้อมออกเลขเอกสารตามหน่วยงาน/ประเภทการซื้อ

## 2. วัตถุประสงค์
ออกใบสั่งซื้อที่ได้เลขเอกสารถูกต้องตาม **หน่วยงาน** และ **ประเภทการซื้อ (Local / Indent-Import / Bulk)** เพื่อรองรับการควบคุมเอกสารและงบประมาณ

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้สร้าง PO
- **ผู้จัดการ/ผู้อำนวยการ** — ผู้อนุมัติ (T-R4-APPROVAL)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `purchase.group_purchase_user`
- ฟิลด์ `department_id`, `od19_purchase_type` ใช้ `tracking=True`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- หน่วยงาน (`hr.department`) ตั้งค่า **รหัส + ลำดับเอกสาร** (PR Sequence / PO Sequence Local / PO Sequence Indent) เรียบร้อย
- มีลำดับเอกสาร Bulk (`seq_purchase_order_bulk`) ในระบบ

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| หน่วยงาน (Department) | ระบบเติมจากพนักงาน | ไม่ (แต่แนะนำ) |
| ประเภทการซื้อ (`od19_purchase_type`) | ผู้ใช้เลือก | ใช่ (default = Local) |
| รายการสินค้า/บริการ + ราคา | RFQ/ผู้ขาย | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
- **สร้าง PO:** `Purchase (สั่งซื้อ) → Orders (คำสั่ง) → Purchase Orders (คำสั่งซื้อ)`
- **ตั้งค่าลำดับของหน่วยงาน:** `พนักงาน (Employees) → Configuration → Departments` → แท็บลำดับเอกสาร
- **ตั้งค่าประเภทใบสั่งซื้อ:** `Purchase → Configuration (การกำหนดค่า) → Purchase Order Types (ประเภทใบสั่งซื้อ)`

> **ยืนยันจาก DB:** `Purchase Orders` id 291 (parent 279, seq 6) · `Purchase Order Types` id 897 (parent 281, seq 40)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ Purchase Orders → กด **สร้าง**
2. เลือก **ผู้ขาย** และกรอก **หน่วยงาน (Department)** · **ประเภทการซื้อ (Purchase Type)**
3. ระบบจะ **ออกเลขเอกสาร** ตามหน่วยงาน+ประเภท (Local → PB/PT/PI/PF/PF-D · Indent → IB/IT/II · Bulk → BULK)
4. กรอกรายการ + ราคา
5. ส่ง **Submit → Approve** (T-R4-APPROVAL)
6. กด **Confirm Order** → state = Purchase Order

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `partner_id` | ผู้ขาย | M2O `res.partner` |
| `department_id` | Department | M2O `hr.department` |
| `od19_purchase_type` | Purchase Type | Selection: Local · Indent/Import · Bulk |
| `date_order` | วันที่ | Datetime |
| `payment_term_id` | เงื่อนไขการชำระเงิน | M2O |
| `order_line` | รายการ | O2M |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `partner_id` | บังคับ | ผู้ขาย |
| `od19_purchase_type` | บังคับ | default = `local` |
| `department_id` | ทางเลือก | ต้องมีถ้าต้องการออกเลขตามหน่วยงาน |
| รายการ | บังคับ | อย่างน้อย 1 บรรทัด |

`od19_purchase_type` 3 ค่า: `local` (Local) · `indent` (Indent/Import) · `bulk` (Bulk)

> **ลำดับเอกสารที่ระบบเตรียมไว้:** PR → `PR`, `PRB`, `PRT`, `PRI`, `PRF`, `PRF/D` · PO Local → `PB`, `PT`, `PI`, `PF`, `PF/D` · PO Indent → `IB`, `IT`, `II` · PO Bulk → `BULK`

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| สร้าง (New) | เปิด PO ใหม่ | เลข = ตาม sequence ที่เลือก |
| Confirm Order | ยืนยัน PO | state → purchase (ต้อง approved ก่อน) |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Confirm ก่อน approved | "Every purchase order must be approved before confirmation." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบสั่งซื้อที่ยืนยันแล้ว (state = purchase) พร้อมเลขเอกสารตามหน่วยงาน/ประเภท

## 14. สถานะที่เกิดขึ้น (Status/State)
`state` (core): draft/sent → **purchase** → done · ร่วมกับ `od19_approval_state` (T-R4-APPROVAL)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R6 (รับสินค้าตามใบสั่งซื้อ) · T-R4-BILL (วางบิลผู้ขาย) · T-R4-REVISION (แก้ไข PO)

## 16. กรณีปกติ (Happy Path)
สร้าง PO → ตั้งหน่วยงาน+ประเภท → เลขออกอัตโนมัติ → Submit/Approve → Confirm

## 17. กรณีพิเศษ (Exception Path)
- **เลขไม่ขึ้นตามหน่วยงาน:** ตรวจว่าหน่วยงานตั้ง PO Sequence แล้ว + ผู้ใช้มีพนักงานผูกหน่วยงาน
- **แก้ประเภทการซื้อ:** ระบบจะออกเลขใหม่ให้ (ถ้าเลขยังเป็น New/`/`)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| เลขเอกสารเป็น "New" | หน่วยงานไม่มี sequence | ตั้ง sequence ที่หน่วยงาน |
| เลขไม่เปลี่ยนตามประเภท | เลขถูกออกไปแล้ว | สร้างเอกสารใหม่ หรือแก้ก่อนเลขถูกใช้ |

## 19. ข้อควรระวัง
- เลขเอกสารถูกออกครั้งเดียว — ตรวจประเภท/หน่วยงานให้ถูกก่อนบันทึก
- ประเภท Bulk ใช้ sequence กลาง (BULK) ไม่ขึ้นกับหน่วยงาน

## 20. Internal Control
- **การควบคุม:** ลำดับเอกสารผูกหน่วยงาน+ประเภท → ตรวจย้อนกลับได้
- **หลักฐาน:** `tracking=True` (purchase_type, department) + ir.sequence
- SoD: ผ่านการอนุมัติก่อนยืนยัน (T-R4-APPROVAL)

## 21. Related Tasks
- prev: T-R4-APPROVAL · next: T-R4-BILL · related: T-R4-REVISION, T-R4-TERMS

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `purchase_order.py` ของ document_sequence + ir_sequence_data) | รอกำหนด Content Owner |

---

<a id="t-r4-revision"></a>
# T-R4-REVISION · แก้ไขใบสั่งซื้อ (Create Revision)

> บทบาท: R4 (ผู้ขอ) + ผู้อำนวยการจัดซื้อ (ผู้สร้าง) · กระบวนการ: 4.5 แก้ไขใบสั่งซื้อ · โมดูล: `od19_purchase_revision` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (เฉพาะ Purchase Director สร้าง revision)

## 1. ชื่อกระบวนการ
แก้ไขใบสั่งซื้อโดยออก **Revision** (ไม่แก้ทับของเดิม)

## 2. วัตถุประสงค์
เมื่อต้องแก้ PO ที่ยืนยันแล้ว ระบบบังคับให้สร้าง **เอกสารฉบับแก้ไข (Revision)** เป็นเอกสารใหม่ (ชื่อ `<base>/R01`) แล้วตั้งฉบับเดิมเป็น **Superseded** — เพื่อรักษาร่องรอยเอกสารและป้องกันการแก้ทับ

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้ยื่นคำขอแก้
- **ผู้อำนวยการจัดซื้อ (Purchase Director)** — ผู้กดสร้าง revision `[SoD]`

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `od19_purchase_procurement_core.group_purchase_director` (เท่านั้น) · `base.group_system` ได้สิทธิ์ implied
- ฟิลด์ `od19_revision_status` ใช้ `tracking=True`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ใบสั่งซื้อ (PO) อยู่ในสถานะ **ยืนยันแล้ว** (`state = purchase`)
- ฉบับเดิมยังไม่ถูก supersede

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| PO ที่ต้องแก้ไข | ระบบ | ใช่ |
| เหตุผลการแก้ไข | ผู้ขอ | ใช่ (เชิงนโยบาย) |

## 7. เส้นทางเมนู (Menu Path)
เปิด PO (`Purchase → Orders → Purchase Orders`) → ปุ่ม **Create Revision** บน header

> **ยืนยันจาก DB:** `Purchase Orders` id 291

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิด PO ที่ state = purchase
2. กด **Create Revision** (visible เฉพาะ Purchase Director และ status != superseded)
3. ระบบสร้างเอกสารใหม่ชื่อ `<base>/R02`, `<base>/R03` … ตั้ง `od19_revision_of_id` ชี้ฉบับเดิม
4. ฉบับเดิมถูกตั้ง `od19_revision_status = superseded`
5. เอกสารใหม่ถูกเปิดให้แก้ต่อ (state = draft) — ยื่นอนุมัติ/ยืนยันตามขั้นตอนปกติ
6. ดู **Revision History** ผ่านปุ่ม statinfo (Revisions)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `od19_revision_of_id` | Revised From | M2O `purchase.order` |
| `od19_revision_ids` | Revision History | O2M |
| `od19_base_name` | Base Reference | Char (compute, store) |
| `od19_revision_no` | Revision No. | Integer (compute, store) |
| `od19_is_revision` | Is Revision | Boolean (compute, store) |
| `od19_revision_status` | Revision Status | Selection: Current · Superseded |
| `od19_revision_count` | Revisions | Integer (compute) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_revision_status` | บังคับ (default current) | เปลี่ยนเป็น superseded อัตโนมัติเมื่อสร้าง revision |
| ฟิลด์อื่น | compute/auto | ไม่ต้องกรอก |

## 11. ความหมายของ Button และ Action
| Button | เมธอด | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| Create Revision | `action_create_revision` | สร้างเอกสารฉบับแก้ไข | ฉบับใหม่ = draft, ฉบับเดิม = superseded |
| (statinfo) Revisions | `action_view_revisions` | เปิดรายการทุกฉบับในสาย revision | เปิด list |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ผู้ไม่มีสิทธิ์กด Create Revision | "Only members of the Purchase Director group can create purchase order revisions." | Verified |
| ฉบับที่ถูก supersede แล้ว | "This document has already been superseded. Please use the latest revision." | Verified |
| PO ยังไม่ยืนยัน | "Only confirmed purchase orders can be revised." | Verified |
| แก้ไขเอกสาร superseded | "Document {name} has been superseded and can no longer be modified. Please use the latest revision." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
เอกสาร revision ใหม่ (current) + ฉบับเดิม (superseded) พร้อมข้อความใน chatter

## 14. สถานะที่เกิดขึ้น (Status/State)
`od19_revision_status`: **current** → **superseded** · revision ใหม่เริ่มที่ `state = draft`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-APPROVAL (ยื่นอนุมัติฉบับใหม่) → T-R4-PO (ยืนยัน)

## 16. กรณีปกติ (Happy Path)
PO ยืนยันแล้ว → Director กด Create Revision → แก้ฉบับใหม่ → ยื่นอนุมัติ → ยืนยัน

## 17. กรณีพิเศษ (Exception Path)
- **ไม่ใช่ Director:** กด Create Revision ไม่ได้ (AccessError) → ให้ Director ดำเนินการ
- **เปิดฉบับเก่า:** ระบบเตือนและบล็อกการแก้ → ใช้ฉบับล่าสุด

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only members of the Purchase Director group can create purchase order revisions." | ผู้ใช้ไม่มีสิทธิ์ | ให้ Director สร้าง revision |
| "Only confirmed purchase orders can be revised." | PO ยังไม่ยืนยัน | ยืนยัน PO ก่อน |
| "Document X has been superseded..." | แก้ฉบับเก่า | เปิดฉบับล่าสุด |

## 19. ข้อควรระวัง
- Revision สร้างเป็น **เอกสารใหม่** — ใบวางบิล/การรับของต้องอ้างฉบับล่าสุด
- ห้ามแก้เอกสาร superseded (ระบบบล็อก ยกเว้นฟิลด์ mail/activity)

## 20. Internal Control
- **การควบคุม:** บังคับ revision แทนการแก้ทับ + จำกัดสิทธิ์ที่ Purchase Director
- **หลักฐาน:** `od19_revision_of_id` สาย revision + ข้อความใน chatter + `tracking` ของ revision_status
- **SoD:** ผู้สร้าง revision ไม่ใช่ผู้จัดทำ PO ต้นทาง

## 21. Related Tasks
- prev: T-R4-PO · next: T-R4-APPROVAL

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยัน error verbatim จาก `purchase_order.py` ของ revision) | รอกำหนด Content Owner |

---

<a id="t-r4-terms"></a>
# T-R4-TERMS · ตั้งเงื่อนไขการซื้อ (Purchase Terms)

> บทบาท: R4 · กระบวนการ: 4.2/4.3 เงื่อนไขการซื้อ · โมดูล: `od19_purchase_terms` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (ผู้จัดการจัดซื้อดูแลแม่แบบ)

## 1. ชื่อกระบวนการ
ตั้งเงื่อนไขการซื้อบนใบสั่งซื้อ (Attach Purchase Terms)

## 2. วัตถุประสงค์
ให้ใบสั่งซื้อมีเงื่อนไขครบ 5 ด้าน (รับประกัน / สถานที่จัดส่ง / เงื่อนไขการชำระเงิน / ขนส่ง / น้ำหนัก) ดึงจาก **แม่แบบเงื่อนไข** แล้วรวมเป็นข้อความชุดเดียวแสดงบนเอกสาร

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — เลือกเงื่อนไขบน PO
- **R2/ผู้จัดการจัดซื้อ** — ดูแลแม่แบบเงื่อนไข

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `base.group_user` (ใช้/แก้แม่แบบ) · `purchase.group_purchase_manager` (ลบแม่แบบ)
- เมนูแม่แบบอยู่ใต้ Configuration

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **แม่แบบเงื่อนไข (Purchase Term Template)** ในแต่ละ `term_type` ที่จะใช้

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| เนื้อหาเงื่อนไขแต่ละด้าน | ฝ่ายจัดซื้อ/กฎหมาย | ใช่ (ต่อแม่แบบ) |
| ประเภทเงื่อนไข (`term_type`) | ระบบกำหนด 5 ประเภท | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
- **ดูแลแม่แบบ:** `Purchase (สั่งซื้อ) → Configuration (การกำหนดค่า) → Purchase Term Templates`
- **เลือกบน PO:** เปิดใบสั่งซื้อ → แท็บ **Terms**

> **ยืนยันจาก DB:** `Purchase Term Templates` id 657 (parent 281 Configuration, seq 90)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. (ครั้งแรก) `Purchase → Configuration → Purchase Term Templates` → สร้างแม่แบบ: **Template Name** · **Term Type** · **Content**
2. เปิดใบสั่งซื้อ → แท็บ **Terms**
3. เลือกแม่แบบในช่องที่ตรงประเภท (warranty / delivery_to / payment_term / shipment / weight)
4. ตรวจ **Terms Text** (ข้อความรวม) → บันทึก

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `name` | Template Name / ชื่อแม่แบบ | Char (บังคับ) |
| `term_type` | Term Type / ประเภทเงื่อนไข | Selection 5 ค่า (ดู §10) |
| `content` | Content / เนื้อหาเงื่อนไข | Text |
| `active` | Active / ใช้งาน | Boolean (default True) |
| `od19_warranty_term_id` | Warranty / การรับประกัน | M2O (domain warranty) |
| `od19_delivery_to_term_id` | Delivery To / สถานที่จัดส่ง | M2O (domain delivery_to) |
| `od19_payment_term_id` | Payment Term / เงื่อนไขการชำระเงิน | M2O (domain payment_term) |
| `od19_shipment_term_id` | Shipment / เงื่อนไขการขนส่ง | M2O (domain shipment) |
| `od19_weight_term_id` | Weight / น้ำหนัก | M2O (domain weight) |
| `od19_terms_text` | Terms Text / ข้อความเงื่อนไขทั้งหมด | Text (compute) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `name` (แม่แบบ) | บังคับ | — |
| `term_type` (แม่แบบ) | บังคับ | index + required |
| `content` | ทางเลือก | แนะนำให้กรอก |
| 5 ฟิลด์เงื่อนไขบน PO | ทางเลือก | เลือกเท่าที่ใช้ |
| `active` (แม่แบบ) | default True | ปิดเพื่อซ่อนแม่แบบเก่า |

`term_type` 5 ค่า (รหัสในระบบ): `warranty` (การรับประกัน / Warranty) · `delivery_to` (สถานที่จัดส่ง / Delivery To) · `payment_term` (เงื่อนไขการชำระเงิน / Payment Term) · `shipment` (เงื่อนไขการขนส่ง / Shipment) · `weight` (น้ำหนัก / Weight)

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| (Save) | บันทึกแม่แบบ/PO | ตรวจ unique(name, term_type) |
| — | รวมข้อความเงื่อนไข | ฟิลด์ `od19_terms_text` (compute) |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ชื่อแม่แบบซ้ำในประเภทเดียวกัน | "A template with the same name and term type already exists." | Verified |
| เลือกแม่แบบผิดประเภท | (ช่องถูกกรอง domain ตาม term_type) | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบสั่งซื้อที่มีเงื่อนไขครบ และข้อความรวม (`od19_terms_text`) พร้อมแสดงบนเอกสาร

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี statusbar — เป็นการแนบเงื่อนไข · แม่แบบมี `active` (เปิด/ปิด)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-DISCOUNT · T-R4-BILL · Related Role: R2 ดูแลแม่แบบ

## 16. กรณีปกติ (Happy Path)
สร้างแม่แบบครบ 5 ด้าน → เปิด PO → แนบเงื่อนไข → ตรวจ Terms Text → บันทึก

## 17. กรณีพิเศษ (Exception Path)
- **หาแม่แบบไม่เจอ:** อาจถูกปิด (`active=False`) → เปิดใช้งานหรือสร้างใหม่
- **ชื่อซ้ำ:** เปลี่ยนชื่อหรือใช้แม่แบบเดิม

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "A template with the same name and term type already exists." | ชื่อ+ประเภทซ้ำ | เปลี่ยนชื่อ |
| ช่องเลือกว่าง | ยังไม่มีแม่แบบในประเภทนั้น | สร้างแม่แบบก่อน |

## 19. ข้อควรระวัง
- แม่แบบถูกใช้ซ้ำหลายใบ — แก้แม่แบบมีผลกับใบใหม่ที่ดึงไปใช้
- อย่าใช้แม่แบบผิดด้าน (ระบบกรอง domain ให้แล้ว)

## 20. Internal Control
- **การควบคุม:** เงื่อนไขมาจากแม่แบบที่กำหนด → ลดความคลาดเคลื่อน
- **หลักฐาน:** unique constraint + ประวัติแม่แบบ
- SoD: ไม่มีในระดับ Task

## 21. Related Tasks
- related: T-R4-DISCOUNT · shared: R2 ดูแล Purchase Term Templates

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `purchase_term_template.py`) | รอกำหนด Content Owner |

---

<a id="t-r4-discount"></a>
# T-R4-DISCOUNT · ส่วนลดทางการค้า (Trade Discount)

> บทบาท: R4 · กระบวนการ: 4.3 จัดทำใบสั่งซื้อ · โมดูล: `od19_purchase_wizards` · สถานะ: **Verified**
> ป้ายกำกับ: — (ใช้ได้เฉพาะ PO ฉบับร่าง)

## 1. ชื่อกระบวนการ
ใช้ส่วนลดทางการค้ากับใบสั่งซื้อ (Apply Trade Discount)

## 2. วัตถุประสงค์
ให้ผู้จัดซื้อปรับส่วนลดทุกรายการในใบสั่งซื้อพร้อมกัน (แบบ % หรือจำนวนเงินคงที่) โดยไม่ต้องแก้ทีละบรรทัด

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้ใช้ wizard
- **R2/ผู้จัดการ** — ผู้ตรวจสอบผลลัพธ์

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `purchase.group_purchase_user` (+ `account.group_account_invoice` สำหรับปุ่ม Create Bill)
- ใช้ได้เฉพาะ PO ที่ state = **draft**

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ใบสั่งซื้ออยู่ในสถานะ **draft** และมีรายการสินค้าอย่างน้อย 1 บรรทัด

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ประเภทส่วนลด | ผู้ใช้เลือก | ใช่ |
| มูลค่าส่วนลด | ผู้ใช้กรอก | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
เปิดใบสั่งซื้อ (draft) → ปุ่ม **Trade Discount** บน header

> **ยืนยันจาก DB:** `Purchase Orders` id 291

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิด PO ที่ draft → กด **Trade Discount**
2. เลือก **ประเภทส่วนลด / Discount Type** (เปอร์เซ็นต์ / จำนวนเงิน)
3. กรอก **มูลค่าส่วนลด / Discount Value**
4. ยืนยัน → ระบบคำนวณส่วนลดให้ทุกรายการ:
   - **เปอร์เซ็นต์:** ลดทุกรายการตามสัดส่วน (รวมส่วนลดเดิม)
   - **จำนวนเงินคงที่:** กระจายตามสัดส่วน subtotal ของแต่ละบรรทัด

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `purchase_order_id` | Purchase Order / ใบสั่งซื้อ | M2O (readonly) |
| `discount_type` | Discount Type / ประเภทส่วนลด | Selection: เปอร์เซ็นต์ / จำนวนเงิน |
| `discount_value` | Discount Value / มูลค่าส่วนลด | Float (บังคับ) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `discount_type` | บังคับ | default = `percent` |
| `discount_value` | บังคับ | default 0.0 |

`discount_type` 2 ค่า: `percent` (Percent / เปอร์เซ็นต์) · `fixed` (Fixed Amount / จำนวนเงิน)

## 11. ความหมายของ Button และ Action
| Button | เมธอด | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| ยืนยัน (Apply) | `action_apply_discount` | คำนวณส่วนลดให้ทุกรายการ | อัปเดต `discount` ของ order line + ปิด wizard |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| PO ไม่ใช่ draft | "Trade discount can only be applied on draft purchase orders." | Verified |
| ไม่มีรายการสินค้า | "There are no product lines to apply the discount to." | Verified |
| % นอกช่วง 0–100 | "Percent discount must be between 0 and 100." | Verified |
| ส่วนลดคงที่ ≤ 0 | "Fixed discount value must be greater than zero." | Verified |
| subtotal รวม = 0 (แบบคงที่) | "Cannot distribute a fixed discount when the total subtotal is zero." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบสั่งซื้อที่มีส่วนลดทุกรายการปรับแล้ว

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี statusbar — เป็นการแก้ไขข้อมูลบน PO ฉบับร่าง

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R4-APPROVAL (ยื่นอนุมัติ) → T-R4-PO

## 16. กรณีปกติ (Happy Path)
เปิด PO draft → Trade Discount → เลือก % → กรอกค่า → Apply → ราคาปรับทุกรายการ

## 17. กรณีพิเศษ (Exception Path)
- **PO ยืนยันแล้ว:** ปุ่มไม่แสดง / ระบบบล็อก — ต้องทำ revision (T-R4-REVISION)
- **ส่วนลดคงที่เกินยอด:** กระจายตามสัดส่วน subtotal

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Trade discount can only be applied on draft purchase orders." | PO ยืนยันแล้ว | ใช้ revision หรือแก้ก่อนยืนยัน |
| "Percent discount must be between 0 and 100." | ค่า % ไม่ถูกต้อง | กรอก 0–100 |
| "Fixed discount value must be greater than zero." | ค่าคงที่ ≤ 0 | กรอกค่ามากกว่า 0 |
| "Cannot distribute a fixed discount when the total subtotal is zero." | subtotal รวม = 0 | ตรวจราคา/จำนวนรายการ |

## 19. ข้อควรระวัง
- ส่วนลดคงที่ถูก **กระจายตามสัดส่วน** — ผลต่อรายบรรทัดอาจไม่เป็นจำนวนกลม
- ใช้ได้เฉพาะฉบับร่าง — ถ้ายืนยันแล้วต้องใช้ revision

## 20. Internal Control
- **การควบคุม:** จำกัดการให้ส่วนลดไว้ที่สถานะร่าง + ช่วงค่า % ที่ถูกต้อง
- **หลักฐาน:** ประวัติการแก้ `discount` บน order line
- SoD: การอนุมัติยังผ่าน T-R4-APPROVAL

## 21. Related Tasks
- prev: T-R4-TERMS · next: T-R4-APPROVAL · related: T-R4-PO

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยัน error verbatim จาก `purchase_trade_discount.py`) | รอกำหนด Content Owner |

---

<a id="t-r4-bill"></a>
# T-R4-BILL · สร้างใบวางบิลผู้ขาย (Create Bill)

> บทบาท: R4 (ผู้เปิด) + R7 (ผู้รับ/ตรวจ) · กระบวนการ: 4.4 ส่งต่อใบวางบิลผู้ขาย ⤵ R7 · โมดูล: `od19_purchase_wizards` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R4 เปิดบิล, R7 ตรวจ/ลงบัญชี)

## 1. ชื่อกระบวนการ
สร้างใบวางบิลผู้ขายจากใบสั่งซื้อ (Create Vendor Bill from PO)

## 2. วัตถุประสงค์
ให้ผู้จัดซื้อออก **ใบแจ้งหนี้ผู้ขาย (Vendor Bill)** จากใบสั่งซื้อที่ยืนยัน/รับของแล้ว เพื่อส่งต่อฝ่ายบัญชี (R7) ตรวจและลงบัญชี

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — ผู้เปิดบิล
- **R7 ฝ่ายบัญชี** — ผู้ตรวจ/ลงบัญชีบิล `[SHARED]`

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `account.group_account_invoice` (ปุ่ม Create Bill)
- PO ต้อง state = **purchase** หรือ **done**

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ใบสั่งซื้อที่ยืนยันแล้ว และมีรายการที่ยัง **ค้างวางบิล** (`qty_to_invoice > 0`)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| วันที่ใบแจ้งหนี้ | ผู้ขาย/ผู้ใช้ | ใช่ (default วันนี้) |
| เลขที่ใบแจ้งหนี้ผู้ขาย | ผู้ขาย | ไม่ (แนะนำ) |

## 7. เส้นทางเมนู (Menu Path)
เปิด PO (`Purchase → Orders → Purchase Orders`) → ปุ่ม **Create Bill** บน header

> **ยืนยันจาก DB:** `Purchase Orders` id 291

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิด PO ที่ยืนยันแล้ว → กด **Create Bill**
2. กรอก **วันที่ใบแจ้งหนี้ / Bill Date** (บังคับ) · **เลขที่ใบแจ้งหนี้ / Bill Reference** (ถ้ามี)
3. ยืนยัน → ระบบสร้าง `account.move` ประเภท in_invoice แล้วเปิดฟอร์มให้ตรวจ
4. ส่งต่อ R7 ตรวจ/ลงบัญชี (T-R7)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | ค่า/รูปแบบ |
|---|---|---|
| `purchase_order_id` | Purchase Order / ใบสั่งซื้อ | M2O (readonly) |
| `bill_date` | Bill Date / วันที่ใบแจ้งหนี้ | Date (บังคับ, default วันนี้) |
| `bill_reference` | Bill Reference / เลขที่ใบแจ้งหนี้ | Char |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `bill_date` | บังคับ | default = วันนี้ |
| `bill_reference` | ทางเลือก | แนะนำกรอกเพื่อกระทบยอด |

## 11. ความหมายของ Button และ Action
| Button | เมธอด | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| Create Bill | `action_create_bill` | สร้างใบแจ้งหนี้ผู้ขาย | เปิด `account.move` (in_invoice) ใหม่ |
| ยืนยันใน wizard | `action_create_bill` | ยืนยัน | เปิดฟอร์ม Vendor Bill |

> ระบบ **ข้ามรายการที่วางบิลครบแล้ว** (`qty_to_invoice <= 0`) — ใบสั่งซื้อที่วางบิลบางส่วนจะไม่ถูกวางบิลซ้ำ และคัดลอก line section มาด้วย

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ไม่ได้เลือก PO | "No purchase order selected." | Verified |
| PO ไม่ใช่ purchase/done | "Vendor bill can only be created from confirmed purchase orders." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบแจ้งหนี้ผู้ขาย (`account.move`, in_invoice) ที่อ้างอิงใบสั่งซื้อ

## 14. สถานะที่เกิดขึ้น (Status/State)
`account.move.state`: draft → posted (ตามขั้นตอนบัญชี R7) · ไม่มี statusbar ใน wizard

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ R7:** ตรวจ/ลงบัญชีใบแจ้งหนี้ผู้ขาย (T-R7 vendor bill) → จ่ายเงิน (T-R7 payment)

## 16. กรณีปกติ (Happy Path)
PO ยืนยัน → Create Bill → กรอกวันที่/เลขที่ → ระบบสร้างบิล → ส่ง R7

## 17. กรณีพิเศษ (Exception Path)
- **วางบิลบางส่วน:** ระบบข้ามรายการที่ครบแล้ว — สร้างบิลเพิ่มได้จนครบ
- **PO ยังไม่ยืนยัน:** ปุ่มไม่แสดง / ระบบบล็อก

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Vendor bill can only be created from confirmed purchase orders." | PO ยังไม่ยืนยัน | ยืนยัน PO ก่อน |
| บิลไม่มีรายการ | รายการถูกวางบิลครบแล้ว | ตรวจ `qty_to_invoice` |
| ไม่เห็นปุ่ม Create Bill | ไม่มีสิทธิ์ `account.group_account_invoice` | ขอสิทธิ์ฝ่ายบัญชี |

## 19. ข้อควรระวัง
- ต้องตรวจว่าได้รับสินค้า/บริการจริง (เทียบ T-R6) ก่อนวางบิล (three-way match) — อย่าวางบิลก่อนรับของ
- การวางบิลซ้ำถูกกันด้วย `qty_to_invoice` — อย่าสร้างบิลด้วยวิธีอื่นนอกระบบ

## 20. Internal Control
- **การควบคุม:** สร้างบิลได้เฉพาะ PO ที่ยืนยันแล้ว + ข้ามรายการที่วางบิลครบ (กันซ้ำ)
- **หลักฐาน:** ใบแจ้งหนี้ผูกกับ PO + `bill_reference`
- **SoD:** R4 เป็นผู้อ้างอิงบิล, R7 เป็นผู้ตรวจ/ลงบัญชี

## 21. Related Tasks
- prev: T-R4-PO · next: T-R7 (บัญชีเจ้าหนี้) · related: T-R6 (รับของ)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยัน error verbatim จาก `purchase_create_vendor_bill.py`) | รอกำหนด Content Owner |

---

<a id="t-r4-report"></a>
# T-R4-REPORT · รายงานจัดซื้อ (Jasper OD15)

> บาทบาท: R4 + R12 · กระบวนการ: 4.4 ติดตามการส่งมอบ / รายงาน · โมดูล: `od19_purchase_jasper` · สถานะ: **Verified**
> ป้ายกำกับ: — (รายงาน Jasper)

## 1. ชื่อกระบวนการ
พิมพ์และดูรายงานจัดซื้อ (Jasper Print Forms OD15)

## 2. วัตถุประสงค์
พิมพ์เอกสารจัดซื้อเป็นฟอร์มมาตรฐาน (ใบขอซื้อ/ใบขอราคา/ใบสั่งซื้อ) และดูรายงานวิเคราะห์ตามช่วงเวลา พร้อมตัวเลือกภาษา/ปี พ.ศ.–ค.ศ.

## 3. ผู้ใช้งานเป้าหมาย
- **R4 ฝ่ายจัดซื้อ** — พิมพ์ฟอร์มเอกสาร + ดูรายงาน
- **R12 ผู้บริหาร** — ดูรายงานสรุป

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `purchase.group_purchase_user` (ฟอร์ม) · `purchase.group_purchase_manager` (รายงาน)
- พารามิเตอร์รายงาน: `p_language` (TH/EN) · `date_type` (AD/BE) · `date_format` · `p_EName` (ชื่อผู้ลงนาม) · `p_ESignature` (รูปลายเซ็น)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีเอกสารจัดซื้อ (PR/RFQ/PO) ให้พิมพ์

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| เอกสาร (PR/RFQ/PO) | ระบบ | ใช่ |
| ช่วงวันที่ (รายงานตามงวด) | ผู้ใช้ | ใช่ |
| ภาษา/ปี (พ.ศ.–ค.ศ.)/ลายเซ็น | ผู้ใช้เลือก | ตามต้องการ |

## 7. เส้นทางเมนู (Menu Path)
- **พิมพ์ฟอร์มเอกสาร:** เปิดเอกสาร → **Print** → เลือกฟอร์ม OD15
- **รายงานตามงวด:** `Purchase (สั่งซื้อ) → Reporting (การรายงาน) → Purchases Report (J-Report OD15)`
  - (J-Report OD15) Purchase Order By Period
  - (J-Report OD15) Purchase Order Outstanding By Period
  - (J-Report OD15) Received Order By Period

> **ยืนยันจาก DB:** `Purchases Report (J-Report OD15)` id 797 (parent 293 Reporting, seq 10) · `Purchase Order By Period` id 798 · `Purchase Order Outstanding By Period` id 799

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. (ฟอร์ม) เปิดเอกสาร → Print → เลือกฟอร์ม: ใบขอซื้อ (F-P-001) · ใบขอราคา (F-P-002) · ใบสั่งซื้อ (F-P-003)
2. เลือกภาษา (TH/EN) · ปี (พ.ศ./ค.ศ.) · แสดงชื่อ/ลายเซ็นผู้ลงนาม
3. (รายงาน) เปิด `Reporting → Purchases Report (J-Report OD15)` → เลือกรายงานตามงวด
4. กรอกช่วงวันที่ → พิมพ์/ส่งออก

## 9. Field ที่ต้องกรอก
| Param | ความหมาย | ค่า/รูปแบบ |
|---|---|---|
| `p_language` | ภาษา | TH / EN |
| `date_type` | ปี | AD (ค.ศ.) / BE (พ.ศ.) |
| `date_format` | รูปแบบวันที่ | ตามที่กำหนด |
| `p_EName` | แสดงชื่อผู้ลงนาม | Boolean |
| `p_ESignature` | แสดงรูปลายเซ็น | Boolean |

## 10. Field บังคับและ Field ทางเลือก
| Param | บังคับ? | หมายเหตุ |
|---|---|---|
| ช่วงวันที่ (รายงาน) | บังคับ | รายงานตามงวด |
| ภาษา/ปี/ลายเซ็น | ทางเลือก | ตามความต้องการของเอกสาร |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Print | พิมพ์ฟอร์ม OD15 | เปิด PDF/รายงาน |
| พิมพ์รายงาน | สร้างรายงานตามงวด | เปิด PDF/Excel |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง | สถานะ |
|---|---|---|
| ช่วงวันที่ว่าง | (บังคับกรอกช่วงวันที่) | Verified (core wizard) |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
เอกสาร/รายงานจัดซื้อในรูปแบบ OD15 (PDF/Excel)

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี statusbar — เป็นการพิมพ์/ดูรายงาน

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** เอกสารส่งผู้ขาย · รายงานส่ง R12 ผู้บริหาร

## 16. กรณีปกติ (Happy Path)
เปิดเอกสาร → Print → เลือกฟอร์ม/ภาษา/ปี → ได้ PDF

## 17. กรณีพิเศษ (Exception Path)
- **ฟอร์มไม่ขึ้น:** ตรวจโมดูล `od19_reporting_jasper` ติดตั้งครบ
- **ปี พ.ศ. ผิด:** เลือก `date_type = BE`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| พิมพ์ไม่ได้ | ไม่มีสิทธิ์/โมดูล Jasper ไม่ครบ | ขอสิทธิ์ผู้จัดการ / ตรวจโมดูล |
| ปีไม่ตรง | เลือก AD แทน BE | เลือก BE |

## 19. ข้อควรระวัง
- เลือกภาษาตามผู้รับเอกสาร (TH/EN)
- ตรวจลายเซ็น/ชื่อผู้ลงนามก่อนส่งผู้ขาย

## 20. Internal Control
- **การควบคุม:** ฟอร์มเอกสารมาตรฐานเดียว (OD15) ลดความคลาดเคลื่อน
- **หลักฐาน:** เอกสารที่พิมพ์ + พารามิเตอร์ที่เลือก
- SoD: ไม่มีในระดับ Task

## 21. Related Tasks
- related: T-R4-PO, T-R4-PR · shared: R12 รายงานผู้บริหาร

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก wizard + menu XML ของ `od19_purchase_jasper`) | รอกำหนด Content Owner |

---

## ส่วนที่ยังไม่เขียน (รอการยืนยันรอบถัดไป)

| Task (TOC) | เหตุผลที่ยังไม่เขียน |
|---|---|
| 4.1 ดูคำขอซื้อที่ได้รับ (มุมมองผู้ขอ) | core `purchase_request` — ต้องยืนยันมุมมอง/ป้ายจากหน้าจอ |
| 4.2 เปรียบเทียบผู้ขายหลายราย | core `purchase` — ต้องยืนยันเครื่องมือเทียบราคา/ป้ายที่แสดงจริง |
| 4.4 ติดตามการรับของ ⤵ R6 | `purchase` / `stock` — เขียนที่ R6 (เจ้าของเรื่อง) แล้ว link |

## Revision Information (ไฟล์)

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก — R4 9 Task ที่ยืนยันครบ (ผลลัพธ์ Verify-before-write) |
