# เนื้อหาคู่มือฉบับปรับปรุง — R5 · โครงการ & วิศวกรรม (Project–Engineering)

> **Deliverable 10 (ส่วนหนึ่ง) ของ 16** · เป็นไปตามเทมเพลต [09_manual_content_template.md](09_manual_content_template.md) (T1 · 22 หัวข้อ)
> **สถานะ:** DRAFT r0 — เขียนจากหลักฐานที่ยืนยันจริง ([verification_log.md](verification_log.md) §R5)
> **วันที่:** 2026-12-03 · **ผู้จัดทำ:** AI Agent (Trae) · **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **ขอบเขตไฟล์นี้:** เฉพาะ Task ของ R5 ที่ **ยืนยันครบ** แล้ว 6 งาน — Task `[NV]` ที่เหลือ (มุมมองรายงานงาน/ผู้รับผิดชอบ, การขอดู Gantt) จะเขียนเมื่อยืนยันรอบถัดไป
> **ครอบครัวธุรกิจ:** C–D (เปิดโครงการ → มอบงาน/วางแผน → ลงเวลา/เบิกของ → เรียกเก็บ → ส่งมอบ–ปิด) ตาม [07_proposed_toc.md §5](07_proposed_toc.md) flow C และ D
> **บทบาทอ้างอิง:** `role_sales_project_officer` + `project.*` [NV-01]

---

## สารบัญไฟล์นี้

