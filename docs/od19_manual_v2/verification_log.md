# บันทึกการตรวจสอบระบบจริง — Verification Log

> **ประเภท:** เอกสารสนับสนุน (Supporting Artifact) — ไม่ใช่หนึ่งใน 16 Deliverable แต่เป็นหลักฐานประกอบ Deliverable 10 (Revised Manual Content)
> **สถานะ:** DRAFT r9 · **วันที่:** 2026-12-03 · **ผู้จัดทำ:** AI Agent (Trae)
> **หลักการ:** ทุกข้อความในคู่มือฉบับใหม่ต้องอ้างหลักฐานได้ — บันทึกนี้เก็บ *คำสั่งที่รัน · ผลที่ได้ · ที่มา source · NV ที่ปิด/ยังเปิด*
> **Capability ที่ใช้:** Read (psql read-only + อ่าน source) — **ไม่แตะ DB เขียน / ไม่แตะ instance 8070** จึงไม่ต้องถือ lease ตาม [AGENTS.md](../../AGENTS.md)

---

## 1. สภาพแวดล้อมที่ตรวจ

| รายการ | ค่า | ที่มา |
|---|---|---|
| Database | `odoo19_pdev` | `odoo.conf` → `db_name`, `dbfilter` |
| HTTP port | `8070` | `odoo.conf` → `http_port` |
| Base version | `19.0.1.3` | `ir_module_module` (base) |
| Addons path หลัก | `C:\odoo-dev\od19_release\custom_addons` | `odoo.conf` → `addons_path` |
| วิธีเชื่อมต่อ | `psql -U odoo -h localhost -d odoo19_pdev` (trust auth บน loopback) | `odoo.conf` บรรทัด db_password |
| ตารางที่ใช้ | `ir_module_module`, `ir_ui_menu`, `ir_model_fields`, `ir_model_fields_selection`, `ir_model_data` | — |

> **ข้อจำกัดที่บันทึกไว้:** ไม่พบ credential UI สำหรับล็อกอิน instance 8070 (ดู [access-readiness-checklist.md](../superpowers/programs/odoo19-enterprise/discovery/access-readiness-checklist.md) — Test credentials = Not Started) จึงใช้ read-only psql + อ่าน source แทนการไล่หน้าจอ · **Field label บางรายการที่มาจาก translation (`ir_model_fields.field_description`) จะยืนยันซ้ำเมื่อมี credential**

---

## 2. การตรวจระดับบนสุด (Top-level) — ปิด NV-TOC-03, NV-RTP-01 (ระดับเมนู)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-01 | `SELECT count(*) FROM ir_module_module WHERE name LIKE 'od19\_%' AND state='installed'` | **140 โมดูล `od19_*` ติดตั้งจริง** | NV-TOC-03 |
| V-02 | `SELECT name FROM ir_module_module WHERE name LIKE 'od19\_sc\_%' AND state='installed'` | ครบ 8 ตัว: `od19_sc_core`, `_sc_designer`, `_sc_finance`, `_sc_hr`, `_sc_iso`, `_sc_portal`, `_sc_sd`, `_sc_ta` | NV-TOC-03 |
| V-03 | ตรวจชื่อโมดูล `[NEW]` (asset/service/payment_pull/bring_forward/claim_document/mis_financial_statements/iso_reporting/iso_print_control/user_guide_manual) | ติดตั้งครบทุกตัว | NV-TOC-03 |
| V-04 | `SELECT id, parent_id, name FROM ir_ui_menu WHERE ...` (ระดับบนสุด) | ยืนยันเมนูบนสุดจริง เช่น แชท, TA Service, SD Service Desk, ISO Document Control, HR Service Desk, Finance Service Desk, Billing Requests, ศูนย์เอกสาร, TA Asset Register, System Health, ผู้ช่วย AI, Service Center, การบัญชี, แดชบอร์ด | NV-RTP-01 (ระดับเมนู) |

> **หมายเหตุ:** การนับ 140 = เฉพาะที่ `state='installed'` และชื่อขึ้นต้น `od19_` — เป็นตัวเลข runtime ไม่ใช่ proposed

---

## 3. การตรวจกลุ่มงาน R1 · พนักงานทั่วไป (Employee)

ตรวจจาก **source จริงใน `custom_addons/`** (ตัวเดียวกับที่ instance 8070 โหลดผ่าน `od19_release`) + **เมนูจาก DB**

### 3.1 โมดูลที่เกี่ยวข้อง (R1)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_hr_expense_claim` | หัวใบเบิก + ใบขอทดรอง + เงินสดย่อย | `models/od19_expense_claim.py`, `views/od19_expense_claim_views.xml` |
| `od19_hr_expense_portal` | ทางยื่นใบเบิกฝั่งพนักงาน | เมนูจาก DB id 951, 952 |
| `od19_hr_expense_enhanced` | แท็บยานพาหนะ ("รถของฉัน") | เมนูจาก DB id 961 (parent 370) |
| `od19_meeting_room_booking` | จองห้องประชุม | `views/meeting_room_menus.xml`, `models/meeting_room_booking.py` |
| `od19_helpdesk_extension` | ตั๋ว Helpdesk ภายใน/ขายบริการ | `views/menu_views.xml` |
| `od19_knowledge_enhanced` | องค์ความรู้ (Articles) | `views/knowledge_article_templates.xml`, `models/knowledge_article.py` |
| `od19_announcement` | ประกาศบริษัท | `views/announcement_menus.xml`, `models/announcement.py` |

### 3.2 ใบเบิกค่าใช้จ่าย — `od19.expense.claim`

**ที่มา:** [od19_expense_claim.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_hr_expense_claim/models/od19_expense_claim.py) · [od19_expense_claim_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_hr_expense_claim/views/od19_expense_claim_views.xml)

**สถานะ (`state`)** — ไล่ตรงกับ statusbar:

| ค่า | ป้าย (source) | ความหมายเชิงงาน |
|---|---|---|
| `draft` | Draft | ฉบับร่าง ยังแก้ได้ |
| `submitted` | Submitted | ส่งขออนุมัติแล้ว (3 ชั้นที่หัวใบ) |
| `approved` | Approved | อนุมัติครบทุกชั้น |
| `sent` | Sent to Accounting | พนักงานยืนยันส่งให้ฝ่ายบัญชีแล้ว |
| `posted` | Posted | ฝ่ายบัญชีบันทึกบัญชีแล้ว |
| `paid` | Paid | จ่าย/คืนเงินแล้ว |
| `cleared` | Cleared | เคลียร์ทดรอง/เงินสดย่อยครบ |
| `refused` | Refused | ถูกปฏิเสธ |

**ประเภทใบ (`claim_type`):** `reimbursement` (เบิกคืน) · `advance` (เงินทดรอง) · `petty_cash` (เงินสดย่อย)
**แหล่งที่มา (`claim_source`):** `self_service` (พนักงานเอง) · `on_behalf` (ฝ่ายบัญชีทำแทน)

**ปุ่มบนหัวใบ (source `string=`):**

| ปุ่ม (`name`) | ป้าย | แสดงเมื่อ |
|---|---|---|
| `action_submit` | Submit | `state == 'draft'` |
| `action_send_to_accounting` | ยืนยันส่งบัญชี | `state == 'approved'` |
| `action_post` | Post Journal Entries | `state == 'sent'` + กลุ่ม `account.group_account_manager` |
| `action_pay` | จ่ายเงิน | `claim_type in ('advance','petty_cash')` และ `state == 'approved'` |
| `action_open_clear_wizard` | เคลียร์/คืนเงิน | `claim_type in ('advance','petty_cash')` และ `state == 'paid'` |
| `action_refuse` | Refuse | `state in ('submitted','approved')` |
| `action_reset` | Reset to Draft | `state == 'refused'` |
| (report) | พิมพ์เอกสารเบิก | ทุกสถานะ |

**แท็บรายการ (notebook):** `รายการเบิกทั่วไป` · `ค่าเบี้ยเลี้ยง` · `ค่าเดินทาง (ไมเลจ)` · `ค่าผ่านทาง` · `หมายเหตุ` — เฉพาะแท็บแรก ๆ แสดงเมื่อ `claim_type == 'reimbursement'`

**Validation ที่ source บังคับ (Exception Path):**
- ส่งได้เฉพาะ `draft`; ใบเบิกคืนต้องมีอย่างน้อย 1 บรรทัด + ทุกบรรทัดต้องมี `analytic_distribution`
- เงินทดรองต้อง `payment_mode = company_account` + มี `purpose` + มี `advance_account_id`
- เงินสดย่อยต้อง `claim_source = on_behalf` + มี `cash_fund_id`
- ใบเบิกคืนห้ามผสมวิธีจ่าย (`payment_mode`) ในบรรทัดเดียวกัน

**เมนู (จาก DB + source):** แอป `ค่าใช้จ่าย` (`hr_expense.menu_hr_expense_root`) → ใบเบิกของฉัน (seq 2) · ใบเบิกทั้งหมด (seq 3, กลุ่ม manager) · ใบขอเงินทดรอง (seq 4) · เงินสดย่อย (ฝ่ายบัญชี) (seq 5, กลุ่มบัญชี) · ศูนย์งานฝ่ายบัญชี (Employee Expenses) (seq 6, กลุ่มบัญชี)

> **ข้อสังเกต (NV-R1-01):** พบเมนู "ใบเบิกของฉัน" **ซ้ำ 2 รายการ** ใน DB (id 984 จาก `od19_hr_expense_claim`, id 952 จาก `od19_hr_expense_portal`) — ต้องยืนยันว่าตั้งใจ (ทางเข้า 2 ทาง) หรือควร dedup

### 3.3 จองห้องประชุม — `meeting.room.booking`

**ที่มา:** [meeting_room_booking.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_meeting_room_booking/models/meeting_room_booking.py) · [meeting_room_menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_meeting_room_booking/views/meeting_room_menus.xml)

- **เมนู:** ปฏิทิน (`calendar.mail_menu_calendar`) → Meeting Rooms (กลุ่ม `group_meeting_room_user`) → `Bookings` (seq 10) · `Room Catalog` (seq 20, กลุ่ม `group_meeting_room_manager`)
- **สถานะ (`state`):** `booked` (Booked) · `in_use` (In Use) · `done` (Done) · `cancelled` (Cancelled)
- **ปุ่ม:** `action_start_meeting` (Start Meeting) · `action_complete` (Finish) · `action_cancel` (Cancel Booking) · `action_reopen` (Reopen)
- **Field หลัก:** `room_id`, `organizer_id` (default = ผู้ใช้ปัจจุบัน), `participant_count` (default 2), `start_datetime`, `end_datetime`, `duration_hours` (compute), `purpose` (Agenda), `attendee_summary`, `equipment_request`
- **Validation (Exception Path):** end ต้อง > start (มีทั้ง SQL CHECK และ `@api.constrains`), horizon การจองล่วงหน้า, การทับซ้อนของช่วงเวลา (overlap), ความจุห้อง (capacity)
- **โมเดลห้อง (`meeting.room`):** `availability_state` = available / reserved / in_use; ปุ่ม `action_view_bookings` (stat Bookings)

### 3.4 ตั๋ว Helpdesk — `helpdesk.ticket` (ส่วนขยาย)

**ที่มา:** [menu_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_helpdesk_extension/views/menu_views.xml)

- **เมนูภายใน:** Helpdesk (`helpdesk_mgmt.helpdesk_ticket_main_menu`) → **Internal Helpdesk** (กลุ่ม `group_internal_helpdesk`) → `Internal Tickets` (seq 10) · `My Internal Tickets` (seq 5)
- **เมนูขายบริการ:** Sales (`sale.sale_menu_root`) → **Sales Services** (กลุ่ม `group_sales_service`) → `Service Tickets` (seq 10) · `My Service Tickets` (seq 5)
- **การกรอง:** internal = `team_type = 'internal'`; customer_service = `team_type = 'customer_service'`; "My" เพิ่ม `user_id = uid`
- **โมเดล:** ใช้ `helpdesk.ticket` ของ OCA `helpdesk_mgmt` (ไม่ได้ override โมเดล)

### 3.5 ประกาศ — `announcement`

**ที่มา:** [announcement.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_announcement/models/announcement.py) · [announcement_menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_announcement/views/announcement_menus.xml)

- **เมนู:** แอป **Announcements** (top, seq 75, มี icon) → Announcements
- **ประเภท (`announcement_type`):** `info` (Info) · `warning` (Warning) · `mandatory` (Mandatory)
- **กลุ่มเป้าหมาย (`target_type`):** `company` (Company-wide) · `department` (Department) · `role` (Role)
- **สถานะเผยแพร่:** `published` (Boolean) + `published_date`
- **ปุ่ม:** `action_publish` (Publish) · `action_unpublish` (Unpublish)
- **ฟังก์ชัน:** `action_mark_as_read` (บันทึกรับทราบรายคน → `announcement.read`), `_notify_targets` (แจ้งเตือนเมื่อ warning/mandatory), cron `_cron_unpublish_expired` (เลิกเผยแพร่เมื่อหมดอายุ)
- **Field:** `name`, `body` (Html), `expiry_date`, `author_id` (default = ผู้ใช้), `read_count` (compute)

### 3.6 องค์ความรู้ — `document.page` (ส่วนขยาย)

**ที่มา:** [knowledge_article.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_knowledge_enhanced/models/knowledge_article.py) · [knowledge_article_templates.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_knowledge_enhanced/views/knowledge_article_templates.xml)

- **เมนู:** Knowledge (`document_knowledge.menu_document_root`) → **Articles** — โมดูลขยายจาก OCA `document_knowledge` (ไม่สร้างแอปซ้ำ); `base.group_user` ถูกทำให้ implied `document_knowledge.group_document_user` เพื่อให้พนักงานทุกคนเห็น
- **หมวด (`category`):** `procedure` (Procedure) · `troubleshooting` (Troubleshooting) · `faq` (FAQ) · `general` (General)
- **Field:** `keywords` (ค้นหา), `is_emergency` (Emergency), `ticket_id` (Source Ticket)
- **ฟังก์ชัน:** `action_create_from_ticket` (สร้างบทความจากตั๋วที่แก้แล้ว), `search_emergency` (ค้นบทความฉุกเฉิน)

---

## 4. การตรวจกลุ่มงาน R7 · บัญชี–การเงิน (Accounting–Finance)

ตรวจจาก **source จริงใน `custom_addons/`** (ตัวเดียวกับที่ instance 8070 โหลดผ่าน `od19_release`) + **เมนูจาก DB** · ต่อจากงาน R1 (ปิดสายโซ่งานเงิน T-R1-EXPENSE ⤵ R7)

### 4.1 โมดูลที่เกี่ยวข้อง (R7)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_hr_expense_claim` | ตรวจ/อนุมัติ/ลงบัญชี/จ่ายใบเบิก (ฝ่ายบัญชี) | `models/od19_expense_claim.py`, `views/od19_expense_claim_views.xml` |
| `od19_thai_tax_reports` | ทะเบียนภาษี (VAT/WHT/ภ.พ./ภ.ง.ด.) + หนังสือรับรอง 50 ทวิ | `views/menus.xml`, `wizard/tax_report_wizard.py`, `report/wht_certificate.xml` |
| `od19_accounting_cheque` | วงจรเช็ครับ/เช็คจ่าย | `models/account_cheque.py`, `views/account_cheque_views.xml` |
| `od19_payment_pull` | ดึงบิล/ใบแจ้งหนี้ตั้งใบสำคัญ | `wizards/od19_payment_pull_wizard.py`, `views/od19_payment_pull_views.xml` |

### 4.2 จ่าย/ลงบัญชีใบเบิกค่าใช้จ่าย (ต่อจาก R1)

**ที่มา:** [od19_expense_claim.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_hr_expense_claim/models/od19_expense_claim.py) · [od19_expense_claim_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_hr_expense_claim/views/od19_expense_claim_views.xml)

- **สถานะ:** ไล่ต่อจาก R1 — `Approved → Sent to Accounting (sent) → Posted → Paid → Cleared` + `Refused → (Reset) Draft`
- **ปุ่มฝั่งบัญชี:** `action_post` (Post Journal Entries, กลุ่ม `account.group_account_manager`) · `action_pay` (**จ่ายเงิน**) · `action_open_clear_wizard` (**เคลียร์/คืนเงิน**)

### 4.3 ภาษีหัก ณ ที่จ่าย — ทะเบียน + หนังสือรับรอง

**ที่มา:** [menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/views/menus.xml) · [tax_report_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/wizard/tax_report_wizard.py) · [wht_certificate.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/report/wht_certificate.xml) · [account_withholding_tax.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/models/account_withholding_tax.py)

- **เมนู:** `Thai Tax Reports` (id 410, seq 30) ใต้ `Reporting/การรายงาน` (id 155) → `Accounting/การบัญชี` (id 132)
- **รายการย่อยที่ยืนยัน:** VAT Sales/Purchase Register · WHT Register · PP30 · PP36 · PND3 · PND53 · PND54 · NPAE · SBC3 · PP40 SBT · PND50 · PND51 · e-Withholding Tax · Deferred Tax · Stamp Duty (Register/Rates/Report)
- **วิซาร์ด:** `thai.tax.report.wizard` — `date_from`, `date_to`, `company_id`, `report_type` (14 ค่า); `action_print()` map report_type → report action
- **WHT Certificate:** model `withholding.tax.cert`; รายงาน `wht_certificate_document` (qweb-pdf) — ผู้จ่าย/ผู้รับเป็น bilingual (ไทย/อังกฤษ) ตามมาตรา 50 ทวิ; แบบ `income_tax_form` รองรับ pnd1/pnd2/pnd3/pnd3a/pnd53 **และ pnd54** (selection_add by OD19)
- **ฟิลด์ส่วนขยายบนบิล:** `od19_vat_deductible` (boolean_toggle บนบรรทัดสินค้า) · `od19_tax_invoice_doc_type`

### 4.4 เช็ครับ / เช็คจ่าย — `account.cheque`

**ที่มา:** [account_cheque.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_cheque/models/account_cheque.py) · [account_cheque_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_cheque/views/account_cheque_views.xml)

- **เมนู:** `Cheques` (id 407, seq 11) ใต้ `Treasury/เงินสดและเงินทดรอง` (id 954) → `Accounting/การบัญชี` (id 132) · `Cheque Books` (id 408) ใต้ `Configuration`
- **สถานะ (`state`) 9 ค่า:** `available → draft → confirmed → to_pay → deposited → cleared → paid` + `bounced` / `cancelled`
- **ประเภท (`cheque_type`):** customer / supplier
- **ปุ่ม (12):** Confirm · Register Payment · To Pay · Deposit · Clear · Mark Paid · Bounce · Cancel · Back to Available · Reset to Draft · Reconcile · Print Cheque
- **Validation ที่ source บังคับ:** "Cheque amount cannot be negative." · "Cheque amount must be greater than zero." · "Due date must be after or equal to cheque date." · "Cheque number %s already exists in this book." · ต้องตั้ง Cheque Received/Paid Account
- **ออกบัญชีอัตโนมัติ:** `_create_cheque_move` (รับ/ออก) + `_deposit_through_payment` (ฝาก/กระทบยอด); `_reverse_cheque_moves` เมื่อ Bounce/Cancel

### 4.5 ดึงเอกสารตั้งใบสำคัญ — `od19.payment.pull.wizard`

**ที่มา:** [od19_payment_pull_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_payment_pull/wizards/od19_payment_pull_wizard.py) · [od19_payment_pull_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_payment_pull/views/od19_payment_pull_views.xml)

- **วิซาร์ด:** `payment_type` (outbound/inbound) · `partner_id` · `date_from`/`date_to` · `only_overdue` · `include_refunds` · `journal_id` · `payment_date` · `group_by_partner` · `line_ids.amount_to_pay` · `selected_count`/`selected_amount`/`planned_voucher_count`
- **ปุ่ม:** `action_pull` — **"ดึงรายการ & สร้างใบสำคัญ / Pull & Create"** → สร้าง `account.payment` สถานะ **ร่าง** (`od19_prepare_payment=True`) แล้วเปิดลิสต์
- **Validation (bilingual):** "กรุณาเลือกรายการเอกสารอย่างน้อย 1 รายการ / Please select at least one document." · "ยอดจ่ายของเอกสาร … ต้องมากกว่า 0" · "ยอดจ่ายของเอกสาร … เกินยอดค้างชำระ"
- **UI:** ทะเบียนใบสำคัญปิดปุ่ม **New** (`view_od19_payment_pull_tree_pull` create=false) เปิดผ่านวิซาร์ดแทน

### 4.6 ใบเพิ่มหนี้ / ใบลดหนี้ / Remaster — `od19_accounting_dncn`

**ที่มา:** [account_move.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_dncn/models/account_move.py) · [account_move_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_dncn/views/account_move_views.xml) · [dncn_reason_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_dncn/views/dncn_reason_views.xml)

