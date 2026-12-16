# เนื้อหาคู่มือฉบับปรับปรุง — R3 · ฝ่ายขาย (Sales)

> **Deliverable 10 (ส่วนหนึ่ง) ของ 16** · เป็นไปตามเทมเพลต [09_manual_content_template.md](09_manual_content_template.md) (T1 · 22 หัวข้อ)
> **สถานะ:** DRAFT r0 — เขียนจากหลักฐานที่ยืนยันจริง ([verification_log.md](verification_log.md) §R3)
> **วันที่:** 2026-12-03 · **ผู้จัดทำ:** AI Agent (Trae) · **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **ขอบเขตไฟล์นี้:** เฉพาะ Task ของ R3 ที่ **ยืนยันครบ** แล้ว 9 งาน — Task `[NV]` ที่เหลือ (สร้าง/แก้ไขลูกค้า, สร้างใบเสนอราคา core, ส่งต่องาน service/billing) จะเขียนเมื่อยืนยันรอบถัดไป
> **ครอบครัวธุรกิจ:** B (ลูกค้าสนใจ → ใบเสนอราคา → ยืนยันคำสั่งขาย) ตาม [07_proposed_toc.md §5](07_proposed_toc.md)

---

## สารบัญไฟล์นี้

| Task ID | ชื่องาน | สถานะ | โมดูล |
|---|---|---|---|
| [T-R3-CUSTOMER](#t-r3-customer) | ตรวจวงเงินเครดิต / บัญชีดำลูกค้า `[SoD]` | Verified | `od19_sales_customer_risk_gate` |
| [T-R3-TERMS](#t-r3-terms) | ตั้งเงื่อนไขการขาย (Sale Terms) | Verified | `od19_sale_terms` |
| [T-R3-APPROVAL](#t-r3-approval) | ขออนุมัติเงื่อนไขพิเศษ / ส่วนลด (Tier Validation) `[SHARED]` | Verified | `od19_sales_oca_bridge_workflow` |
| [T-R3-STAMP](#t-r3-stamp) | ยืนยันคำสั่งขาย (Confirm Stamp) | Verified | `od19_sales_confirm_stamp` |
| [T-R3-CONTRACT](#t-r3-contract) | จัดทำสัญญาขาย (Sales Contract) | Verified | `od19_sales_contract_core` |
| [T-R3-BILLEVID](#t-r3-billevid) | แนบหลักฐานการเรียกเก็บเงิน (Billing Evidence) | Verified | `od19_sales_billing_evidence` |
| [T-R3-RETENTION](#t-r3-retention) | เงินประกันผลงาน (Retention) | Verified | `od19_sales_retention` |
| [T-R3-PROJECT](#t-r3-project) | เปิดโครงการ / บริบทโครงการ (Project Context) | Verified | `od19_sales_project_context` |
| [T-R3-REPORT](#t-r3-report) | รายงานฝ่ายขาย (Project Revenue · Repeat Business · Stamp Date) | Verified | `od19_sales_reporting`, `od19_sales_stamp_report` |

> **หมายเหตุเส้นทางเมนู:** เมนู R3 บางรายการถูก **ย้ายตำแหน่ง (reparent)** โดย `od19_ui_defaults` — source XML เขียน parent เป็น `sale.sale_menu_root` แต่ UI จริงย้ายเข้าไปใต้เมนูใหม่ **"Contracts / สัญญา"** (DB id 955) ตามที่ยืนยันจาก DB จึงระบุเส้นทางเมนู **ตาม UI จริง** (ดู [verification_log.md §R3](verification_log.md))
> **หมายเหตุความสอดคล้องภาษา:** ระบบมีทั้งป้ายที่แปลผ่าน `th.po` (msgid อังกฤษ) และป้ายที่ **ฝังคำไทยไว้ใน source โดยตรง** (`string="..."` / menu `name="..."`) — ระบุไว้เพื่อให้ตรงกับที่ผู้ใช้เห็นจริง (ตาม [08 Dictionary §6](08_terminology_dictionary.md))

---

<a id="t-r3-customer"></a>
# T-R3-CUSTOMER · ตรวจวงเงินเครดิต / บัญชีดำลูกค้า

> บทบาท: R3 (ฝ่ายขาย) + R2 (ผู้จัดการ/ผู้ตรวจสอบเครดิต) · กระบวนการ: 3.1 จัดการลูกค้า & ผู้ติดต่อ · โมดูล: `od19_sales_customer_risk_gate` · สถานะ: **Verified**
> ป้ายกำกับ: `[SoD]` (ผู้ขอ ≠ ผู้อนุมัติ) · `[SHARED]` (R2 อนุมัติวงเงินเครดิต)

## 1. ชื่อกระบวนการ
ตรวจวงเงินเครดิต / บัญชีดำลูกค้า (Customer Credit & Risk Gate)

## 2. วัตถุประสงค์
ควบคุมความเสี่ยงด้านเครดิตก่อนขาย: ตรวจว่าลูกค้าไม่ถูกขึ้นบัญชีดำ มีวงเงินเครดิตที่อนุมัติแล้ว และไม่ติด "Hold" จากหนี้ค้างชำระ — ระบบจะบล็อกการสร้าง/ยืนยันใบเสนอราคาของลูกค้าที่ไม่ผ่านเงื่อนไข พร้อมบันทึกเหตุการณ์ที่ถูกบล็อกไว้เป็นหลักฐาน

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้ยื่นคำขอวงเงินเครดิต + ผู้ถูกบล็อกเมื่อขายไม่ได้ (Requester)
- **R2/ผู้ตรวจสอบเครดิต (Credit Reviewer)** — ผู้อนุมัติ/ปฏิเสธวงเงิน + จัดการบัญชีดำ `[SoD]`
- **ผู้จัดการคู่ค้า (Partner Manager)** — ดูสถานะบัญชีดำ (แต่ไม่ใช่ผู้อนุมัติเสมอ)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec` (ฝ่ายขาย) · `credit_reviewer` (ผู้ตรวจสอบเครดิต)
- กลุ่ม Odoo: `od19_sales_customer_risk_gate.group_od19_credit_reviewer` ("Credit Reviewer" — implied `base.group_user` + `base.group_partner_manager`; implied_by `account.group_account_manager`)
- เงื่อนไขสิทธิ์ (บังคับที่ระดับ Model — ดู error จริงใน §12):
  - ฟิลด์กลุ่ม **คู่ค้า/ผู้จัดการ** (`od19_blacklist_status`, `od19_credit_limit_amount`, `od19_credit_aging_hold_enabled`) → groups = reviewer + partner_manager
  - ฟิลด์กลุ่ม **ผู้ตรวจสอบเท่านั้น** (`od19_blacklist_reason`, `od19_credit_review_date`, `od19_credit_expiry_date`, `od19_credit_review_note` ฯลฯ) → groups = reviewer
  - **Protected fields** ที่แก้ได้เฉพาะ reviewer: `od19_blacklist_status`, `od19_blacklist_reason`, `od19_credit_request_state`, `od19_credit_review_date`, `od19_credit_limit_amount`, `od19_credit_expiry_date`, `od19_credit_aging_hold_enabled`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีลูกค้า (`res.partner`) ที่ผูกเป็น **Commercial Customer** แล้ว
- ประเภทเงื่อนไขการชำระเงิน (`account.payment.term`) ถูกตั้ง `od19_is_credit_term` ถูกต้อง (ใช้ตัดสินว่าใบเสนอราคาเป็น **credit sale** หรือไม่)
- ก่อนขายจริง: ต้องมีกลุ่ม `group_od19_credit_reviewer` สำหรับผู้อนุมัติ

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า (Commercial Customer) | Contacts / Sales → Customers | ใช่ |
| ยอดขอวงเงินเครดิต + สกุลเงิน | ฝ่ายขาย | ใช่ (ตอนยื่นขอ) |
| วันหมดอายุวงเงิน (Expiry) | ผู้ตรวจสอบ | ใช่ (ตอนอนุมัติ) |
| เหตุผลบัญชีดำ | ผู้ตรวจสอบ | ใช่ (ตอนตั้งบัญชีดำ) |

## 7. เส้นทางเมนู (Menu Path)
- **ฝั่งลูกค้า (ยื่นขอ/อนุมัติ/บัญชีดำ):** `Sales (การขาย) → Orders → Customers` → เปิดลูกค้า → แท็บ **Credit & Risk** (`od19_credit_risk`) → ใช้ปุ่มใน button box
- **ติดตามผลการบล็อก:** `Sales (การขาย) → Reporting (การรายงาน) → Credit Gate (การควบคุมวงเงินสินเชื่อ) → Blocked Documents (เอกสารที่ถูกระงับ)` / `Credit Pending (รออนุมัติวงเงินสินเชื่อ)`

> **ยืนยันจาก DB:** `Credit Gate` = id 298 (parent 206 Reporting, seq 60) · `Blocked Documents` = 299 · `Credit Pending` = 300 (โมเดล `od19.credit.gate.event` และ `res.partner` domain `od19_credit_request_state='pending'`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดลูกค้า: `Sales → Orders → Customers` → เลือกลูกค้า
2. ไปแท็บ **Credit & Risk** → ตรวจค่า **Credit Request State** (ยังไม่ขอ = `Not Requested`)
3. ถ้าต้องใช้เครดิต กดปุ่ม **Request Credit** (ฝั่งลูกค้า) → สถานะเป็น `Pending Review` + ระบบ **สร้างกิจกรรม "Review credit request"** ให้เจ้าของการตรวจ (`od19_credit_review_owner_id`)
4. **ผู้ตรวจสอบเครดิต** เปิดลูกค้ารายเดิม → กรอก **Credit Limit / Expiry / Review Note** → กด **Approve Credit** หรือ **Reject Credit** (ต้องกรอก review note ก่อนตัดสิน)
5. ถ้าต้องขึ้นบัญชีดำ: กด **Blacklist** (ต้องกรอกเหตุผล) / ยกเลิก: **Clear Blacklist**
6. กด **Re-check Aging** เพื่อประเมิน Hold จากหนี้ค้างใหม่ (ผู้ตรวจสอบ/ผู้จัดการคู่ค้า)
7. ฝ่ายขายสร้างใบเสนอราคา — ถ้าลูกค้าติดเงื่อนไข ระบบจะบล็อกและขึ้นแถบเตือนสีแดง (ดู §12)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_credit_request_state` | สถานะคำขอวงเงินเครดิต | — | Not Requested / Pending Review / Approved / Rejected |
| `od19_credit_limit_amount` | วงเงินเครดิต | — | Monetary (groups reviewer+partner_manager) |
| `od19_credit_currency_id` | สกุลเงินวงเงิน | — | Currency |
| `od19_credit_expiry_date` | วันหมดอายุวงเงิน | — | Date (groups reviewer) |
| `od19_credit_review_note` | บันทึกการตรวจ | — | Text (บังคับตอน Approve/Reject) |
| `od19_blacklist_status` | สถานะบัญชีดำ | — | Normal / Blacklisted |
| `od19_blacklist_reason` | เหตุผลบัญชีดำ | — | Text (บังคับตอน Blacklist) |
| `od19_credit_aging_hold_enabled` | เปิดใช้ Hold จาก Aging | — | Boolean (default True) |

> ฟิลด์ที่ **คำนวณอัตโนมัติ (compute)** ผู้ใช้ไม่กรอก: `od19_credit_used_amount`, `od19_credit_available`, `od19_credit_sale_allowed`, `od19_credit_overdue_amount`, `od19_credit_oldest_overdue_days`, `od19_credit_rolling_limit`, `od19_credit_on_hold`, `od19_credit_hold_reason`

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_credit_limit_amount` / `od19_credit_expiry_date` | บังคับโดยพฤติกรรม | ต้องมีก่อนอนุมัติ |
| `od19_credit_review_note` | บังคับ | ระบบบังคับตอนกด Approve/Reject |
| `od19_blacklist_reason` | บังคับ | ระบบบังคับตอนกด Blacklist |
| `od19_credit_review_owner_id` / `od19_credit_review_date` | — | ระบบบันทึกให้ (readonly) |
| `od19_credit_requested_by` / `od19_credit_request_date` | — | ระบบบันทึกให้ (readonly) |

## 11. ความหมายของ Button และ Action
| Button (`name`) | ป้ายที่เห็น | การทำงาน | ผลที่เกิด |
|---|---|---|---|
| `action_od19_request_credit` | Request Credit | ฝ่ายขายยื่นขอวงเงิน | `→ Pending Review` + สร้าง activity |
| `action_od19_approve_credit` | Approve Credit | ผู้ตรวจสอบอนุมัติ (ต้องมี review note) | `→ Approved` |
| `action_od19_reject_credit` | Reject Credit | ผู้ตรวจสอบปฏิเสธ (ต้องมี review note) | `→ Rejected` |
| `action_od19_set_blacklist` | Blacklist | ขึ้นบัญชีดำ (ต้องมีเหตุผล) | `od19_blacklist_status = Blacklisted` |
| `action_od19_clear_blacklist` | Clear Blacklist | ยกเลิกบัญชีดำ | `→ Normal` |
| `action_od19_recheck_credit_aging` | Re-check Aging | ประเมิน Hold ใหม่จากหนี้ค้าง | อัปเดต `od19_credit_on_hold` + post note |

> ปุ่มฝั่งลูกค้าทั้งหมดเป็น msgid อังกฤษ (แปลผ่าน `th.po`) · `action_od19_request_credit` แสดงกับ `base.group_user`, ปุ่ม Approve/Reject/Blacklist จำกัดกลุ่ม reviewer

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| non-reviewer แก้ protected field | "Only credit reviewers can modify customer risk fields." | Verified |
| non-reviewer กด Approve/Reject | "Only credit reviewers can approve or reject credit requests." | Verified |
| Approve/Reject ขณะไม่ใช่ Pending | "Credit request must be in 'Pending Review' state." | Verified |
| Approve/Reject โดยไม่มี note | "Please fill in the review note before deciding." | Verified |
| non-reviewer จัดการบัญชีดำ | "Only credit reviewers can manage the blacklist." | Verified |
| Blacklist โดยไม่มีเหตุผล | "A blacklist reason is required before blacklisting." | Verified |
| สร้าง/แก้ใบเสนอราคา — ลูกค้าบัญชีดำ | "Blacklist: customer %s is blacklisted and cannot be sold to." | Verified |
| ขายลูกค้าที่ยังไม่อนุมัติเครดิต (credit sale) | "credit: customer %s is not approved for credit sales. Request credit approval or use a cash payment term." | Verified |
| ลูกค้าติด Hold จาก Aging | "credit_hold: customer %s is on credit hold (%s)." | Verified |
| วงเงินไม่พอ | "credit: customer %s has insufficient available credit (available %.2f, order %.2f)." | Verified |
| เหตุผล Hold (ข้อความประกอบ) | "Overdue %(days)s days exceeds the %(limit)s-day tolerance." / "Overdue amount %(amount).2f exceeds the %(limit).2f tolerance." | Verified |

> เกณฑ์ Hold ใช้ค่าบริษัท `od19_credit_hold_enabled` / `od19_credit_hold_max_overdue_days` / `od19_credit_hold_max_overdue_amount` · การบล็อกทำงานที่ stage `quotation_create` / `quotation_write` / `order_confirm` (และการ revalidate เอกสารที่เปิดอยู่)

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ลูกค้าที่มีสถานะเครดิตชัดเจน (Approved / Rejected / Hold) และเหตุการณ์ที่ถูกบล็อกถูกบันทึกเป็น `od19.credit.gate.event` (มี reason code + stage + user + เอกสารอ้างอิง)

## 14. สถานะที่เกิดขึ้น (Status/State)
- คำขอวงเงิน: `Not Requested → Pending Review → Approved / Rejected`
- บัญชีดำ: `Normal ↔ Blacklisted`
- ผลขาย: อนุญาต / ถูกบล็อก (ไม่เปลี่ยน state ใบเสนอราคา แต่ขึ้นแถบเตือน)
- Credit Hold: `od19_credit_on_hold` (Boolean จาก Aging)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R3 สร้างใบเสนอราคาได้เมื่อผ่าน Gate · Related Role: R2/ผู้ตรวจสอบเครดิตเป็นผู้อนุมัติ `[SoD]`

## 16. กรณีปกติ (Happy Path)
ฝ่ายขายยื่นขอ → ผู้ตรวจสอบอนุมัติ (มีวงเงิน + วันหมดอายุ) → ลูกค้าไม่ติด Hold/บัญชีดำ → ฝ่ายขายสร้าง/ยืนยันใบเสนอราคาได้ตามปกติ

## 17. กรณีพิเศษ (Exception Path)
- **ลูกค้าเป็นเงินสด (ไม่ใช่ credit term):** ข้ามการบล็อกเครดิตได้ — เปลี่ยนเงื่อนไขการชำระเงินเป็นแบบ cash
- **วงเงินไม่พอ:** ขึ้นข้อความ insufficient available credit → ขอเพิ่มวงเงินหรือลดยอดใบเสนอราคา
- **ลูกค้าติดบัญชีดำ/Hold:** ต้องให้ผู้ตรวจสอบ Clear Blacklist / Re-check Aging ก่อน
- **ไม่มีสิทธิ์อนุมัติ:** ปุ่ม Approve/Reject/Blacklist ไม่แสดงหรือกดแล้วขึ้น AccessError → เป็นหน้าที่ผู้ตรวจสอบ `[SoD]`
- **อนุมัติโดยไม่กรอก note:** ระบบไม่ให้ผ่าน — ต้องกรอก review note ก่อน

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only credit reviewers can ..." | ผู้ใช้ไม่ใช่กลุ่ม reviewer | ให้ผู้ตรวจสอบทำ หรือขอสิทธิ์ |
| "A blacklist reason is required..." | กด Blacklist โดยไม่กรอกเหตุผล | กรอกเหตุผลก่อน |
| "Please fill in the review note..." | กด Approve/Reject โดยไม่มี note | กรอก review note |
| สร้างใบเสนอราคาไม่ได้ | ลูกค้าติดเงื่อนไข Gate | ดู `od19_gate_blocked_reason` แล้วแก้ตามเงื่อนไข |

## 19. ข้อควรระวัง
- **ห้ามผู้ขออนุมัติเอง** — เป็นจุด `[SoD]` ที่ระบบบังคับด้วย AccessError
- เปลี่ยน `payment_term` เป็น credit term จะทำให้ใบเสนอราคากลายเป็น credit sale ทันที (`od19_is_credit_sale`) และเข้าสู่การตรวจ Gate
- ตรวจ `od19_gate_blocked_reason` บนหัวใบเสนอราคาเพื่อรู้สาเหตุที่แน่ชัด

## 20. Internal Control
- **SoD:** ผู้ยื่นขอวงเงิน (ฝ่ายขาย) ≠ ผู้อนุมัติ (Credit Reviewer) — บังคับที่ระดับ Model
- **การอนุมัติ:** อนุมัติวงเงิน + วันหมดอายุ ต้องมี review note
- **หลักฐาน:** `od19.credit.gate.event` เก็บทุกครั้งที่ถูกบล็อก (ใคร/เมื่อไร/เหตุผล/stage)
- **จุดตรวจสอบ:** KPI `od19_credit_gate_kpis` — pending_count, pending_avg_age_days, rejected_count, blocked_blacklist_count, blocked_credit_count

## 21. Related Tasks
- next: T-R3-TERMS (ตั้งเงื่อนไขการขาย) · T-R3-STAMP (ยืนยันคำสั่งขาย)
- shared: R2 §2.2 อนุมัติวงเงินเครดิต `[SoD]` (เขียนที่ R3 — link กลับ)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `res_partner.py` + `sale_order.py` + view + security) | รอผู้ใช้กำหนด Content Owner |

---

<a id="t-r3-terms"></a>
# T-R3-TERMS · ตั้งเงื่อนไขการขาย (Sale Terms)

> บทบาท: R3 · กระบวนการ: 3.2 จัดทำใบเสนอราคา · โมดูล: `od19_sale_terms` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (ผู้จัดการขายดูแลแม่แบบ)

## 1. ชื่อกระบวนการ
ตั้งเงื่อนไขการขายบนใบเสนอราคา (Attach Sale Terms)

## 2. วัตถุประสงค์
ให้ใบเสนอราคามีเงื่อนไขการขายครบ 7 ด้าน (ราคา/ส่งของ/ชำระเงินสินค้า/ชำระเงินงานวิศวกรรม/อายุใบเสนอราคา/รับประกัน/เครดิต) ดึงจาก **แม่แบบเงื่อนไข** ที่กำหนดไว้ล่วงหน้า แล้วรวมเป็นข้อความชุดเดียวเพื่อแสดงบนเอกสาร

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — เลือกเงื่อนไขบนใบเสนอราคา
- **R2/ผู้จัดการขาย** — ดูแลแม่แบบเงื่อนไข (Sale Term Templates)

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บาทบท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman` (ขาย) · `sales_team.group_sale_manager` (ดูแลแม่แบบ)
- เงื่อนไขสิทธิ์: ฟิลด์เงื่อนไขบน `sale.order` ใช้ `tracking=True` (บันทึกการเปลี่ยนแปลง); เมนูแม่แบบอยู่ใต้ Configuration

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **แม่แบบเงื่อนไข (Sale Term Template)** ในแต่ละ `term_type` ที่จะใช้
- ผู้มีสิทธิ์ตั้งค่า Configuration (สำหรับสร้าง/แก้แม่แบบ)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| หัวข้อ/เนื้อหาเงื่อนไขแต่ละด้าน | ฝ่ายขาย/กฎหมาย/ผู้จัดการ | ใช่ (ต่อแม่แบบ) |
| ประเภทเงื่อนไข (`term_type`) | ระบบกำหนด 7 ประเภท | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
- **เลือกบนใบเสนอราคา:** `Sales (การขาย) → Orders → Orders` → เปิดใบเสนอราคา → แท็บ **Terms** (`od19_terms`)
- **ดูแลแม่แบบ:** `Sales (การขาย) → Configuration (การตั้งค่า) → Sale Term Templates`

> **ยืนยันจาก DB:** `Sale Term Templates` = id 662 (parent 211 Configuration, seq 90)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. (ครั้งแรก) ไปที่ `Sales → Configuration → Sale Term Templates` → สร้างแม่แบบ: กรอก **Template Name** · เลือก **Term Type** · กรอก **Content (เนื้อหา)**
2. เปิดใบเสนอราคา → แท็บ **Terms** → กลุ่ม **Terms (เงื่อนไข)**
3. เลือกแม่แบบในแต่ละช่อง (ช่องจะกรองเฉพาะ `term_type` ที่ตรงกัน) — เลือกได้ทั้ง 7 ด้านตามต้องการ
4. ตรวจ **Combined Terms Preview (ตัวอย่างข้อความเงื่อนไขทั้งหมด)** — ระบบจะรวมเนื้อหาเงื่อนไขที่เลือกไว้ ตามลำดับคงที่
5. บันทึก

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | ชื่อแม่แบบ | — | Char (บังคับ) |
| `term_type` | ประเภทเงื่อนไข | — | 1 ใน 7: see §10 |
| `content` | เนื้อหาเงื่อนไข | — | Text |
| `od19_price_term_id` | เงื่อนไขราคา | — | M2O (domain price) |
| `od19_delivery_term_id` | เงื่อนไขส่งของ | — | M2O (domain delivery) |
| `od19_payment_product_term_id` | เงื่อนไขชำระเงิน (สินค้า) | — | M2O (domain payment_product) |
| `od19_payment_engineering_term_id` | เงื่อนไขชำระเงิน (งานวิศวกรรม) | — | M2O (domain payment_engineering) |
| `od19_validity_term_id` | เงื่อนไขอายุใบเสนอราคา | — | M2O (domain validity) |
| `od19_warranty_term_id` | เงื่อนไขรับประกัน | — | M2O (domain warranty) |
| `od19_credit_term_id` | เงื่อนไขเครดิต | — | M2O (domain credit) |

> ป้ายไทยของแต่ละ `term_type` และป้ายฟิลด์บน sale.order เป็น **bilingual label ฝังใน source** (`string="... / ..."`) — ค่าแสดงอาจต่างตามเวอร์ชัน `[NV]` ให้ยืนยันที่หน้าจอ (ตาม R-02/R-09)

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `name` (แม่แบบ) | บังคับ | — |
| `term_type` (แม่แบบ) | บังคับ | index + required |
| `content` | ทางเลือก | แนะนำให้กรอก |
| 7 ฟิลด์เงื่อนไขบนใบเสนอราคา | ทางเลือก | เลือกเท่าที่ใช้ |
| `active` (แม่แบบ) | default True | ปิดเพื่อซ่อนแม่แบบเก่า |

`term_type` 7 ค่า (รหัสในระบบ): `price` · `delivery` · `payment_product` · `payment_engineering` · `validity` · `warranty` · `credit`

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| (Save) | บันทึกแม่แบบ/ใบเสนอราคา | ตรวจ unique(name, term_type) |
| **Combined Terms Preview** | แสดงรวมเนื้อหาเงื่อนไข | ฟิลด์ `od19_terms_text` (compute, readonly) |

> `od19_terms_text` เป็นฟิลด์ computed (ไม่เก็บ) — รวม content เรียงลำดับคงที่ price → delivery → payment_product → payment_engineering → validity → warranty → credit คั่นด้วยบรรทัดว่าง

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ชื่อแม่แบบซ้ำในประเภทเดียวกัน | "A template with the same name and term type already exists." | Verified |
| เลือกแม่แบบผิดประเภท | (ช่องถูกกรอง domain ตาม term_type — เลือกผิดไม่ได้) | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบเสนอราคาที่มีเงื่อนไขการขายครบ และข้อความรวม (`od19_terms_text`) พร้อมแสดงบนเอกสาร

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี statusbar — เป็นการแนบเงื่อนไข (ข้อมูลประกอบ) · แม่แบบมี `active` (เปิด/ปิด)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R3-APPROVAL (ถ้าเงื่อนไขพิเศษต้องอนุมัติ) · Related Role: R2 ดูแลแม่แบบ

## 16. กรณีปกติ (Happy Path)
สร้างแม่แบบครบ 7 ด้าน → เปิดใบเสนอราคา → แนบเงื่อนไข → ตรวจ Combined Preview → บันทึก

## 17. กรณีพิเศษ (Exception Path)
- **หาแม่แบบไม่เจอ:** อาจถูกปิด (`active=False`) → เปิดใช้งานหรือสร้างใหม่
- **บันทึกไม่ได้ (ชื่อซ้ำ):** เปลี่ยนชื่อหรือใช้แม่แบบเดิม
- **ต้องแก้ข้อความเฉพาะใบ:** ปิด/replace แม่แบบหรือแก้ที่แม่แบบต้นทาง (ไม่แนะนำให้แก้ข้อความรายใบ)
- **ไม่มีสิทธิ์ดูแลแม่แบบ:** ต้องเป็นผู้จัดการขาย

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "A template with the same name and term type already exists." | ชื่อ+ประเภทซ้ำ | เปลี่ยนชื่อ |
| ช่องเลือกเงื่อนไขว่าง | ยังไม่มีแม่แบบในประเภทนั้น | สร้างแม่แบบก่อน |
| Combined Preview ไม่ขึ้น | ยังไม่เลือกเงื่อนไขใดเลย | เลือกอย่างน้อย 1 ช่อง |

## 19. ข้อควรระวัง
- แม่แบบถูกใช้ซ้ำหลายใบ — แก้แม่แบบมีผลกับใบใหม่ที่ดึงไปใช้ (ใบเก่าที่บันทึกแล้วได้ข้อความที่บันทึกไว้)
- อย่าใช้แม่แบบผิดด้าน (เช่น เอาเงื่อนไขราคาไปใส่ช่องรับประกัน) — ระบบกรอง domain ให้แล้ว

## 20. Internal Control
- **การควบคุม:** เนื้อหาเงื่อนไขมาจากแม่แบบที่กำหนด → ลดความคลาดเคลื่อนของสัญญา
- **หลักฐาน:** `tracking=True` บนฟิลด์เงื่อนไข บันทึกว่าใครเปลี่ยนเงื่อนไขใด
- SoD: ไม่มีในระดับ Task (การอนุมัติเงื่อนไขพิเศษเป็น T-R3-APPROVAL)

## 21. Related Tasks
- prev: T-R3-CUSTOMER · next: T-R3-APPROVAL · shared: R2 ดูแล Sale Term Templates

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `sale_term_template.py`, `sale_order.py` + views) | รอกำหนด Content Owner |

---

<a id="t-r3-approval"></a>
# T-R3-APPROVAL · ขออนุมัติเงื่อนไขพิเศษ / ส่วนลด (Tier Validation)

> บทบาท: R3 (ผู้ขอ) + R2 (ผู้อนุมัติ) · กระบวนการ: 3.2 จัดทำใบเสนอราคา · โมดูล: `od19_sales_oca_bridge_workflow` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R2 อนุมัติ) · `[SoD]` (ผู้ขอ ≠ ผู้อนุมัติ)

## 1. ชื่อกระบวนการ
ขออนุมัติใบสั่งขายตามมูลค่า (Sale Order Tier Validation)

## 2. วัตถุประสงค์
บังคับให้ใบสั่งขายที่มูลค่าสูงต้องผ่านการอนุมัติตามขั้น (Tier) ก่อนยืนยัน — ยอดตั้งแต่เกณฑ์ผู้จัดการขึ้นไปต้องให้ผู้จัดการอนุมัติ และยอดสูงมากต้องให้ผู้อำนวยการอนุมัติ เพื่อควบคุมอำนาจอนุมัติตามวงเงิน

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้ขออนุมัติ (ยืนยันใบสั่งขาย)
- **R2 ผู้จัดการขาย (Sales Manager)** — อนุมัติชั้นที่ 1
- **ผู้อำนวยการขาย (Sales Director)** — อนุมัติชั้นที่ 2

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec` · `sales_manager` · `sales_director`
- กลุ่ม Odoo: `sales_team.group_sale_manager` (ชั้น 1) · `od19_sales_oca_bridge_workflow.group_sale_director` (ชั้น 2)
- เงื่อนไขสิทธิ์: ต้องเป็นสมาชิกกลุ่มที่กำหนดในคำจำกัดความ Tier (per-company)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ตั้งค่าเกณฑ์อนุมัติที่บริษัทแล้ว: `od19_so_manager_approval_threshold` (default **1,000,000**) และ `od19_so_director_approval_threshold` (default **10,000,000**)
- ใบสั่งขายที่ยอดถึงเกณฑ์มี `od19_requires_tier_validation = True`

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ใบเสนอราคา/ใบสั่งขาย (ยอดรวม) | ฝ่ายขาย | ใช่ |
| เงื่อนไขพิเศษ/ส่วนลด (เหตุผล) | ฝ่ายขาย | ใช่ (ประกอบการอนุมัติ) |

## 7. เส้นทางเมนู (Menu Path)
ไม่มีเมนูเฉพาะ — เข้าผ่าน **ปุ่มบนใบสั่งขาย** โดยตรง `Sales (การขาย) → Orders → Orders → เปิดใบสั่งขาย`
> **ยืนยันจาก DB:** โมดูลนี้ **ไม่สร้างเมนู** — ทำงานผ่าน `state = Waiting Approval` + ปุ่ม Tier Validation บน `sale.order`

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ฝ่ายขายเปิดใบสั่งขาย → ตรวจยอดรวมเทียบเกณฑ์
2. กด **Confirm** — ถ้ายอดถึงเกณฑ์และยังไม่อนุมัติ ระบบจะตั้ง `state = Waiting Approval` และร้องขอการอนุมัติ (Tier) แทนการยืนยันทันที
3. **ผู้อนุมัติ** เปิดใบ → กดอนุมัติ (Approve) ตามชั้นที่กำหนด
4. เมื่อครบทุกชั้น (`validation_status = Validated`) จึงกด **Confirm** ต่อได้ → `state = Sales Order`

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_requires_tier_validation` | ต้องอนุมัติตามขั้น | — | Boolean (compute) |
| `od19_so_manager_approval_threshold` | เกณฑ์อนุมัติ (ผู้จัดการ) | — | Monetary (ต่อบริษัท) |
| `od19_so_director_approval_threshold` | เกณฑ์อนุมัติ (ผู้อำนวยการ) | — | Monetary (ต่อบริษัท) |
| (Tier) Approve / Reject | อนุมัติ/ปฏิเสธ | — | ปุ่มของ Tier Validation |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| เกณฑ์ผู้จัดการ/ผู้อำนวยการ | บังคับ (ตั้งค่าบริษัท) | มีค่า default |
| ใบสั่งขายยอดสูง | — | เข้าสู่ validation อัตโนมัติเมื่อถึงเกณฑ์ |

## 11. ความหมายของ Button และ Action
| Button/State | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm (ยอดถึงเกณฑ์) | ขออนุมัติแทนยืนยันทันที | `state → Waiting Approval` + request_validation |
| Approve (Tier) | อนุมัติชั้นที่กำหนด | validation_status → ไล่ขั้น |
| Confirm (หลัง validated) | ยืนยันใบสั่งขาย | `Waiting Approval → Sales Order` |

> ป้ายปุ่มของ widget Tier Validation (Approve/Reject) มาจาก OCA `base_tier_validation` — **[NV]** ให้ยืนยันป้ายที่แสดงจริงบนหน้าจอ (ตาม R-09)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| กด Confirm ขณะ Waiting Approval (ยังไม่อนุมัติ) | "This sale order is waiting for tier validation before it can be confirmed." | Verified |

**คำจำกัดความ Tier (จาก `res_company.py`):**
| Tier | เงื่อนไข | กลุ่ม | ลำดับ |
|---|---|---|---|
| `Sale Order Approval (Sales Manager)` | amount ≥ manager และ < director | `sales_team.group_sale_manager` | 10 |
| `Sale Order Approval (Sales Director)` | amount ≥ director | `od19_sales_oca_bridge_workflow.group_sale_director` | 20 |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบสั่งขายที่ผ่านการอนุมัติครบชั้น (`validation_status = Validated`) และยืนยันได้เป็น Sales Order

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Sent → Waiting Approval → (Validated) → Sales Order` (มี `Waiting Approval` เพิ่มเข้ามาใน `sale.order.state`)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R3-STAMP (ยืนยันคำสั่งขาย) · Related Role: R2 ผู้อนุมัติ

## 16. กรณีปกติ (Happy Path)
ยอดถึงเกณฑ์ → Confirm → Waiting Approval → ผู้จัดการอนุมัติ → (ยอดสูง) ผู้อำนวยการอนุมัติ → Validated → Confirm → Sales Order

## 17. กรณีพิเศษ (Exception Path)
- **ยอดไม่ถึงเกณฑ์:** Confirm ยืนยันทันที (ไม่เข้าสู่ validation)
- **ถูกปฏิเสธ:** ใบไม่ผ่าน — แก้เงื่อนไข/ยอดแล้วขอใหม่
- **Confirm ซ้ำขณะรอ:** ขึ้น "waiting for tier validation..."
- **ไม่มีสิทธิ์อนุมัติ:** ไม่เห็นปุ่ม Approve — ต้องเป็นกลุ่มที่กำหนดใน Tier

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "This sale order is waiting for tier validation..." | ยืนยันก่อนอนุมัติครบ | รอ/ตรวจการอนุมัติให้ครบ |
| ยืนยันแล้วไม่เปลี่ยนเป็น SO | ยังไม่ validated | ให้ผู้อนุมัติกด Approve |

## 19. ข้อควรระวัง
- เกณฑ์อนุมัติเป็น **รายบริษัท** (multi-company) — ตรวจเกณฑ์ของบริษัทที่ออกเอกสาร
- อย่าแก้เกณฑ์เพื่อหลบเลี่ยงการอนุมัติ — เป็นการทุจริตเชิงควบคุมภายใน

## 20. Internal Control
- **SoD:** ผู้ยืนยันใบ (ฝ่ายขาย) ≠ ผู้อนุมัติ (Manage/Director)
- **การอนุมัติ:** ตามวงเงิน 2 ชั้น (Manager / Director)
- **หลักฐาน:** ระบบ Tier Validation เก็บบันทึกการอนุมัติ/ผู้ Approve/เวลา
- **จุดตรวจสอบ:** ตรวจว่าใบยอดสูงมี validated ก่อนเป็น SO

## 21. Related Tasks
- prev: T-R3-TERMS · next: T-R3-STAMP · shared: R2 §2.1 ภาพรวมการอนุมัติ

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `sale_order_bridge.py` + `res_company.py`; ป้ายปุ่ม OCA รอ [NV]) | รอกำหนด Content Owner |

---

<a id="t-r3-stamp"></a>
# T-R3-STAMP · ยืนยันคำสั่งขาย (Confirm Stamp)

> บาทบาท: R3 · กระบวนการ: 3.3 ยืนยันคำสั่งขาย & ตรวจเครดิต · โมดูล: `od19_sales_confirm_stamp` · สถานะ: **Verified**

## 1. ชื่อกระบวนการ
ยืนยันคำสั่งขายและประทับตรา CONFIRMED (Confirm Sale Order with Stamp)

## 2. วัตถุประสงค์
ให้คำสั่งขายที่ยืนยันแล้วมีข้อมูล "ตราประทับ" (Stamp) ครบ — ผู้ยืนยัน, วันที่, เลขใบงาน (Job Number), รหัสตรา, วันที่ส่งมอบ — เพื่อให้เอกสารใบเสนอราคาที่พิมพ์ออกมามีกล่อง **CONFIRMED** สีแดงเป็นหลักฐานการยืนยัน

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้ยืนยันและกรอกข้อมูล Stamp

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman`
- เงื่อนไขสิทธิ์: `confirmed_by_id` และ `od19_project_id` เป็น **readonly** (ระบบเติมให้ตอนยืนยัน)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- ใบเสนอราคาผ่านการตรวจเครดิต (T-R3-CUSTOMER) แล้ว
- ถ้ามีเงื่อนไขพิเศษ/ยอดสูง — ต้องผ่านการอนุมัติ (T-R3-APPROVAL) ก่อน
- มีโครงการ (`project.project`) ที่ผูกกับคำสั่งขาย (ถ้าต้องการ Job Number)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| Stamp Date | ฝ่ายขาย | ใช่ (สำหรับแสดงตรา) |
| Stamp Code | ฝ่ายขาย | ทางเลือก |
| Commitment Date (วันส่งมอบ) | ฝ่ายขาย | ทางเลือก |
| โครงการ (Job Number) | `project.project` | ทางเลือก |
| ผู้ยืนยัน (SIGN) | ระบบเติมตอนยืนยัน | ใช่ (อัตโนมัติ) |

## 7. เส้นทางเมนู (Menu Path)
`Sales (การขาย) → Orders → Orders` → เปิดคำสั่งขาย → แท็บ **Stamp** (`od19_stamp_page`)
> ไม่มีเมนูเฉพาะ — เข้าผ่านแท็บบนฟอร์มคำสั่งขาย

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดคำสั่งขาย → แท็บ **Stamp**
2. กลุ่ม **Confirmed Stamp**:
   - **Stamp Date** — วันที่ประทับ
   - **Stamp Code** — รหัสตรา (placeholder `e.g. PMB26014 (MA)`)
   - **Commitment Date** — วันที่ส่งมอบ
   - **Confirmed By** (SIGN) — readonly (ระบบเติมตอนยืนยัน)
   - **Project** (Job Number) — readonly
3. อ่านกลุ่ม **Stamp Data Source** เพื่อเข้าใจที่มาของแต่ละส่วน (SIGN/DATE/DELIVERY ON/JOB/CODE)
4. กด **Confirm** บนคำสั่งขาย
5. พิมพ์เอกสารด้วย action **Print Quotation (with Stamp)** เพื่อให้ได้ใบเสนอราคาที่มีกล่อง CONFIRMED

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `stamp_date` | วันที่ประทับ | — | Date |
| `stamp_code` | รหัสตรา | — | Char |
| `commitment_date` | วันที่ส่งมอบ | — | Date |
| `confirmed_by_id` | ผู้ยืนยัน | — | M2O res.users (readonly) |
| `od19_project_id` | โครงการ | — | M2O project.project (readonly) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `stamp_date` | — | จำเป็นสำหรับ **แสดง** ตรา CONFIRMED |
| `stamp_code` | ทางเลือก | — |
| `commitment_date` | ทางเลือก | — |
| `confirmed_by_id` / `od19_project_id` | — | readonly |

## 11. ความหมายของ Button และ Action
| Button/Action | การทำงาน | ผลที่เกิด |
|---|---|---|
| Confirm | ยืนยันคำสั่งขาย | `state → Sales Order` + เติม `confirmed_by_id` |
| Print Quotation (with Stamp) | พิมพ์ใบเสนอราคาพร้อมตรา | แสดงกล่อง CONFIRMED แดง (เมื่อ confirmed + มี Stamp Date) |

> **กล่อง CONFIRMED แดง** แสดงบนใบเสนอราคาที่พิมพ์ **เฉพาะเมื่อ** คำสั่งขายถูกยืนยันแล้ว **และ** มี Stamp Date · **[NV]** ยืนยันตำแหน่งเมนู/ปุ่ม "Print Quotation (with Stamp)" ที่แสดงจริงบนหน้าจอ (ตาม R-09)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง | สถานะ |
|---|---|---|
| กล่อง CONFIRMED ไม่แสดง | ต้อง confirmed + มี Stamp Date | Verified (ตาม view) |
| ตราประทับอ้างแหล่งข้อมูล | SIGN=ผู้ยืนยัน · DATE=Stamp Date · DELIVERY ON=Commitment Date · JOB=Job Number · CODE=Stamp Code | Verified (alert ใน view) |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำสั่งขายที่ยืนยัน (`state = Sales Order`) + ข้อมูลตราครบ + เอกสารใบเสนอราคาที่มีตรา CONFIRMED

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Sent → (Waiting Approval) → Sales Order`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 วางบิล/รับเงิน · R5 เปิดโครงการ (ผ่าน `od19_sales_project_context`) · Related Role: R2 (ถ้ายังต้องอนุมัติ)

## 16. กรณีปกติ (Happy Path)
กรอก Stamp Date/Code → Confirm → ระบบเติม SIGN → พิมพ์เอกสารพร้อมตรา CONFIRMED

## 17. กรณีพิเศษ (Exception Path)
- **ตราไม่ขึ้นบนเอกสาร:** ตรวจว่ายืนยันแล้วจริง + มี Stamp Date
- **Job Number ว่าง:** ยังไม่ผููกโครงการ → ผูก `od19_project_id`
- **ยืนยันไม่ได้:** ติด Gate เครดิต (T-R3-CUSTOMER) หรือรออนุมัติ (T-R3-APPROVAL)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| ไม่เห็นกล่อง CONFIRMED | ยังไม่ยืนยัน หรือไม่มี Stamp Date | ยืนยัน + กรอก Stamp Date |
| พิมพ์ได้เอกสารไม่มีตรา | ใช้ action พิมพ์ปกติ | ใช้ "Print Quotation (with Stamp)" |

## 19. ข้อควรระวัง
- `confirmed_by_id`/`od19_project_id` เป็น readonly — อย่าพยายามแก้ตรง
- Stamp Date ต้องมีก่อนพิมพ์ ถ้าต้องการตรา

## 20. Internal Control
- **การควบคุม:** ตรา CONFIRMED เป็นหลักฐานว่าเอกสารถูกยืนยันอย่างเป็นทางการ
- **หลักฐาน:** Stamp Code + ผู้ยืนยัน + วันที่ ประทับบนเอกสารที่พิมพ์
- SoD: ไม่มีใน Task นี้ (การอนุมัติเป็น T-R3-APPROVAL)

## 21. Related Tasks
- prev: T-R3-APPROVAL · next: T-R3-CONTRACT / T-R3-PROJECT · related: T-R3-REPORT (Stamp Date Analysis)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `sale_order_views.xml` แท็บ Stamp) | รอกำหนด Content Owner |

---

<a id="t-r3-contract"></a>
# T-R3-CONTRACT · จัดทำสัญญาขาย (Sales Contract)

> บทบาท: R3 · กระบวนการ: 3.4 สัญญาขาย & หลักฐาน · โมดูล: `od19_sales_contract_core` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 อ้างสัญญา · R7 รับรู้รายได้)

## 1. ชื่อกระบวนการ
จัดทำสัญญาขายหลัก (Sales Master Contract) และตารางวางบิล/รับรู้รายได้

## 2. วัตถุประสงค์
สร้างสัญญาขายหลักที่ผูกกับโครงการและลูกค้า กำหนดวงเงินสัญญา (limit) พร้อมติดตามการใช้งาน (consumed) และมีตาราง **Billing Schedule** กับ **Revenue Schedule** สำหรับวางบิลเป็นงวดและรับรู้รายได้ตาม TFRS 15

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้จัดทำสัญญา
- **R5 โครงการ** — ผู้ใช้สัญญาเป็นกรอบงบโครงการ
- **R7 บัญชี** — รับรู้รายได้/ออกใบแจ้งหนี้ตามงวด

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman`
- เงื่อนไขสิทธิ์: การ Approve/Activate/Close เป็นการเปลี่ยน state ของสัญญา

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีลูกค้า (`res.partner`) และโครงการ (`project.project`) แล้ว
- ถ้าจะรับรู้รายได้ ต้องตั้ง **Revenue Journal + Deferred Revenue Account + Revenue Account** บนสัญญา

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ลูกค้า (Customer) | res.partner | ใช่ |
| โครงการ (Project) | project.project | ใช่ |
| วงเงินสัญญา (Limit Amount) | ฝ่ายขาย | ใช่ |
| วันเริ่ม–สิ้นสุดสัญญา | ฝ่ายขาย | ใช่ (ตรวจ end ≥ start) |
| นโยบายเกินวงเงิน (`over_limit_policy`) | บริษัท | ใช่ (default warn) |

## 7. เส้นทางเมนู (Menu Path)
`Sales (การขาย) → Contracts (สัญญา) → Sales Contracts`
และ `Sales (การขาย) → Contracts (สัญญา) → Revenue Recognition Schedule`

> **ยืนยันจาก DB:** `Sales Contracts` = id 236 (parent 955 "Contracts/สัญญา", seq 1) · `Revenue Recognition Schedule` = id 907 (parent 955, seq 2) — แม้ source XML เขียน parent `sale.sale_menu_root` แต่ UI จริงย้ายเข้าใต้ **Contracts** โดย `od19_ui_defaults`

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เข้า `Sales → Contracts → Sales Contracts` → กด **New**
2. กรอก **Name · Customer · Project · Start Date · End Date · Limit Amount**
3. เลือก **Over Limit Policy**: `Warn` / `Approval` / `Block`
4. (ถ้ามี) แท็บ **Activities** เพิ่มรายการงาน + จำนวนที่จะใช้ (`amount_to_consume`)
5. (ถ้ามี) แท็บ **Amendments** เพิ่มการแก้ไขสัญญา (ระบบบวกวงเงินให้อัตโนมัติจาก `added_limit_amount`)
6. ตั้ง **Billing** (ตารางวางบิล) และ **Revenue (TFRS 15)** (ตารางรับรู้รายได้ + บัญชี)
7. กด **Approve** → **Activate** (สัญญาพร้อมใช้)
8. เมื่อถึงงวด: กด **Create Next Installment Invoice** (ออกใบวางบิลงวดถัดไป) หรือ **Recognize Revenue** (รับรู้รายได้)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | เลขที่/ชื่อสัญญา | — | Char (บังคับ) |
| `partner_id` | ลูกค้า | — | M2O (บังคับ) |
| `od19_project_id` | โครงการ | — | M2O project.project (บังคับ) |
| `start_date` / `end_date` | วันเริ่ม/สิ้นสุด | — | Date |
| `limit_amount` | วงเงินสัญญา | — | Float (บังคับ) |
| `over_limit_policy` | นโยบายเกินวงเงิน | — | Warn / Approval / Block |
| `revenue_journal_id` | สมุดรายวันรับรู้รายได้ | — | M2O account.journal |
| `deferred_revenue_account_id` | บัญชีรายได้รับล่วงหน้า | — | M2O account.account |
| `revenue_account_id` | บัญชีรายได้ | — | M2O account.account |

ฟิลด์คำนวณ (compute+store): `consumed_amount`, `consumed_from_orders`, `billing_scheduled_amount`, `billing_invoiced_amount`, `billing_remaining_amount`, `revenue_total_amount`, `revenue_recognized_amount`, `revenue_deferred_amount`

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `name` / `partner_id` / `od19_project_id` / `limit_amount` | บังคับ | required |
| `start_date` / `end_date` | ทางเลือก | ถ้าใส่ ต้อง end ≥ start |
| ตาราง Billing / Revenue | ทางเลือก | ต้องมีเมื่อจะวางบิล/รับรู้รายได้ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Approve | อนุมัติสัญญา | `Draft → Approved` |
| Activate | เปิดใช้สัญญา | `Approved → Active` |
| Close | ปิดสัญญา | `Approved/Active → Closed` |
| Reset to Draft | กลับเป็นฉบับร่าง | `Closed → Draft` |
| Create Next Installment Invoice | ออกใบวางบิลงวดถัดไป | สร้างใบแจ้งหนี้/วางบิลงวดถัดไป |
| Recognize Revenue | รับรู้รายได้ | สร้าง/ปรับรายการรับรู้รายได้ |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| end < start | "Contract end date cannot be earlier than start date." | Verified |
| Approve ขณะไม่ใช่ Draft | "Only draft contracts can be approved." | Verified |
| Activate ขณะไม่ใช่ Approved | "Only approved contracts can be activated." | Verified |
| Close ขณะไม่ใช่ Approved/Active | "Only approved or active contracts can be closed." | Verified |
| Reset ขณะไม่ใช่ Closed | "Only closed contracts can be reset to draft." | Verified |
| รับรู้รายได้หมดแล้ว | "There is no revenue left to recognize for this contract." | Verified |
| วางบิลครบทุกงวด | "All installments of this contract have already been invoiced." | Verified |
| เกินวงเงิน (policy) | "Contract %s would exceed its limit (projected %.2f > limit %.2f)." | Verified |
| งานเกินวงเงิน (Block policy) | "Contract activity exceeds blocked contract limit." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
สัญญาที่ Active พร้อมตารางวางบิล/รับรู้รายได้ และยอด consumed/invoiced/recognized ที่อัปเดตอัตโนมัติ

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Approved → Active → Closed` · ย้อนกลับได้เฉพาะ `Closed → Draft` (Reset to Draft)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 ออกใบแจ้งหนี้/รับรู้รายได้ · R5 ใช้กรอบงบโครงการ · Related Role: R3 (วางบิลงวด)

## 16. กรณีปกติ (Happy Path)
สร้างสัญญา → กรอกวงเงิน/โครงการ/วันที่ → ตั้งตาราง Billing + Revenue → Approve → Active → วางบิล/รับรู้รายได้ตามงวด

## 17. กรณีพิเศษ (Exception Path)
- **เกินวงเงิน:** ตาม `over_limit_policy` — Warn (เตือน), Approval (ต้องอนุมัติ), Block (บล็อก)
- **ต้องการเพิ่มวงเงิน:** ใช้ **Amendments** (ระบบบวก `added_limit_amount`)
- **สัญญาปิดแล้วต้องแก้:** Reset to Draft (จาก Closed) แล้วแก้
- **ใบสั่งขายอ้างสัญญาเกินงบ:** ระบบตรวจตอน `action_confirm` ของ sale.order (`_od19_check_contract_budget`)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Only draft contracts can be approved." | สถานะไม่ใช่ Draft | ตรวจ state ปัจจุบัน |
| รับรู้รายได้ไม่ขึ้น | ไม่มีรายได้เหลือ | ตรวจตาราง Revenue |
| วางบิลไม่ได้ | วางบิลครบทุกงวดแล้ว | ตรวจตาราง Billing |
| เกินวงเงินแบบ Block | ยอดใช้เกิน limit | เพิ่มวงเงิน (Amendment) หรือปรับ |

## 19. ข้อควรระวัง
- `over_limit_policy = Block` จะแข็ง — กระทบการยืนยันใบสั่งขายที่อ้างสัญญา
- ตั้ง **บัญชีรับรู้รายได้** ให้ถูกก่อน Activate เพื่อให้ Recognize Revenue ทำงานได้

## 20. Internal Control
- **การควบคุม:** วงเงินสัญญา + นโยบายเกินวงเงิน + ตารางวางบิล/รับรู้รายได้
- **การอนุมัติ:** สัญญาต้อง Approve ก่อน Activate
- **หลักฐาน:** ตาราง Billing/Revenue + บันทึกการรับรู้รายได้ (มี move ที่ออกบัญชี)
- **จุดตรวจสอบ:** ตรวจว่า `consumed_amount` ไม่เกิน `limit_amount` เกินนโยบาย

## 21. Related Tasks
- prev: T-R3-STAMP · next: T-R3-BILLEVID, T-R3-RETENTION · related: T-R3-PROJECT (โครงการ), R7 (รับรู้รายได้/วางบิล)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `sales_contract.py`, `sale_order.py` + view + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r3-billevid"></a>
# T-R3-BILLEVID · แนบหลักฐานการเรียกเก็บเงิน (Billing Evidence)

> บทบาท: R3 (+ R5/R6 ผู้ส่งมอบ) · กระบวนการ: 3.4 สัญญาขาย & หลักฐาน · โมดูล: `od19_sales_billing_evidence` · สถานะ: **Verified**

## 1. ชื่อกระบวนการ
แนบหลักฐานการส่งมอบ/บริการ เพื่อให้พร้อมวางบิล (Billing Evidence)

## 2. วัตถุประสงค์
บังคับให้มี **หลักฐาน** (เอกสารแนบ) ยืนยันการส่งมอบ/ให้บริการ ก่อนระบบยอมให้ออกใบแจ้งหนี้จากคำสั่งขาย — กันวางบิลก่อนส่งมอบจริง

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — แนบและยืนยันหลักฐาน
- **R5/R6 โครงการ/คลัง** — ผู้ส่งมอบงาน/สินค้า

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ประเภทหลักฐาน (Billing Evidence Type)** ที่ตั้ง `required_for_billing` ตามต้องการ
- คำสั่งขายอยู่ในสถานะที่พร้อมวางบิล

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| เอกสารแนบ (ใบส่งของ/ใบตรวจรับ/หลักฐานบริการ) | R5/R6 | ใช่ (อย่างน้อย 1 ไฟล์) |
| ประเภทหลักฐาน | Billing Evidence Type | ใช่ |

## 7. เส้นทางเมนู (Menu Path)
ไม่มีเมนูเฉพาะ — เข้าผ่าน **รายการหลักฐานบนคำสั่งขาย**
> **ยืนยันจาก DB:** โมดูลนี้ **ไม่สร้างเมนู** — ทำงานผ่านฟิลด์ `od19_billing_readiness_state` + `od19_evidence_ids` บน `sale.order` (intercept ที่ `_create_invoices`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดคำสั่งขาย → เพิ่มรายการหลักฐาน (`od19_evidence_ids`)
2. เลือก **ประเภทหลักฐาน** (`evidence_type_id`)
3. แนบไฟล์ (`attachment_ids`) — ระบบนับ `attachment_count`
4. ตั้ง **Verified** (`is_verified = True`) — ต้องมีไฟล์แนบอย่างน้อย 1 ไฟล์
5. ตรวจ **Billing Readiness State** (`od19_billing_readiness_state`) ให้เป็น `Ready`
6. เมื่อพร้อมแล้วจึงออกใบแจ้งหนี้ได้ (`_create_invoices`)

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | ชื่อหลักฐาน | — | Char |
| `sale_order_id` | คำสั่งขาย | — | M2O (cascade) |
| `contract_activity_id` | งานในสัญญา | — | M2O (cascade) |
| `evidence_type_id` | ประเภทหลักฐาน | — | M2O (required, restrict) |
| `is_verified` | ยืนยันแล้ว | — | Boolean (default False) |
| `attachment_ids` | เอกสารแนบ | — | Many2many ir.attachment |
| `attachment_count` | จำนวนไฟล์ | — | Integer (compute+store) |

**ประเภทหลักฐาน (`od19.billing.evidence.type`):** `name` · `trigger_kind` (`delivery`/`service`/`other`) · `required_for_billing` (default True)

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `evidence_type_id` | บังคับ | restrict — ลบไม่ได้ถ้าถูกใช้ |
| ไฟล์แนบ | บังคับโดยพฤติกรรม | ต้องมีก่อน Verified |
| `name` / `contract_activity_id` | ทางเลือก | — |

## 11. ความหมายของ Button และ Action
| Button/Action | การทำงาน | ผลที่เกิด |
|---|---|---|
| (Verify) | ยืนยันหลักฐาน | `is_verified = True` (ต้องมีไฟล์) |
| Create Invoice | ออกใบแจ้งหนี้ | ผ่านเมื่อ readiness = Ready |

> **Billing Readiness State:** `draft` / `waiting` / `ready` / `billed` (compute+store)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ยืนยันโดยไม่มีไฟล์แนบ | "Billing evidence '%s' cannot be verified without at least one attachment." | Verified |
| ออกใบแจ้งหนี้ขณะหลักฐานไม่พร้อม | "Cannot create invoice for sale order '%s': billing evidence is not ready (state: %s). Please verify all required billing evidence." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำสั่งขายที่ `od19_billing_readiness_state = ready` และออกใบแจ้งหนี้ได้

## 14. สถานะที่เกิดขึ้น (Status/State)
หลักฐาน: `is_verified` (False/True) · ความพร้อมวางบิล: `Draft → Waiting → Ready → Billed`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 ออกใบแจ้งหนี้/วางบิล · Related Role: R5/R6 ผู้ส่งมอบ

## 16. กรณีปกติ (Happy Path)
แนบไฟล์ → เลือกประเภท → Verify → readiness = Ready → ออกใบแจ้งหนี้

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีไฟล์แนบ:** Verify ไม่ผ่าน → แนบไฟล์ก่อน
- **ออกใบแจ้งหนี้ไม่ได้:** readiness ไม่ใช่ Ready → ตรวจ/ยืนยันหลักฐานให้ครบ
- **หลักฐานไม่จำเป็น:** ตั้ง `required_for_billing = False` ที่ประเภทหลักฐาน

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "cannot be verified without at least one attachment." | ยังไม่แนบไฟล์ | แนบไฟล์ |
| "billing evidence is not ready" | หลักฐานยังไม่พร้อม/ยังไม่ verify | ตรวจ readiness + verify |

## 19. ข้อควรระวัง
- ลบ type ที่ถูกอ้างอิงไม่ได้ (restrict) — ควรปิด active แทน
- ตรวจ `required_for_billing` ของแต่ละประเภท ว่าบังคับจริงตามนโยบาย

## 20. Internal Control
- **การควบคุม:** บังคับมีหลักฐานก่อนวางบิล → กันวางบิลก่อนส่งมอบ
- **หลักฐาน:** ไฟล์แนบ (ir.attachment) ต่อรายการ
- **จุดตรวจสอบ:** readiness state ต้อง Ready ก่อน `_create_invoices`

## 21. Related Tasks
- prev: T-R3-CONTRACT · next: R7 วางบิล · shared: R5/R6 (ส่งมอบ)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `billing_evidence.py`, `sale_order.py`) | รอกำหนด Content Owner |

---

<a id="t-r3-retention"></a>
# T-R3-RETENTION · เงินประกันผลงาน (Retention)

> บทบาท: R3 (+ R7 ด้านบัญชี) · กระบวนการ: 3.4 สัญญาขาย & หลักฐาน · โมดูล: `od19_sales_retention` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R7 ออกบัญชี Hold/Release)

## 1. ชื่อกระบวนการ
ติดตามเงินประกันผลงาน (เงิน Retention) ที่หักจากใบกำกับแต่ละงวดจนถึงกำหนดคืน

## 2. วัตถุประสงค์
ติดตามยอด **เงินประกันผลงาน** ที่ถูกหักจากใบกำกับภาษีของงานตามงวด แล้วคืนให้ลูกค้าเมื่อครบกำหนด — เพื่อให้การออกใบกำกับเต็มจำนวน (net + VAT) ถูกต้องตามหลัก Revenue Department (อ้าง กค 0706/พ.789) โดยแยก retention ไปพักบัญชีลูกหนี้เงินประกัน และ ภ.พ.30 ยังถูกต้อง

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้ติดตาม/ปล่อยเงินประกันตามกำหนด
- **R7 บัญชี** — ตั้งค่า journal/บัญชี + ตรวจรายการบัญชี Hold/Release

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman` (ใช้งาน) · `account.group_account_manager` (ตั้งค่าบัญชี)
- เงื่อนไขสิทธิ์: ต้องตั้ง **Retention Journal** + **Retention Receivable Account** บนสัญญาก่อน

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีสัญญาขาย (T-R3-CONTRACT) ที่ตั้งค่า retention (อัตรา/วันคืน/บัญชี/journal) แล้ว
- มีใบกำกับภาษีที่ถูกหัก retention (ระบบสร้างรายการ retention อัตโนมัติเมื่อ post ใบกำกับ)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| สัญญาขาย | T-R3-CONTRACT | ใช่ |
| ใบกำกับภาษี (มีหัก retention) | R7 | ใช่ (ต้นเหตุ) |
| อัตรา retention (%) | สัญญา | ใช่ |
| วันครบกำหนดคืน | ระบบคำนวณจากสัญญา | ใช่ (compute) |

## 7. เส้นทางเมนู (Menu Path)
`Sales (การขาย) → Contracts (สัญญา) → Retentions (เงินประกันผลงาน)`
และ `Sales (การขาย) → Contracts (สัญญา) → Retentions (เงินประกันผลงาน) → Retention Outstanding (ค้างคืน)`

> **ยืนยันจาก DB:** `Retentions (เงินประกันผลงาน)` = id 910 (parent 955 Contracts, seq 3) · `Retention Outstanding (ค้างคืน)` = id 911 (parent 910, seq 10)
> **ป้ายฝังไทยใน source:** ชื่อเมนู/ชื่อ action เป็นไทย ("เงินประกันผลงาน", "ค้างคืน") ตามที่ผู้ใช้เห็นจริง

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เมื่อใบกำกับภาษีของงวดถูก post ระบบจะ **สร้างรายการ retention อัตโนมัติ** (state `Draft`)
2. เปิด `Sales → Contracts → Retentions` → เปิดรายการ
3. ตรวจ **Base Amount · Retention Rate · Retention Amount · Release Date**
4. กด **Hold** เพื่อกันเงินประกัน → `Draft → Held` (สร้างบัญชี Hold อัตโนมัติ)
5. เมื่อครบกำหนด กด **Release** → `Held → Released` (สร้างบัญชี Release อัตโนมัติ)
6. กด **Close** เมื่อปิดงาน → `Released → Closed`
7. ดูรายการค้างคืนทั้งหมดที่ `Retention Outstanding (ค้างคืน)` (pivot/list เฉพาะ state `Held`)
8. พิมพ์ **Retention Receipt** (stat button) ได้เมื่อพ้น state Draft

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `name` | เลขที่รายการ | — | Char (sequence `od19.sales.retention`, default "New") |
| `contract_id` | สัญญา | — | M2O (required, cascade) |
| `partner_id` | ลูกค้า | — | M2O (required) |
| `billing_line_id` | งวดงาน (Installment) | — | M2O (set null) |
| `base_amount` | ฐานคำนวณ | — | Monetary |
| `retention_rate` | อัตรา (%) | — | Float (digits 5,2) |
| `retention_amount` | ยอดเงินประกัน | — | Monetary |
| `release_date` | วันครบกำหนดคืน | — | Date (compute+store) |
| `released_date` | วันที่คืนจริง | — | Date |
| `journal_id` | สมุดรายวัน retention | — | related จากสัญญา |
| `retention_account_id` | บัญชีลูกหนี้เงินประกัน | — | related จากสัญญา |

ฟิลด์ readonly/ระบบ: `invoice_id`, `invoice_date`, `invoice_amount_untaxed`, `invoice_amount_total` (related store), `is_overdue` (compute), `move_id`, `release_move_id`

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `contract_id` / `partner_id` / `company_id` / `currency_id` | บังคับ | required |
| `retention_rate` | บังคับโดยพฤติกรรม | 0–100 |
| `retention_amount` | บังคับโดยพฤติกรรม | ต้อง > 0 ก่อน Hold |
| `release_date` | compute+store | แก้ได้ (readonly=False) |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Hold | กันเงินประกัน | `Draft → Held` + สร้าง Retention Entry |
| Release | คืนเงินประกัน | `Held → Released` + สร้าง Release Entry |
| Close | ปิดรายการ | `Released → Closed` |
| Cancel | ยกเลิก (เฉพาะ Draft) | `Draft → Cancelled` |
| Reset to Draft | กลับฉบับร่าง | `Cancelled → Draft` |
| Retention Receipt | พิมพ์ใบรับเงินประกัน | เปิดรายงาน (stat button) |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| อัตราไม่ 0–100 | "Retention rate must be between 0 and 100." | Verified |
| ยอดติดลบ | "Retention amount cannot be negative." | Verified |
| ไม่ตั้ง journal บนสัญญา | "Please configure the retention journal on contract '%s' first." | Verified |
| ไม่ตั้งบัญชีลูกหนี้เงินประกัน | "Please configure the retention receivable account on contract '%s' first." | Verified |
| บัญชีลูกหนี้เงินประกันซ้ำกับลูกหนี้การค้า | "The retention receivable account must be different from the customer receivable account (%s)." | Verified |
| Hold ขณะไม่ใช่ Draft | "Only draft retentions can be held (current state: %s)." | Verified |
| Hold ยอด ≤ 0 | "Retention amount must be greater than zero to hold it." | Verified |
| Release ขณะไม่ใช่ Held | "Only held retentions can be released (current state: %s)." | Verified |
| Close ขณะไม่ใช่ Released | "Only released retentions can be closed." | Verified |
| Cancel ขณะไม่ใช่ Draft | "Only draft retentions can be cancelled. Release the retention first if it is already held." | Verified |
| Reset ขณะไม่ใช่ Cancelled | "Only cancelled retentions can be reset." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
รายการเงินประกันที่มีสถานะครบวงจร และมีรายการบัญชี Hold/Release ที่ออกให้อัตโนมัติ

## 14. สถานะที่เกิดขึ้น (Status/State)
`Draft → Held → Released → Closed` · ทางเลือก: `Draft → Cancelled → (Reset) Draft`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R7 ตรวจรายการบัญชี Hold/Release · Related Role: R3 ติดตามกำหนดคืน

## 16. กรณีปกติ (Happy Path)
ใบกำกับ post → ระบบสร้าง retention (Draft) → Hold → ครบกำหนด → Release → Close

## 17. กรณีพิเศษ (Exception Path)
- **ยังไม่ตั้งค่า journal/บัญชี:** Hold ไม่ได้ → ตั้งค่าที่สัญญาก่อน
- **ต้องยกเลิกรายการที่ Hold แล้ว:** Cancel ทำไม่ได้ — ต้อง Release ก่อน
- **เลยกำหนดคืน:** `is_overdue = True` (list แสดงสีแดง) + cron แจ้งเตือน
- **ไม่มีสิทธิ์:** ปุ่ม Hold/Release ต้องมีสิทธิ์ตามกลุ่ม

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "configure the retention journal..." | สัญญาไม่ตั้ง journal | ตั้งค่าในสัญญา |
| "must be greater than zero to hold it." | ยอด retention 0 | ตรวจอัตรา/ฐาน |
| ยกเลิกไม่ได้ | สถานะไม่ใช่ Draft | Release ก่อนแล้วค่อยจัดการ |

## 19. ข้อควรระวัง
- บัญชีลูกหนี้เงินประกัน **ต้องไม่ซ้ำ** กับบัญชีลูกหนี้การค้า
- อย่าแก้ Base/Rate หลัง Hold — กระทบรายการบัญชี

## 20. Internal Control
- **การควบคุม:** คำนวณ retention อัตโนมัติจากสัญญา + แยกบัญชีเงินประกัน
- **การอนุมัติ:** Hold/Release ต้องมีสิทธิ์ + ตั้งค่าบัญชีก่อน
- **หลักฐาน:** รายการบัญชี Hold/Release + Retention Receipt + รายงานค้างคืน
- **จุดตรวจสอบ:** ติดตามรายการ `is_overdue` และยอดคงค้างที่ `Retention Outstanding`

## 21. Related Tasks
- prev: T-R3-CONTRACT · next: R7 ออกบัญชี · related: T-R3-BILLEVID (วางบิล), T-R3-REPORT

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `sales_retention.py` + view + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r3-project"></a>
# T-R3-PROJECT · เปิดโครงการ / บริบทโครงการ (Project Context)

> บทบาท: R3 (ส่งต่องาน ⤵ R5) · กระบวนการ: 3.5 ส่งต่องาน (Handoff) · โมดูล: `od19_sales_project_context` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 รับช่วงโครงการ)

## 1. ชื่อกระบวนการ
ผูกลูกค้ากับโครงการบนคำสั่งขาย และวิเคราะห์ต้นทุน/กำไรก่อนเสนอราคา

## 2. วัตถุประสงค์
ให้คำสั่งขายระบุ **โหมดการขาย** (ครั้งเดียว/ตามสัญญา) และผูกกับ **ลูกค้าโครงการ** (Project end-user) เพื่อให้ R5 รับงานต่อได้ทันที และเปิด **Cost & Profit Analysis** ประเมินต้นทุน/กำไรจากบัญชีวิเคราะห์ของโครงการก่อนตัดสินใจเสนอราคา

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ผู้ผูกโครงการ
- **R5 โครงการ** — ผู้รับช่วงโครงการ ⤵

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **โครงการ (project.project)** และมี **Commercial Customer** (`od19_is_commercial_customer = True`)
- มีผู้ติดต่อที่ตั้ง **Project Owner** (`od19_is_project_owner = True`) หากจะระบุเจ้าของโครงการ

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| โหมดการขาย (Sale Mode) | ฝ่ายขาย | ใช่ (default One-time) |
| โครงการ (Customer Project) | project.project | ทางเลือก |
| เจ้าของโครงการ (Project end-user) | res.partner (flagged) | ทางเลือก |

## 7. เส้นทางเมนู (Menu Path)
- **ผูกบนคำสั่งขาย:** `Sales (การขาย) → Orders → Orders` → เปิดคำสั่งขาย → ฟิลด์ **Sale Mode / Customer Project / Project (end-user)** ใต้ช่องลูกค้า
- **ดูโครงการขาย:** `Sales (การขาย) → Sale Projects (โครงการ)`
- **วิเคราะห์ต้นทุน/กำไร:** ปุ่ม **Cost & Profit Analysis** ใน button box ของคำสั่งขาย

> **ยืนยันจาก DB:** `Sale Projects` = id 235 (parent 193 root Sales, seq 34)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดคำสั่งขาย → เลือกลูกค้า (ต้องเป็น Commercial Customer)
2. เลือก **Sale Mode**: `One-time` หรือ `Contract-based`
3. เลือก **Customer Project** (ระบบเติม **Project (end-user)** ให้อัตโนมัติจาก `project_owner_id` ของโครงการ)
4. (ถ้าต้อง) แก้ **Project (end-user)** — ต้องเป็นผู้ติดต่อที่ติดธง Project Owner
5. กดปุ่ม **Cost & Profit Analysis** เพื่อดู Revenue / Cost / Gross Margin / Margin % (ช่วงวันที่ From–To)
6. บันทึก แล้วยืนยันคำสั่งขาย — ข้อมูลโครงการพร้อมส่งต่อ R5

## 9. Field ที่ต้องกรอก
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_sale_mode` | โหมดการขาย | — | One-time / Contract-based (default One-time, required) |
| `od19_project_id` | ลูกค้าโครงการ | — | M2O project.project |
| `od19_project_owner_id` | เจ้าของโครงการ (end-user) | — | M2O res.partner |

**ฟอร์มวิเคราะห์ (Cost & Profit Analysis, `od19.sale.order.pnl.analysis`):** `date_from` (default = วันที่ 1 ของเดือน) · `date_to` (default = วันนี้) · `revenue` · `cost` · `gross_margin` · `margin_percent` · `uncategorized_amount` · `has_analytic` · `note`

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `od19_sale_mode` | บังคับ | required, default One-time |
| `od19_project_id` | ทางเลือก | กรองเฉพาะโครงการ active |
| `od19_project_owner_id` | ทางเลือก | ต้องเป็นผู้ติดต่อ flagged Project Owner |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Cost & Profit Analysis | เปิดวิเคราะห์ต้นทุน/กำไรโครงการ | เปิดฟอร์ม (target new) |
| (Save) | บันทึกคำสั่งขาย | ตรวจความสอดคล้องเจ้าของโครงการ |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| เจ้าของโครงการบน SO ≠ เจ้าของโครงการบนโครงการ | "Project owner on sale order must match project owner on selected project." | Verified |
| เจ้าของไม่ใช่ผู้ติดต่อที่ติดธง Project Owner | "%s is not flagged as a Project Owner contact." | Verified |

**ข้อความในฟอร์มวิเคราะห์ (note):**
- ไม่มีโครงการ: "Select a project on the sale order to analyse cost and profit."
- โครงการไม่มี analytic: "The project has no analytic account - cost and profit cannot be analysed."
- ยังไม่มีรายได้: "No recognized revenue on the project yet."
- มีรายการไม่จัดหมวด: "Uncategorized amounts must be reviewed."

## 13. ผลลัพธ์หลังดำเนินการ (Output)
คำสั่งขายที่ผููกโครงการ/ลูกค้าโครงการแล้ว และรายงานวิเคราะห์ต้นทุน/กำไรของโครงการ

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี statusbar (ข้อมูลประกอบ) · Sale Mode: `One-time / Contract-based`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R5 เปิด/รับมอบหมายโครงการ (flow C) · Related Role: R3 (เจ้าของดีล)

## 16. กรณีปกติ (Happy Path)
เลือก Commercial Customer → เลือก Sale Mode → ผูกโครงการ → end-user เติมอัตโนมัติ → วิเคราะห์ต้นทุน/กำไร → บันทึก/ยืนยัน

## 17. กรณีพิเศษ (Exception Path)
- **เลือกเจ้าของไม่ตรงกับโครงการ:** ระบบบังคับให้ตรง — แก้ที่โครงการหรือเลือกใหม่
- **เจ้าของไม่ติดธง Project Owner:** เลือกได้เฉพาะผู้ติดธง — ไปตั้งธงที่ผู้ติดต่อ
- **ไม่มี analytic:** วิเคราะห์ไม่ได้ → แจ้ง R5 ตั้งบัญชีวิเคราะห์
- **หาปุ่มวิเคราะห์ไม่เจอ:** ปุ่มแสดงเฉพาะเมื่อมี `od19_project_id`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "must match project owner on selected project." | end-user ไม่ตรงโครงการ | แก้ให้ตรง |
| "... is not flagged as a Project Owner contact." | ผู้ติดต่อไม่ติดธง | ติดธง Project Owner |
| ปุ่ม Cost & Profit หาย | ไม่ได้ผูกโครงการ | ผูกโครงการก่อน |

## 19. ข้อควรระวัง
- การเลือกโครงการจะ **ทับค่า Project (end-user)** อัตโนมัติ (onchange) — ตรวจก่อนบันทึก
- ต้องมี Commercial Customer เท่านั้นที่เลือกในช่องลูกค้าได้

## 20. Internal Control
- **การควบคุม:** บังคับความสอดคล้องเจ้าของโครงการ + ผูกโครงการเพื่อส่งต่องาน
- **หลักฐาน:** ฟิลด์โครงการบนคำสั่งขาย (`tracking`) + รายงาน PnL
- SoD: ไม่มี

## 21. Related Tasks
- prev: T-R3-STAMP · next: R5 โครงการ (flow C) · related: T-R3-CONTRACT, T-R3-REPORT

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `sale_order.py`, `sale_order_pnl_analysis.py` + views + DB menu) | รอกำหนด Content Owner |

---

<a id="t-r3-report"></a>
# T-R3-REPORT · รายงานฝ่ายขาย (Project Revenue · Repeat Business · Stamp Date)

> บทบาท: R3 (+ R2/R12 อ่านรายงาน) · กระบวนการ: 3.6 ติดตามการส่งมอบ & วางบิล · โมดูล: `od19_sales_reporting`, `od19_sales_stamp_report` · สถานะ: **Verified**

## 1. ชื่อกระบวนการ
ดูรายงานวิเคราะห์ยอดขาย (Sales Analysis Reports)

## 2. วัตถุประสงค์
ให้ฝ่ายขาย/ผู้บริหารดูรายได้ตามโครงการ ลูกค้าที่ซื้อซ้ำ และวิเคราะห์ยอดขายตามวันประทับตรา (Stamp Date) เพื่อวางแผนเจาะลูกค้า/ประเมินผล

## 3. ผู้ใช้งานเป้าหมาย
- **R3 ฝ่ายขาย** — ดูยอดของตัวเอง/ทีม
- **R2/R12 ผู้จัดการ/ผู้บริหาร** — ดูภาพรวมและ KPI

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_exec`
- กลุ่ม Odoo: `sales_team.group_sale_salesman` · `sales_team.group_sale_manager`

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีคำสั่งขายที่ยืนยันแล้ว (`state in ('sale','done')`)
- รายงาน Stamp Date ต้องมีคำสั่งขายที่มี **Stamp Date** แล้วเท่านั้น

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ช่วงวันที่ / ตัวกรอง | ผู้ใช้ | ใช่ (สำหรับ stamp wizard) |
| — (รายอื่นอ่านจากข้อมูลจริง) | — | — |

## 7. เส้นทางเมนู (Menu Path)
- **Project Revenue:** `Sales (การขาย) → Reporting (การรายงาน) → Project Revenue`
- **Repeat Business:** `Sales (การขาย) → Reporting (การรายงาน) → Repeat Business`
- **Stamp Date Analysis:** `Sales (การขาย) → Reporting (การรายงาน) → Stamp Date Analysis`
- **Stamp Date Report (PDF / Excel):** `Sales (การขาย) → Reporting (การรายงาน) → Stamp Date Report (PDF / Excel)`

> **ยืนยันจาก DB:** `Project Revenue` = id 301 (parent 206, seq 50) · `Repeat Business` = id 302 (seq 55) · `Stamp Date Analysis` = id 1046 (seq 60) · `Stamp Date Report (PDF / Excel)` = id 1047 (seq 61)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เลือกรายงานที่ต้องการจากเมนู Reporting
2. **Project Revenue / Repeat Business:** อ่านตาราง/pivot (ไม่มีปุ่มกรอก — เป็น SQL view)
3. **Stamp Date Analysis:** อ่านตารางสรุปตามวันประทับ
4. **Stamp Date Report:** เปิดวิซาร์ด → ตั้ง **Date From / Date To**, เลือก **Period Type**, ตัวกรอง (แผนก/ผู้ใช้/ลูกค้า/Sale Mode), **Top N** (default 10)
5. กด **Print PDF** หรือ **Export XLSX** เพื่อออกรายงาน

## 9. Field ที่ต้องกรอก (วิซาร์ด Stamp Date Report)
| Field (msgid) | คำแปล (TH) | รหัสคำ | ค่า/รูปแบบ |
|---|---|---|---|
| `date_from` | จากวันที่ | — | Date (default 1 ม.ค.) |
| `date_to` | ถึงวันที่ | — | Date |
| `company_id` | บริษัท | — | M2O |
| `period_type` | ประเภทช่วง | — | Month / Quarter / Year |
| `department_ids` | แผนก | — | Many2many |
| `user_ids` | ผู้ใช้ | — | Many2many |
| `partner_ids` | ลูกค้า | — | Many2many |
| `sale_mode` | โหมดการขาย | — | One-time / Contract-based |
| `top_n` | อันดับสูงสุด | — | Integer (default 10) |

**Field ของรายงาน (SQL view):**
- `od19.sales.project.revenue.report`: `company_id`, `project_id`, `commercial_customer_id`, `project_owner_id`, `order_count`, `amount_untaxed`
- `od19.sales.repeat.business.report`: `company_id`, `commercial_customer_id`, `project_owner_id`, `project_count`, `sale_order_count`
- `od19.sales.stamp.report`: `company_id`, `currency_id`, `stamp_date`, `department_id`, `sale_mode`, `project_id`, `project_owner_id`, `partner_id`, `user_id`, `team_id`, `confirmed_by_id`, `order_count`, `amount_untaxed`, `amount_total`

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `date_from` / `date_to` | บังคับ (วิซาร์ด) | from ≤ to |
| `company_id` | — | default บริษัทปัจจุบัน |
| `top_n` | — | default 10 |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Print PDF | ออกรายงาน PDF | เปิด/ดาวน์โหลด PDF |
| Export XLSX | ออกรายงาน Excel | ดาวน์โหลดไฟล์ XLSX |
| (Cancel) | ปิดวิซาร์ด | — |

> Stamp Date Report ใช้ `report_xlsx` + qweb-pdf · รายงาน Project Revenue / Repeat Business / Stamp Date Analysis เป็น **SQL view** (`_auto=False`) — อ่านอย่างเดียว

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| Date From หลัง Date To | "Date From must be earlier than or equal to Date To." | Verified |
| ไม่มีข้อมูลตามตัวกรอง | "No confirmed sale order carries a stamp date in the selected period and filters.\n\nPlease widen the date range or relax the filters." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
รายงาน/ไฟล์ (PDF/XLSX) ของยอดขายตามโครงการ / ลูกค้าซื้อซ้ำ / วันประทับ

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มี state — เป็นรายงาน (read-only) · เฉพาะคำสั่งขาย `state in ('sale','done')` ที่มี Stamp Date เข้า Stamp report

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R12/R2 ใช้ประกอบ KPI/ตัดสินใจ · ไม่มี handoff เชิงเอกสาร

## 16. กรณีปกติ (Happy Path)
เลือกเมนูรายงาน → (สำหรับ Stamp) ตั้งช่วงวันที่ → Print PDF / Export XLSX → ได้รายงาน

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีข้อมูล:** ขยายช่วงวันที่/ผ่อนตัวกรอง (ตามข้อความแจ้ง)
- **Date From > Date To:** แก้ให้ from ≤ to
- **ไม่เห็นเมนู Reporting:** ตรวจสิทธิ์กลุ่มขาย

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "No confirmed sale order carries a stamp date..." | ไม่มีคำสั่งขายที่มี Stamp Date ในช่วง | ขยายช่วง/ตรวจว่ามีการยืนยัน+Stamp |
| "Date From must be earlier..." | ตั้งช่วงกลับด้าน | สลับวันที่ |

## 19. ข้อควรระวัง
- Stamp report นับเฉพาะคำสั่งขายที่ **ยืนยันแล้ว + มี Stamp Date** — ถ้าไม่กรอก Stamp Date จะไม่ปรากฏ
- รายงาน Project Revenue อิง `od19_project_id` — ถ้าไม่ผูกโครงการจะไม่ถูกนับ

## 20. Internal Control
- **การควบคุม:** รายงานมาจากข้อมูลจริง (SQL view บน sale_order ที่ยืนยันแล้ว) — ตรวจสอบย้อนหลังได้
- **หลักฐาน:** ไฟล์ XLSX/PDF ที่ export (มีตัวกรอง/ช่วงวันที่กำกับ)
- SoD: ไม่มี

## 21. Related Tasks
- prev: T-R3-STAMP · T-R3-PROJECT · T-R3-CONTRACT · related: R12 แดชบอร์ด/KPI

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก report models + wizard + DB menus) | รอกำหนด Content Owner |

---

## ส่วนที่ยังไม่เขียน (รอการยืนยันรอบถัดไป)

| Task (TOC) | เหตุผลที่ยังไม่เขียน |
|---|---|
| 3.1 สร้าง/แก้ไขลูกค้า · จัดการผู้ติดต่อ | core (`sales_team`, part `sales`) — ต้องยืนยันเส้นทางเมนู/ฟิลด์ commercial customer (`od19_is_commercial_customer`) |
| 3.2 สร้างใบเสนอราคา (core) | part `sales` (Odoo core) — ต้องยืนยันป้าย/โฟลว์จากหน้าจอ |
| 3.5 ส่งต่องานบริการ ⤵ R10 | `od19_helpdesk_extension` — เขียนที่ R10 (เจ้าของเรื่อง) แล้ว link |
| 3.5 ส่งต่อวางบิล ⤵ R7 | `od19_billing_request` — เขียนที่ R7 (เจ้าของเรื่อง) แล้ว link |
| 3.6 ติดตามสถานะการส่งมอบ · ติดตามการวางบิล/รับเงิน | `od19_after_sales_reporting` / `od19_accounting_operational_closure` — ต้องยืนยันโฟลว์ |

## Revision Information (ไฟล์)

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก — R3 9 Task ที่ยืนยันครบ (ผลลัพธ์ Verify-before-write) |