| Task ID | ชื่องาน | สถานะ | โมดูล |
|---|---|---|---|
| [T-R5-PROJECT](#t-r5-project) | สร้างและมอบหมายโครงการ (Create & Assign Project) | Verified | `od19_project_analytic`, `od19_project_document_sequence`, `od19_project_enhanced` |
| [T-R5-PLAN](#t-r5-plan) | วางแผนและตั้งบัญชีวิเคราะห์โครงการ (Plan & Analytic) | Verified | `od19_project_analytic` |
| [T-R5-TIMESHEET](#t-r5-timesheet) | บันทึกความคืบหน้าและลงเวลา (Progress & Timesheet) | Verified | `od19_project_enhanced`, `hr_timesheet` |
| [T-R5-MATERIAL](#t-r5-material) | ขอเบิกวัสดุ/อุปกรณ์จากคลัง (Goods Issue Request) `[SHARED→R6]` | Verified | `od19_goods_issue` |
| [T-R5-BILLING](#t-r5-billing) | เรียกเก็บค่าบริการจาก Timesheet (Timesheet → Invoice) `[SHARED→R7]` | Verified | `od19_project_timesheet_billing` |
| [T-R5-CLOSE](#t-r5-close) | ส่งมอบ–ปิดโครงการ และตรวจ P&L/ความเสี่ยง | Verified | `od19_project_enhanced` |

> **หมายเหตุความสอดคล้องของชื่อฟิลด์ (สำคัญ):** บนฟอร์มโครงการมีฟิลด์ชื่อคล้ายกัน 3 จุด ต้องแยกให้ถูก —
> (1) **Project Type / ประเภทโครงการ** (`od19_project_type`, Selection: Job / Preventive Maintenance / Service / Sales) มาจาก `od19_project_document_sequence` — เป็นตัวกำหนด **รูปแบบเลขงาน (Job No.)**
> (2) **Project Category / หมวดหมู่โครงการ** (`od19_project_type_id`, M2O `od19.project.type`) มาจาก `od19_project_enhanced` — เป็น **หมวดหมู่ธุรกิจ** (จัดลำดับชั้นได้)
> (3) เมนู **Project Types / ประเภทโครงการ** (`od19_project_enhanced.menu_od19_project_type`) ใช้จัดการข้อมูล (2)
> **ยืนยันจาก DB:** `od19_project_type` = "Project Type / ประเภทโครงการ" · `od19_project_type_id` = "Project Category / หมวดหมู่โครงการ"
>
> **หมายเหตุเส้นทางเมนูรายงาน:** เมนู **Project Reports / รายงานโครงการ** (id 957) ไม่ได้ประกาศใน XML ของ `od19_project_enhanced` โดยตรง แต่ถูกสร้างและจัดกลุ่มใหม่ตอน runtime โดย `od19_ui_defaults` (`NAVBAR_GROUPS`) แล้วย้ายเมนูรายงานทั้ง 4 เข้าไว้ใต้เมนูนี้ (ดู [T-R5-CLOSE §7](#t-r5-close))

---

<a id="t-r5-project"></a>
# T-R5-PROJECT · สร้างและมอบหมายโครงการ (Create & Assign Project)

> บทบาท: R5 · กระบวนการ: 5.1 สร้าง/รับมอบหมายโครงการ · โมดูล: `od19_project_analytic`, `od19_project_document_sequence`, `od19_project_enhanced` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R3 เปิดโครงการจากคำสั่งขาย → R5 รับช่วง)

## 1. ชื่อกระบวนการ
สร้างและมอบหมายโครงการ (Create & Assign Project)

## 2. วัตถุประสงค์
เปิดโครงการให้มี **เลขงาน (Job No.)** ที่ไม่ซ้ำ, ระบุ **แผนกเจ้าของ**, **ประเภท/หมวดหมู่โครงการ**, **ลูกค้าเจ้าของโครงการ (end-user)** และ **ผู้รับผิดชอบ/ผู้ประสานงาน** เพื่อให้ทุกเอกสาร (ขาย/ซื้อ/เวลา/เบิกของ) อ้างถึงโครงการเดียวกันได้ และมีพื้นฐานสำหรับรายงานกำไร–ต้นทุน (P&L)

## 3. ผู้ใช้งานเป้าหมาย
- **R5 เจ้าหน้าที่โครงการ/วิศวกรรม** — ผู้สร้างและดูแลโครงการ
- **R3 ฝ่ายขาย** — ผู้เปิดโครงการจากคำสั่งขาย (handoff)
- **หัวหน้างาน/ผู้จัดการโครงการ** — ผู้มอบหมายผู้รับผิดชอบ

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_project_officer` (+ `project.group_project_user` / `project.group_project_manager`)
- กลุ่ม Odoo: `project.group_project_user` (ผู้ใช้โครงการ) · `project.group_project_manager` (ผู้จัดการ)
- ระบบมี ir.rule ตามแผนก (`od19_department_rule.xml`) และใช้ `project.group_project_manager` กับเมนูตรวจคุณภาพข้อมูล (Projects without Job/Analytic)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **แผนก (`hr.department`)** พร้อมตั้งค่า **Project Job No. Sequence / Project PM No. Sequence / Project Service No. Sequence** (ถ้าสร้างโครงการแบบ Job/PM/Service)
- กรณีโครงการแบบ **Sales** — พนักงานขายต้องมี **Sale Project Job No. Sequence** และ (ถ้าต้องการ) ค่า **Initials** ในโปรไฟล์ผู้ใช้
- มี **หมวดหมู่โครงการ (`od19.project.type`)** ที่ตั้งค่า `Usable on Projects = True` (ถ้าจะระบุ Project Category)
- มีผู้ติดต่อที่ถูกตั้งค่าบทบาท **Project Owner** / **Contractor** (โมดูล `od19_contacts_partner_roles`)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ชื่อโครงการ (Project Name) | ผู้สร้าง | ใช่ |
| เลขงาน (Job No.) | ระบบสร้างอัตโนมัติ / ผู้ใช้แก้ได้ | ใช่ (UI) |
| Project Type (Job/PM/Service/Sales) | ผู้สร้าง | ใช่ (default = Job) |
| แผนกเจ้าของโครงการ (`od19_department_id`) | ระบบเติม/ผู้ใช้ | ไม่ |
| ลูกค้าเจ้าของโครงการ (`project_owner_id`) | ผู้สร้าง | ไม่ |
| ผู้รับผิดชอบ/ผู้ประสานงาน | ผู้จัดการโครงการ | ไม่ |
| เลขที่ใบสั่งขาย (ถ้าเปิดจาก Sale) | R3 / `od19_sales_project_context` | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- **สร้างโครงการ:** `Project (โปรเจกต์) → Projects (โปรเจกต์) → New`
- **จัดการหมวดหมู่:** `Project (โปรเจกต์) → Project Types (ประเภทโครงการ)`
- **ตรวจคุณภาพข้อมูล:** `Project (โปรเจกต์) → Project Reports (รายงานโครงการ) → Projects without Job Number / Projects without Analytic Account`

> **ยืนยันจาก DB:** โปรเจกต์ (Project) root id 306 · ใต้ root มี Projects (โปรเจกต์) id 307 และ Projects by Stage id 308 · หมวดหมู่ id 660 (Project Types / ประเภทโครงการ)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Project (โปรเจกต์) → Projects (โปรเจกต์)` แล้วกด **New**
2. ที่หัวฟอร์ม กรอก/ตรวจ **Project Job No** (ช่องป้าย `#`) — ถ้าเว้นว่าง ระบบสร้างให้จากลำดับเอกสาร (§12)
3. กรอก **Project Name / Project Name** (ป้ายไทยแสดง "ชื่อโครงการ")
4. เลือก **Project Type / ประเภทโครงการ** (Job / Preventive Maintenance / Service / Sales) — กำหนดรูปแบบเลขงาน
5. เลือก **Project Category / หมวดหมู่โครงการ** (`od19_project_type_id`)
6. เลือก **Department / แผนก** (`od19_department_id`) · **Project (end-user) / ลูกค้าเจ้าของโครงการ** (`project_owner_id`) · **Contractors / ผู้รับเหมา**
7. เปิดแท็บ **Job Assignment** → ใส่ **Responsible Persons / ผู้รับผิดชอบ** · **Coordinators / ผู้ประสานงาน** และกรอก **Scope of Work / ขอบเขตของงาน** · **Document Requirements / เอกสารที่ต้องส่งมอบ**
8. กด **Save** — ตรวจว่าได้เลขงาน (Job No.) และ **บัญชีวิเคราะห์ (Analytic Account)** ถูกสร้างให้อัตโนมัติ (ดู §12)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา (โมดูล) | ค่า/รูปแบบ |
|---|---|---|---|
| `job_no` | Project Job No / เลขงานโครงการ | `od19_project_analytic` | Char · ไม่ซ้ำทั้งระบบ (unique) · UI บังคับ |
| `name` | Project Name (ป้ายไทย "ชื่อโครงการ") | core `project` | Char |
| `od19_project_type` | Project Type / ประเภทโครงการ | `od19_project_document_sequence` | Selection: Job · Preventive Maintenance · Service · Sales |
| `od19_project_type_id` | Project Category / หมวดหมู่โครงการ | `od19_project_enhanced` | M2O `od19.project.type` (domain: `project_ok = True`) |
| `od19_department_id` | Department / แผนก | `od19_project_analytic` | M2O `hr.department` |
| `project_owner_id` | Project (end-user) | `od19_project_analytic` | M2O `res.partner` (domain: `od19_is_project_owner = True`) |
| `contractor_ids` | Contractors / ผู้รับเหมา | `od19_project_analytic` | M2M `res.partner` (domain: `od19_is_contractor = True`) |
| `od19_sale_person_id` | Salesperson / พนักงานขาย | `od19_project_document_sequence` | M2O `res.users` |
| `od19_responsible_person_ids` | Responsible Persons / ผู้รับผิดชอบ | `od19_project_enhanced` | M2M `hr.employee` |
| `od19_coordinator_ids` | Coordinators / ผู้ประสานงาน | `od19_project_enhanced` | M2M `hr.employee` |
| `od19_scope_of_work` | Scope of Work / ขอบเขตของงาน | `od19_project_enhanced` | Text |
| `od19_document_requirements` | Document Requirements / เอกสารที่ต้องส่งมอบ | `od19_project_enhanced` | Text |
| `account_id` | บัญชีวิเคราะห์ (analytic) | `od19_project_analytic` | M2O `account.analytic.account` (สร้างอัตโนมัติ) |
| `od19_title` | Project Title | `od19_project_enhanced` | Char (compute, readonly — "(job_no) name") |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `job_no` | บังคับ (ระดับ UI) | ที่ระดับโมเดลไม่บังคับ เพื่อให้โมดูล core (sale_project) สร้างโครงการได้ · ระบบสร้างให้ถ้าเว้นว่าง |
| `od19_project_type` | บังคับ | default = `job` |
| `od19_department_id` | ทางเลือก | ระบบเติมจากแผนกของพนักงานผู้สร้าง |
| `od19_project_type_id` | ทางเลือก | ใช้จัดกลุ่มธุรกิจ |
| `project_owner_id`, `contractor_ids` | ทางเลือก | ถูกตรวจบทบาทตาม §12 |
| `account_id` | ระบบสร้างให้ | ถ้าไม่มี ระบบสร้างบัญชีวิเคราะห์อัตโนมัติตอน Save |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| New | เปิดฟอร์มโครงการใหม่ | — |
| Save | บันทึก | สร้าง Job No. (ถ้าเว้นว่าง) + สร้างบัญชีวิเคราะห์ (ถ้าไม่มี) |
| `+ สร้าง Analytic` (`action_od19_create_analytic`) | สร้างบัญชีวิเคราะห์ให้โครงการที่ยังไม่มี | ลิงก์ `account_id` ให้โครงการ |
| `action_od19_view_unbilled_timesheets` | เปิดรายการ Timesheet รอเรียกเก็บของโครงการ | เปิด list `account.analytic.line` |

> ป้ายปุ่ม Stage/งาน (เช่น "Mark as Done") มาจาก core `project` — **[NV]** ให้ยืนยันป้ายที่แสดงจริงบนหน้าจอ (ตาม R-09)

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| บันทึกเลขงานซ้ำ (`job_no`) | "Job Number must be unique." | Verified |
| `project_owner_id` ไม่ได้ถูกตั้งบทบาท Project Owner | "Project owner must have the Project Owner role." | Verified |
| `contractor_ids` มีผู้ติดต่อที่ไม่ได้เป็น Contractor | "All contractors must have the Contractor role." | Verified |
| สร้างโครงการแบบ Sales แต่พนักงานขายไม่มี Sequence | "Set a Sale Project Job No. Sequence on the salesperson before creating a Sales-type project." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
โครงการที่บันทึกแล้ว มีเลขงาน (Job No.) ไม่ซ้ำ + บัญชีวิเคราะห์ (Analytic Account) ผูกอัตโนมัติ + ผู้รับผิดชอบ/ผู้ประสานงาน/ขอบเขตงานครบ พร้อมใช้ผูกกับใบสั่งขาย/ใบสั่งซื้อ/Timesheet

## 14. สถานะที่เกิดขึ้น (Status/State)
- โครงการ (`project.project`) ใช้สถานะของ core project (เช่น `active`, `closed`) — **[NV]** ตรวจป้ายจริง
- **วันที่:** default = วันที่ปัจจุบัน (core)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R5-PLAN (วางแผน/ตั้งงบประมาณ) · T-R5-TIMESHEET (ลงเวลา) · เปิดโครงการจากคำสั่งขาย ดู R3 (§3.5)
Related Role: R3 (ฝ่ายขาย), R6 (รับของ/เบิกของ), R7 (วางบิล)

## 16. กรณีปกติ (Happy Path)
กด New → ระบบเติมแผนก/พนักงานขาย → เลือก Project Type + Category → กรอกชื่อ/ลูกค้าเจ้าของ → Save → ได้ Job No. + Analytic อัตโนมัติ → มอบหมายผู้รับผิดชอบ → พร้อมใช้งาน

## 17. กรณีพิเศษ (Exception Path)
- **เลขงานชนกัน:** ระบบบล็อกด้วย "Job Number must be unique." → แก้หรือเว้นว่างให้ระบบออกใหม่
- **ลูกค้าเจ้าของโครงการยังไม่ตั้งบทบาท Project Owner:** ถูกบล็อก → ไปตั้งบทบาทที่ผู้ติดต่อก่อน
- **ไม่มีบัญชีวิเคราะห์:** ใช้ปุ่ม `+ สร้าง Analytic` บนฟอร์ม
- **ไม่มีสิทธิ์:** ตรวจ group `project.group_project_user`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "Job Number must be unique." | เลขงานซ้ำ | เปลี่ยนเลขงานหรือเว้นว่างให้ระบบออกใหม่ |
| "Project owner must have the Project Owner role." | ผู้ติดต่อไม่ได้ถูกตั้งบทบาท Project Owner | ไปตั้งบทบาทที่บันทึกผู้ติดต่อ (`od19_contacts_partner_roles`) |
| "All contractors must have the Contractor role." | ผู้รับเหมาไม่ได้ถูกตั้งบทบาท Contractor | ตั้งบทบาท Contractor ให้ผู้ติดต่อนั้น |
| "Set a Sale Project Job No. Sequence..." | พนักงานขายยังไม่มี Sequence | ตั้งค่า Sale Project Job No. Sequence ให้ผู้ใช้ |

## 19. ข้อควรระวัง
- **อย่าแก้ Job No. ให้ซ้ำ** — ใช้ทั่วทั้งระบบอ้างอิง (display name = "(Job No) Project Name")
- โครงการแบบ **Sales** ใช้ Sequence ของพนักงานขาย — ไม่ใช่ของแผนก (คนละเส้นทางกับ Job/PM/Service)
- ตรวจให้ **Project Owner** เป็น **end-user (ลูกค้า)** ไม่ใช่พนักงาน — เพื่อให้สอดคล้องกับใบสั่งขาย

## 20. Internal Control
- **การควบคุม:** เลขงานไม่ซ้ำ (unique constraint) + บทบาทผู้ติดต่อ (Project Owner/Contractor) ถูกบังคับที่ระดับโมเดล
- **หลักฐาน:** ฟอร์มโครงการ + เลขงาน + ประวัติการแก้ (tracking)
- **SoD:** ไม่บังคับในระดับ Task นี้

## 21. Related Tasks
- next: T-R5-PLAN · related: T-R5-TIMESHEET, T-R5-MATERIAL · shared: R3 §3.5 (เปิดโครงการจากคำสั่งขาย)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก source `od19_project_analytic` + `od19_project_document_sequence` + `od19_project_enhanced` + DB) | รอกำหนด Content Owner |

---

<a id="t-r5-plan"></a>
# T-R5-PLAN · วางแผนและตั้งบัญชีวิเคราะห์โครงการ (Plan & Analytic Account)

> บทบาท: R5 · กระบวนการ: 5.2 วางแผนโครงการ · โมดูล: `od19_project_analytic` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 ตั้งงบ/บัญชีวิเคราะห์ → R7 ดู P&L)

## 1. ชื่อกระบวนการ
วางแผนและตั้งบัญชีวิเคราะห์โครงการ (Project Planning & Analytic Account)

## 2. วัตถุประสงค์
ผูกโครงการกับ **บัญชีวิเคราะห์ (Analytic Account)** เพื่อให้รายรับ–รายจ่ายที่เกิดจากใบสั่งขาย ใบสั่งซื้อ Timesheet และค่าใช้จ่าย ถูกเก็บเข้าโครงการเดียวกัน และนำไปคำนวณ **กำไรขั้นต้น (P&L)** และ **ความเสี่ยง (Risk)** ได้

## 3. ผู้ใช้งานเป้าหมาย
- **R5 เจ้าหน้าที่โครงการ/วิศวกรรม**
- **ผู้จัดการโครงการ/หัวหน้างาน** — ผู้ดู P&L
- **R7 บัญชี** — ผู้ใช้ข้อมูลต้นทุน

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_project_officer` · กลุ่ม Odoo: `project.group_project_user`
- อ่าน P&L ใช้ `project._od19_get_pnl_values()` ที่อ่านจาก `account.analytic.line` (posted เท่านั้น)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโครงการที่บันทึกแล้ว (T-R5-PROJECT)
- มี **แผนบัญชีวิเคราะห์ (analytic plan)** ตั้งต้น (ระบบใช้ plan "Projects" ที่ตั้งไว้)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| โครงการ (project.project) | T-R5-PROJECT | ใช่ |
| บัญชีวิเคราะห์ | ระบบสร้างอัตโนมัติ | ใช่ (เพื่อให้ P&L ทำงาน) |
| เอกสารที่ลงบัญชีผูกกับโครงการ (SO/PO/Timesheet/ค่าใช้จ่าย) | R3/R4/R5 | ไม่ (เกิดภายหลัง) |

## 7. เส้นทางเมนู (Menu Path)
- **ดูโครงการ + บัญชีวิเคราะห์:** `Project (โปรเจกต์) → Projects (โปรเจกต์) → <โครงการ>`
- **บัญชีวิเคราะห์:** `Project (โปรเจกต์) → Reporting (การรายงาน)` (core) · หรือจากลิงก์ "บัญชีวิเคราะห์" ใต้ชื่อโครงการ
- **P&L ของโครงการ:** `Project (โปรเจกต์) → Project Reports (รายงานโครงการ) → P&L Report`

> **ยืนยันจาก DB:** ใต้ชื่อโครงการมีลิงก์ "บัญชีวิเคราะห์" (`od19_analytic_link_id`, related `account_id`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดโครงการ → ที่หัวฟอร์ม ตรวจว่ามีบรรทัด **บัญชีวิเคราะห์** (ลิงก์) — ถ้าไม่มีจะเห็นป้ายเตือน "ยังไม่มีเลข Analytic" + ปุ่ม `+ สร้าง Analytic`
2. กด `+ สร้าง Analytic` (ถ้าจำเป็น) → ระบบสร้าง `account.analytic.account` โดยใช้ชื่อโครงการเป็นชื่อบัญชี และ **Job No. เป็นรหัส (code)**
3. ตรวจในกลุ่ม Analytic ของฟอร์ม (ป้าย "บัญชีวิเคราะห์") ว่าผูกถูกต้อง
4. เมื่อมีรายรับ–รายจ่ายเข้ามา (SO/PO/Timesheet) ระบบจะนับเป็น revenue/cost ให้เองผ่าน `analytic_profitability`
5. เปิด `Project Reports → P&L Report` เพื่อตรวจกำไรขั้นต้น (ดู [T-R5-CLOSE](#t-r5-close))

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `account_id` | บัญชีวิเคราะห์ | `od19_project_analytic` (core `account_id`) | M2O `account.analytic.account` |
| `od19_analytic_link_id` | Analytic Account (ลิงก์ readonly) | `od19_project_analytic` | related `account_id` |
| `od19_department_id` | Department / แผนก | `od19_project_analytic` | M2O `hr.department` (ใช้กับการรายงานตามแผนก) |
| `job_no` | Project Job No | `od19_project_analytic` | Char · กลายเป็น code ของบัญชีวิเคราะห์ |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `account_id` | ระบบสร้างให้ | ถ้าเว้นว่างตอน Save ระบบสร้างอัตโนมัติ (ชื่อ = ชื่อโครงการ, code = Job No.) |
| `od19_department_id` | ทางเลือก | ใช้จัดกลุ่มรายงานตามแผนก |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| `+ สร้าง Analytic` (`action_od19_create_analytic`) | สร้างบัญชีวิเคราะห์ให้โครงการที่ยังไม่มี | ผูก `account_id` |
| P&L Report (`action_od19_project_pnl_report`) | เปิด wizard สร้างรายงานกำไร–ต้นทุน | เปิดฟอร์มกรองวันที่ |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ชื่อบัญชีวิเคราะห์ | ค่าที่เป็นข้อความจากโครงการ/Job No. | Verified (create hook) |

> ไม่พบ ValidationError เฉพาะในระดับบัญชีวิเคราะห์ (โมดูลนี้สร้างบัญชีให้อัตโนมัติ)

## 13. ผลลัพธ์หลังดำเนินการ (Output)
โครงการที่มีบัญชีวิเคราะห์ผูกแล้ว — พร้อมให้ใบสั่งขาย/ใบสั่งซื้อ/Timesheet/ค่าใช้จ่ายลงเป็น revenue/cost ของโครงการ

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มีการเปลี่ยนสถานะเอกสารในขั้นนี้ — เป็นการตั้งค่าข้อมูลอ้างอิง (analytic)

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R5-TIMESHEET (ลงเวลาเข้าโครงการ) · T-R5-CLOSE (ตรวจ P&L)
Related Role: R7 (บัญชี–ต้นทุน)

## 16. กรณีปกติ (Happy Path)
เปิดโครงการ → มีบัญชีวิเคราะห์อยู่แล้ว (สร้างอัตโนมัติ) → เอกสารต่าง ๆ อ้างโครงการ → P&L รวมได้อัตโนมัติ

## 17. กรณีพิเศษ (Exception Path)
- **โครงการที่นำเข้ามาจากโมดูลอื่น (sale_project) ยังไม่มี Analytic:** ใช้ปุ่ม `+ สร้าง Analytic` แก้บนฟอร์ม
- **มี Analytic แต่ยอด P&L = 0:** ตรวจว่าเอกสารที่อ้างโครงการได้ **post** แล้วหรือยัง — ระบบนับเฉพาะ `posted`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| P&L = 0 / ไม่มีเงรายรับ | ยังไม่มีเอกสาร post ที่ผูกกับ Analytic | ตรวจว่า SO/PO/Timesheet ลง analytic_distribution ถูกและ post แล้ว |
| ไม่เห็นลิงก์บัญชีวิเคราะห์ | โครงการยังไม่มี `account_id` | กด `+ สร้าง Analytic` |

## 19. ข้อควรระวัง
- **อย่าเปลี่ยนบัญชีวิเคราะห์ของโครงการกลางทาง** — จะทำให้รายรับ–รายจ่ายไปคนละบัญชี
- รหัสบัญชีวิเคราะห์ = Job No. → ถ้าแก้ Job No. ต้องกระทบ code (ตรวจก่อนแก้)

## 20. Internal Control
- **การควบคุม:** โครงการ 1 ราย = บัญชีวิเคราะห์ 1 ราย (code = Job No.)
- **หลักฐาน:** หน้าจอโครงการ + บัญชีวิเคราะห์ที่ผูก
- **SoD:** ไม่มีในระดับ Task

## 21. Related Tasks
- prev: T-R5-PROJECT · next: T-R5-TIMESHEET, T-R5-CLOSE · shared: R7 (P&L)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `od19_project_analytic/models/project_project.py`) | รอกำหนด Content Owner |

---

<a id="t-r5-timesheet"></a>
# T-R5-TIMESHEET · บันทึกความคืบหน้าและลงเวลา (Progress & Timesheet)

> บทบาท: R5 · กระบวนการ: 5.3 บันทึกความคืบหน้า · โมดูล: `od19_project_enhanced` (+ core `hr_timesheet`) · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 ลงเวลา → R7 เรียกเก็บ)

## 1. ชื่อกระบวนการ
บันทึกความคืบหน้าและลงเวลา (Update Progress & Log Timesheet)

## 2. วัตถุประสงค์
อัปเดต **ขั้นของงาน (Task Stage)** เพื่อบอกความคืบหน้า และบันทึก **เวลา (Timesheet)** เข้าโครงการ เพื่อใช้คิดต้นทุนและเรียกเก็บค่าบริการตามเวลาที่ใช้

## 3. ผู้ใช้งานเป้าหมาย
- **R5 วิศวกร/เจ้าหน้าที่โครงการ** — ผู้ทำงานและลงเวลา
- **ผู้จัดการโครงการ** — ผู้ตรวจความคืบหน้า

## 4. บทบาทและสิทธิ์ที่ต้องมี
- บทบาท: `role_sales_project_officer` · กลุ่ม Odoo: `project.group_project_user` (ผู้ใช้) · `project.group_project_manager` (ผู้จัดการ)
- **ห้ามเลื่อนขั้นงานย้อนหลัง** เว้นแต่เป็นผู้ดูแลระบบ (`env.is_admin()`)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโครงการ + งาน (Task) อยู่ในโครงการ
- มี **ขั้นงาน (`project.task.type`)** ที่มีค่า `sequence` กำกับ (เพื่อเรียงลำดับ)
- งานผูกกับใบสั่งขาย (ถ้าจะเรียกเก็บจากเวลา)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| งาน (Task) | โครงการ | ใช่ |
| จำนวนชั่วโมง | ผู้ทำงาน | ใช่ |
| ขั้นงานปลายทาง | ผู้ทำงาน | ใช่ |
| วันที่ครบกำหนด (Deadline) | หัวหน้างาน | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
- **งานของฉัน:** `Project (โปรเจกต์) → Tasks (งาน) → My Tasks (งานของฉัน)`
- **งานทั้งหมด:** `Project (โปรเจกต์) → Tasks (งาน) → All Tasks (งานทั้งหมด)`
- **Timesheet รายงาน:** `Project (โปรเจกต์) → Reporting (การรายงาน) → Timesheets (ใบบันทึกเวลา) → By Project (ตามโปรเจ็กต์)`

> **ยืนยันจาก DB:** โปรเจกต์→งาน id 309 (Tasks) · งานของฉัน id 310 · งานทั้งหมด id 311 · Reporting id 312 · Timesheets id 940 · By Project id 942

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดงาน (`project.task`) แล้วอัปเดต **ขั้นงาน (Stage)** ไปข้างหน้า (ตาม `sequence` ที่มากขึ้น)
2. กรอก **ชั่วโมงที่ใช้ (Timesheet)** — เพิ่มบรรทัดเวลา วันที่ รายละเอียด
3. ระบบจะออก **Task Code** (`od19_task_code`) ให้อัตโนมัติเมื่อสร้างงานใหม่ (ดู §9)
4. ถ้างานใกล้ครบกำหนด ระบบมีครบ (cron) แจ้งเตือนทางอีเมลล่วงหน้า **3 วัน** ให้ผู้รับผิดชอบ (ต้องตั้ง cron เปิดใช้)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `stage_id` | Stage / ขั้นงาน | core `project` | M2O `project.task.type` |
| `state` | Status | core `project` | Selection (ดู §14) |
| `priority` | Priority | core `project` | Selection (Low/Medium/High/Urgent) |
| `od19_task_code` | Task Code / รหัสงาน | `od19_project_document_sequence` | Char (auto: T + dept_code + initials + number) |
| `od19_project_type_id` | Project Type / ประเภทโครงการ | `od19_project_enhanced` | M2O `od19.project.type` (domain: `task_ok = True`) |
| `date_deadline` | Deadline / กำหนดเสร็จ | core `project` | Datetime |
| `unit_amount` (Timesheet) | จำนวนชั่วโมง | core `hr_timesheet` | Float |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `name` (งาน) | บังคับ | core |
| `stage_id` | ทางเลือก | ถ้าไม่ตั้ง ระบบใช้ default stage |
| `od19_task_code` | ระบบออกให้ | อัตโนมัติเมื่อสร้างงานในโครงการ |
| `date_deadline` | ทางเลือก | ใช้กับการแจ้งเตือน 3 วัน |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| ปุ่มเปลี่ยน Stage (core) | เลื่อนงานไปขั้นถัดไป | `stage_id` เปลี่ยน — เลื่อนย้อนหลังถูกบล็อก |
| ปุ่ม Timesheet | เพิ่ม/แก้เวลา | สร้าง `account.analytic.line` |

> ป้ายปุ่มจริงเป็นของ core `project` — **[NV]** ยืนยันป้ายบนหน้าจอ

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| เลื่อนงานย้อนหลัง (Stage sequence น้อยลง) โดยไม่ใช่แอดมิน | "You cannot move task '%(task)s' backward from stage '%(old)s' (sequence %(old_seq)s) to '%(new)s' (sequence %(new_seq)s). Only administrators can perform this action." | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
งานที่มีขั้นอัปเดต + เวลาที่บันทึกเข้าโครงการ (พร้อมเข้า call P&L)

## 14. สถานะที่เกิดขึ้น (Status/State)
**สถานะงาน (`project.task.state`)** — ยืนยันจาก DB:

| ค่า | ป้าย EN | ป้าย TH |
|---|---|---|
| `01_in_progress` | In Progress | กำลังดำเนินการ |
| `02_changes_requested` | Changes Requested | คำขอการเปลี่ยนแปลง |
| `03_approved` | Approved | อนุมัติแล้ว |
| `04_waiting_normal` | Waiting | รอ |
| `1_done` | Done | เสร็จสิ้น |
| `1_canceled` | Cancelled | ยกเลิก |

**ลำดับความสำคัญ (`priority`):** `0` Low · `1` Medium · `2` High · `3` Urgent

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** T-R5-BILLING (เรียกเก็บจากเวลา) · R7 (บันทึกต้นทุน)
Related Role: R5 (ผู้จัดการ), R7

## 16. กรณีปกติ (Happy Path)
เปิดงาน → เลื่อนขั้นไปข้างหน้า → ลงเวลา → เวลาถูกนับเข้าโครงการ → พร้อมเรียกเก็บ

## 17. กรณีพิเศษ (Exception Path)
- **กดย้อนขั้นไม่ได้:** ระบบบล็อก → ต้องให้แอดมินแก้
- **งานเลยกำหนด:** ได้รับอีเมลเตือนล่วงหน้า 3 วัน (ถ้า cron เปิด)
- **ไม่มีสิทธิ์แก้:** ตรวจ group โครงการ

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "You cannot move task ... backward ..." | กดย้อนขั้นงาน | ไปข้างหน้าหรือให้แอดมินแก้ |
| ไม่ได้รับอีเมลเตือนกำหนด | cron ปิดอยู่/ไม่มีอีเมลผู้รับ | ตรวจ `ir.cron` + อีเมลผู้รับผิดชอบ |

## 19. ข้อควรระวัง
- **ห้ามเลื่อนงานย้อนหลังเอง** — เพื่อรักษาความถูกต้องของประวัติความคืบหน้า
- ลงเวลาให้ผูกกับงาน/โครงการให้ถูก มิฉะนั้นต้นทุนจะไปผิดโครงการ

## 20. Internal Control
- **การควบคุม:** กฎห้ามเลื่อนขั้นย้อนหลัง (non-admin) + การแจ้งเตือนกำหนดเสร็จอัตโนมัติ
- **หลักฐาน:** ประวัติการเปลี่ยนขั้น (`tracking`) + บรรทัดเวลา
- **SoD:** ไม่มีในระดับ Task

## 21. Related Tasks
- prev: T-R5-PROJECT, T-R5-PLAN · next: T-R5-BILLING · related: T-R5-MATERIAL

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `od19_project_enhanced/models/project_task.py` + `od19_project_document_sequence` + DB) | รอกำหนด Content Owner |

---

<a id="t-r5-material"></a>
# T-R5-MATERIAL · ขอเบิกวัสดุ/อุปกรณ์จากคลัง (Goods Issue Request)

> บทบาท: R5 (ผู้ขอ) → R6 (ผู้จ่าย) · กระบวนการ: 5.4 เบิกวัสดุ/อุปกรณ์ · โมดูล: `od19_goods_issue` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED→R6]` (R5 ขอ, R6 เบิกจ่าย)

## 1. ชื่อกระบวนการ
ขอเบิกวัสดุ/อุปกรณ์จากคลัง (Request Goods Issue for Project)

## 2. วัตถุประสงค์
ให้เจ้าหน้าที่โครงการขอเบิกวัสดุ/อุปกรณ์จากคลัง โดยอ้าง **โครงการ (Job)** และเหตุผลการเบิก เพื่อให้คลัง (R6) จ่ายของและตัดสต็อกได้อย่างถูกต้อง พร้อมเก็บร่องรอยว่าเบิกเพื่อโครงการใด

## 3. ผู้ใช้งานเป้าหมาย
- **R5 เจ้าหน้าที่โครงการ/วิศวกร** — ผู้ขอเบิก
- **R6 คลังสินค้า** — ผู้จ่ายของ

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `stock_request.group_stock_request_user` (ผู้ขอ) · `stock_request.group_stock_request_manager` (ผู้จัดการ)
- ระบบดึง **แผนก/พนักงาน** ของผู้ขอให้อัตโนมัติ (อ่านผ่าน `sudo()` เพราะเป็นข้อมูล HR)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มีโครงการที่บันทึกแล้ว (Job) ถ้าจะอ้างโครงการ
- มีสินค้าในคลัง และมี **ประเภทการเบิก (`od19.goods.issue.type`)** ตั้งไว้ (ถ้าจะระบุประเภท)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| รายการสินค้าที่จะเบิก | ผู้ขอ | ใช่ |
| ประเภทการเบิก (`od19_issue_type_id`) | ผู้จัดการ (master data) | ไม่ |
| งาน/โครงการ (`od19_job_id`) | โครงการ | ไม่ |
| เหตุผลการเบิก (`od19_reason`) | ผู้ขอ | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Stock Requests (ใบขอเบิกสินค้า) → Operations (ปฏิบัติการ) → ใบเบิกสินค้า / Goods Issue`

> **ยืนยันจาก DB:** Stock Requests root id 728 · Operations id 729 · ใบเบิกสินค้า / Goods Issue id 734 (โมดูล `od19_goods_issue`)
> **ประเภทการเบิก:** `Stock Requests → Master Data → Issue Types (ประเภทการเบิก)`

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Stock Requests → Operations → ใบเบิกสินค้า / Goods Issue` แล้วกด **New**
2. ระบบเติม **Requesting Department / แผนกที่ขอเบิก** และ **Requested By / ผู้ขอเบิก (พนักงาน)** ให้อัตโนมัติจากผู้ใช้ปัจจุบัน
3. เลือก **Issue Type / ประเภทการเบิก** (`od19_issue_type_id`)
4. เลือก **Job / งาน-โครงการ** (`od19_job_id`) และกรอก **Issue Reason / เหตุผลการเบิก** (`od19_reason`)
5. เพิ่มรายการสินค้าที่จะเบิก
6. บันทึก — ระบบออก **เลขที่เอกสารเบิก** อัตโนมัติต่อแผนก (เช่น `GI/IA/00001`)
7. ส่งเรื่องให้คลัง (R6) เพื่อจ่ายของ (ดู [T-R6](#t-r5-close))

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `od19_issue_type_id` | ประเภทการเบิก / Issue Type | `od19_goods_issue` | M2O `od19.goods.issue.type` |
| `department_id` | แผนกที่ขอเบิก / Requesting Department | `od19_goods_issue` | M2O `hr.department` (compute, store) |
| `od19_employee_id` | ผู้ขอเบิก / Requested By (Employee) | `od19_goods_issue` | M2O `hr.employee` (compute, store) |
| `od19_job_id` | งาน/โครงการ / Job | `od19_goods_issue` | M2O `project.project` |
| `od19_reason` | เหตุผลการเบิก / Issue Reason | `od19_goods_issue` | Text |
| `name` | เลขที่เอกสารเบิก | `od19_goods_issue` | Char (auto `GI/<dept>/#####`) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| รายการสินค้า | บังคับ (ตาม core stock_request) | ต้องมีอย่างน้อย 1 บรรทัด |
| `od19_issue_type_id` | ทางเลือก | จัดกลุ่มประเภทการเบิก |
| `od19_job_id` | ทางเลือก | อ้างโครงการเพื่อควบคุมต้นทุน |
| `department_id`, `od19_employee_id` | ระบบเติม | อ่านจากพนักงานของผู้ใช้ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| New | เปิดใบเบิกใหม่ | เติมแผนก/พนักงานให้ |
| Save/Confirm (core) | ยืนยันใบเบิก | ออกเลขเอกสาร + ส่งให้คลัง |

> ป้ายปุ่มยืนยันของ `stock.request.order` มาจาก OCA — **[NV]** ยืนยันป้ายบนหน้าจอ

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| การออกเลขเอกสาร | ไม่พบ ValidationError เฉพาะ (ออกเลขใน `create()`: `GI/<dept>/#####`) | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบเบิกสินค้า (Goods Issue) ที่มีเลขเอกสารแยกตามแผนก + อ้างโครงการ + เหตุผล พร้อมให้คลังจ่ายของ

## 14. สถานะที่เกิดขึ้น (Status/State)
ใช้สถานะของ core `stock.request.order` (OCA `stock_request`) — **[NV]** ตรวจป้ายจริง

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ (R6):** คลังจ่ายของ/ตัดสต็อก ตามใบเบิก (ดู R6 · การเบิกจ่ายสินค้า)
Related Role: R6 (คลังสินค้า)

## 16. กรณีปกติ (Happy Path)
สร้างใบเบิก → ระบบเติมแผนก/พนักงาน + ออกเลข `GI/...` → ระบุสินค้า + โครงการ → ส่งให้คลัง → คลังจ่ายของ

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มีแผนกในโปรไฟล์พนักงาน:** เลขเอกสารใช้ fallback `GI/GEN/...`
- **เบิกให้โครงการ:** ต้องเลือก `od19_job_id` เพื่อให้ต้นทุนเข้ากับโครงการ
- **ไม่มีสิทธิ์:** ตรวจ `stock_request.group_stock_request_user`

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| เลขเอกสารเป็น GI/GEN/... | ผู้ขอไม่มีแผนก | ตั้งแผนกให้พนักงาน (HR) |
| ไม่เห็นเมนู Goods Issue | ไม่มีสิทธิ์ stock_request | ขอสิทธิ์จากผู้ดูแล |

## 19. ข้อควรระวัง
- **ต้องระบุโครงการ (`od19_job_id`) เมื่อเบิกเพื่อโครงการ** — มิฉะนั้นต้นทุนไม่เข้า P&L ของโครงการ
- เลขเอกสารแยกตามแผนก → ตัวเลขรันไม่ต่อเนื่องกันข้ามแผนก (เป็นโดยออกแบบ)

## 20. Internal Control
- **การควบคุม:** เลขเอกสารแยกตามแผนก + เหตุผลการเบิก + ผู้อ้างอิงโครงการ
- **หลักฐาน:** ใบเบิก + เหตุผล + ประวัติ (tracking)
- **SoD:** `[SHARED]` — ผู้ขอ (R5) ≠ ผู้จ่ายของ (R6)

## 21. Related Tasks
- prev: T-R5-PROJECT · related: T-R5-TIMESHEET · shared: R6 (การเบิกจ่ายสินค้า), R5 §5.4

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `od19_goods_issue/models/stock_request_order.py` + `goods_issue_type.py` + DB) | รอกำหนด Content Owner |

---

<a id="t-r5-billing"></a>
# T-R5-BILLING · เรียกเก็บค่าบริการจาก Timesheet (Timesheet → Invoice)

> บทบาท: R5 (ผู้เรียกเก็บ) → R7 (ใบแจ้งหนี้) · กระบวนการ: 5.5 บันทึกค่าใช้จ่ายโครงการ/วางบิลงานตามงวด · โมดูล: `od19_project_timesheet_billing` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED→R7]`

## 1. ชื่อกระบวนการ
เรียกเก็บค่าบริการจาก Timesheet (Invoice Timesheets)

## 2. วัตถุประสงค์
สร้าง **ใบแจ้งหนี้** จาก **เวลาที่ใช้ (Timesheet)** ของงานบริการ/โครงการ ที่ยังไม่ถูกเรียกเก็บ โดยเลือกช่วงวันที่ได้ เพื่อให้เรียกเก็บตามผลงานจริงอย่างเป็นระบบ

## 3. ผู้ใช้งานเป้าหมาย
- **R5 เจ้าหน้าที่โครงการ/ผู้จัดการ** — ผู้เรียกเก็บ
- **R7 บัญชี–การเงิน** — ผู้รับใบแจ้งหนี้ไปดำเนินการต่อ

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `sales_team.group_sale_salesman` (ดูใบสั่งขาย) · สิทธิ์สร้างใบแจ้งหนี้ตาม core `sale_timesheet`
- ใบสั่งขายต้องอยู่สถานะ **ยืนยันแล้ว (`sale`)**

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- มี **ใบสั่งขายที่ยืนยันแล้ว** ที่มีรายการขายแบบ **เรียกเก็บตามเวลา (Timesheet)**
- มี **Timesheet ที่ยังไม่ถูกเรียกเก็บ** (`Billable (Unbilled) = True`)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| ใบสั่งขาย (ยืนยันแล้ว) | R3 | ใช่ |
| ช่วงวันที่ที่ต้องการเรียกเก็บ | ผู้เรียกเก็บ | ไม่ (เว้นว่าง = ทั้งหมด) |

## 7. เส้นทางเมนู (Menu Path)
- **จากใบสั่งขาย:** `Sales (การขาย) → Orders (คำสั่งขาย) → <ใบสั่งขาย> → ปุ่มเรียกเก็บจาก Timesheet`
- **จากรายการ Timesheet:** `Project (โปรเจกต์) → Reporting (การรายงาน) → Timesheets (ใบบันทึกเวลา)`

> **ยืนยันจาก source:** action `Invoice Timesheets` เปิด wizard `od19.timesheet.invoice.wizard` (target `new`)

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. เปิดใบสั่งขายที่สถานะ **ยืนยันแล้ว (sale)**
2. กดปุ่ม **เรียกเก็บจาก Timesheet** (`action_od19_open_timesheet_invoice_wizard`) → เปิด wizard `Invoice Timesheets`
3. เลือก **Sales Orders / ใบสั่งขาย** (ระบบใส่ใบที่เปิดมาอยู่แล้ว) และกำหนด **Start Date / End Date** (เว้นว่าง = ทั้งหมด)
4. กดปุ่ม **สร้างใบแจ้งหนี้** (`action_create_invoices`)
5. ระบบคำนวณจำนวนที่เรียกเก็บได้ใหม่ตามช่วงวันที่ แล้วสร้างใบแจ้งหนี้ (`account.move`) → เปิดรายการให้ตรวจ

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `sale_order_ids` | Sales Orders / ใบสั่งขาย | `od19_project_timesheet_billing` | M2M `sale.order` (domain: `state = sale`) |
| `date_start` | Start Date | `od19_project_timesheet_billing` | Date (เว้นว่าง = ทั้งหมด) |
| `date_end` | End Date | `od19_project_timesheet_billing` | Date (เว้นว่าง = ทั้งหมด) |
| `od19_unbilled_timesheet_count` | Unbilled Timesheets | `od19_project_timesheet_billing` | Integer (compute) |
| `od19_unbilled_timesheet_hours` | Unbilled Hours | `od19_project_timesheet_billing` | Float (compute) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `sale_order_ids` | บังคับ (มีอย่างน้อย 1 และต้อง state = sale) | ถ้าไม่เลือก → error (§12) |
| `date_start`, `date_end` | ทางเลือก | ใช้กรองช่วงเวลา |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| เรียกเก็บจาก Timesheet (`action_od19_open_timesheet_invoice_wizard`) | เปิด wizard | เปิดฟอร์มกรองวันที่ |
| สร้างใบแจ้งหนี้ (`action_create_invoices`) | สร้างใบแจ้งหนี้จาก Timesheet | คืน action เปิด `account.move` |
| สร้างใบแจ้งหนี้ทันที (`action_od19_create_invoice_from_timesheets`) | เรียกเก็บทุก Timesheet ที่ยังไม่ถูกเรียกเก็บของใบสั่งขาย | เปิด `account.move` |
| เปิด Timesheet รอเรียกเก็บ (`action_od19_view_unbilled_timesheets`) | เปิด list Timesheet รอเรียกเก็บ | เปิด `account.analytic.line` |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความที่ระบบแจ้ง (verbatim) | สถานะ |
|---|---|---|
| ไม่เลือกใบสั่งขายที่ยืนยันแล้ว | "เลือกใบสั่งขายที่ยืนยันแล้วอย่างน้อยหนึ่งรายการ" | Verified |
| ใบสั่งขายที่เลือกไม่มีรายการแบบ Timesheet | "ไม่พบรายการขายที่เรียกเก็บตามเวลาที่ใช้ (Timesheet) ในใบสั่งขายที่เลือก" | Verified |
| ไม่มี Timesheet ที่ยังไม่เรียกเก็บในช่วงวันที่ | "ไม่พบ Timesheet ที่ยังไม่ถูกเรียกเก็บในช่วงที่เลือก" | Verified |
| เรียกเก็บจากใบสั่งขายที่ยังไม่ยืนยัน | "ต้องยืนยันใบสั่งขายก่อนจึงจะเรียกเก็บเงินได้" | Verified |
| ไม่มี Timesheet ที่ยังไม่เรียกเก็บของใบสั่งขาย | "ไม่พบ Timesheet ที่ยังไม่เรียกเก็บสำหรับ %s" | Verified |
| สร้างใบแจ้งหนี้ไม่ได้ | "ไม่สามารถสร้างใบแจ้งหนี้ได้ (ไม่พบรายการที่เรียกเก็บได้)" | Verified |

## 13. ผลลัพธ์หลังดำเนินการ (Output)
ใบแจ้งหนี้ (`account.move`) ที่สร้างจาก Timesheet ตามช่วงวันที่ที่เลือก พร้อมลิงก์กลับไปยัง Timesheet/ใบสั่งขาย

## 14. สถานะที่เกิดขึ้น (Status/State)
- ใบแจ้งหนี้ (`account.move`): `Draft → Posted` (ตาม core)
- Timesheet ที่ถูกเรียกเก็บ: `od19_is_billable_unbilled` เปลี่ยนจาก `True → False`

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ (R7):** ตรวจ/ยืนยันใบแจ้งหนี้ และดำเนินการเก็บเงิน
Related Role: R7 (บัญชี–การเงิน)

## 16. กรณีปกติ (Happy Path)
เปิดใบสั่งขาย (sale) → เรียกเก็บจาก Timesheet → เลือกช่วงวันที่ → สร้างใบแจ้งหนี้สำเร็จ → Timesheet ถูกทำเครื่องหมายว่าเรียกเก็บแล้ว

## 17. กรณีพิเศษ (Exception Path)
- **ใบสั่งขายยังไม่ยืนยัน:** ถูกบล็อก → ยืนยันก่อน
- **Timesheet ถูกเรียกเก็บไปแล้ว:** จะไม่ถูกนับซ้ำ (ระบบคำนวณ `qty_to_invoice` ใหม่)
- **ไม่มี Timesheet ในช่วงที่เลือก:** ถูกบล็อก → ปรับช่วงวันที่

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| "เลือกใบสั่งขายที่ยืนยันแล้วอย่างน้อยหนึ่งรายการ" | ไม่เลือก หรือเลือกใบที่ยังไม่ยืนยัน | เลือกใบที่ state = sale |
| "ไม่พบรายการขายที่เรียกเก็บตามเวลาที่ใช้..." | ใบสั่งขายไม่มีสินค้าแบบ Timesheet | ตรวจสินค้า/นโยบายการเรียกเก็บ |
| "ไม่พบ Timesheet ที่ยังไม่ถูกเรียกเก็บในช่วงที่เลือก" | ช่วงวันที่ไม่ตรง หรือถูกเรียกเก็บไปแล้ว | ปรับช่วงวันที่ |

## 19. ข้อควรระวัง
- **อย่าเรียกเก็บซ้ำ** — ระบบคำนวณจำนวนที่เรียกเก็บได้ใหม่ (`qty_to_invoice`) จึงกันซ้ำได้ ควรตรวจช่วงวันที่ให้ตรง
- ตัวกรอง **Billable (Unbilled)** ใช้ได้เฉพาะค่า `= True` / `!= True` (ดู §12 ของ R7)

## 20. Internal Control
- **การควบคุม:** เรียกเก็บจาก Timesheet ที่ผูกใบสั่งขายเท่านั้น + การคำนวณจำนวนที่เรียกเก็บได้ใหม่
- **หลักฐาน:** ใบแจ้งหนี้ + ลิงก์ Timesheet + ใบสั่งขาย
- **SoD:** `[SHARED]` — ผู้เรียกเก็บ (R5) ≠ ผู้รับเงิน (R7)

## 21. Related Tasks
- prev: T-R5-TIMESHEET · shared: R7 (ใบแจ้งหนี้/รับเงิน) · related: T-R5-CLOSE

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `od19_project_timesheet_billing/wizards/od19_timesheet_invoice_wizard.py` + `models/sale_order.py` + `models/account_analytic_line.py`) | รอกำหนด Content Owner |

---

<a id="t-r5-close"></a>
# T-R5-CLOSE · ส่งมอบ–ปิดโครงการ และตรวจ P&L/ความเสี่ยง (Deliver, Close & Review)

> บทบาท: R5 · กระบวนการ: 5.6 ส่งมอบ & ปิดโครงการ · โมดูล: `od19_project_enhanced` · สถานะ: **Verified**
> ป้ายกำกับ: `[SHARED]` (R5 ปิดโครงการ → R12/R7 ดูรายงาน)

## 1. ชื่อกระบวนการ
ส่งมอบ–ปิดโครงการ และตรวจ P&L/ความเสี่ยง

## 2. วัตถุประสงค์
ตรวจ **กำไร–ต้นทุน (P&L)** ของโครงการ และ **ความเสี่ยง (Risk)** ก่อนปิดโครงการ เพื่อให้หัวหน้างาน/ผู้บริหารเห็นสุขภาพโครงการ (กำไรขั้นต้น, AR ค้างชำระ, ต้นทุนผูกพัน) และโครงการที่ยังมีปัญหาข้อมูล (ไม่มีเลขงาน/ไม่มีบัญชีวิเคราะห์)

## 3. ผู้ใช้งานเป้าหมาย
- **R5 ผู้จัดการโครงการ** — ผู้ตรวจ–ปิดโครงการ
- **R12 ผู้บริหาร** — ผู้ดูรายงาน
- **R7 บัญชี** — ผู้ตรวจตัวเลข

## 4. บทบาทและสิทธิ์ที่ต้องมี
- กลุ่ม Odoo: `project.group_project_manager` (เมนูรายงานคุณภาพข้อมูลจำกัดเฉพาะผู้จัดการ)
- รายงาน P&L/Risk เป็น read-only (view `create/edit/delete = false`)

## 5. เงื่อนไขก่อนเริ่ม (Preconditions)
- โครงการมี **บัญชีวิเคราะห์** และมีเอกสาร **post** ที่อ้างโครงการ (SO/PO/Timesheet/ใบแจ้งหนี้)
- มีการตั้งค่าใช้งาน cron แจ้งเตือนกำหนดเสร็จ (ถ้าต้องการ)

## 6. ข้อมูลและเอกสารที่ต้องเตรียม (Input)
| รายการ | ที่มา | บังคับ? |
|---|---|---|
| โครงการ + บัญชีวิเคราะห์ | T-R5-PROJECT / T-R5-PLAN | ใช่ |
| ใบสั่งขาย/ใบสั่งซื้อ/ใบแจ้งหนี้ที่ post | R3/R4/R7 | ใช่ (เพื่อให้มียอด) |
| ช่วงวันที่รายงาน | ผู้ตรวจ | ไม่ |

## 7. เส้นทางเมนู (Menu Path)
`Project (โปรเจกต์) → Project Reports (รายงานโครงการ) → P&L Report / Risk Report / Projects without Job Number / Projects without Analytic Account`

> **ยืนยันจาก DB:** เมนู **Project Reports / รายงานโครงการ** (id 957) ถูกสร้างโดย `od19_ui_defaults` (NAVBAR_GROUPS) และรวบเมนู 4 รายการเข้าไว้: Risk Report (661), P&L Report (716), Projects without Job Number (714), Projects without Analytic Account (715) — ต้นทางจาก `od19_project_enhanced`

## 8. ขั้นตอนการใช้งานแบบ Step-by-Step
1. ไปที่ `Project → Project Reports → P&L Report` → กรอก **From / To / Companies / Projects** (เว้น Projects ว่าง = ทุกโครงการ) → กด **Generate**
2. ตรวจคอลัมน์ **Revenue / Cost / Gross Margin / Margin % / Uncategorized** + คอลัมน์ **Warning**
3. ไปที่ `Project → Project Reports → Risk Report` → ตรวจ **Risk Score / Risk Level** (High/Medium/Low) และดูต่อในมุม graph/pivot
4. ไปที่ `Projects without Job Number` / `Projects without Analytic Account` เพื่อเก็บงานข้อมูลให้ครบ
5. เมื่อข้อมูลครบและตัวเลขถูกต้อง → ปิดโครงการ (ตามขั้นตอน core project — **[NV]** ป้ายจริง)

## 9. Field ที่ต้องกรอก
| Field | คำแปล (TH) | ที่มา | ค่า/รูปแบบ |
|---|---|---|---|
| `date_from` | From | `od19_project_enhanced` | Date (default = วันที่ 1 ของเดือน) |
| `date_to` | To | `od19_project_enhanced` | Date (default = วันนี้) |
| `company_ids` | Companies | `od19_project_enhanced` | M2M `res.company` |
| `project_ids` | Projects | `od19_project_enhanced` | M2M `project.project` (เว้นว่าง = ทุกโครงการ) |
| `revenue` / `cost` / `gross_margin` / `margin_percent` | Revenue / Cost / Gross Margin / Margin % | Risk/P&L line | Float (read-only) |
| `risk_score` / `risk_level` | Risk Score / Risk Level | `od19.project.risk.report` | Integer / Selection (Low/Medium/High) |

## 10. Field บังคับและ Field ทางเลือก
| Field | บังคับ? | หมายเหตุ |
|---|---|---|
| `date_from`, `date_to` | บังคับ | default ให้ทั้งคู่ |
| `company_ids` | ทางเลือก | default = บริษัทปัจจุบัน |
| `project_ids` | ทางเลือก | เว้นว่าง = ทุกโครงการ |

## 11. ความหมายของ Button และ Action
| Button | การทำงาน | ผลที่เกิด |
|---|---|---|
| Generate (`action_generate`) | สร้างรายงาน P&L ตามตัวกรอง | เปิด list `od19.project.pnl.report.line` |
| Cancel | ปิด wizard | — |

## 12. Validation ที่ระบบตรวจสอบ
| Field/เงื่อนไข | ข้อความ/กติกา (verbatim) | สถานะ |
|---|---|---|
| เตือนข้อมูล P&L (P&L Report) | "No analytic account - P&L shows 0." · "No recognized revenue yet." · "Uncategorized amounts must be reviewed." | Verified |
| เตือนข้อมูล P&L (Risk Report) | "No analytic account - P&L shows 0." · "No recognized revenue in the analytic lines yet." · "Uncategorized analytic amounts must be reviewed." | Verified |

> **กติกาคะแนนความเสี่ยง (Risk Score):** revenue > 0 และ margin < 15% → +40 · ยอดค้างรับเกินกำหนด (Overdue AR) > 0 → +30 · เลยกำหนด (past due date) → +30 · ระดับ: High ≥ 70, Medium ≥ 40, Low < 40
> **P&L:** Revenue = ยอดจาก analytic lines ที่จัดเป็น revenue · Cost = ยอด loss (กลับเครื่องหมาย) · Gross Margin = Revenue − Cost · Margin % = (Revenue − Cost) ÷ Revenue × 100

## 13. ผลลัพธ์หลังดำเนินการ (Output)
รายงาน P&L ต่อโครงการ (revenue/cost/margin) + รายงานความเสี่ยง (score/level) + รายการโครงการที่มีปัญหาข้อมูล เพื่อประกอบการปิดโครงการและรายงานผู้บริหาร

## 14. สถานะที่เกิดขึ้น (Status/State)
ไม่มีสถานะเอกสาร — เป็นรายงาน (read-only) · การปิดโครงการใช้สถานะของ core `project.project` — **[NV]** ป้ายจริง

## 15. ผู้รับผิดชอบขั้นตอนถัดไป (Handoff)
⤵ **ส่งต่อ:** R12 (รายงานผู้บริหาร) · R7 (ตรวจตัวเลขบัญชี)
Related Role: R12, R7

## 16. กรณีปกติ (Happy Path)
มี analytic + เอกสาร post → Generate P&L → เห็น revenue/cost/margin → Risk ระดับต่ำ → ปิดโครงการ

## 17. กรณีพิเศษ (Exception Path)
- **ไม่มี Analytic:** Warning "No analytic account - P&L shows 0." → สร้าง Analytic (T-R5-PLAN)
- **มี Uncategorized:** Warning → ตรวจ analytic_distribution ของเอกสาร
- **ยังไม่มีรายรับ:** Warning "No recognized revenue yet." → ปกติสำหรับโครงการที่เริ่ม (WIP)

## 18. ข้อผิดพลาดที่พบบ่อยและวิธีแก้
| อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| P&L = 0 + Warning "No analytic account..." | ไม่มีบัญชีวิเคราะห์ | สร้าง Analytic |
| Uncategorized > 0 | ลง analytic แบบไม่ระบุบัญชี | ตรวจ/แก้การกระจาย analytic ของเอกสาร |
| Risk = High | margin < 15% หรือมี Overdue AR หรือเลยกำหนด | ตรวจราคา/ต้นทุน + ตามเก็บ AR |

## 19. ข้อควรระวัง
- **Uncategorized ต้องเคลียร์ก่อนปิดโครงการ** — มิฉะนั้นตัวเลขกำไรไม่น่าเชื่อถือ
- Risk Score เป็น **non-stored** — เรียงตามคอลัมน์นี้ได้เฉพาะใน UI (ไม่ใช่ `_order`)

## 20. Internal Control
- **การควบคุม:** เมนูรายงานคุณภาพข้อมูลจำกัดเฉพาะ `project.group_project_manager` + รายงาน P&L/Risk read-only
- **หลักฐาน:** รายงาน P&L/Risk ณ วันที่ปิดโครงการ
- **SoD:** ไม่มีในระดับ Task

## 21. Related Tasks
- prev: T-R5-PLAN, T-R5-BILLING · shared: R12 (รายงานผู้บริหาร), R7 (ตัวเลขบัญชี)

## 22. Revision Information
| เวอร์ชัน | วันที่ | ผู้แก้ | การเปลี่ยนแปลง | ผู้อนุมัติเนื้อหา |
|---|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก (ยืนยันจาก `od19_project_enhanced/models/project_pnl_report.py` + `project_risk_report.py` + DB เมนู) | รอกำหนด Content Owner |

---

## ส่วนที่ยังไม่เขียน (รอการยืนยันรอบถัดไป)

| Task (TOC) | เหตุผลที่ยังไม่เขียน |
|---|---|
| 5.1 มุมมองรายงานงาน/ผู้รับผิดชอบ (Job Assignment Report) | มี `report/job_assignment_report.xml` — ต้องยืนยันรูปแบบรายงาน/ป้ายที่พิมพ์จริง |
| 5.5 บันทึกค่าใช้จ่ายโครงการ (จาก hr_expense) | `hr_expense` + analytic — เขียนที่ R7/R8 (เจ้าของเรื่อง) แล้ว link |
| 5.x เปิดโครงการจากคำสั่งขาย (flow C handoff) | `od19_sales_project_context` — เขียนที่ R3 (เจ้าของ flow) แล้ว link มา R5 |
| ป้ายปุ่ม Stage/Close ของ core `project` | ต้องเปิดหน้าจอยืนยันป้ายจริง (ตาม R-09) |

## Revision Information (ไฟล์)

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก — R5 6 Task ที่ยืนยันครบ (ผลลัพธ์ Verify-before-write) |