- **Field ใหม่:** `dncn` (dn / cn / re) · `parent_id` / `child_ids` · `reason_id` · `remark` · `partner_tax_name` · `partner_branch_code`
- **ปุ่มบนใบแจ้งหนี้:** `action_create_debit_note` (Debit Note) · `action_create_credit_note` (Credit Note) · `action_remaster_invoice` (Remaster) — แสดงเมื่อ `state=='posted' and not dncn`; stat `action_view_parent`; **ซ่อน `action_reverse` เดิมของ Odoo**
- **Validation:** Post โดยไม่มีเหตุผล → "Please select a reason before posting this …" · posted แล้วเหตุผลหาย → "A reason is required for … documents."
- **กระทบยอด:** ใบลดหนี้ (`dncn='cn'`) เรียก `_od19_reconcile_with_parent()` หลัง Post (จับคู่ลูกหนี้/เจ้าหนี้กับใบต้นทาง; ข้ามเงียบหากไม่มี parent/คนละคู่ค้า/ไม่ posted)
- **โมเดลเหตุผล:** `account.move.dncn.reason` (name/description/active)
- **เมนู (DB):** `DN/CN Reasons` (id 409, seq 50) ใต้ `Configuration/การกำหนดค่า` (id 162) → `Accounting/การบัญชี` (id 132)

### 4.7 e-Tax Invoice / e-Receipt — `od19_etax_invoice`

**ที่มา:** [etax_document.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/models/etax_document.py) · [etax_submission.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/models/etax_submission.py) · [account_move.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/models/account_move.py) · [menu_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/views/menu_views.xml) · [etax_document_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/views/etax_document_views.xml) · [namespaces.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_etax_invoice/lib/namespaces.py)

- **มาตรฐาน:** ETDA ขมธอ.3-2560 (UN/CEFACT CII 9.1 profile); `GUIDELINE_ID = "ER3-2560"`
- **โมเดล:** `od19.etax.document` (state draft/generated/signed/cancelled) · `od19.etax.submission` (state draft/accepted/rejected/failed; channel mock/live) · `od19.etax.certificate`
- **ประเภทเอกสาร (`DOCUMENT_TYPES`):** tax_invoice(388) · receipt(T01) · abbreviated_tax_invoice(T05) · invoice(380) · debit_credit_note(81) · cancellation_note(T07)
- **ปุ่มบนใบแจ้งหนี้:** `action_od19_create_etax_document` (Create e-Tax Document) · `action_od19_view_etax_documents` (stat "e-Tax") · ปุ่ม **Import Purchase e-Tax** (ใบซื้อ)
- **ปุ่มบนเอกสาร:** Generate XML · Sign · Generate PDF · Print · Submit to RD · Cancel Document · Reset to Draft
- **Validation:** ต้อง posted ก่อน Sign · signed แก้ไม่ได้ (regenerate/cancel/reset) · ต้องมี certificate · XML ต้องผ่าน Schema ETDA · unique (name, document_type, company) · นำส่งเฉพาะ signed · submission ที่ accepted นำส่งซ้ำไม่ได้ · Submission: `action_retry`, `action_export_batch` (ZIP + manifest.txt)
- **เมนู (DB):** `e-Tax Invoice` (id 744, seq 15) ใต้ `Accounting/การบัญชี` (id 132) → `e-Tax Documents` (745) · `Import Purchase e-Tax` (928); ตาม source: + `Signing Certificates` · `RD Submissions` (กลุ่ม `account.group_account_invoice`)

### 4.8 รายงานภาษีมูลค่าเพิ่ม ภ.พ.30 / ภ.พ.36 + สมุดทะเบียนภาษี — `od19_thai_tax_reports`

**ที่มา:** [tax_report_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/wizard/tax_report_wizard.py) · [menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/views/menus.xml) · [pp30_register.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/report/pp30_register.py) · [pp36_register.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_thai_tax_reports/report/pp36_register.py)

- **โมเดลวิซาร์ด:** `thai.tax.report.wizard` — Field: `date_from` · `date_to` · `company_id` · `report_type`; ไม่มี ValidationError
- **ประเภทเอกสาร (`report_map`, 14 ตัวเลือก):** vat_sales · vat_purchase (สมุดทะเบียนภาษีขาย/ซื้อ) · wht · pp30 · pp36 · pnd3 · pnd53 · pnd54 · pnd50 · pnd51 · npae · sbc3 · sbt_pp40 · stamp_duty
- **ปุ่มวิซาร์ด:** `action_print` (Print) · Cancel
- **ใบแนบ ภ.พ.30** (`action_pp30_register`, qweb-pdf) — 3 ส่วน: ภาษีขาย · ภาษีซื้อ (แยกหักได้/หักไม่ได้) · สรุปภาษีที่ต้องชำระหรือยกไปเครดิต
- **ใบแนบ ภ.พ.36** (`action_pp36_register`, qweb-pdf) — reverse charge จาก `in_invoice` (ภาษีซื้อที่ต้องเสียเอง); อ้างกลุ่มภาษี `tax_group_vat_pp36`
- **`account.withholding_tax`:** `selection_add ("pnd54","PND54")`
- **เมนู (DB):** `Thai Tax Reports` (id 410, seq 30) ใต้ `Reporting/การรายงาน` (id 155) → `Accounting/การบัญชี` (id 132); รายการย่อย 16 ตัว (id 411, 412, 413, 780, 782, 783, 784, 785, 786, 787, 788, 789, 790, 794, 795, 927); ภ.พ.30 = id 927 · ภ.พ.36 = id 780; อ้างไม่มี `groups=` (ใช้สิทธิ์ตาม parent)

### 4.9 เงินรับ/จ่ายล่วงหน้า · มัดจำ · เงินประกัน — `od19_accounting_advance`

**ที่มา:** [account_advance.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_advance/models/account_advance.py) · [ir_sequence_data.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_advance/data/ir_sequence_data.xml)

- **โมเดล:** `account.advance` (mail.thread + activity.mixin)
- **Field:** `name` · `advance_type` (customer/supplier) · `od19_advance_kind` (deposit/security/prepayment) · `partner_id` · `amount` · `used_amount` (computed+stored) · `remaining_amount` (computed+stored) · `currency_id` · `date` · `state` (draft/posted/reconciled/cancel) · `move_id` · `advance_account_id` · `journal_id` · `note` · `od19_tax_id` · `od19_tax_amount` · `od19_total_amount` · `od19_wht_tax_id` · `od19_wht_amount`
- **ปุ่ม (4):** Post บันทึกบัญชี · Reconcile กระทบยอด · Cancel ยกเลิก · Reset to Draft กลับเป็นฉบับร่าง
- **Validation (8 รายการ, ข้อความอังกฤษล้วน):** ตรวจยอด/คู่ค้า/บัญชี/รายการที่ Already posted — เช่น port ไม่อนุญาตให้แก้, กระทบยอดเกินยอดคงเหลือ ฯลฯ
- **Sequence:** code `account.advance` · prefix `ADV/%(year)s/` · padding 5 → ตัวอย่างรหัส `ADV/2026/00001`
- **เมนู (DB):** `Advance Payments` (id 396) ใต้ `Accounting/การบัญชี` (id 132)

### 4.10 เตรียมการจ่ายเงิน (Prepare Payments) — `od19_accounting_prepayment`

**ที่มา:** [od19_prepayment_security.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_prepayment/security/od19_prepayment_security.xml) · inherit `account.payment` / `account.move` / `purchase.order`

- **ไม่มีโมเดลใหม่:** inherit `account.payment` (เพิ่ม `od19_prepayment_id` · `od19_prepayment_bill_type` · `od19_prepayment_count`) · `account.move` · `purchase.order`
- **กลุ่มสิทธิ์:** `group_od19_prepayment` "Prepare Payments" — implied by `account.group_account_manager` / `base.group_system`; implied `account.group_account_invoice`
- **ปุ่ม (2):** `action_od19_register_payment` (Register Payment) · `action_od19_open_prepayments` (stat เปิดรายการ Prepare Payments)
- **Validation (1):** `UserError` — "The selected Prepare Payment has no posted invoice to pay."
- **ใช้โมเดล OCA `account.billing`** (ยืนยัน DB): `bill_type` = out_invoice/in_invoice · `state` = draft/cancel/billed · field name/partner_id/date(Billing Date)/state/amount_total
- **เมนู (DB):** `Prepare Payments` (id 763) ใต้ `Vendors/ผู้จำหน่าย` (id 140) → `Accounting/การบัญชี` (id 132)
- **[NV]:** ป้ายปุ่ม confirm ของ OCA `account.billing` ยังไม่ยืนยันจากหน้าจอ

### 4.11 เงินสดย่อย (Petty Cash) — `od19_accounting_petty_cash`

**ที่มา:** [petty_cash_fund.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_petty_cash/models/petty_cash_fund.py) · [petty_cash_transaction.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_petty_cash/models/petty_cash_transaction.py) · [payment_certificate_report.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_petty_cash/report/payment_certificate_report.xml)

- **โมเดลกองทุน:** `petty.cash.fund` — `name` · `account_id` (บัญชีประเภท asset_cash) · `amount` · `currency_id` · `balance` (computed+stored) · `state` (active/inactive) · `transaction_ids`; ปุ่ม 2 (`activate` / `deactivate`)
- **โมเดลรายการ:** `petty.cash.transaction` (mail.thread + activity.mixin) — `fund_id` · `name` (Description) · `amount` · `currency_id` (related) · `transaction_type` (expense/replenishment) · `expense_account_id` · `date` · `state` (draft/posted/cancelled) · `move_id` · `journal_id` · `note` · `od19_document_type` (tax_invoice/receipt/payment_certificate) · `od19_certificate_number` · `od19_payee_name` · `od19_vat_creditable` (computed); ปุ่ม 5
- **Validation (5 รายการ):** ตรวจยอดเงินคงเหลือ/บัญชีค่าใช้จ่าย/สถานะกองทุน/เอกสาร
- **รายงาน:** `action_report_payment_certificate` (template `payment_certificate_document`, qweb-pdf) — ใบรับรองการจ่ายเงิน (ใช้เป็นหลักฐานทดรอง)
- **เมนู (DB):** `Petty Cash` (id 400) ใต้ `Treasury/เงินสดและเงินทดรอง` (id 954) → `Accounting/การบัญชี` (id 132); รายการย่อย `Funds` (401) · `Transactions` (402)

### 4.12 หนี้สงสัยจะสูญ — `od19_accounting_doubtful_debt`

**ที่มา:** [od19_doubtful_debt_aging.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/models/od19_doubtful_debt_aging.py) · [od19_doubtful_debt_provision.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/models/od19_doubtful_debt_provision.py) · [od19_doubtful_debt_writeoff.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/models/od19_doubtful_debt_writeoff.py) · [od19_writeoff_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/wizard/od19_writeoff_wizard.py) · [menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/views/menus.xml) · [doubtful_debt_reports.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_doubtful_debt/report/doubtful_debt_reports.xml)

- **โมเดลใหม่:** `od19.doubtful.debt.aging.line` (ช่วงอายุหนี้) · `od19.doubtful.debt.provision` (+line) · `od19.doubtful.debt.writeoff` (+line, mail.thread+activity) · `od19.doubtful.debt.writeoff.wizard` (+line)
- **Field หลัก (provision):** date · journal_id · expense_account_id ("Doubtful Debt Expense") · allowance_account_id · line_ids · state (draft/posted/cancelled) · total_balance/total_provision_amount (computed)
- **Field หลัก (writeoff):** date · journal_id · expense_account_id ("Bad Debt Expense") · partner_id · reason (บังคับ) · reference · state (draft/approved/posted/cancelled) · approver_id · approval_date · evidence_count (computed) · total_amount
- **ปุ่ม Provision:** Compute (`action_compute`) · Post (`action_post`) · Journal Entry (`action_view_move`) · Print (report) · Cancel · Reset to Draft
- **ปุ่ม Write-off:** Approve (`action_approve`, groups=`account.group_account_manager`) · Write Off (`action_post`) · Journal Entry · Print · Cancel · Reset to Draft
- **Validation (สรุป):** aging — from_days ≥ 0 · to_days ≥ from_days · rate 0–100; provision post ต้องมีรายการ+ยอด ≠ 0; write-off ต้อง state=approved + **ต้องมีหลักฐานแนบ (evidence_count > 0)** + ยอด ≠ 0; Approve เฉพาะ `account.group_account_manager`
- **State:** provision draft→posted ; write-off draft→approved→posted (+cancelled ↔ draft)
- **Reports:** `action_report_od19_doubtful_debt_provision` · `action_report_od19_doubtful_debt_writeoff` (qweb-pdf, มีช่องลงนาม Prepared/Checked/Approved)
- **เมนู (DB):** `Doubtful Debt/หนี้สงสัยจะสูญ` (id 912, seq 140) ใต้ `Customers/ลูกค้า` (id 134) → `Accounting/การบัญชี` (id 132); ย่อย `ตั้งค่าเผื่อหนี้สงสัยจะสูญ` (id 913) · `ตัดหนี้สูญ` (id 914) · `ช่วงอายุหนี้ (Aging Buckets)` (id 915, ใต้ Configuration id 162, กลุ่ม `account.group_account_manager`)

### 4.13 จำหน่าย/ย้อนกลับสินทรัพย์ — `od19_asset_disposal`

**ที่มา:** [account_asset.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_asset_disposal/models/account_asset.py) · [account_move.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_asset_disposal/models/account_move.py) · [account_asset_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_asset_disposal/views/account_asset_views.xml)

- **Depends:** `account_asset_management` (OCA); ไม่มี model ใหม่ — inherit `account.asset` · `account.move` · `account.move.line`
- **State ใหม่:** `disposed` (Disposed) เพิ่มเข้า `account.asset.state` (ondelete → set open)
- **Field ใหม่ (asset):** od19_additional_bill_ids · od19_supporting_move_ids · od19_disposal_date (ro) · od19_disposal_reason · od19_disposal_move_id (ro)
- **Field ใหม่ (move.line):** od19_target_asset_id ("Merge into Asset")
- **ปุ่ม:** Dispose (`action_dispose`, groups=`account.group_account_manager`, แสดงเมื่อ state open/close) · Revert Disposal (`action_revert_disposal`, groups=`account.group_account_manager`, แสดงเมื่อ state disposed) · Open Additional Documents (`action_open_additional_bills`) · Open Supporting Documents (`action_open_supporting_documents`)
- **Validation (สรุป):** Dispose ต้อง state open/close + ต้องมี Residual Value Account บน profile; Revert ต้อง state disposed + มี disposal move; Merge ต้อง company ตรง + สถานะ draft/open + ยังไม่มีค่าเสื่อม posted; source document ห้ามเลือกซ้ำเป็น additional document
- **ไม่เพิ่มเมนูใหม่** — ใช้เมนู Assets ของ OCA; ผู้ใช้เข้าทาง `Accounting → Assets (id 449) → Assets (450)`
- **Cron:** "Asset Management: Safe Depreciation (OD19)" (รายเดือน, savepoint ต่อสินทรัพย์)

### 4.14 ปิดงานดำเนินงาน (Operational Closure) — `od19_accounting_operational_closure`

**ที่มา:** [account_move.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_operational_closure/models/account_move.py) · [purchase_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_operational_closure/models/purchase_order.py) · [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_operational_closure/models/sale_order.py) · [purchase_order_line.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_operational_closure/models/purchase_order_line.py)

- **Depends:** `account`, `sale_management`, `od19_purchase_procurement_core`, `od19_sales_billing_evidence`, `od19_accounting_payment_voucher_reports`
- **ไม่มีโมเดลใหม่** — เพิ่มฟิลด์บน `account.move` · `sale.order` · `purchase.order` · `purchase.order.line`
- **Field (`account.move`):** `od19_operational_flow` (customer/vendor/other) · `od19_operational_closure_state` (draft/posted/partially_paid/paid) · `od19_source_document` (compute+store+readonly, = invoice_origin | ref | name)
- **Field (`purchase.order`):** `od19_vendor_bill_closure_state` — 6 สถานะไล่: waiting_commitment → waiting_service_acceptance → ready_to_bill → billed → partially_paid → paid
- **Field (`sale.order`):** `od19_invoice_closure_state` (5 สถานะ) · `od19_customer_invoice_count`
- **Field (`purchase.order.line`):** `od19_service_acceptance_required` · `od19_service_accepted` · ปุ่ม `action_od19_accept_service`
- **Validation (Exception Path):** เขียน `od19_service_accepted` ตรง ๆ ไม่ได้ → raise `UserError`; แก้ราคา/จำนวน → reset acceptance เป็น False
- **ไม่เพิ่มเมนูใหม่** — manifest `data` มีแค่ 3 view (ยืนยันว่าไม่มี `ir.ui.menu`); ผู้ใช้เข้าผ่านใบแจ้งหนี้/ใบสั่งซื้อ/ใบสั่งขายโดยตรง

### 4.15 ยกยอดปิดงวด (Bring Forward) — `od19_accounting_bring_forward`

**ที่มา:** [od19_bring_forward.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_bring_forward/models/od19_bring_forward.py) · [ir_sequence_data.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_bring_forward/data/ir_sequence_data.xml) · [res_config_settings.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_bring_forward/models/res_config_settings.py)

- **โมเดลใหม่:** `od19.bring.forward` (+ `od19.bring.forward.line`)
- **Field (run):** `doc_no` (run `account.bring.forward`) · `name` · `remark` · `date` · `journal_id` (default = `company.bring_forward_journal_id`) · `mode` (manual/auto) · `date_from`/`date_to` · `line_ids` · `state` (draft/computed/posted/cancelled) · `company_id` · `move_id` · **9 one2many** (stock.quant, account.move ×4 types, account.payment ×2, account.asset)
- **Field (line):** `account_id` · `target_total_debit` / `compute_debit` / `difference_debit` (= target − compute) และคู่ credit · `is_create_manual`
- **ปุ่ม (3):** `action_gather` (Gather Documents — เฉพาะ mode auto) · `action_compute` (Compute/Recompute) · `action_post` (Post, มี confirm dialog)
- **Validation:** `_check_period` (date_from ≤ date_to) · `_validate_compute` (เอกสารต้อง posted/cancel) · `_validate_post` (Target ≥ Compute · เดบิต = เครดิต · มีข้อมูล)
- **Security:** multi-company rule (global)
- **ตั้งค่า:** `res.company.bring_forward_journal_id` (domain type=general) + setting "Bring Forward Journal (สมุดรายวัน)" ใต้แอป `account`
- **เมนู (DB):** `Bring Forward` (id 1013, parent 150 `Closing/ปิด`, seq 10) = `od19_accounting_bring_forward.menu_od19_bring_forward` (groups `account.group_account_user`)

### 4.16 รายงานปิดงานบัญชี + Finance Control Board — `od19_accounting_reporting`

**ที่มา:** [od19_report_accounting_operational_closure.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_reporting/models/od19_report_accounting_operational_closure.py) · [account_menu_overrides.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_reporting/views/account_menu_overrides.xml) · [finance_control_dashboard_data.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_reporting/data/finance_control_dashboard_data.xml) · [reporting_security.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_reporting/security/reporting_security.xml)

- **โมเดลใหม่:** `od19.report.accounting.operational.closure` (`_auto=False` — SQL view) · Field: `metric_key` · `metric_label` · `company_id` · `item_count` · `total_amount`
- **8 ตัวชี้วัด:** billable_backlog · open_receivable · overdue_receivable · open_payable · due_payable · cash_application_status · unreconciled_customer_items · unreconciled_vendor_items
- **Security:** `account.group_account_manager` **implies** `account.group_account_user` (แก้ hierarchy) + company rule
- **Menu Override:** เปลี่ยนชื่อ root app → `Accounting` (TH `การบัญชี`), แอปย่อย → `Accounting Entries` (TH `รายการบัญชี`), Configuration seq 99; override ป้ายแอป Settings
- **แดชบอร์ด:** `dashboard_finance_control` + **12 widgets** + **3 sources** (`account.move.line`, `account.cheque`, `petty.cash.transaction`) + client action (tag `od19_dashboard.builder`)
- **เมนู (DB):** `Accounting Operational Closure` (id 296, parent 155 `Reporting/การรายงาน`, seq 7) = `od19_accounting_reporting.menu_od19_accounting_operational_closure_report` · `Finance Control Board` (id 737, parent 953 `Dashboards/แดชบอร์ด`, seq 1) = `od19_accounting_reporting.menu_od19_finance_control_dashboard`

### 4.17 งบการเงิน MIS (Balance Sheet / P&L / Cash Flow) — `od19_mis_financial_statements`

**ที่มา:** `custom_addons/od19_mis_financial_statements/data/*.xml` (mis.report · instance · budget · styles) · migrations `post-migrate`

- **Data-only module** — **ไม่มี Python / view / menu เอง**; depends `mis_builder`, `mis_builder_budget`, `account`
- **mis.report (3):** Balance Sheet (DB id 6) · Profit & Loss (DB id 7) · Cash Flow (DB id 9)
- **mis.report.instance (4):** BS (id 4) · PL (id 5) · CF (id 7) · Budget vs Actual (id 8)
- **เพิ่ม:** budget + styles + 2 migrations (post-migrate)
- **เมนู:** มาจาก OCA — `mis_builder` (DB id 803/804/805/806/808) และ `mis_builder_budget` (DB id 1022/1023) — โมดูลนี้ไม่สร้างเมนูเอง
- **ข้อสังเกต:** ต้องมี credential UI เพื่อยืนยันเลย์เอาต์/ป้าย instance ที่แสดงจริง [NV]

### 4.18 รายงานเงินเข้า (Money In Analysis) — `od19_accounting_money_in_report`

**ที่มา:** [od19_money_in_report_run.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_money_in_report/models/od19_money_in_report_run.py) · [od19_money_in_report_line.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_money_in_report/models/od19_money_in_report_line.py) · [od19_money_in_report_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_money_in_report/wizard/od19_money_in_report_wizard.py) · [money_in_report_security.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_accounting_money_in_report/security/money_in_report_security.xml)

- **โมเดลใหม่:** `od19.money.in.report.run` (mail.thread + activity) · `od19.money.in.report.line` · `od19.money.in.report.builder` (AbstractModel) · wizard `od19.money.in.report.wizard` · `report_xlsx`
- **Field (run):** `name` · `company_id` · `date_from`/`date_to` · `phase` (phase1_invoice_based / phase2_cash_invoice_based) · `generated_by`/`generated_at` · `status` (draft/done) · `notes` · filters · `line_ids`
- **Field (line):** `recognition_mode` (invoice_proxy / cash_based) · `recognized_amount`/`cost`/`profit`/`margin` · `paid`/`refund`/`net_cash` · cycle dates
- **ปุ่ม (run):** `action_open_lines` (Open Analysis) · `action_export_xlsx` (Export XLSX)
- **Validation:** wizard จำกัด date range + preview counts · `action_generate_report` raise `UserError` ถ้าไม่มีบรรทัด · `write()` ล็อก snapshot เมื่อ done + **ห้ามย้อน status**
- **Security:** multi-company rules (`active=False`)
- **เมนู (DB):** `Money In Analysis` (id 326, parent 155 `Reporting/การรายงาน`, seq 210) — ย่อย: Generate Report (327) · Report Runs (328) · Analysis Lines (329)

---

## 5. การตรวจกลุ่มงาน R3 · ฝ่ายขาย (Sales)

ตรวจจาก **source จริงใน `custom_addons/`** (ตัวเดียวกับที่ instance 8070 โหลดผ่าน `od19_release`) + **เมนูจาก DB** · ต่อจากงาน R7 (ปิดสายโซ่งานขาย T-R3-* → R7 วางบิล)
> **ข้อสังเกตสำคัญ:** โมดูล `od19_sales_stamp_report` **ไม่มีใน `custom_addons/` (dev)** — อยู่เฉพาะที่ `C:\odoo-dev\od19_release\custom_addons` (ใช้ source จาก release path)

### 5.1 โมดูลที่เกี่ยวข้อง (R3)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_sales_customer_risk_gate` | ตรวจวงเงินเครดิต/บัญชีดำ + Gate บน sale/purchase order | `models/res_partner.py`, `models/sale_order.py`, `models/od19_credit_gate_event.py`, `views/res_partner_views.xml` |
| `od19_sale_terms` | แม่แบบเงื่อนไขการขาย 7 ประเภท | `models/sale_term_template.py`, `models/sale_order.py`, `views/sale_order_views.xml` |
| `od19_sales_oca_bridge_workflow` | Tier Validation ใบสั่งขาย 2 ชั้น | `models/sale_order_bridge.py`, `models/res_company.py` |
| `od19_sales_confirm_stamp` | แท็บ Stamp + ตรา CONFIRMED | `views/sale_order_views.xml` |
| `od19_sales_contract_core` | สัญญาขายหลัก + Billing/Revenue Schedule | `models/sales_contract.py`, `models/sale_order.py`, `views/sales_contract_views.xml` |
| `od19_sales_billing_evidence` | หลักฐานการเรียกเก็บเงิน (gate วางบิล) | `models/billing_evidence.py`, `models/sale_order.py` |
| `od19_sales_retention` | เงินประกันผลงาน (retention) | `models/sales_retention.py`, `views/sales_retention_views.xml` |
| `od19_sales_project_context` | ผูกโครงการ + วิเคราะห์ต้นทุน/กำไร | `models/sale_order.py`, `models/sale_order_pnl_analysis.py`, `views/sale_order_views.xml` |
| `od19_sales_reporting` | รายงาน Project Revenue / Repeat Business | `models/report_sales_project_revenue.py`, `models/report_repeat_business.py` |
| `od19_sales_stamp_report` | Stamp Date Analysis (SQL view) + wizard PDF/Excel | `models/sales_stamp_report.py`, `wizard/sales_stamp_report_wizard.py` |
| `od19_ui_defaults` | **reparent** เมนูเข้า "Contracts / สัญญา" | `models/ir_ui_menu.py` |

### 5.2 ตรวจวงเงินเครดิต / บัญชีดำ — `od19_sales_customer_risk_gate`

**ที่มา:** [res_partner.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_customer_risk_gate/models/res_partner.py) · [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_customer_risk_gate/models/sale_order.py) · [od19_credit_gate_event.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_customer_risk_gate/models/od19_credit_gate_event.py) · [res_partner_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_customer_risk_gate/views/res_partner_views.xml) · [od19_credit_gate_security.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_customer_risk_gate/security/od19_credit_gate_security.xml)

- **สถานะคำขอ (`od19_credit_request_state`):** not_requested / pending / approved / rejected
- **บัญชีดำ (`od19_blacklist_status`):** normal / blacklisted
- **กลุ่มสิทธิ์:** `group_od19_credit_reviewer` "Credit Reviewer" (implied `base.group_user` + `base.group_partner_manager`; implied_by `account.group_account_manager`)
- **Protected fields** (แก้ได้เฉพาะ reviewer): `od19_blacklist_status`, `od19_blacklist_reason`, `od19_credit_request_state`, `od19_credit_review_date`, `od19_credit_limit_amount`, `od19_credit_expiry_date`, `od19_credit_aging_hold_enabled`
- **ปุ่ม (res.partner):** `action_od19_request_credit` · `action_od19_approve_credit` · `action_od19_reject_credit` · `action_od19_set_blacklist` · `action_od19_clear_blacklist` · `action_od19_recheck_credit_aging`
- **Gate (sale.order):** `_od19_check_customer_gate(stage)` — 4 เงื่อนไข (blacklist / credit not approved / credit_hold / insufficient) ที่ stage quotation_create · quotation_write · order_confirm
- **Validation (verbatim):** "Only credit reviewers can modify customer risk fields." · "Only credit reviewers can approve or reject credit requests." · "Credit request must be in 'Pending Review' state." · "Please fill in the review note before deciding." · "Only credit reviewers can manage the blacklist." · "A blacklist reason is required before blacklisting." + 4 ข้อความ Gate ("Blacklist: customer %s ..." ฯลฯ)
- **KPI:** `od19_credit_gate_kpis` (pending_count, pending_avg_age_days, rejected_count, blocked_blacklist_count, blocked_credit_count)
- **โมเดลเหตุการณ์:** `od19.credit.gate.event` (partner_id, user_id, company_id, reason_code=blacklist/credit/credit_hold, stage, order_ref)
- **เมนู (DB):** `Credit Gate/การควบคุมวงเงินสินเชื่อ` (id 298, parent 206, seq 60); ย่อย `Blocked Documents/เอกสารที่ถูกระงับ` (299) · `Credit Pending/รออนุมัติวงเงินสินเชื่อ` (300)

### 5.3 เงื่อนไขการขาย — `od19_sale_terms`

**ที่มา:** [sale_term_template.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sale_terms/models/sale_term_template.py) · [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sale_terms/models/sale_order.py) · [sale_order_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sale_terms/views/sale_order_views.xml) · [sale_term_template_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sale_terms/views/sale_term_template_views.xml)

- **โมเดลแม่แบบ:** `od19.sale.term.template` — `name` (required) · `term_type` (selection 7, required+index) · `content` · `active` · `note`; constraint `_name_type_unique`
- **term_type 7 ค่า:** price · delivery · payment_product · payment_engineering · validity · warranty · credit (labels เป็น **bilingual ฝังใน source** — ต้องยืนยันป้ายที่หน้าจอ)
- **7 M2O บน sale.order:** `od19_price_term_id` · `od19_delivery_term_id` · `od19_payment_product_term_id` · `od19_payment_engineering_term_id` · `od19_validity_term_id` · `od19_warranty_term_id` · `od19_credit_term_id` (tracking + domain ตาม term_type)
- **ฟิลด์รวม:** `od19_terms_text` (compute) — join content เรียง price→…→credit ด้วย "\n\n"
- **แท็บบน sale.order:** page "Terms" (`od19_terms`) + group "Combined Terms Preview"
- **Validation (verbatim):** "A template with the same name and term type already exists."
- **เมนู (DB):** `Sale Term Templates` (id 662, parent 211 Configuration, seq 90)

### 5.4 ขออนุมัติใบสั่งขาย — `od19_sales_oca_bridge_workflow`

**ที่มา:** [sale_order_bridge.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_oca_bridge_workflow/models/sale_order_bridge.py) · [res_company.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_oca_bridge_workflow/models/res_company.py)

- **State เพิ่ม:** `state` selection_add `("waiting_approval", "Waiting Approval")` (ondelete set default)
- **เกณฑ์บริษัท:** `od19_so_manager_approval_threshold` (default 1,000,000) · `od19_so_director_approval_threshold` (default 10,000,000)
- **Tier:** `Sale Order Approval (Sales Manager)` (≥ manager, < director, `sales_team.group_sale_manager`, seq 10) · `Sale Order Approval (Sales Director)` (≥ director, `od19_sales_oca_bridge_workflow.group_sale_director`, seq 20)
- **Bridge-ready compute:** `od19_delivery_state_bridge_ready` · `od19_revision_bridge_ready` · `od19_exception_bridge_ready` · `od19_blanket_bridge_ready` · `od19_requires_tier_validation` · `od19_invoice_plan_mode` (none/event/schedule)
- **Validation (verbatim):** "This sale order is waiting for tier validation before it can be confirmed."
- **ไม่มีเมนู** — ทำงานผ่านปุ่ม/state บน sale.order
- **[NV]:** ป้ายปุ่ม Approve/Reject ของ widget OCA `base_tier_validation` ที่แสดงจริง

### 5.5 ยืนยันคำสั่งขาย (Stamp) — `od19_sales_confirm_stamp`

**ที่มา:** [sale_order_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_confirm_stamp/views/sale_order_views.xml)

- **แท็บ:** page "Stamp" (`od19_stamp_page`) — group "Confirmed Stamp" (stamp_date · stamp_code · commitment_date · confirmed_by_id readonly · od19_project_id readonly) + group "Stamp Data Source" (alert-info: SIGN/DATE/DELIVERY ON/JOB/CODE; alert-warning: กล่อง CONFIRMED แดงแสดงเมื่อ confirmed + มี Stamp Date)
- **ไม่มีเมนู** — เข้าผ่านแท็บบน sale.order
- **[NV]:** ตำแหน่ง/ป้าย action "Print Quotation (with Stamp)" ที่แสดงจริง

### 5.6 สัญญาขาย — `od19_sales_contract_core`

**ที่มา:** [sales_contract.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_contract_core/models/sales_contract.py) · [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_contract_core/models/sale_order.py) · [sales_contract_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_contract_core/views/sales_contract_views.xml) · [contract_revenue_line_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_contract_core/views/contract_revenue_line_views.xml)

- **โมเดล:** `od19.sales.contract` (+activity/amendment) · `od19.contract.revenue.line`
- **State:** draft / approved / active / closed (default draft)
- **Field สำคัญ:** name(req) · partner_id(req) · od19_project_id(req) · start_date/end_date · limit_amount(Float req) · consumed_amount/consumed_from_orders(compute+store) · over_limit_policy(warn/approval/block default warn) · billing_line_ids · billing_scheduled/invoiced/remaining_amount · revenue_line_ids · revenue_journal_id/deferred_revenue_account_id/revenue_account_id · revenue_total/recognized/deferred_amount
- **ปุ่ม:** Approve · Activate · Close · Reset to Draft · Create Next Installment Invoice · Recognize Revenue
- **Constraint:** `_name_type_unique` ของ activity/amendment; activity > limit (block) → "Contract activity exceeds blocked contract limit."
- **Validation (verbatim):** "Contract end date cannot be earlier than start date." · "Only draft contracts can be approved." · "Only approved contracts can be activated." · "Only approved or active contracts can be closed." · "Only closed contracts can be reset to draft." · "There is no revenue left to recognize for this contract." · "All installments of this contract have already been invoiced." · "Contract %s would exceed its limit (projected %.2f > limit %.2f)."
- **เมนู (DB):** `Sales Contracts` (id 236, parent 955 Contracts, seq 1) · `Revenue Recognition Schedule` (id 907, parent 955, seq 2)

### 5.7 หลักฐานการเรียกเก็บเงิน — `od19_sales_billing_evidence`

**ที่มา:** [billing_evidence.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_billing_evidence/models/billing_evidence.py) · [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_billing_evidence/models/sale_order.py)

- **โมเดล:** `od19.billing.evidence.type` (name · trigger_kind=delivery/service/other · required_for_billing default True) · `od19.billing.evidence` (name · sale_order_id cascade · contract_activity_id cascade · evidence_type_id restrict req · is_verified default False · attachment_ids · attachment_count compute+store)
- **บน sale.order:** `od19_billing_readiness_state` (draft/waiting/ready/billed compute+store) · `od19_evidence_ids`
- **Validation (verbatim):** "Billing evidence '%s' cannot be verified without at least one attachment." · "Cannot create invoice for sale order '%s': billing evidence is not ready (state: %s). Please verify all required billing evidence."
- **ไม่มีเมนู** — intercept ที่ `_create_invoices`

### 5.8 เงินประกันผลงาน — `od19_sales_retention`

**ที่มา:** [sales_retention.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_retention/models/sales_retention.py) · [sales_retention_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_retention/views/sales_retention_views.xml)

- **โมเดล:** `od19.sales.retention` (`_order = "release_date asc, id desc"`) · Docstring อ้าง Revenue Department **กค 0706/พ.789**
- **State:** draft / held / released / closed / cancelled (default draft)
- **ปุ่ม:** Hold (`action_hold`) · Release (`action_release`) · Close (`action_close`) · Cancel (`action_cancel`) · Reset to Draft (`action_draft`) · stat "Retention Receipt" (`action_report_od19_sales_retention`, invisible เมื่อ draft)
- **Field:** name(sequence `od19.sales.retention`) · contract_id(cascade req) · billing_line_id(set null) · partner_id(req) · invoice_id(readonly) · invoice_date/amount_untaxed/amount_total(related store) · base_amount · retention_rate(5,2) · retention_amount · release_date(compute+store) · released_date · is_overdue(compute+store) · state · move_id · release_move_id · journal_id/retention_account_id(related contract)
- **Validation (verbatim):** "Retention rate must be between 0 and 100." · "Retention amount cannot be negative." · "Please configure the retention journal on contract '%s' first." · "Please configure the retention receivable account on contract '%s' first." · "The retention receivable account must be different from the customer receivable account (%s)." · "Only draft retentions can be held (current state: %s)." · "Retention amount must be greater than zero to hold it." · "Only held retentions can be released (current state: %s)." · "Only released retentions can be closed." · "Only draft retentions can be cancelled. Release the retention first if it is already held." · "Only cancelled retentions can be reset."
- **Cron:** `_cron_retention_due_reminder(days=30)` · `_cron_retention_overdue_alert`
- **เมนู (DB):** `Retentions (เงินประกันผลงาน)` (id 910, parent 955, seq 3) · `Retention Outstanding (ค้างคืน)` (id 911, parent 910, seq 10) — **ป้ายฝังไทยใน source**

### 5.9 โครงการ & รายงาน — `od19_sales_project_context` · `od19_sales_reporting` · `od19_sales_stamp_report`

**ที่มา:** [sale_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_project_context/models/sale_order.py) · [sale_order_pnl_analysis.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_project_context/models/sale_order_pnl_analysis.py) · [sale_order_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_project_context/views/sale_order_views.xml) · [report_sales_project_revenue.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_reporting/models/report_sales_project_revenue.py) · [report_repeat_business.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_sales_reporting/models/report_repeat_business.py) · [sales_stamp_report.py](file:///C:/odoo-dev/od19_release/custom_addons/od19_sales_stamp_report/models/sales_stamp_report.py) · [sales_stamp_report_wizard.py](file:///C:/odoo-dev/od19_release/custom_addons/od19_sales_stamp_report/wizard/sales_stamp_report_wizard.py)

- **project_context (sale.order):** `od19_sale_mode` (one_time/contract, default one_time, required, tracking) · `od19_project_id` · `od19_project_owner_id`; onchange เติม end-user จาก project_owner_id; ปุ่ม `action_open_project_pnl_analysis`
- **Validation (verbatim):** "Project owner on sale order must match project owner on selected project." · "%s is not flagged as a Project Owner contact."
- **PnL analysis (`od19.sale.order.pnl.analysis`):** date_from/date_to · revenue/cost/gross_margin/margin_percent/uncategorized_amount/has_analytic/note; note 4 แบบ ("Select a project ..." / "The project has no analytic account ..." / "No recognized revenue ..." / "Uncategorized amounts must be reviewed.")
- **รายงาน SQL view (`_auto=False`):** `od19.sales.project.revenue.report` · `od19.sales.repeat.business.report` · `od19.sales.stamp.report`
- **Stamp wizard:** `od19.sales.stamp.report.wizard` — date_from(default 1 ม.ค.)/date_to/company_id/period_type(month/quarter/year)/department_ids/user_ids/partner_ids/sale_mode/top_n(default 10); ปุ่ม `action_print_pdf`/`action_export_xlsx`
- **Validation (verbatim):** "Date From must be earlier than or equal to Date To." · "No confirmed sale order carries a stamp date in the selected period and filters.\n\nPlease widen the date range or relax the filters."
- **เมนู (DB):** `Sale Projects` (id 235, parent 193 root Sales, seq 34) · `Project Revenue` (301, parent 206, seq 50) · `Repeat Business` (302, seq 55) · `Stamp Date Analysis` (1046, seq 60) · `Stamp Date Report (PDF / Excel)` (1047, seq 61)

### 5.10 โครงเมนูแอป Sales (ยืนยันจาก DB) — รวม reparenting

| เมนู | id | parent | seq |
|---|---|---|---|
| Sales / การขาย (root) | 193 | — | — |
| Orders | 194 | 193 | — |
| To Invoice | 199 | 193 | — |
| Products | 202 | 193 | — |
| **Contracts / สัญญา** | **955** | **193** | 31 |
| Sale Projects | 235 | 193 | 34 |
| After-Sales / บริการหลังการขาย | 956 | 193 | 36 |
| Reporting / การรายงาน | 206 | 193 | — |
| Configuration / การตั้งค่า | 211 | 193 | — |
| Sales Contracts | 236 | **955** | 1 |
| Revenue Recognition Schedule | 907 | **955** | 2 |
| Retentions (เงินประกันผลงาน) | 910 | **955** | 3 |
| Retention Outstanding (ค้างคืน) | 911 | 910 | 10 |
| Credit Gate / การควบคุมวงเงินสินเชื่อ | 298 | 206 | 60 |
| Blocked Documents / เอกสารที่ถูกระงับ | 299 | 298 | 10 |
| Credit Pending / รออนุมัติวงเงินสินเชื่อ | 300 | 298 | 20 |
| Project Revenue | 301 | 206 | 50 |
| Repeat Business | 302 | 206 | 55 |
| Stamp Date Analysis | 1046 | 206 | 60 |
| Stamp Date Report (PDF / Excel) | 1047 | 206 | 61 |
| Sale Term Templates | 662 | 211 | 90 |

> **สรุป reparenting:** source XML ของ contract/revenue/retention เขียน parent `sale.sale_menu_root` (seq 31/32/33) แต่ `od19_ui_defaults` ได้สร้างเมนู **"Contracts / สัญญา"** (id 955) ขึ้นมาแล้วย้ายเมนูย่อยเข้าไป (236/907/910 เป็น child ของ 955) — **คู่มือระบุ Menu Path ตาม UI จริง (Contracts)**

---

## 6. การตรวจกลุ่มงาน R4 · ฝ่ายจัดซื้อ (Purchasing)

### 6.1 โมดูลที่เกี่ยวข้อง (R4)

| โมดูล | หน้าที่ | สถานะตรวจ |
|---|---|---|
| `od19_purchase_request_extend` | ขยายคำขอซื้อ (priority/reason/department/budget year) + ir.rule + notify | Verified (source) |
| `od19_purchase_procurement_core` | Approval gate 2 ระดับ (manager/director) + budget warning + group Purchase Director | Verified (source) |
| `od19_purchase_document_sequence` | ลำดับเอกสารตามหน่วยงาน/ประเภทการซื้อ | Verified (source) |
| `od19_purchase_revision` | ระบบ revision (supersede) เฉพาะ Purchase Director | Verified (source) |
| `od19_purchase_terms` | แม่แบบเงื่อนไขการซื้อ 5 ประเภท + ฟิลด์บน PO | Verified (source) |
| `od19_purchase_wizards` | Trade Discount + Create Vendor Bill | Verified (source) |
| `od19_purchase_jasper` | ฟอร์ม/รายงาน Jasper OD15 | Verified (source) |
| (core) `purchase` · `purchase_request` · `purchase_requisition` | โฟลว์ RFQ/PO/Agreement | Verified (core) |

### 6.2 คำขอซื้อ — `od19_purchase_request_extend`

- ฟิลด์: `od19_request_reason` (Text) · `od19_priority` (Selection ปกติ/ด่วน/ด่วนพิเศษ — **label ฝังไทย** `"ปกติ / Normal"` ฯลฯ) · `department_id` (M2O compute store) · `od19_budget_year` (default ปี+543) · `od19_issue_id` (M2O helpdesk.ticket)
- ปุ่ม: `button_to_approve` / `button_approved` / `button_rejected` (override + notify)
- Validation verbatim: **"กรุณาระบุเหตุผลในการขอซื้อ (Request Reason) สำหรับคำขอที่มีความเร่งด่วน Urgent หรือ Emergency"**
- ir.rule 2 ข้อ: ผู้อนุมัติ (assigned_to) เห็น/แก้เฉพาะคำขอที่มอบหมายให้ตน
- notify: `notification.service.notify(...)` (event `purchase_request_approval` / `purchase_request_decision`)

### 6.3 ใบสั่งซื้อ + การอนุมัติ — `od19_purchase_procurement_core`

- ฟิลด์ PO: `od19_entry_mode` (compute: requisition/direct) · `od19_approval_state` (draft/submitted/approved — required, tracking, copy=False) · `od19_approval_level` (compute manager/director) · `od19_budget_warning_count` / `od19_budget_warning_summary`
- ฟิลด์ line: `od19_procurement_purpose` (internal/project) · `od19_item_kind` (compute) · `od19_project_id` · `od19_budget_reference` · `od19_budget_warning` / `od19_budget_warning_message`
- ฟิลด์ res.company: `od19_po_director_approval_threshold` (default `100,000.00`)
- ปุ่ม: `action_od19_submit_for_approval` · `action_od19_approve` (override `button_confirm` / `button_approve`)
- Validation verbatim (ครบ 9 ข้อ):
  1. "Approval state can only be changed through the approval actions."
  2. "Only draft documents can be submitted for approval."
  3. "Only submitted documents can be approved."
  4. "This purchase order totals {amount}, which is at or above the director approval threshold of {threshold}. Only a Purchase Director can approve it."
  5. "Only purchase managers can approve this purchase order."
  6. "Every purchase order must be approved before confirmation."
  7. "This purchase order needs a fresh procurement approval before manager approval."
  8. "Confirmed purchase orders cannot be materially edited after unlock. Create a change through a new procurement review flow instead."
  9. "Project-linked procurement lines must reference a project."
- Material-blocked fields: company_id · currency_id · date_order · dest_address_id · fiscal_position_id · order_line · partner_id · partner_ref · payment_term_id · requisition_id (แก้แล้วรีเซ็ต approval อัตโนมัติ)
- กลุ่มใหม่: `group_purchase_director` ("Purchase Director" — implied `purchase.group_purchase_manager`)

### 6.4 ลำดับเอกสาร — `od19_purchase_document_sequence`

- ฟิลด์ hr.department: `code` · `pr_sequence_id` · `po_sequence_id` · `po_indent_sequence_id`
- ฟิลด์ PO: `department_id` (tracking) · `od19_purchase_type` (Selection Local/Indent-Import/Bulk — default local, required)
- Sequence ในระบบ: PR → `PR`, `PRB`, `PRT`, `PRI`, `PRF`, `PRF/D` · PO Local → `PB`, `PT`, `PI`, `PF`, `PF/D` · PO Indent → `IB`, `IT`, `II` · Bulk → `BULK`
- ตรรกะออกเลขใน `create` + `write` (เฉพาะเมื่อ name = New หรือ `/`)

### 6.5 Revision — `od19_purchase_revision`

- ฟิลด์ PO: `od19_revision_of_id` · `od19_revision_ids` · `od19_base_name` · `od19_revision_no` · `od19_is_revision` · `od19_revision_status` (current/superseded) · `od19_revision_count`
- ชื่อ revision: `<base>/R%02d`
- ปุ่ม: `action_create_revision` (เฉพาะกลุ่ม `group_purchase_director`) · `action_view_revisions`
- Validation verbatim (4 ข้อ):
  1. "Only members of the Purchase Director group can create purchase order revisions."
  2. "This document has already been superseded. Please use the latest revision."
  3. "Only confirmed purchase orders can be revised."
  4. "Document {name} has been superseded and can no longer be modified. Please use the latest revision."

### 6.6 เงื่อนไขการซื้อ — `od19_purchase_terms`

- Model ใหม่: `od19.purchase.term.template` — `name` · `term_type` (5: warranty/delivery_to/payment_term/shipment/weight) · `content` · `active`
- ฟิลด์ PO: `od19_warranty_term_id` · `od19_delivery_to_term_id` · `od19_payment_term_id` · `od19_shipment_term_id` · `od19_weight_term_id` · `od19_terms_text` (compute)
- Constraint verbatim: **"A template with the same name and term type already exists."**
- `models.Constraint("unique(name, term_type)", ...)`

### 6.7 Wizards — `od19_purchase_wizards`

- Model `od19.purchase.trade.discount` (Transient): `discount_type` (percent/fixed) · `discount_value`
- Validation verbatim: "Trade discount can only be applied on draft purchase orders." · "There are no product lines to apply the discount to." · "Percent discount must be between 0 and 100." · "Fixed discount value must be greater than zero." · "Cannot distribute a fixed discount when the total subtotal is zero."
- Model `od19.purchase.create.vendor.bill` (Transient): `bill_date` (required) · `bill_reference`
- Validation verbatim: "No purchase order selected." · "Vendor bill can only be created from confirmed purchase orders."
- ฟิลด์ที่เพิ่มบน purchase.request/line/order: `od19_vendor_ref` · `od19_your_ref` · `od19_price_unit` · `od19_discount` · `od19_taxes_id`

### 6.8 รายงาน Jasper — `od19_purchase_jasper`

- Wizard: Purchase Order Form (F-P-003) · RFQ Form (F-P-002) · PO Purchase Request Form (F-P-001) · PO Period Report (r_p_001) · PO Outstanding Report (r_p_003) · Received PO Period Report (r_p_002)
- พารามิเตอร์ร่วม: `p_language` (TH/EN) · `date_type` (AD/BE) · `date_format` · `p_EName` · `p_ESignature`

### 6.9 โครงเมนูแอป Purchase (ยืนยันจาก DB)

| เมนู | id | parent | seq | module |
|---|---|---|---|---|
| Purchase / สั่งซื้อ (root) | 278 | — | 310 | purchase |
| Orders / คำสั่ง | 279 | 278 | 1 | purchase |
| Requests for Quotation / ใบขอเสนอราคา | 290 | 279 | 0 | purchase |
| Purchase Orders / คำสั่งซื้อ | 291 | 279 | 6 | purchase |
| Purchase Agreements / ข้อตกลงการซื้อ | 295 | 279 | 10 | purchase_requisition |
| Purchase Requests / คำขอซื้อ | 741 | 279 | 10 | purchase_request |
| Purchase Request Lines / รายการคำขอซื้อ | 461 | 279 | 10 | purchase_request |
| Vendors / ผู้จำหน่าย | 280 | 279 | 15 | purchase |
| Products / สินค้า | 287 | 278 | 5 | purchase |
| Reporting / การรายงาน | 293 | 278 | 99 | purchase |
| Purchases Report (J-Report OD15) | 797 | 293 | 10 | od19_purchase_jasper |
| (J-Report OD15) PO By Period | 798 | 797 | 10 | od19_purchase_jasper |
| (J-Report OD15) PO Outstanding By Period | 799 | 797 | 20 | od19_purchase_jasper |
| GRNI / ของรับแล้วยังไม่วางบิล | 748 | 293 | 90 | od19_document_pull |
| Purchase / สั่งซื้อ (report) | 294 | 293 | 99 | purchase |
| Configuration / การกำหนดค่า | 281 | 278 | 100 | purchase |
| Settings / การตั้งค่า | 292 | 281 | 0 | purchase |
| Vendor Pricelists / รายการราคาผู้ขาย | 282 | 281 | 1 | purchase |
| Products / สินค้า | 283 | 281 | 30 | purchase |
| Purchase Order Types / ประเภทใบสั่งซื้อ | 897 | 281 | 40 | purchase_order_type |
| Purchase Term Templates | 657 | 281 | 90 | od19_purchase_terms |
| **Purchase Requests / คำขอซื้อ (root แยก)** | **458** | — | 320 | purchase_request |
| Purchase Requests / คำขอซื้อ | 741 | 279 | 10 | purchase_request |
| Purchase Requests / คำขอซื้อ | 459 | 458 | 10 | purchase_request |
| Purchase Requests / คำขอซื้อ | 460 | 459 | 10 | purchase_request |
| Purchase Request Lines / รายการคำขอซื้อ | 462 | 459 | 20 | purchase_request |

> **สรุป:** แอป Purchase มีรากเดียว (278) · **Purchase Requests** ปรากฏสองที่ — ใต้ Purchase → Orders (741) และเป็นรากแยก (458 → 459 → 460/462) · ไม่มี reparenting แบบ R3

---

## 7. การตรวจกลุ่มงาน R5 · โครงการ & วิศวกรรม (Project–Engineering)

### 7.1 โมดูลที่เกี่ยวข้อง (R5)

| โมดูล | หน้าที่ | สถานะตรวจ |
|---|---|---|
| `od19_project_analytic` | ผูกบัญชีวิเคราะห์ (analytic account) + Job No. unique + 3 validation + P&L values | Verified (source) |
| `od19_project_document_sequence` | Project Type → รูปแบบเลขงาน Job No. + Task code | Verified (source) |
| `od19_project_enhanced` | Project Category + ผู้รับผิดชอบ/ผู้ประสานงาน + ขอบเขต/เอกสาร + no-backward-stage + cron deadline + P&L/Risk report | Verified (source) |
| `od19_project_timesheet_billing` | เรียกเก็บจาก Timesheet → ใบแจ้งหนี้ (wizard + ปุ่มบน SO + ตัวกรอง Billable) | Verified (source) |
| `od19_goods_issue` | ขอเบิกวัสดุ/อุปกรณ์ (goods issue) + เลข `GI/<dept>/#####` | Verified (source) |
| `od19_sales_project_context` | เชื่อมบริบทโครงการกับใบสั่งขาย (Sale Mode / Customer Project / Project owner) | Verified (source) |
| `od19_ui_defaults` (ส่วน project) | สร้าง–จัดกลุ่มเมนู "Project Reports" + เปลี่ยนชื่อ "Projects by Stage" ตอน runtime | Verified (source + DB) |
| (core) `project` · `hr_timesheet` · `sale_timesheet` · `stock_request` | โฟลว์โครงการ/Timesheet/เบิกของ | Verified (core) |

### 7.2 Job No. & บัญชีวิเคราะห์ — `od19_project_analytic`

- ฟิลด์บน `project.project`: `job_no` (Char, `copy=False`, `tracking`) · `od19_department_id` (M2O hr.department) · `project_owner_id` (M2O res.partner, domain `od19_is_project_owner`) · `contractor_ids` (M2M, domain `od19_is_contractor`) · `od19_analytic_link_id` (related `account_id`, readonly)
- Constraint: `models.Constraint("unique(job_no)", "Job Number must be unique.")`
- `_compute_display_name` = `"(job_no) name"` · `_rec_names_search = ["job_no", "name"]`
- `_create_analytic_account` (name = ชื่อโครงการ, code = job_no) → `action_od19_create_analytic`
- `_od19_get_pnl_values()` — สัญญา P&L เดียว อ่านจาก `account.analytic.line.analytic_profitability`
- Validation verbatim (3 ข้อ):
  1. "Job Number must be unique."
  2. "Project owner must have the Project Owner role."
  3. "All contractors must have the Contractor role."

### 7.3 Project Type & Sequence — `od19_project_document_sequence`

- ฟิลด์ `od19_project_type` (Selection: `job` / `Preventive Maintenance` / `Service` / `Sales`, default `job`, required) · `od19_sale_person_id`
- `PROJECT_TYPE_SEQUENCE_MAP = { job:(J, project_job_sequence_id), pm:(PM, project_pm_sequence_id), service:(S, project_service_sequence_id), sale:(S, None) }`
- ฟิลด์ hr.department: `project_job_sequence_id` · `project_pm_sequence_id` · `project_service_sequence_id`
- ฟิลด์ res.users: `od19_initials` (size 10) · `project_sale_sequence_id` · `_od19_derive_initials` (อักษรตัวแรกชื่อ + นามสกุล) · `_od19_job_no_initials` (ค่าที่กรอกชนะค่าที่อนุมาน)
- เลขงานแบบ Sales = `S + initials + YY + running` (ไม่ใช้ prefix ของ sequence) ผ่าน `_build_sale_job_no` / `_insert_initials_before_year`
- Validation verbatim: **"Set a Sale Project Job No. Sequence on the salesperson before creating a Sales-type project."**
- ฟิลด์ `project.task`: `od19_task_code` (auto = `T + dept_code + initials + number`) ผ่าน `_generate_task_code`

### 7.4 Task: ห้ามย้อนขั้น + แจ้งเตือนกำหนดส่ง — `od19_project_enhanced`

- ฟิลด์ `project.task`: `od19_project_type_id` (M2O `od19.project.type`, domain `task_ok`)
- **ห้ามย้อนขั้น (no backward stage):** `write()` raise `UserError` verbatim — "You cannot move task '%(task)s' backward from stage '%(old)s' (sequence %(old_seq)s) to '%(new)s' (sequence %(new_seq)s). Only administrators can perform this action."
- Cron `_cron_task_deadline_notification` — แจ้งเตือนล่วงหน้า **3 วัน**
- Model `od19.project.type`: `_parent_store`, `project_ok`, `task_ok`, `complete_name` (จัดลำดับชั้นได้)

### 7.5 Goods Issue — `od19_goods_issue`

- ฟิลด์ `stock.request.order`: `od19_issue_type_id` (M2O `od19.goods.issue.type`) · `department_id` (compute/store) · `od19_employee_id` (compute/store, sudo) · `od19_job_id` (M2O project.project) · `od19_reason` (Text)
- Model `od19.goods.issue.type`: `name` · `code` · `active` · `company_id` · `description`
- เลขเอกสาร `_od19_get_goods_issue_sequence` = `GI/<dept_code>/#####` (padding 5, แยกรันตามแผนก, fallback `GEN`)
- ป้ายฝังไทย: "ประเภทการเบิก / Issue Type" · "แผนกที่ขอเบิก / Requesting Department" · "ผู้ขอเบิก / Requested By (Employee)" · "งาน/โครงการ / Job" · "เหตุผลการเบิก / Issue Reason"

### 7.6 Timesheet Billing — `od19_project_timesheet_billing`

- Wizard `od19.timesheet.invoice.wizard` (Transient): `sale_order_ids` (M2M, domain `state = sale`) · `date_start` / `date_end`
- `action_create_invoices` — สร้างใบแจ้งหนี้จาก Timesheet ตามช่วงวันที่ที่เลือก
- ฟิลด์ `sale.order`: `od19_unbilled_timesheet_count` / `_hours` (compute) · `action_od19_open_timesheet_invoice_wizard` · `action_od19_create_invoice_from_timesheets`
- ฟิลด์ `account.analytic.line`: `od19_is_billable_unbilled` (compute + search) — ตัวกรอง **Billable (Unbilled)**
- Validation verbatim (6 ข้อ):
  1. "เลือกใบสั่งขายที่ยืนยันแล้วอย่างน้อยหนึ่งรายการ"
  2. "ไม่พบรายการขายที่เรียกเก็บตามเวลาที่ใช้ (Timesheet) ในใบสั่งขายที่เลือก"
  3. "ไม่พบ Timesheet ที่ยังไม่ถูกเรียกเก็บในช่วงที่เลือก"
  4. "ต้องยืนยันใบสั่งขายก่อนจึงจะเรียกเก็บเงินได้"
  5. "ไม่พบ Timesheet ที่ยังไม่ถูกเรียกเก็บสำหรับ %s"
  6. "ไม่สามารถสร้างใบแจ้งหนี้ได้ (ไม่พบรายการที่เรียกเก็บได้)"
- Validation ตัวกรอง Billable: "ไม่รองรับเงื่อนไขการค้นหาสำหรับตัวกรอง 'Billable (Unbilled)'" · "Timesheet นี้ยังไม่ได้ผูกกับรายการขาย"

### 7.7 P&L / Risk Report — `od19_project_enhanced`

- `od19.project.pnl.report` (Transient): `date_from` (default วันที่ 1 ของเดือน) · `date_to` (default วันนี้) · `company_ids` · `project_ids` → `od19.project.pnl.report.line`
- `od19.project.risk.report`: `_auto=False` (SQL view) · ค่าคงที่ `RISK_LEVEL_HIGH=70`, `RISK_LEVEL_MEDIUM=40`, `RISK_MARGIN_THRESHOLD=15` · `risk_score` / `risk_level` (compute, non-stored)
- กติกาคะแนนความเสี่ยง: revenue>0 & margin<15% → +40 · Overdue AR>0 → +30 · เลยกำหนด (past due date) → +30 · ระดับ High ≥70, Medium ≥40, Low <40
- Warning verbatim (P&L report): "No analytic account - P&L shows 0." · "No recognized revenue yet." · "Uncategorized amounts must be reviewed."
- Warning verbatim (Risk report): "No analytic account - P&L shows 0." · "No recognized revenue in the analytic lines yet." · "Uncategorized analytic amounts must be reviewed."

### 7.8 บริบทโครงการบนใบสั่งขาย — `od19_sales_project_context`

- ฟิลด์ `sale.order`: `od19_sale_mode` (one_time/contract, default one_time, required, tracking) · `od19_project_id` (M2O project.project) · `od19_project_owner_id` (M2O res.partner)
- onchange `_onchange_od19_project_id` — เติม project owner จากโครงการที่เลือก
- Validation verbatim (2 ข้อ):
  1. "Project owner on sale order must match project owner on selected project."
  2. "%s is not flagged as a Project Owner contact."

### 7.9 โครงเมนูแอป Project (ยืนยันจาก DB)

| เมนู | id | parent | seq | module | xmlid |
|---|---|---|---|---|---|
| Project / โปรเจกต์ (root) | 306 | — | 410 | project | menu_main_pm |
| Projects / โปรเจกต์ | 307 | 306 | 1 | project | menu_projects |
| Projects by Stage / โครงการ (แยกตามขั้น) | 308 | 306 | 1 | project | menu_projects_group_stage |
| Tasks / งาน | 309 | 306 | 2 | project | menu_project_management |
| Project Types / ประเภทโครงการ | 660 | 306 | 90 | od19_project_enhanced | menu_od19_project_type |
| **Project Reports / รายงานโครงการ** | **957** | **306** | **95** | **od19_ui_defaults** | **menu_od19_project_reports** |
| My Tasks / งานของฉัน | 310 | 309 | 1 | project | menu_project_management_my_tasks |
| All Tasks / งานทั้งหมด | 311 | 309 | 2 | project | menu_project_management_all_tasks |
| Reporting / การรายงาน | 312 | 306 | 99 | project | menu_project_report |
| Configuration / การกำหนดค่า | 315 | 306 | 100 | project | menu_project_config |
| Tasks Analysis / วิเคราะห์งาน | 313 | 312 | 10 | project | menu_project_report_task_analysis |
| Customer Ratings / การให้คะแนนลูกค้า | 314 | 312 | 51 | project | rating_rating_menu_project |
| Risk Report / รายงานความเสี่ยง | 661 | 957 | 1 | od19_project_enhanced | menu_od19_project_risk_report |
| P&L Report / รายงานกำไรขาดทุน | 716 | 957 | 2 | od19_project_enhanced | menu_od19_project_pnl_report |
| Projects without Job Number / โครงการที่ไม่มีเลขที่งาน | 714 | 957 | 3 | od19_project_enhanced | menu_od19_project_without_job_no |
| Projects without Analytic Account / โครงการที่ไม่มีบัญชีวิเคราะห์ | 715 | 957 | 4 | od19_project_enhanced | menu_od19_project_without_analytic |
| Settings / การตั้งค่า | 316 | 315 | 0 | project | project_config_settings_menu_action |
| Projects / โปรเจกต์ (config: group stage) | 317 | 315 | 5 | project | menu_projects_config_group_stage |
| Projects / โปรเจกต์ (config) | 318 | 315 | 5 | project | menu_projects_config |
| Project Stages / ระยะของโปรเจ็กต์ | 319 | 315 | 9 | project | menu_project_config_project_stage |
| Task Stages / ขั้นตอนงาน | 320 | 315 | 10 | project | menu_project_config_project |
| Tags / แท็ก | 321 | 315 | 10 | project | menu_project_tags_act |
| Project Roles | 322 | 315 | 10 | project | project_menu_config_project_roles |
| Activity Types / ประเภทกิจกรรม | 323 | 315 | 10 | project | project_menu_config_activity_type |
| Activity Plans / แผนกิจกรรม | 324 | 315 | 10 | project | mail_activity_plan_menu_config_project |
| To-do / To-do (แอปรากแยก) | 325 | — | 710 | project_todo | menu_todo_todos |

**Goods Issue (ใต้แอป Inventory → `stock_request`):**

| เมนู | id | parent | seq | module | xmlid |
|---|---|---|---|---|---|
| Operations | 729 | 728 | 10 | stock_request | menu_stock_request_operations |
| ใบเบิกสินค้า / Goods Issue | 734 | 729 | 25 | od19_goods_issue | menu_od19_goods_issue |
| Master Data | 732 | 728 | 100 | stock_request | menu_stock_request_master_data |
| ประเภทการเบิก / Issue Types | 735 | 732 | 25 | od19_goods_issue | menu_od19_goods_issue_type |

> **สรุป:** เมนู **Project Reports (957)** ถูกสร้างโดย `od19_ui_defaults` (`NAVBAR_GROUPS` — parent 306, seq 95) **ไม่ใช่ XML ของ project module** แล้วรวบ 4 เมนูรายงานของ `od19_project_enhanced` ไว้ใต้ seq 1–4 · เมนู 308 ถูกเปลี่ยนชื่อเป็น "Projects by Stage / โครงการ (แยกตามขั้น)" ตอน runtime (`NAVBAR_RENAMES`) · แอปแยก To-do (325) อยู่ที่ seq 710 · **Goods Issue** อยู่ใต้แอป Inventory ที่ `stock_request` (Operations seq 25 / Master Data seq 25)

### 7.10 ป้ายฟิลด์สำคัญบน `project.project` (ยืนยันจาก `ir_model_fields`)

| field | en_US | th_TH |
|---|---|---|
| `job_no` | Project Job No | เลขที่งานโครงการ |
| `od19_department_id` | Department | แผนก |
| `od19_project_type` | Project Type | ประเภทโครงการ |
| `od19_project_type_id` | Project Category | หมวดหมู่โครงการ |
| `project_owner_id` | Project (end-user) | โครงการ (ผู้ใช้ปลายทาง) |
| `contractor_ids` | Contractors | ผู้รับเหมา |
| `od19_scope_of_work` | Scope of Work | ขอบเขตของงาน |
| `od19_title` | Project Title | (ไม่มี th_TH) |

---

## 8. การตรวจกลุ่มงาน R6 · คลังสินค้า (Warehouse–Inventory)

ตรวจจาก **source จริงใน `custom_addons/`** (ตัวเดียวกับที่ instance 8070 โหลดผ่าน `od19_release`) + **เมนูและป้ายฟิลด์จาก DB** · ครอบคลุม process 6.1–6.7 ตาม [07_proposed_toc.md §6](07_proposed_toc.md)

### 8.1 โมดูลที่เกี่ยวข้อง (R6)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_inventory_execution_control` | ชั้นควบคุมงานคลัง: `od19_flow_class`, `od19_execution_state`, backdate, FIFO-requires-lot | `models/stock_picking.py`, `models/stock_move.py`, `models/product_template.py`, `models/stock_valuation_by_lot.py`, `models/stock_valuation_layer.py` |
| `od19_stock_picking_features` | ฟิลด์หัวใบรับ/จ่าย: ผู้ขาย, หัวหน้าแผนก, บรรทัดเพิ่มเติม, signature chain | `models/stock_picking.py`, `models/stock_picking_additional_line.py` |
| `od19_delivery_label` | DEPT + เหตุผลการส่ง 6 แบบ + ผู้ติดต่อ, จัดรูปชื่อ picking, project จาก SO | `models/stock_picking.py`, `models/hr_department.py` |
| `od19_goods_issue` | เบิกจ่าย: ประเภทการเบิก, แผนก/ผู้ขอเบิก/งาน, เลข `GI/<DEPT>/#####` | `models/stock_request_order.py`, `models/goods_issue_type.py`, `models/stock_picking.py` |
| `od19_transportation` | ใบขนส่ง + tier validation + เส้นทาง | `models/transportation.py` |
| `od19_product_return` | RMA คืนสินค้า + credit note | `models/product_return.py`, `wizard/reject_wizard.py` |
| `od19_inventory_audit_count` | ตรวจนับสต็อก (session + line) | `models/stock_count_session.py` |
| `od19_stock_valuation_adjustment` | ปรับมูลค่าสต็อก + account move | `models/stock_valuation_adjustment.py` |
| `od19_stock_fifo` | ประเมิน FIFO/BF + cron รายงานสต็อกรายเดือน (openpyxl) | `models/stock_fifo.py`, `models/stock_fifo_service.py`, `wizards/stock_fifo_asof.py`, `wizards/stock_bf_revaluation.py` |
| `od19_inventory_reporting` | รายงาน Inventory Accuracy / Movement Backlog (SQL view) | `models/report_inventory_accuracy.py`, `models/report_inventory_movement_backlog.py` |

### 8.2 รับสินค้าตามใบสั่งซื้อ + backdate — `od19_inventory_execution_control` · `od19_stock_picking_features`

**ที่มา:** [stock_picking.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_inventory_execution_control/models/stock_picking.py) · [stock_move.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_inventory_execution_control/models/stock_move.py) · [stock_picking.py (features)](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_picking_features/models/stock_picking.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-01 | อ่าน `stock.picking` (`od19_inventory_execution_control`) | ฟิลด์ compute store: `od19_flow_class` (receipt/delivery/transfer/return) · `od19_execution_state` (waiting/ready/done/exception) · `backdate_date` (Date) | — |
| V-R6-02 | อ่าน `_check_backdate_access` (picking) | ต้องมีกลุ่ม `stock.group_stock_manager` — ข้อความ: *"Only inventory managers are allowed to backdate stock operations."* · `_action_done` propagate `backdate_date` ไปที่ moves | — |
| V-R6-03 | อ่าน `stock.move` | `od19_reference_document` (compute store = `origin`) · `backdate_date` · ข้อความ validate: *"Only inventory managers are allowed to backdate stock moves."* / *"Backdate %(date)s cannot be in the future."* / *"Backdate %(date)s falls on or before the locked accounting date %(lock)s. The accounting period is closed."* | — |
| V-R6-04 | อ่าน `product_template.py` | `od19_tracking_required` (compute store) + `_check_fifo_requires_lot_tracking` — ข้อความ: *"Product '%s' uses FIFO costing. FIFO valuation requires lot or serial tracking; please set 'Track Lots' or 'Track Serial Numbers' on the product."* (เหตุผล compute: *"FIFO costing requires lot or serial tracking."*) | — |
| V-R6-05 | อ่าน `stock_picking_features/stock_picking.py` (เต็ม) | `od19_additional_line_ids` ("Additional Lines / บรรทัดเพิ่มเติม") · `od19_sale_user_id` ("Salesperson / พนักงานขาย") · `od19_dept_manager_id` ("Department Manager / หัวหน้าแผนก") · helpers `_od19_resolve_sale_order`, `_od19_get_user_department`, `_od19_get_department_manager_user`, `_od19_resolve_signature_chain`, `_onchange_od19_signature_chain` | — |
| V-R6-06 | อ่าน `stock_picking_additional_line.py` | `od19.stock.picking.additional.line` — `picking_id` (required, cascade) · `name` ("Description / คำอธิบาย") · `quantity` (default 1.0) · `product_uom_id` · `sequence` (default 10) · `_get_display_qty_uom` | — |

### 8.3 จัดเก็บ & ย้าย + FIFO/BF — `od19_stock_fifo`

**ที่มา:** [stock_fifo.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_fifo/models/stock_fifo.py) · [stock_fifo_service.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_fifo/models/stock_fifo_service.py) · [stock_fifo_asof.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_fifo/wizards/stock_fifo_asof.py) · [stock_bf_revaluation.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_fifo/wizards/stock_bf_revaluation.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-07 | อ่าน `models/stock_fifo.py` | `od19.stock.fifo` (`_inherit='od19.stock.fifo.service'`) — `od19_product_id/od19_date/od19_quantity/od19_total_value/od19_unit_cost/company_id` · `_send_monthly_stock_report` (cron) · `_generate_xlsx_report` (openpyxl) · `_send_report_email` · `_get_report_recipients` · `ResCompany.od19_stock_revaluation_account_id` ("Stock Revaluation Account / บัญชีปรับมูลค่าสินค้า") | — |
| V-R6-08 | อ่าน `stock_fifo_service.py` | AbstractModel `od19.stock.fifo.service` — `compute_fifo_valuation` · `_consume_moves_fifo` (สร้าง negative layer เมื่อของไม่พอ) — **Odoo 19 ไม่มี `stock.valuation.layer`** จึงคำนวณจาก `stock.move` (`is_in`/`is_out`/`value`) | — |
| V-R6-09 | อ่าน wizard `stock_fifo_asof.py` | `od19.stock.fifo.asof` (`od19_as_of_date`, `od19_product_ids`) + `action_compute_fifo` · `od19.stock.fifo.asof.line` · ข้อความ: *"Please select an as-of date."* / *"No products found to compute FIFO valuation for."* | — |
| V-R6-10 | อ่าน wizard `stock_bf_revaluation.py` | `od19.stock.bf.revaluation` + `action_apply_revaluation` · ข้อความ: *"Please specify the new BF value."* / *"The new value is the same as the current value. No revaluation is needed."* / *"No inventory valuation account is configured on the product category %s..."* / *"No stock revaluation account is configured on the company %s. Please set it in Settings > Inventory > Stock Revaluation Account."* / *"No general journal found. Please create a miscellaneous journal."* | — |
| V-R6-11 | อ่าน `models/stock_valuation_by_lot.py` | `od19.stock.valuation.by.lot` — `_auto=False` SQL view (product_id/categ_id/lot_id/quantity/cost_method/unit_cost/total_value) | — |
| V-R6-12 | อ่าน `models/stock_valuation_layer.py` | guarded `try import` (ตั้งแฟล็ก `_SVL_AVAILABLE`) + `_get_fifo_layers_for_lot` — ยืนยันการรับมือกับ Odoo 19 ที่ยกเลิกโมเดล | — |

### 8.4 เบิกจ่าย & ส่งมอบ + DEPT — `od19_goods_issue` · `od19_delivery_label`

**ที่มา:** [stock_request_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_goods_issue/models/stock_request_order.py) · [goods_issue_type.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_goods_issue/models/goods_issue_type.py) · [stock_picking.py (delivery_label)](file:///C:/odoo-dev/odoo19/custom_addons/od19_delivery_label/models/stock_picking.py) · [hr_department.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_delivery_label/models/hr_department.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-13 | อ่าน `stock_request_order.py` | `_inherit="stock.request.order"` — `od19_issue_type_id` ("ประเภทการเบิก / Issue Type") · `department_id` ("แผนกที่ขอเบิก / Requesting Department", compute store) · `od19_employee_id` ("ผู้ขอเบิก / Requested By (Employee)", compute store, sudo) · `od19_job_id` ("งาน/โครงการ / Job") · `od19_reason` ("เหตุผลการเบิก / Issue Reason") · `_od19_get_goods_issue_sequence` = `GI/<dept_code>/#####` (padding 5, fallback `GEN`) | — |
| V-R6-14 | อ่าน `goods_issue_type.py` | `od19.goods.issue.type` — `name` ("ชื่อประเภท / Type Name") · `code` ("รหัส / Code") · `active` ("ใช้งาน / Active") · `company_id` · `description` | — |
| V-R6-15 | อ่าน `delivery_label/stock_picking.py` (เต็ม) | `DELIVERY_REASON_FIELDS` 6 แบบ (สินค้าเคลม/สินค้าส่งคืน/สินค้าชำรุด/สินค้าอยู่ในประกัน/ส่งมอบสินค้า/เอกสารสำคัญ) · `od19_department_code` ("DEPT") · `od19_reason_*` (6 Boolean, `od19_reason_delivery` default=True) · `od19_delivery_reason_display` (compute store) · `od19_contact_name` ("ผู้ติดต่อ") / `od19_contact_phone` ("เบอร์ติดต่อ") | — |
| V-R6-16 | อ่าน `_check_od19_department_code` | ข้อความ: *"DEPT (Department Code) is required on the delivery order."* / *"Department code '%(code)s' is not valid. Please select a code that exists on a department (e.g. IA, BA, TA, DES, FA)."* · `_format_name_with_department` (`WH/OUT/00001` → `WH/IA/OUT/00001`) · `_apply_project_from_sale` (ใช้ `project_id` core จาก `project_stock`) · `_apply_delivery_contact_defaults` | — |
| V-R6-17 | อ่าน `hr_department.py` | `hr.department.code` ("Department Code", ตัวอย่าง IA, BA, TA, DES, FA) | — |
| V-R6-18 | อ่าน `goods_issue/stock_picking.py` | `od19_goods_issue_reason` ("เหตุผลการเบิก / Issue Reason") · `od19_goods_issue_department_id` | — |

### 8.5 ขนส่ง — `od19_transportation`

**ที่มา:** [transportation.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_transportation/models/transportation.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-19 | อ่าน `transportation.py` (เต็ม) | `od19.transport.order` (mail.thread + mail.activity.mixin + tier.validation) · `_state_from=['draft','waiting_approval']`, `_state_to=['confirmed']` · state: draft/waiting_approval/confirmed/in_transit/delivered/cancelled · ปุ่ม: action_confirm/action_start_transit/action_deliver/action_cancel | — |
| V-R6-20 | เก็บข้อความ validate | *"Please specify a vehicle."* / *"Please specify a driver."* / *"This transport order is waiting for tier validation before it can be confirmed."* / *"Only confirmed orders can start transit."* / *"Only in-transit orders can be delivered."* / *"Delivered orders cannot be cancelled."* · `od19.transport.route` (name/code/origin/destination/distance_km/estimated_hours/active) | — |

### 8.6 คืนสินค้า (RMA) — `od19_product_return`

**ที่มา:** [product_return.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_product_return/models/product_return.py) · [reject_wizard.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_product_return/wizard/reject_wizard.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-21 | อ่าน `product_return.py` (เต็ม) | `od19.product.return` · reason Selection 6 (defective/wrong_product/damaged/not_as_described/warranty/other — ป้ายไทย) · state: draft/confirmed/approved/returned/refunded/rejected | — |
| V-R6-22 | เก็บปุ่ม + ข้อความ validate | ปุ่ม: action_confirm, action_approve, action_reject (wizard), action_return (สร้าง incoming picking), action_refund (credit note `out_refund`) · `_get_refund_unit_price` · ข้อความ: *"Quantity must be greater than zero."* / *"Only draft returns can be confirmed."* / *"Only confirmed returns can be approved."* / *"A %s return cannot be rejected."* / *"Only approved returns can be received."* / *"Only returned or approved returns can be refunded."* / *"No incoming operation type is configured for company %s, so the returned goods cannot be received."* / *"The incoming operation type %s is missing its default source or destination location."* | — |
| V-R6-23 | อ่าน `reject_wizard.py` | `od19.product.return.reject.wizard` (`return_id`, `rejection_reason`) + `action_reject` | — |

### 8.7 ตรวจนับสต็อก — `od19_inventory_audit_count` · `od19_inventory_reporting`

**ที่มา:** [stock_count_session.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_inventory_audit_count/models/stock_count_session.py) · [report_inventory_accuracy.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_inventory_reporting/models/report_inventory_accuracy.py) · [report_inventory_movement_backlog.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_inventory_reporting/models/report_inventory_movement_backlog.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-24 | อ่าน `stock_count_session.py` (line 100+) | `od19.stock.count.line` — `quant_id` · `product_id` (related store) · `system_qty` (readonly) · `counted_qty` · `variance_qty` (compute store) · ข้อความ: *"Count line quant must belong to the same location as the session."* / *"A quant can only be counted once within the same session."* | — |
| V-R6-25 | อ่าน report models | `od19.report.inventory.accuracy` (`_auto=False`) · `od19.report.inventory.movement.backlog` (`_auto=False`) — เป็น SQL view | — |

### 8.8 ปรับมูลค่าสต็อก — `od19_stock_valuation_adjustment`

**ที่มา:** [stock_valuation_adjustment.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_stock_valuation_adjustment/models/stock_valuation_adjustment.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R6-26 | อ่าน `stock_valuation_adjustment.py` (line 100+) | `od19.stock.valuation.adjustment` — action_confirm/action_approve/action_cancel/action_reset_to_draft · `_create_valuation_layer` (guarded `env.get`) · `_create_account_move` · `_reverse_account_move` | — |
| V-R6-27 | เก็บข้อความ validate | *"Only draft adjustments can be confirmed."* / *"Please specify the new value."* / *"Only inventory managers can approve stock valuation adjustments."* / *"Only confirmed adjustments can be approved."* / *"Only draft, confirmed or done adjustments can be cancelled."* / *"Only cancelled adjustments can be reset to draft."* / *"No stock valuation account is configured on the product category %s."* / *"Please configure a Stock Valuation Adjustment Account on the company settings."* · `od19.stock.valuation.adjustment.line` (audit) · `ResCompany.od19_stock_valuation_adjustment_account_id` | — |

### 8.9 โครงเมนูแอป Inventory + Stock Requests (ยืนยันจาก DB)

รัน `psql -U odoo -h localhost -d odoo19_pdev` (read-only) ตรวจ `ir_ui_menu` `parent_id`/`name`/`sequence` — ผลที่ได้:

| เมนู (id) | parent | seq | โมดูล | xmlid |
|---|---|---|---|---|
| Inventory / คลังสินค้า (237) | — | — | `stock` | — |
| Operations (238) | 237 | — | `stock` | — |
| Transfers (239) | 238 | — | `stock` | — |
| Receipts (259) | 239 | — | `stock` | — |
| Deliveries (260) | 239 | — | `stock` | — |
| Internal (261) | 239 | — | `stock` | — |
| Adjustments (240) | 238 | — | `stock` | — |
| Physical Inventory (254) | 240 | — | `stock` | — |
| Scrap (253) | 240 | — | `stock` | — |
| Landed Costs (738) | 240 | — | `stock_landed_costs` | — |
| Procurement (241) | 238 | — | `stock` | — |
| Products (249) | 237 | — | `stock` | — |
| Products (264) | 249 | — | `stock` | — |
| Product Variants (265) | 249 | — | `product` | — |
| Transportation (414) | 249 | — | `od19_transportation` | — |
| Valuation Adjustments (392) | 249 | — | `od19_stock_valuation_adjustment` | — |
| Valuation by Lot (480) | 249 | — | `od19_stock_fifo` | — |
| Audit Counts (481) | 249 | — | `od19_inventory_audit_count` | — |
| Lots / Serial Numbers (252) | 249 | — | `stock` | — |
| FIFO Valuation / มูลค่า FIFO (641) | 237 | — | `od19_stock_fifo` | — |
| Records (642) | 641 | — | `od19_stock_fifo` | — |
| As-Of (643) | 641 | — | `od19_stock_fifo` | — |
| BF Revaluation (644) | 641 | — | `od19_stock_fifo` | — |
| Reporting (250) | 237 | — | `stock` | — |
| Stock (266) | 250 | — | `stock` | — |
| Stock Reports (J-Report OD15) (812) | 250 | — | `stock` | — |
| Inventory Accuracy (304) | 250 | — | `od19_inventory_reporting` | — |
| Movement Backlog (303) | 250 | — | `od19_inventory_reporting` | — |
| Stock Requests (728) | — | — | `stock_request` | — |
| Operations (729) | 728 | 10 | `stock_request` | menu_stock_request_operations |
| Goods Issue / ใบเบิกสินค้า (734) | 729 | 25 | `od19_goods_issue` | menu_od19_goods_issue |
| Master Data (732) | 728 | 100 | `stock_request` | menu_stock_request_master_data |
| Issue Types / ประเภทการเบิก (735) | 732 | 25 | `od19_goods_issue` | menu_od19_goods_issue_type |

> **สรุป:** แอป **Inventory (237)** ถูกจัดกลุ่มใหม่ตอน runtime โดย `od19_ui_defaults` (`NAVBAR_GROUPS`/`NAVBAR_MOVES`/`NAVBAR_RENAMES`) — จัดเมนู `od19_transportation` (Transportation 414) และ `od19_stock_valuation_adjustment` (Valuation Adjustments 392) ให้อยู่ใต้ Products (249) ร่วมกับเมนูสต็อกอื่น และสร้างกลุ่ม FIFO Valuation (641) ไว้บนสุดของแอป · **Goods Issue (734)** อยู่ใต้แอปแยก **Stock Requests (728)** ไม่ได้อยู่ใต้ Inventory

### 8.10 ป้ายฟิลด์สำคัญ (ยืนยันจาก `ir_model_fields`)

| model | field | en_US | th_TH |
|---|---|---|---|
| `stock.picking` | `od19_department_code` | DEPT | (ใช้ en_US) |
| `stock.picking` | `od19_sale_user_id` | Salesperson | พนักงานขาย |
| `stock.picking` | `od19_dept_manager_id` | Department Manager | หัวหน้าแผนก |
| `stock.picking` | `od19_contact_name` | Contact Name | ผู้ติดต่อ |
| `stock.picking` | `od19_contact_phone` | Contact Phone | เบอร์ติดต่อ |
| `stock.request.order` | `od19_issue_type_id` | Issue Type | ประเภทการเบิก |
| `stock.request.order` | `department_id` | Requesting Department | แผนกที่ขอเบิก |
| `stock.request.order` | `od19_employee_id` | Requested By (Employee) | ผู้ขอเบิก |
| `stock.request.order` | `od19_job_id` | Job | งาน/โครงการ |
| `stock.request.order` | `od19_reason` | Issue Reason | เหตุผลการเบิก |

> **หมายเหตุ:** ป้าย `od19_reason_*` (6 Boolean) ฝังป้ายไทยใน source (`string="... / ..."`) — ต้องยืนยันป้ายที่แสดงจริงบนหน้าจอเมื่อมี credential UI

---

## 9. การตรวจกลุ่มงาน R10 · บริการหลังการขาย (After-Sales–Service)

ตรวจจาก **source จริงใน `custom_addons/`** (10 โมดูลบริการ + 1 โมดูลรายงาน) + **โครงเมนูจาก DB** · ครอบคลุม process 10.1–10.7 ตาม [07_proposed_toc.md §10](07_proposed_toc.md) · ผลลัพธ์เขียนเป็นคู่มือที่ [10_r10_aftersales.md](10_r10_aftersales.md)

### 9.1 โมดูลที่เกี่ยวข้อง (R10)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_helpdesk_extension` | ตั๋วบริการขาย/ภายใน: `team_type`, `service_type`, `is_customer_service`, `action_create_invoice` | `models/helpdesk_ticket.py`, `views/menu_views.xml`, `views/helpdesk_ticket_views.xml` |
| `od19_service_contract` | สัญญาบริการ (extends OCA `contract.contract`): `auto_renew`, `renewal_interval_months`, `renewal_notice_days`, `is_expiring_soon`, `action_renew`, cron | `models/contract.py`, `views/menus.xml`, `views/contract_views.xml` |
| `od19_service_warranty` | เคลมประกัน/RMA: `claim_type`, `state` (6), `under_warranty`, `action_confirm/start/done/reject/cancel/create_repair_order` | `models/warranty_claim.py`, `views/warranty_claim_views.xml` |
| `od19_service_card` | บัตรบริการ + PM/SLA: `next_service_date`, `sla_deadline`, `is_sla_breached`, `action_confirm/done/cancel/reset_to_draft` | `models/service_card.py`, `views/service_card_views.xml` |
| `od19_quality_control` | ตรวจคุณภาพ: `inspection_type`, `result`, `action_start/pass/fail/cancel/create_nonconformity` + line | `models/qc_inspection.py`, `views/qc_inspection_views.xml` |
| `od19_document_sign` | ลงนามอิเล็กทรอนิกส์: `action_send/resend/reset_draft/expire` | `models/document.py`, `models/document_signer.py`, `models/document_template.py`, `views/document_views.xml`, `views/menu_views.xml` |
| `od19_billing_request` | ขอเปิดบิล AR/AP: `direction`, `state`, `action_submit/reject/reset_draft/cancel`, sequence `BRI/<DIR>/#####` | `models/billing_request.py`, `views/billing_request_views.xml`, `views/billing_request_menus.xml` |
| `od19_ta_asset` | ทะเบียน TA: `od19.ta.plant` ("TA Plant / Site"), `od19.ta.tank` ("TA Tank"), extends `maintenance.equipment`, `res.partner` | `models/od19_ta_plant.py`, `models/od19_ta_tank.py`, `models/maintenance_equipment.py`, `views/od19_ta_menus.xml` |
| `od19_ta_service` | งานบริการ ATG: extends `helpdesk.ticket` + `maintenance.equipment` + `od19.ta.plant`/`od19.ta.tank` | `models/helpdesk_ticket.py`, `models/maintenance_equipment.py`, `views/od19_ta_service_menus.xml` |
| `od19_after_sales_reporting` | Dashboard/KPI: 6 SQL view (`_auto = False`) | `models/report_*.py` (6 ไฟล์), `views/report_after_sales_views.xml`, `data/after_sales_dashboard_data.xml` |

### 9.2 ตั๋วบริการ — `od19_helpdesk_extension`

**ที่มา:** [helpdesk_ticket.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_helpdesk_extension/models/helpdesk_ticket.py) · [helpdesk_ticket_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_helpdesk_extension/views/helpdesk_ticket_views.xml) · [menu_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_helpdesk_extension/views/menu_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-01 | อ่าน `models/helpdesk_ticket.py` | `team_type` เป็น `related="team_id.team_type"` · `is_customer_service` compute = (`team_type == "customer_service"`) · `service_type` เป็น Selection | — |
| V-R10-02 | อ่าน `tests/test_helpdesk_extension.py` | `team_type` มีค่า `internal`/`customer_service` · ใช้ `service_type="repair"` จริง · `action_create_invoice` idempotent + noop ถ้าไม่มี partner | — |
| V-R10-03 | อ่าน `views/helpdesk_ticket_views.xml` | ปุ่ม **Create Invoice** (`action_create_invoice`) + กลุ่ม **Service Information** — แสดงเฉพาะ `is_customer_service = True` | — |
| V-R10-04 | อ่าน `views/menu_views.xml` | 2 เมนู: **Internal Helpdesk** (parent `helpdesk_mgmt.helpdesk_ticket_main_menu`) · **Sales Services** (parent `sale.sale_menu_root`) | — |

### 9.3 สัญญาบริการขาย — `od19_service_contract`

**ที่มา:** [contract.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_contract/models/contract.py) · [contract_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_contract/views/contract_views.xml) · [menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_contract/views/menus.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-05 | อ่าน `models/contract.py` | `_inherit = "contract.contract"` (OCA) · `auto_renew`, `renewal_interval_months`, `renewal_notice_days`, `is_expiring_soon` (compute) · `action_renew` (ขยายทุก dated line ตาม `renewal_interval_months` ดีฟอลต์ 12) · `action_view_service_cards` · cron auto-renew สัญญาที่ `auto_renew` และ `date_end < today` | — |
| V-R10-06 | อ่าน `tests/test_service_contract.py` | ยืนยัน cron auto-renewal + `renewal_notice_days` | — |
| V-R10-07 | อ่าน `views/contract_views.xml` | ปุ่ม **Renew Contract** (confirm "Renew this contract for another term?") · แท็บ **Service** | — |
| V-R10-08 | อ่าน `views/menus.xml` + DB | เมนู **Service Contracts** parent `account.menu_finance_receivables` seq 98 กลุ่ม `group_account_invoice` | — |

### 9.4 เคลมประกัน + Repair — `od19_service_warranty`

**ที่มา:** [warranty_claim.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_warranty/models/warranty_claim.py) · [warranty_claim_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_warranty/views/warranty_claim_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-09 | อ่าน `models/warranty_claim.py` | `_name = 'od19.warranty.claim'` · `claim_type` (Selection) · `state` (6 ค่า) · `under_warranty` (compute/store จาก `lot_id.warranty_status == 'active'` หรือ `_is_product_under_warranty()`) · `action_confirm/start/done/reject/cancel` + `action_create_repair_order` (สร้าง `repair.order`) | — |
| V-R10-10 | อ่าน `views/warranty_claim_views.xml` | ปุ่ม Confirm/Start/Done/Reject/Cancel/Create Repair Order | — |
| V-R10-11 | อ่าน field ประกันบน `stock.lot` + `product.template` | ฟิลด์ประกัน 2 ระดับ (lot + product template) — ดู [10_r10_aftersales.md §T-R10-WARRANTY](10_r10_aftersales.md) §9.1–9.2 | — |

### 9.5 บัตรบริการ + PM/SLA — `od19_service_card`

**ที่มา:** [service_card.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_card/models/service_card.py) · [service_card_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_service_card/views/service_card_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-12 | อ่าน `models/service_card.py` | `_name = 'od19.service.card'` · `next_service_date` compute = `service_date + service_interval` · `sla_deadline` compute = `create_date + sla_hours` · `is_sla_breached` (compute) · `action_confirm/done/cancel/reset_to_draft` | — |
| V-R10-13 | อ่าน `tests/test_service_card.py` | ยืนยัน compute ทั้ง 3 + เคส interval=0 / hours=0 | — |
| V-R10-14 | อ่าน `views/service_card_views.xml` | ปุ่ม Confirm/Done/Cancel/Reset to Draft | — |

### 9.6 ตรวจคุณภาพ — `od19_quality_control`

**ที่มา:** [qc_inspection.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_quality_control/models/qc_inspection.py) · [qc_inspection_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_quality_control/views/qc_inspection_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-15 | อ่าน `models/qc_inspection.py` | `_name = 'od19.qc.inspection'` · `inspection_type` (incoming/outgoing) · `result` · `action_start/pass/fail/cancel/create_nonconformity` · line model `od19.qc.inspection.line` · `stock.picking` มี `action_view_qc_inspections` | — |
| V-R10-16 | อ่าน `views/qc_inspection_views.xml` | ปุ่ม Start/Pass/Fail/Cancel/Create Nonconformity | — |

### 9.7 ลงนามอิเล็กทรอนิกส์ — `od19_document_sign`

**ที่มา:** [document.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_document_sign/models/document.py) · [document_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_document_sign/views/document_views.xml) · [menu_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_document_sign/views/menu_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-17 | อ่าน `models/document.py` | `_name = "od19.document"` · `action_send/resend/reset_draft/expire` | — |
| V-R10-18 | อ่าน model อื่นในโมดูล | `od19.document.signer` (มี `role_name`) · `od19.document.template` · `od19.document.template.role` | — |
| V-R10-19 | อ่าน `views/document_views.xml` | ปุ่ม Send for Signature/Resend/Mark Expired/Reset to Draft/Print · state badge (draft/sent/signed/refused/expired) | — |
| V-R10-20 | อ่าน `views/menu_views.xml` | root **Signing** seq 82 · Documents · Templates | — |

### 9.8 ขอเปิดบิล AR/AP — `od19_billing_request`

**ที่มา:** [billing_request.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_billing_request/models/billing_request.py) · [billing_request_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_billing_request/views/billing_request_views.xml) · [billing_request_menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_billing_request/views/billing_request_menus.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-21 | อ่าน `models/billing_request.py` | `_name = "od19.billing.request"` · `_inherit = ["mail.thread", "mail.activity.mixin", "od19.document.pull.mixin"]` · `direction` (ar/ap) · `state` (draft/submitted/invoiced/rejected/cancelled) · `_ACTIVE_REQUEST_STATES = ("draft","submitted","invoiced")` · sequence `BRI/<DIR>/` padding 5 (`_od19_get_billing_request_sequence`) · `_od19_format_transfer_name` แปลง `WH/IA/IN/00008` → `BRI/AP/WII/00008` · `action_submit/reject/reset_draft/cancel` · `action_create_invoice` (row-level lock `FOR UPDATE` + `_od19_link_target_lines` abort เมื่อจำนวนบรรทัดไม่ตรง) | — |
| V-R10-22 | อ่าน `views/billing_request_views.xml` | ปุ่ม Submit/Create Invoice/Reject/Reset Draft/Cancel/Pull Lines/Manage Source | — |
| V-R10-23 | อ่าน `views/billing_request_menus.xml` | root **Billing Requests** · All Requests · Billing Queue | — |

### 9.9 ทะเบียน TA — `od19_ta_asset`

**ที่มา:** [od19_ta_plant.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_ta_asset/models/od19_ta_plant.py) · [od19_ta_tank.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_ta_asset/models/od19_ta_tank.py) · [maintenance_equipment.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_ta_asset/models/maintenance_equipment.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-24 | อ่าน `models/` | `od19.ta.plant` ("TA Plant / Site", inherit mail.thread + activity) · `od19.ta.tank` ("TA Tank", inherit mail.thread) · extends `maintenance.equipment` · `res.partner` | — |
| V-R10-25 | อ่าน `views/od19_ta_menus.xml` | root **TA Asset Register** seq 85 · Plants & Tanks · Tanks · ATG Equipment · TA Companies | — |

### 9.10 งานบริการ ATG — `od19_ta_service`

**ที่มา:** [helpdesk_ticket.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_ta_service/models/helpdesk_ticket.py) · [od19_ta_service_menus.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_ta_service/views/od19_ta_service_menus.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-26 | อ่าน `models/` | extends `helpdesk.ticket`, `maintenance.equipment`, `od19.ta.plant`, `od19.ta.tank` | — |
| V-R10-27 | อ่าน `views/od19_ta_service_menus.xml` | เมนู Service อยู่ใต้แอป `od19_ta_asset.od19_ta_menu_root` | — |

### 9.11 After-Sales Reporting/KPI — `od19_after_sales_reporting`

**ที่มา:** [report_helpdesk_ticket.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_after_sales_reporting/models/report_helpdesk_ticket.py) · [report_after_sales_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_after_sales_reporting/views/report_after_sales_views.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R10-28 | อ่าน `models/report_*.py` (6 ไฟล์) | 6 SQL view (`_auto = False`): `od19.report.after.sales.ticket` · `.csat.period` · `.product.return` · `.qc.inspection` · `.service.card` · `.warranty.claim` | — |
| V-R10-29 | อ่าน field ของแต่ละ report | ticket: `team_id, team_type, service_type, stage_id, closed, company_id, ticket_count` · csat.period: `period, survey_count, completed_count, avg_score, avg_csat` · product.return: `reason, state, return_count, total_quantity, total_refund_amount` · qc.inspection: `inspection_type, state, result, inspection_count, pass_count, fail_count, nc_count, tested_qty, accepted_qty, rejected_qty, pass_rate` (compute `_compute_pass_rate`) · service.card: `service_type, state, team_id, card_count, sla_breach_count, due_count, overdue_count` · warranty.claim: `claim_type, state, under_warranty, claim_count, avg_turnaround_days` | — |
| V-R10-30 | อ่าน `views/report_after_sales_views.xml` + `__manifest__` | depends: `od19_helpdesk_extension, od19_service_warranty, od19_service_card, od19_product_return, od19_quality_control, od19_iso_customer_satisfaction, od19_dashboard, sale` · data: `views/report_after_sales_views.xml`, `data/after_sales_dashboard_data.xml` · 6 actions (pivot/graph/list) · menu root `menu_od19_after_sales_reporting_root` (parent `sale.sale_menu_root`, seq 45) + 6 sub-menus | — |

### 9.12 โครงเมนูที่ยืนยันจาก DB (`ir_ui_menu`)

รัน `psql -U odoo -h localhost -d odoo19_pdev` (read-only) ตรวจ `parent_id`/`name`/`sequence` — ผลที่ได้:

| เมนู (id) | parent | หมายเหตุ |
|---|---|---|
| Helpdesk / เฮลป์เดสก์ (434) | — | แอพระดับบน |
| Internal Helpdesk (472) | 434 | |
| Internal Tickets (473) / My Internal Tickets (474) | 472 | |
| Sales / การขาย (193) | — | แอพระดับบน |
| After-Sales / บริการหลังการขาย (956) | 193 | กลุ่มใหม่จาก `od19_ui_defaults` |
| Sales Services (475) | 956 | |
| Service Tickets (476) / My Service Tickets (477) | 475 | |
| After-Sales Reporting (720) | 956 | |
| After-Sales Dashboard (727) | 720 | |
| Service Tickets (721) / Warranty Claims (722) / Service Cards (723) / Product Returns (724) / Quality Control (725) / Customer Satisfaction (726) | 720 | |
| Accounting / การบัญชี (132) | — | แอพระดับบน |
| Customers (134) | 132 | |
| Service Contracts / สัญญาบริการ (926) | 134 | |
| Inventory / คลังสินค้า (237) | — | แอพระดับบน |
| Products (249) | 237 | |
| Service Cards (391) / QC Inspections (390) | 249 | |
| Repairs / ซ่อมแซม (417) | — | แอพระดับบน |
| Warranty Claims (427) | 417 | |
| Signing (711) | — | แอพระดับบน |
| Documents (712) / Templates (713) | 711 | |
| Billing Requests / คำขอเปิดบิล (929) | — | แอพระดับบน |
| All Requests (930) / Billing Queue (931) | 929 | |
| TA Asset Register (1024) | — | แอพระดับบน |
| Plants & Tanks (1025) → Tanks (1026) | 1024 | |
| ATG Equipment (1027) | 1024 | |
| Service (1029) → Service Tickets (1030) / My Service Tickets (1031) | 1024 | |
| TA Companies (1028) | 1024 | |
| TA Service (1038) | — | **นอกขอบเขต R10** — มาจาก Service Center `od19_sc_*` (R9 §9.7) [NV-R10-07] |
| Equipment Register (1039) / Service Requests (1042) / Equipment Categories (1045) | 1038 | [NV-R10-07] |

> **สรุป:** OD19 จัดกลุ่มเมนูตอน runtime ด้วย `od19_ui_defaults` + โมดูล Service Center ทำให้แอปบริการกระจายอยู่หลายแอป (Helpdesk · Sales→After-Sales · Accounting→Customers · Inventory→Products · Repairs · Signing · Billing Requests · TA Asset Register) — **ไม่ตรง**กับตำแหน่งใน source XML เพียงอย่างเดียว

### 9.13 ป้ายปุ่ม/ข้อความสำคัญ (ยืนยันจาก source)

| model | ปุ่ม/ฟิลด์ | string (ตาม source) |
|---|---|---|
| `od19.billing.request` | `name` | Number / เลขที่คำขอ |
| `od19.billing.request` | `direction` | AR - ลูกหนี้ / Customer · AP - เจ้าหนี้ / Vendor |
| `od19.billing.request` | validation (AP) | ยังไม่ได้รับต้นฉบับเอกสาร — กรุณาระบุ 'รับต้นฉบับจริงแล้ว' ก่อนออกบิล |
| `helpdesk.ticket` | ปุ่ม | Create Invoice |
| `od19.service.card` | ปุ่ม | Confirm · Done · Cancel · Reset to Draft |
| `od19.warranty.claim` | ปุ่ม | Confirm · Start · Done · Reject · Cancel · Create Repair Order |
| `od19.qc.inspection` | ปุ่ม | Start · Pass · Fail · Cancel · Create Nonconformity |
| `od19.document` | ปุ่ม | Send for Signature · Resend · Mark Expired · Reset to Draft · Print |
| `contract.contract` | ปุ่ม | Renew Contract |

> **หมายเหตุ:** ป้ายปุ่ม/Stage ของ core/OCA ที่แสดงจริงบนหน้าจอ (`helpdesk_mgmt` / `contract` / `repair` / `stock`) ยังไม่ยืนยัน — ติด NV-R10-01…06

---

## 10. การตรวจกลุ่มงาน R11 · ISO / คุณภาพ / ความเสี่ยง (ISO–Quality–Risk)

ตรวจจาก **source จริงใน `custom_addons/`** (13 โมดูล ISO ตระกูล `od19_iso_*`) + **โครงเมนูจาก DB** · ครอบคลุม process 11.1–11.9 ตาม [07_proposed_toc.md §R11](07_proposed_toc.md) · ผลลัพธ์เขียนเป็นคู่มือที่ [10_r11_iso.md](10_r11_iso.md)

### 10.1 โมดูลที่เกี่ยวข้อง (R11)

| โมดูล | หน้าที่ | หลักฐาน |
|---|---|---|
| `od19_iso_document_control` | ควบคุมเอกสาร ISO: `od19.iso.document` (4-level approval + revision) + หมวดเอกสาร/มาตรฐาน + พิมพ์เอกสารควบคุม (merge PDF) | `models/iso_document.py`, `models/iso_document_category.py`, `models/iso_standard.py`, `models/ir_actions_report.py` |
| `od19_iso_dar` | ใบคำขอเอกสาร (DAR) 4-level approval: `od19.iso.dar` + change line + copy record | `models/od19_iso_dar.py`, `models/od19_iso_dar_change_line.py`, `models/od19_iso_dar_copy_record.py` |
| `od19_iso_print_control` | ควบคุมการพิมพ์: ใบขอพิมพ์ · สำเนาควบคุม · ทะเบียนแจกจ่าย | `models/od19_iso_print_request.py`, `models/od19_iso_print_copy.py`, `models/od19_iso_distribution_list.py`, `models/od19_iso_document.py` |
| `od19_iso_nonconformity` | ไม่สอดคล้อง & CAPA: `od19.iso.nonconformity` + `od19.iso.nc.action` | `models/nonconformity.py` |
| `od19_iso_annual_plan` | แผนงาน ISO ประจำปี + ตารางแผนงานทั้งปี | `models/iso_annual_plan.py`, `models/iso_annual_plan_schedule.py`, `models/iso_plan_activity_type.py` |
| `od19_iso_internal_audit` | ตรวจประเมินภายใน: program / audit / finding | `models/audit.py` |
| `od19_iso_risk` | ความเสี่ยงและโอกาส: `od19.iso.risk` + `od19.iso.risk.action` | `models/risk.py` |
| `od19_iso_calibration` | สอบเทียบเครื่องมือวัด + บันทึกการสอบเทียบ | `models/calibration.py` |
| `od19_iso_supplier_quality` | คุณภาพผู้จำหน่าย: evaluation + criteria + บล็อก PO ผู้จำหน่ายไม่ผ่านเกณฑ์ | `models/supplier_quality.py`, `models/purchase_order.py`, `models/res_company.py` |
| `od19_iso_customer_satisfaction` | ความพึงพอใจลูกค้า: survey + item + period report | `models/customer_satisfaction.py` |
| `od19_iso_management_review` | ทบทวนฝ่ายบริหาร: review + input + decision | `models/management_review.py` |
| `od19_iso_training` | ฝึกอบรม & ความสามารถ: course + participant + competence + employee competence | `models/training.py` |
| `od19_iso_reporting` | รายงาน ISO (Dashboard) — inherit `od19.iso.dar` เพิ่ม `sla_due_date` | `models/od19_iso_dar.py`, `views/od19_iso_report_views.xml`, `data/od19_iso_dashboard_data.xml` |

### 10.2 ควบคุมเอกสาร ISO — `od19_iso_document_control`

**ที่มา:** [iso_document.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_document_control/models/iso_document.py) · [ir_actions_report.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_document_control/models/ir_actions_report.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-01 | อ่าน `models/iso_document.py` | `od19.iso.document` (`_inherit mail.thread + mail.activity.mixin`, `_order="code"`, `_rec_name="code"`) · `DOCUMENT_STATUS` 7 ค่า: draft "ร่าง" / review "รอตรวจทาน" / approval "รออนุมัติ" / final_approval "รออนุมัติสุดท้าย" / approved "อนุมัติแล้ว" / rejected "ถูกปฏิเสธ" / obsolete "เลิกใช้" · **4-level approval** ผ่าน `_check_approval_role()` (ตรวจ expected user + ยอม `base.group_system`) | — |
| V-R11-02 | อ่าน `models/iso_document.py` | `_generate_document_code()` = `{PREFIX}-{DEPT}-{NNN}` (จาก `ir.sequence seq_iso_doc_<prefix>`; `XX` เป็น fallback รหัสแผนก) · ถ้า `category.use_sequence` ปิด → code = "" · `_check_code_unique` ("รหัสเอกสาร '%(code)s' มีอยู่แล้วในระบบ") · `_check_revision_format` ("Revision ต้องเป็นตัวเลขเท่านั้น") · actions: submit/review approve+reject/approve+reject/final approve+reject/`action_new_revision`/`action_mark_obsolete`/`action_reset_to_draft` · model `od19.iso.document.revision` (ประวัติการแก้ไข) | — |
| V-R11-03 | อ่าน `models/ir_actions_report.py` | `_inherit = "ir.actions.report"` · 2 ฟิลด์: `od19_iso_document_id` ("ISO Document (เลขที่กำกับ)") + `od19_iso_show_footer` (default True) · `_render_qweb_pdf` รวม (merge) PDF attachments เฉพาะรายงาน `report_iso_controlled_document` | — |
| V-R11-04 | อ่าน `models/iso_document.py` (การใช้งาน) | หมวดเอกสารมีฟิลด์ `prefix` + `use_sequence` · เอกสารผูกมาตรฐานผ่าน `standard_ids` (`od19.iso.standard`) · `document_attachment_ids` (rename ไฟล์ตาม `filename_pattern = {CODE}_{TITLE}_Rev.{REV}`) | — |

### 10.3 ใบคำขอเอกสาร (DAR) — `od19_iso_dar`

**ที่มา:** [od19_iso_dar.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_dar/models/od19_iso_dar.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-05 | อ่าน `models/od19_iso_dar.py` | `DAR_STATUS` 8 ค่า: draft "ร่าง" / review "รอตรวจทาน" / approval "รออนุมัติ" / final_approval "รออนุมัติสุดท้าย" / approved / rejected / cancelled / closed · `_generate_dar_number()` = `"DC%s-%s"` (year2) จาก `ir.sequence od19_iso_dar.seq_iso_dar` | — |
| V-R11-06 | อ่าน `models/od19_iso_dar.py` | `REQUEST_TYPE` 11 ค่า + `DOCUMENT_REQUIRED_TYPES` · `PRINT_REQUIRED_TYPES = ("print","new_with_print","revise_with_print")` · `PRINT_SCOPE` (controlled "สำเนาควบคุม (Controlled)" / uncontrolled "สำเนาไม่ควบคุม (Uncontrolled)") · `_check_document_required` ("ประเภทคำขอ '%s' ต้องเลือกเอกสารอ้างอิงก่อนบันทึก" / "ต้องระบุจำนวนสำเนาที่ขอพิมพ์มากกว่า 0") | — |
| V-R11-07 | อ่าน `models/od19_iso_dar.py` | `_check_approval_role(expected_user_field)` ("ยังไม่ได้กำหนด %s กรุณาตั้งค่าก่อนดำเนินการ" / "เฉพาะ %s เท่านั้นที่สามารถดำเนินการขั้นตอนนี้ได้") · `_apply_approval_effect()` idempotent ด้วย `effect_applied` (ใช้ `sudo()`) · `SLA_DAYS = 5` + `PENDING_STATES` (review/approval/final_approval) + `_cron_dar_sla_reminder()` → "ใบ DAR ค้างเกิน %s วัน" | — |
| V-R11-08 | อ่าน `models/od19_iso_dar_change_line.py` + `od19_iso_dar_copy_record.py` | child models ของ DAR: บรรทัดรายการเปลี่ยนแปลง + ทะเบียนสำเนาที่ขอ | — |

### 10.4 ควบคุมการพิมพ์ — `od19_iso_print_control`

**ที่มา:** [od19_iso_print_request.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_print_control/models/od19_iso_print_request.py) · [od19_iso_print_copy.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_print_control/models/od19_iso_print_copy.py) · [od19_iso_distribution_list.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_print_control/models/od19_iso_distribution_list.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-09 | อ่าน `models/od19_iso_print_request.py` | `REQUEST_STATE` (draft "ฉบับร่าง"/review "รออนุมัติ"/approved "อนุมัติแล้ว"/printed "พิมพ์แล้ว"/cancelled "ยกเลิก") · `REQUEST_TYPE` (new_print "พิมพ์ใหม่"/reprint "พิมพ์ซ้ำ"/replace_revision "พิมพ์แทน (เปลี่ยน revision)") · `_generate_name()` = `"PRN%s-%s"` จาก `seq_iso_print_request` · actions submit/approve/mark_printed/cancel/reset_draft · `_apply_approval_effect` idempotent (`effective_applied`) → `_generate_copies()` | — |
| V-R11-10 | อ่าน `models/od19_iso_print_copy.py` | `COPY_STATE` (reserved "สำรองไว้"/issued "จ่ายแล้ว"/returned "คืนแล้ว"/replaced "ถูกแทนที่ (เปลี่ยน revision)"/destroyed "ทำลายแล้ว"/lost "สูญหาย") · `_compute_name()` = `"%s/P%03d"` → **`{code}/P{NNN}`** (ยืนยัน **NV-R11-03** เฉพาะรูปแบบ) · `_compute_stamp_text()` ("CONTROLLED COPY / UNCONTROLLED COPY … Rev.…") · `_compute_qr_payload` · create() auto `copy_number` ต่อเอกสาร · `_on_document_revision_change` + `_cron_copy_return_overdue()` | — |
| V-R11-11 | อ่าน `models/od19_iso_distribution_list.py` | `LIST_STATE` (draft "ฉบับร่าง"/active "ประกาศใช้"/superseded "ถูกแทนที่ (มี revision ใหม่)") · `COPY_TYPE` (controlled/uncontrolled) · `_generate_name()` = `"DL%s-%s"` จาก `seq_iso_distribution_list` · `action_activate` (supersede siblings + raise ถ้าไม่มี line) · child `od19.iso.distribution.line` | — |

### 10.5 ความไม่สอดคล้อง & CAPA — `od19_iso_nonconformity`

**ที่มา:** [nonconformity.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_nonconformity/models/nonconformity.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-12 | อ่าน `models/nonconformity.py` | `NC_STATUS` 7 ค่า: draft "ร่าง"/open "เปิด"/analysis "วิเคราะห์สาเหตุ"/action "ดำเนินการแก้ไข"/verification "ตรวจสอบผล"/closed "ปิด"/cancel "ยกเลิก" · `NC_SEVERITY` (minor "รอง (Minor)"/major "หลัก (Major)"/critical "ร้ายแรง (Critical)") · `NC_SOURCE` 8 ค่า · `NC_CATEGORY` 9 ค่า · `_order="create_date desc"` · name auto `od19.iso.nc` | — |
| V-R11-13 | อ่าน `models/nonconformity.py` | actions open/analysis/action/verification/close/cancel/reset · `_check_dates` ("วันดำเนินการต้องไม่หลังวันกำหนด") · `_check_verification` ("กรุณากรอกวันที่ตรวจสอบก่อนปิด") · `action_close` ตั้ง `close_date` + `closed_by_id` | — |
| V-R11-14 | อ่าน `models/nonconformity.py` | `_cron_nc_due_reminder(days=7)` (open_states = open/analysis/action/verification) → "การแก้ไขไม่สอดคล้องใกล้ครบกำหนด/เกินกำหนด: %s" · child `od19.iso.nc.action` (action_type corrective/preventive/improvement; status pending/in_progress/done; actions `action_in_progress`/`action_done`) | — |

### 10.6 แผนงาน ISO ประจำปี — `od19_iso_annual_plan`

**ที่มา:** [iso_annual_plan.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_annual_plan/models/iso_annual_plan.py) · [iso_annual_plan_schedule.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_annual_plan/models/iso_annual_plan_schedule.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-15 | อ่าน `models/iso_annual_plan.py` | `PLAN_STATE` (draft/approved/closed) · `MONTH_SELECTION` 01–12 ("ม.ค."…"ธ.ค.") · `MONTH_STATUS` (planned "วางแผน"/in_progress "กำลังทำ"/done "เสร็จ"/overdue "เลยกำหนด") · `reminder_days` default "30,15,7" · `_check_reminder_days` ("รูปแบบแจ้งล่วงหน้าไม่ถูกต้อง ตัวอย่างที่ถูกต้อง: 30,15,7") · `_check_year` · actions `action_approve`/`action_close`/`action_reset_to_draft`/`action_open_matrix` ("ตารางแผนงาน ISO ทั้งปี") | — |
| V-R11-16 | อ่าน `models/iso_annual_plan.py` | line `od19.iso.annual.plan.line` (activity_type_id/responsible/department/frequency/year related store + 12 month compute columns `month_01`…`month_12`) | — |
| V-R11-17 | อ่าน `models/iso_annual_plan_schedule.py` | `SCHEDULE_STATUS` (not_started "ยังไม่เริ่ม"/in_progress "กำลังทำ"/done "เสร็จ") · `is_overdue` (compute + search) · `display_name` = `"{line.name} - {month_label}"` · `_get_display_status(today)` → done/overdue/in_progress/planned · actions `action_start`/`action_done`/`action_reset` · `_notify_channels` ใช้ `notification.service` (fallback message_post) · `_cron_annual_plan_reminder()` | — |

### 10.7 การตรวจประเมินภายใน — `od19_iso_internal_audit`

**ที่มา:** [audit.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_internal_audit/models/audit.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-18 | อ่าน `models/audit.py` | `AUDIT_STATUS` (draft "ร่าง"/planned **"วางแปรยัง"** [typo]/in_progress/report/follow_up/closed/cancel) · `AUDIT_TYPE` 4 (system/process/product/compliance) · `FINDING_SEVERITY` 4 (minor/major/observation/ofi) · `FINDING_STATUS` (open/in_progress/verified/closed) | — |
| V-R11-19 | อ่าน `models/audit.py` | `od19.iso.audit.program` (name/year "ปี"/standard_ids/scope/state draft/approved/closed; actions `action_approve`/`action_close`; `_check_year` → "ปีต้องอยู่ระหว่าง 2000 ถึง 2100") · `od19.iso.audit` name auto `od19.iso.audit` + actions plan/start/report/follow_up/close/cancel/reset + `_check_dates` ("วันที่เริ่มต้นต้องไม่หลังวันที่สิ้นสุด") · cron `_cron_audit_planned_reminder(days=7)` → "การตรวจสอบภายในใกล้ถึงกำหนด: %s" | — |
| V-R11-20 | อ่าน `models/audit.py` | `od19.iso.audit.finding` (severity/status/iso_clause/requirement/evidence/description/correct_action/root_cause/responsible_id/due_date/verification_date/close_date; actions `action_in_progress`/`action_verify`/`action_close`/`action_open`) · cron `_cron_finding_due_reminder(days=7)` | — |

### 10.8 ความเสี่ยงและโอกาส — `od19_iso_risk`

**ที่มา:** [risk.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_risk/models/risk.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-21 | อ่าน `models/risk.py` | `RISK_TYPE` (risk "ความเสี่ยง (Risk)"/opportunity "โอกาส (Opportunity)") · `RISK_STATUS` 8 (draft/identified/analyzed/evaluated/treated/monitored/closed/cancel) · `RISK_CATEGORY` 11 · `LIKELIHOOD_LEVEL` = `SEVERITY_LEVEL` 1–5 ("1 - น้อยมาก"…"5 - สูงมาก") · `RISK_LEVEL` (low ต่ำ/medium ปานกลาง/high สูง/critical วิกฤต) | — |
| V-R11-22 | อ่าน `models/risk.py` | `od19.iso.risk` `_order="risk_score desc, id"` · `risk_score = likelihood × severity` (compute store) · `risk_level` compute (≥20 critical/≥12 high/≥6 medium/else low) · `residual_score` compute · `TREATMENT_TYPE` 7 · **ไม่มี `@api.constrains`** · cron `_cron_risk_due_reminder(days=7)` · child `od19.iso.risk.action` (status pending "รอ"/in_progress "กำลังทำ"/done "เสร็จ") | — |

### 10.9 การสอบเทียบเครื่องมือ — `od19_iso_calibration`

**ที่มา:** [calibration.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_calibration/models/calibration.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-23 | อ่าน `models/calibration.py` | `EQUIPMENT_STATUS` (active "ใช้งาน"/calibrated "สอบเทียบแล้ว"/due "ใกล้หมดอายุ"/overdue "หมดอายุ"/out_of_service "พักใช้งาน"/decommissioned "เลิกใช้") · `CALIBRATION_STATUS` (draft "ร่าง"/scheduled "ตารางสอบเทียบ"/in_progress "กำลังสอบเทียบ"/passed "ผ่าน"/failed "ไม่ผ่าน"/cancelled "ยกเลิก") · `CALIBRATION_TYPE` (internal/external/self) · `ACCURACY_RESULT` (within_tolerance/out_of_tolerance/adjusted) | — |
| V-R11-24 | อ่าน `models/calibration.py` | `od19.iso.calibration.equipment` (`next_calibration_date` compute = last + interval; `calibration_status` compute; `is_overdue`) · `od19.iso.calibration.record` (name จาก `ir.sequence od19.iso.cal`; actions schedule/start/pass/fail/cancel/reset_draft; `action_pass` อัปเดต `last_calibration_date`+`reminder_sent` ของเครื่องมือ) · cron `_cron_calibration_due_reminder(days=7)` → "สอบเทียบใกล้ครบกำหนด: %s"/"หมดอายุสอบเทียบ: %s" | — |

### 10.10 คุณภาพผู้จำหน่าย — `od19_iso_supplier_quality`

**ที่มา:** [supplier_quality.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_supplier_quality/models/supplier_quality.py) · [purchase_order.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_supplier_quality/models/purchase_order.py) · [res_company.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_supplier_quality/models/res_company.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-25 | อ่าน `models/supplier_quality.py` | `SUPPLIER_STATUS` 8 (prospective/evaluated/approved/conditional/rejected/disqualified/suspended/inactive) · `BLOCKED_SUPPLIER_STATUSES = ("disqualified","suspended","rejected")` · `EVAL_STATUS` (draft/in_progress/done/cancelled) · `EVAL_TYPE` (initial/periodic/re-evaluation/special) · `od19.iso.supplier.evaluation` (`total_score`/`max_score`/`percentage` compute ถ่วงน้ำหนัก/`grade` A–F) · criteria `_check_score` ("คะแนนต้องอยู่ระหว่าง 0 ถึง %.2f สำหรับ '%s'") | — |
| V-R11-26 | อ่าน `models/supplier_quality.py` | `action_done` เขียนกลับ `res.partner`: `od19_iso_supplier_status` + `od19_iso_next_evaluation_date` · `res.partner` เพิ่ม 3 ฟิลด์ (`od19_iso_supplier_status`/`od19_iso_next_evaluation_date`/`od19_iso_evaluation_ids`) | — |
| V-R11-27 | อ่าน `models/purchase_order.py` + `models/res_company.py` | ยืนยัน **NV-R11-04**: `_inherit = "purchase.order"` + ฟิลด์ `override_supplier_block`/`override_supplier_block_reason` · `_get_blocked_supplier_message()` ตรวจ `od19_iso_supplier_status in BLOCKED_SUPPLIER_STATUSES` · `_check_supplier_quality_block()` (override เฉพาะ `purchase.group_purchase_manager` หรือ `base.group_system`) เรียกใน `create()` (@api.model_create_multi) + `write()` · `res.company.enable_supplier_quality_block` (default True, "บล็อก PO จากผู้จำหน่ายที่ไม่ผ่านเกณฑ์") | **NV-R11-04 (source)** |

### 10.11 ความพึงพอใจลูกค้า — `od19_iso_customer_satisfaction`

**ที่มา:** [customer_satisfaction.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_customer_satisfaction/models/customer_satisfaction.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-28 | อ่าน `models/customer_satisfaction.py` | `SURVEY_STATUS` (draft/sent/completed/cancelled) · `CSAT_LEVEL` 1–5 · `od19.iso.customer.satisfaction` (`overall_score` compute = (ผลรวม/เต็ม)×5; `overall_csat`; `would_recommend`) · actions sent/complete/cancel/reset/close · item `_check_score` | — |
| V-R11-29 | อ่าน `models/customer_satisfaction.py` | `od19.iso.csat.item` (category 8 ค่า) · `od19.iso.csat.period.report` (`survey_count`/`avg_score` compute; `action_done`) | — |

### 10.12 การทบทวนฝ่ายบริหาร — `od19_iso_management_review`

**ที่มา:** [management_review.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_management_review/models/management_review.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-30 | อ่าน `models/management_review.py` | `MR_STATUS` (draft "ร่าง"/planned **"วางแปรยัง"** [typo]/in_progress "กำลังประชุม"/reviewed "ทบทวนแล้ว"/closed "ปิด"/cancel "ยกเลิก") · `INPUT_TOPIC` 11 ค่า (ISO 9001 §9.3.2) · `DECISION_TYPE` 6 ค่า (ISO 9001 §9.3.3) · actions plan/start/reviewed/close/cancel/reset | — |
| V-R11-31 | อ่าน `models/management_review.py` | child `od19.iso.mr.input` (`topic`/`summary` required + `name_get`) · `od19.iso.mr.decision` (status open/in_progress/done/closed + actions `action_in_progress`/`action_done`/`action_close`) | — |

### 10.13 การฝึกอบรมและความสามารถ — `od19_iso_training`

**ที่มา:** [training.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_training/models/training.py)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-32 | อ่าน `models/training.py` | `COURSE_STATUS` (draft "ร่าง"/planned **"วางแปรยัง"** [typo]/in_progress "กำลังจัดฝึก"/completed "จบหลักสูตร"/cancelled "ยกเลิก") · `COMPETENCE_LEVEL` 1–5 · `od19.iso.training.course` + `_check_max_participants` ("จำนวนผู้เข้าร่วมสูงสุดต้องติดลบไม่ได้") + actions plan/start/complete/cancel/reset | — |
| V-R11-33 | อ่าน `models/training.py` | `od19.iso.training.participant` (pre/post test, competence_level_before/after, certificate) · `od19.iso.competence` · `od19.iso.employee.competence` (level/valid_from/valid_to/source_course_id) · cron `_cron_competence_expiry_reminder(days=30)` → "ความสามารถใกล้หมดอายุ: %s"/"ความสามารถหมดอายุแล้ว: %s" | — |

### 10.14 รายงาน ISO — `od19_iso_reporting`

**ที่มา:** [od19_iso_dar.py](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_reporting/models/od19_iso_dar.py) · [od19_iso_report_views.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_reporting/views/od19_iso_report_views.xml) · [od19_iso_dashboard_data.xml](file:///C:/odoo-dev/odoo19/custom_addons/od19_iso_reporting/data/od19_iso_dashboard_data.xml)

| # | คำสั่ง / วิธี | ผลที่ได้ (บันทึกตามจริง) | NV ที่ปิด |
|---|---|---|---|
| V-R11-34 | อ่าน `models/od19_iso_dar.py` | `_inherit = "od19.iso.dar"` เพิ่ม `sla_due_date` (compute store = `create_date + SLA_DAYS` โดยอ้าง `SLA_DAYS` ของโมดูล DAR) | — |
| V-R11-35 | อ่าน `views/od19_iso_report_views.xml` + `data/od19_iso_dashboard_data.xml` | 8 action รายงาน (pivot/graph/list) + ชุด dashboard "รายงาน ISO" — ดู [NV-R11-09](10_r11_iso.md) เรื่องชื่อ/โดเมนที่แสดงจริง | — |

### 10.15 โครงเมนูที่ยืนยันจาก DB (`ir_ui_menu`)

รัน `psql -U odoo -h localhost -d odoo19_pdev` (read-only) ตรวจ `parent_id`/`name`/`sequence` — ผลที่ได้:

| เมนู (id) | parent | หมายเหตุ |
|---|---|---|
| ISO Management (608) | — | แอพระดับบน (`od19_iso_document_control.menu_iso_root`, seq 650) |
| ควบคุมเอกสาร (609) | 608 | |
| เอกสารควบคุม (610) · ใบคำขอ DAR (973) · ทะเบียนสำเนา (974) · รายงานสรุป DAR (975) | 609 | |
| ทะเบียนแจกจ่าย (986) · ใบขอพิมพ์ (987) · ทะเบียนสำเนาควบคุม (988) | 609 | |
| รายงานการพิมพ์ (989) → ทะเบียนพิมพ์ (990) · ทะเบียนแจกจ่าย (991) · สำเนาค้างคืน (992) | 609 → 989 | |
| แผนงาน ISO ประจำปี (1008) → แผนงานประจำปี (1009) · ตารางแผนงานทั้งปี (1010) | 608 → 1008 | |
| การตรวจสอบภายใน (626) → แผนการตรวจสอบประจำปี (627) · การตรวจสอบ (628) · ผลการตรวจสอบ (629) | 608 → 626 | |
| การจัดการ ISO (611) | 608 | |
| ไม่สอดคล้อง / CAPA (651) → รายการไม่สอดคล้อง (652) | 611 → 651 | |
| การทบทวนระบบจัดการ (658) → รายการการทบทวน (659) | 611 → 658 | |
| ความเสี่ยงและโอกาส (630) → รายการความเสี่ยง/โอกาส (631) | 611 → 630 | |
| การฝึกอบรมและความสามารถ (635) → หลักสูตรการฝึกอบรม (636) · ความสามารถ/ทักษะ (637) · ตารางความสามารถพนักงาน (638) | 611 → 635 | |
| การสอบเทียบเครื่องมือ (620) → เครื่องมือวัดและสอบเทียบ (621) · บันทึกการสอบเทียบ (622) | 611 → 620 | |
| คุณภาพผู้จำหน่าย (632) → การประเมินผู้จำหน่าย (633) · รายชื่อผู้จำหน่ายที่อนุมัติ (ASL) (634) | 611 → 632 | |
| ความพึงพอใจลูกค้า (623) → แบบสอบถามความพึงพอใจ (624) · รายงานรายงวด (625) | 611 → 623 | |
| รายงาน ISO (998) | 608 | |
| งานค้างรออนุมัติ (999) · คำขอที่ใช้งานอยู่ (1000) · เอกสารขึ้นทะเบียน (1001) · เอกสาร ISO ทั้งหมด (1002) · ทะเบียนเอกสารควบคุม (1003) · รายงานประวัติการแก้ไข (1004) · รายงานทะเบียนแจกจ่าย (1005) · ทะเบียนการพิมพ์ (1006) | 998 | |
| ตั้งค่า (612) | 608 | |
| มาตรฐาน ISO (613) · ประเภทเอกสาร (614) · ประเภทกิจกรรมแผนงาน ISO (1011) | 612 | |
| ตั้งค่า ISO Print (993) → Sequences (ISO Print) (994) | 612 → 993 | |
| **ISO Document Control (1074)** → Controlled Documents (1075) · Document Categories (1078) · ISO Standards (1081) | — | **นอกขอบเขต R11** — ไม่มี external id (จากเทมเพลต Service Center `od19_sc_iso`) ชี้โมเดลเดียวกับ `od19_iso_document_control` [NV-R11-10] |
| ปรับปรุง-ISO (982) | 434 (Helpdesk) | **นอกขอบเขต R11** — มาจาก `od19_internal_issue.menu_internal_issue_improvement_iso` |

> **สรุป:** แอปหลักของ R11 = **ISO Management (608)** (`od19_iso_document_control.menu_iso_root`) รวมเมนู 5 กลุ่มย่อย: ควบคุมเอกสาร (609) · แผนงาน ISO ประจำปี (1008) · การตรวจสอบภายใน (626) · การจัดการ ISO (611) · รายงาน ISO (998) · ตั้งค่า (612) · **ถูกจัดกลุ่มตอน runtime ด้วย `od19_ui_defaults`** — และมีแอป ISO Document Control (1074) ที่ซ้ำซ้อน (นอกขอบเขต) มาจาก Service Center

### 10.16 ป้ายปุ่ม/สถานะ/ข้อความสำคัญ (ยืนยันจาก source)

| model | ฟิลด์/ปุ่ม | string (ตาม source) |
|---|---|---|
| `od19.iso.document` | `status` | ร่าง · รอตรวจทาน · รออนุมัติ · รออนุมัติสุดท้าย · อนุมัติแล้ว · ถูกปฏิเสธ · เลิกใช้ |
| `od19.iso.document` | validation | รหัสเอกสาร '%(code)s' มีอยู่แล้วในระบบ · Revision ต้องเป็นตัวเลขเท่านั้น เช่น 00, 01, 02 |
| `od19.iso.dar` | `state` | ร่าง · รอตรวจทาน · รออนุมัติ · รออนุมัติสุดท้าย · อนุมัติแล้ว · ถูกปฏิเสธ · ยกเลิก · ปิด |
| `od19.iso.print.request` | `state` | ฉบับร่าง · รออนุมัติ · อนุมัติแล้ว · พิมพ์แล้ว · ยกเลิก |
| `od19.iso.print.copy` | `state` | สำรองไว้ · จ่ายแล้ว · คืนแล้ว · ถูกแทนที่ (เปลี่ยน revision) · ทำลายแล้ว · สูญหาย |
| `od19.iso.distribution.list` | `state` | ฉบับร่าง · ประกาศใช้ · ถูกแทนที่ (มี revision ใหม่) |
| `od19.iso.nonconformity` | `state` | ร่าง · เปิด · วิเคราะห์สาเหตุ · ดำเนินการแก้ไข · ตรวจสอบผล · ปิด · ยกเลิก |
| `od19.iso.annual.plan.schedule` | `status` | ยังไม่เริ่ม · กำลังทำ · เสร็จ |
| `od19.iso.audit` | `state` (planned) | **วางแปรยัง** [typo — ควรเป็น "วางแผนไว้/วางแผนแล้ว"] |
| `od19.iso.risk` | `risk_level` | ต่ำ · ปานกลาง · สูง · วิกฤต |
| `od19.iso.calibration.record` | `status` | ร่าง · ตารางสอบเทียบ · กำลังสอบเทียบ · ผ่าน · ไม่ผ่าน · ยกเลิก |
| `od19.iso.management.review` | `state` (planned) | **วางแปรยัง** [typo] |
| `od19.iso.training.course` | `state` (planned) | **วางแปรยัง** [typo] |

> **หมายเหตุ:** ป้ายปุ่ม/สถานะในตารางยืนยันจาก `string=` ใน source model/view โดยตรง · แต่ป้ายที่ **แสดงจริงบนหน้าจอ** (override ผ่าน `th.po`/view/`od19_ui_defaults`), external id ของบทบาท `role_iso_qa`, record rule ต่อแผนก และ typo `วางแปรยัง` ยังติด `[NV-R11-01…10]` ตาม R-03/R-09

---

## 11. NV ที่ปิด / ยังเปิด (R1 + R7 + R3 + R4 + R5 + R6 + R10 + R11)

| ID | ประเด็น | สถานะ | หลักฐาน |
|---|---|---|---|
| NV-TOC-03 | โมดูล `[NEW]` ติดตั้งแล้วหรือยัง | **ปิด** | V-01…V-03 |
| NV-RTP-01 (เมนู) | โครงเมนูระดับบน | **ปิด** | V-04 |
| NV-R1-01 | เมนู "ใบเบิกของฉัน" ซ้ำ 2 รายการ | **เปิด** | DB id 984 + 952 |
| NV-R1-02 | Field label ภาษาไทยจริงของฟอร์ม claim (จาก translation) | **เปิด** | ต้องมี credential UI หรือเช็ก `ir_model_fields.field_description` |
| NV-R1-03 | ชื่อเมนู R1 บางรายการ (รถของฉัน / ยื่นใบเบิก) อยู่ในโฟลว์ใด | **เปิด** | เมนู DB 951/961 ยังไม่เจาะโฟลว์ |
| NV-R7-01 | กลุ่มสิทธิ์ที่เห็นเมนู `Thai Tax Reports` / `Cheques` / ทะเบียนใบสำคัญ (record rule รายบรรทัด) | **เปิด** | source บอกเฉพาะกลุ่มอ้างอิง ยังไม่ยืนยัน record rule |
| NV-R7-02 | ป้ายเมนู 2 ภาษา (id 407/410) ที่แสดงจริงตาม user language | **เปิด** | เมนู DB name เป็น JSONB (en_US + th_TH) — ต้องยืนยันที่หน้าจอ |
| NV-R7-03 | รายการย่อยทั้งหมดใต้ `Thai Tax Reports` (ลำดับ/ป้าย) ว่าตรงกับ source menus.xml | **ปิด** | ยืนยัน id 410 + รายการย่อย 16 ตัว (411…927) ตรงกับ source |
| NV-R7-04 | ป้ายปุ่ม confirm ของ OCA `account.billing` (Prepare Payments) ที่แสดงจริง | **เปิด** | ต้องยืนยันที่หน้าจอ/ป้ายปุ่ม — บันทึกใน T-R7-PREPAY §8 |
| NV-R7-05 | เลย์เอาต์/ป้าย mis.report.instance ของ `od19_mis_financial_statements` ที่แสดงจริง | **เปิด** | data-only module — ต้องมี credential UI ยืนยันหน้าจอ MIS |
| NV-R3-01 | ป้ายไทยของแต่ละ `term_type` (7 ค่า) + ป้ายฟิลด์บน sale.order ที่แสดงจริง | **เปิด** | bilingual label ฝังใน source (`string="... / ..."`) — ต้องยืนยันที่หน้าจอ (T-R3-TERMS §4) |
| NV-R3-02 | ป้ายปุ่ม Approve/Reject ของ OCA Tier Validation ที่แสดงจริง | **เปิด** | มาจาก `base_tier_validation` — ต้องยืนยันที่หน้าจอ (T-R3-APPROVAL §8) |
| NV-R3-03 | ตำแหน่งเมนู/ปุ่ม "Print Quotation (with Stamp)" ที่แสดงจริง | **เปิด** | ยืนยันจาก source `ir.actions.report` — ต้องดูตำแหน่งปุ่มบนหน้าจอ (T-R3-STAMP §8) |
| NV-R4-01 | ป้ายปุ่ม "ส่งขออนุมัติ / อนุมัติ / ปฏิเสธ" ของ OCA `purchase_request` ที่แสดงจริง | **เปิด** | มาจาก OCA module — ต้องยืนยันที่หน้าจอ (T-R4-PR §11) |
| NV-R4-02 | ป้ายปุ่ม Submit / Approve / Confirm Order บน purchase.order ที่แสดงจริง | **เปิด** | ฝัง `string="Submit"`/`string="Approve"` ใน view — ต้องยืนยันหน้าจอ (T-R4-APPROVAL §11) |
| NV-R4-03 | ป้าย statusbar ของ purchase.request (draft/to_approve/approved/rejected) | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R4-PR §14) |
| NV-R5-01 | ป้ายปุ่ม Stage/Close ของ core `project` ที่แสดงจริง (เช่น "Mark as Done") | **เปิด** | core module — ต้องยืนยันหน้าจอ (T-R5-PROJECT §11, T-R5-CLOSE §14) |
| NV-R5-02 | ป้ายปุ่มยืนยัน/ป้ายสถานะของ `stock.request.order` (OCA `stock_request`) ที่แสดงจริง | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R5-MATERIAL §11, §14) |
| NV-R5-03 | สิทธิ์/record rule ที่มองเห็นเมนูรายงาน Risk/P&L/Projects without ... จริง | **เปิด** | source ระบุจำกัด `project.group_project_manager` — ต้องยืนยัน record rule (T-R5-CLOSE §20) |
| NV-R6-01 | ป้ายปุ่ม Validate ของ core `stock.picking` ที่แสดงจริง | **เปิด** | core module — ต้องยืนยันหน้าจอ (T-R6-RECEIPT §11) |
| NV-R6-02 | ป้ายปุ่มของ wizard FIFO (As-Of) / BF Revaluation ที่แสดงจริง | **เปิด** | wizard ใน `od19_stock_fifo` — ต้องยืนยันป้ายจริง (T-R6-TRANSFER §11) |
| NV-R6-03 | ป้ายปุ่ม/ป้ายสถานะของ OCA `stock_request` และ core delivery ที่แสดงจริง | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R6-ISSUE §11, §14) |
| NV-R6-04 | ป้ายปุ่ม/สถานะจริงของ OCA `stock.request` / `stock.request.order` | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R6-MATERIAL) |
| NV-R6-05 | สิทธิ์/record rule ของ `od19_department_rule.xml` (ใครเห็นใบเบิกของแผนกใด) | **เปิด** | source อ้าง record rule ตามแผนก — ต้องยืนยัน record rule (T-R6-MATERIAL §20) |
| NV-R6-06 | เส้นทาง "จ่ายของ" ที่แน่นอนว่าใช้ฟลว์ Goods Issue → picking ใด (ชื่อ picking type) | **เปิด** | ต้องยืนยัน picking type จริง (T-R6-MATERIAL §12) |
| NV-R6-07 | โครงรายงานใบเบิก (`report/goods_issue_report.xml`) ที่พิมพ์จริง | **เปิด** | ต้องยืนยันรายงานที่พิมพ์ (T-R6-MATERIAL §13) |
| NV-R10-01 | ป้ายปุ่ม/Stage ของ OCA `helpdesk_mgmt` ที่แสดงจริงบนหน้าจอ | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R10-RECEIVE §11, T-R10-TA-SERVICE §11) |
| NV-R10-02 | ป้ายปุ่ม Print/Preview + Dialog ของ OCA `contract` ที่แสดงจริง | **เปิด** | OCA module — ต้องยืนยันป้ายจริง (T-R10-CONTRACT §11) |
| NV-R10-03 | ป้ายปุ่ม/สถานะจริงของ core `repair.order` (จาก Create Repair Order) | **เปิด** | core module — ต้องยืนยันป้ายจริง (T-R10-WARRANTY §11, §14) |
| NV-R10-04 | สิทธิ์/record rule ของกลุ่ม `group_od19_document_sign_*`, `group_od19_ta_*`, `group_od19_billing_*`, `group_od19_ta_service` | **เปิด** | source ระบุกลุ่มอ้างอิง — ต้องยืนยัน record rule (หลาย Task §4) |
| NV-R10-05 | ป้าย Stat button (Tanks/Equipment/Service Cards) ที่แสดงจริง | **เปิด** | ฝัง `string` ใน view — ต้องยืนยันหน้าจอ (T-R10-TA-ASSET §11) |
| NV-R10-06 | ป้ายปุ่ม "Send for Signature / Resend / Mark Expired" ที่แสดงจริง | **เปิด** | ฝัง `string` ใน view — ต้องยืนยันหน้าจอ (T-R10-DOC-SIGN §11, §12) |
| NV-R10-07 | แอป **TA Service (1038)** + เมนูย่อย (Equipment Register/Service Requests/Equipment Categories) มาจากโมดูลใด (Service Center `od19_sc_*`) | **เปิด** | ยืนยันจาก DB menu 1038/1039/1042/1045 — ต้องยืนยันโมดูลต้นทาง (นอกขอบเขต R10) |
| NV-R10-08 | เนื้อหา **After-Sales Dashboard (727)** ว่ามาจาก `od19_dashboard` (dashboard content) ใด | **เปิด** | DB menu 727 — ต้องยืนยัน dashboard definition (T-R10-KPI §7) |
| NV-R11-01 | external id ของบทบาท `role_iso_qa` (บทบาทอ้างอิง R11) | **เปิด** | ต้องตรวจ `ir_model_data` ของกลุ่ม/บทบาทใน `od19_security_roles` เมื่อมี credential |
| NV-R11-02 | ป้ายปุ่ม/ป้ายสถานะภาษาไทยจริงที่แสดงบนหน้าจอ (รวมป้าย override ผ่าน view/`od19_ui_defaults`) | **เปิด** | source ยืนยัน `string=` ใน model แล้ว — ต้องยืนยันหน้าจอด้วย credential (§10.16) |
| NV-R11-03 | รูปแบบรหัสสำเนาควบคุม `{code}/P{NNN}` — ลำดับ `NNN` ต่อเอกสารหรือทั้งระบบ | **เปิด (source ระบุรูปแบบ)** | V-R11-10: `_compute_name()` = `"%s/P%03d"` + copy_number ต่อเอกสาร — คงเหลือยืนยันการรันจริง |
| NV-R11-04 | การบล็อก PO จริงของผู้จำหน่ายที่ถูกระงับ/ตัดสิทธิ์ (`BLOCKED_SUPPLIER_STATUSES` → ผูก `purchase_order.py`?) | **ปิด (source)** | V-R11-27: `purchase_order.py` (`_check_supplier_quality_block` ใน create/write) + `res_company.py` (`enable_supplier_quality_block`) |
| NV-R11-05 | record rule ตามแผนกของเครื่องมือสอบเทียบ (`od19_iso_calibration` มี `od19_department_rule.xml` หรือไม่) | **เปิด** | ต้องอ่าน security xml ของโมดูล |
| NV-R11-06 | record rule ตามแผนกของ NC/ความเสี่ยง (`od19_department_rule.xml` ใน 9 โมดูล — ระบุชื่อโมดูลครบ) | **เปิด** | ต้องอ่าน security xml ของแต่ละโมดูล |
| NV-R11-07 | typo ป้ายสถานะ `วางแปรยัง` (ของ "วางแผนยัง") ใน management review + training | **เปิด (source ยืนยัน typo)** | V-R11-18/30/32: `AUDIT_STATUS`/`MR_STATUS`/`COURSE_STATUS` มีค่า planned = "วางแปรยัง" — ต้องยืนยันหน้าจอ + เสนอแก้ source |
| NV-R11-08 | ป้าย field บางรายการที่มาจาก translation (`ir_model_fields.field_description`) vs source | **เปิด** | เทียบเมื่อมี credential |
| NV-R11-09 | ชื่อ/โดเมน action ของ report 8 ชุดที่แสดงจริงในเมนู | **เปิด** | V-R11-35: source ยืนยัน 8 action — ต้องเปิดเมนูจริงยืนยันลำดับ/ชื่อไทย |
| NV-R11-10 | เมนู **ISO Document Control (1074)** ไม่มี external id ใน DB — มาจากเทมเพลต `od19_sc_iso` (Service Center) | **เปิด** | §10.15: DB menu 1074/1075/1078/1081 — ต้องยืนยันแหล่งที่มา + สิทธิ์การมองเห็น |

---

## 12. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-03 | AI Agent (Trae) | ฉบับร่างแรก — ตรวจระดับบนสุด (V-01…V-04) + กลุ่มงาน R1 ครบ 6 หัวข้อ |
| r1 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §4 กลุ่มงาน R7 (EXPREV/WHT/CHEQUE/PAYPULL) + NV-R7-01…03 |
| r2 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §4.8–§4.11 (VAT ภ.พ.30/36 · ADVANCE เงินล่วงหน้า · PREPAY Prepare Payments · PETTY เงินสดย่อย) + NV-R7-04; ปิด NV-R7-03 |
| r3 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §4.12 (DOUBTFUL หนี้สงสัยจะสูญ) · §4.13 (ASSETDISP จำหน่ายสินทรัพย์) — ยืนยันเมนูจาก DB (912/913/914/915, 449/450) |
| r4 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §4.14–§4.18 (CLOSURE ปิดงานดำเนินงาน · BRINGFWD ยกยอดปิดงวด · ACCREPORT รายงานบัญชี + Finance Control Board · FINSTAT งบการเงิน MIS · MONEYIN รายงานเงินเข้า) + NV-R7-05; ยืนยันเมนูจาก DB (1013, 296, 737, 326/327/328/329) |
| r5 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §5 กลุ่มงาน R3 ครบ 10 หัวข้อ (CREDITGATE/TERMS/APPROVAL/STAMP/CONTRACT/BILLEVID/RETENTION/PROJECT/REPORT + โครงเมนู) — ยืนยันจาก source 12 โมดูล + DB menu 21 รายการ + reparenting · เพิ่ม NV-R3-01…03 · renumber ส่วน Revision เป็น §7 |
| r6 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §6 กลุ่มงาน R4 ครบ 9 หัวข้อ (PR/RFQ/APPROVAL/PO/REVISION/TERMS/DISCOUNT/BILL/REPORT) — ยืนยันจาก source 7 โมดูลจัดซื้อ + DB menu 26 รายการ · เพิ่ม NV-R4-01…03 · renumber NV เป็น §7, Revision เป็น §8 |
| r7 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §7 กลุ่มงาน R5 ครบ 10 หัวข้อ (JOB/ANALYTIC·TYPE/SEQ·TASK·MATERIAL/GOODS·BILLING·P&L/RISK·SALES-CTX·โครงเมนู Project + Goods Issue·ป้ายฟิลด์) — ยืนยันจาก source 6 โมดูลโครงการ + DB menu 26+2 รายการ + `ir_model_fields` 8 ฟิลด์ · เพิ่ม NV-R5-01…03 · renumber NV เป็น §8, Revision เป็น §9 |
| r8 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §8 กลุ่มงาน R6 ครบ 10 หัวข้อ (RECEIPT/TRANSFER·FIFO·ISSUE·TRANSPORT·RETURN·COUNT·REVALUE + โครงเมนู Inventory/Stock Requests + ป้ายฟิลด์) — ยืนยันจาก source 10 โมดูลคลัง (V-R6-01…27) + DB menu Inventory (237/238/…/735) + `ir_model_fields` 10 ฟิลด์ · เพิ่ม NV-R6-01…07 · renumber NV เป็น §9, Revision เป็น §10 |
| r9 | 2026-12-03 | AI Agent (Trae) | เพิ่ม §9 กลุ่มงาน R10 ครบ 13 หัวข้อ (RECEIVE/CONTRACT/WARRANTY/SERVICE-CARD/QC/DOC-SIGN/BILLING/TA-ASSET/TA-SERVICE/KPI + โครงเมนู + ป้ายปุ่ม) — ยืนยันจาก source 10 โมดูลบริการ + 1 โมดูลรายงาน (V-R10-01…30) + DB menu (434/193/956/475/720/132/134/926/237/249/390/391/417/427/711/929/1024/1038) · เพิ่ม NV-R10-01…08 · renumber NV เป็น §10, Revision เป็น §11 |
| r10 | 2026-12-05 | AI Agent (Trae) | เพิ่ม §10 กลุ่มงาน **R11** ครบ 13 หัวข้อ (DOC-CONTROL/DAR/PRINT/NC/ANNUAL-PLAN/AUDIT/RISK/CALIBRATION/SUPPLIER/CSAT/MR/TRAINING/REPORT) — ยืนยันจาก source 13 โมดูล ISO (`od19_iso_*`, V-R11-01…35) + DB menu (608/609/610/973/974/975/986–992/1008–1010/626–629/611/651/652/658/659/630/631/635–638/620–622/632–634/623–625/998–1006/612–614/1011/993/994 + นอกขอบเขต 1074/982) · **ปิด NV-R11-04 (source)** · เพิ่ม NV-R11-01…10 · renumber NV เป็น §11, Revision เป็น §12 |
