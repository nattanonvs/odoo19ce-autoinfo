# OD19 Source Discount Allocation (กองกลางส่วนลดเอกสารต้นทาง) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างโมดูล `od19_source_discount_allocation` ให้พนักงานบัญชีจัดการ **ส่วนลดเหมาท้ายบิลของเอกสารต้นทาง** ได้ถูกต้อง แม้จะ **เปิดบิลไม่ครบทุกรายการ** และ **แยกเปิดหลายบิลในเวลาต่างกัน** — โดยปันส่วนตามสัดส่วนมูลค่าที่เปิดจริง, บิลปิดยอดดูดเศษ, กระจายลงส่วนลดรายบรรทัด (ฐาน VAT/WHT ถูกต้อง), และมียอดคงเหลือกลางให้ตรวจสอบได้

**Architecture:** โมดูลใหม่ต่อยอด lineage ของ `od19_document_pull` (ไม่แตะ core) — เพิ่มฟิลด์กองกลางบนเอกสารต้นทาง (PO/SO/picking) ผ่าน abstract mixin, เพิ่ม Ledger model ถาวร (`od19.source.discount.allocation`) ที่มี UNIQUE(source_ref, move_id) กันปันซ้ำ, เพิ่มตรรกะปันส่วนบน `account.move` + กระจายลง `account.move.line` โดยปรับ `discount` (ไม่ override ภาษี), และ wizard กรอก/พรีวิว/ยืนยัน

**Tech Stack:** Odoo 19 Community, Python 3.12, QWeb/XML views, Odoo `TransactionCase` tests

**Spec:** [2026-12-17-od19-source-discount-allocation-design.md](file:///c:/odoo-dev/odoo19/docs/superpowers/specs/2026-12-17-od19-source-discount-allocation-design.md)

**Decisions ที่ยืนยันแล้ว:** D1 แนวทาง C (เก็บบนต้นทาง + แก้ได้ + remaining กลาง) · D2 กระจายเป็นส่วนลดรายบรรทัด · D3 AP+AR + PO/ใบรับของ/ใบส่งของ · D4 สัดส่วน + ดูดเศษบิลปิดยอด · D5 ต่อยอด lineage ของ `od19_document_pull`

---

## Test / Run Convention

- Python venv: `c:\odoo-dev\odoo19\venv19\Scripts\python.exe`
- Odoo binary: `c:\odoo-dev\odoo19\odoo-bin`
- Config: `c:\odoo-dev\odoo19\odoo.conf`
- **AGENT_ID:** `trae-od19_source_discount_allocation` · **test port:** `8091` · **DB ทดสอบ:** `odoo19_t_trae-od19_source_discount_allocation`
- รันเทสต์ (isolated, DB ทดสอบส่วนตัว — ตาม convention โปรเจกต์):

```powershell
cd c:\odoo-dev\odoo19
.\run-tests.ps1 -Module od19_source_discount_allocation `
  -Database odoo19_t_trae-od19_source_discount_allocation -HttpPort 8091
```

- **S1 (หลังเทสต์ผ่าน, อัตโนมัติ):** `-u od19_source_discount_allocation` ลง `odoo19_pdev` → deploy ขึ้น `C:\odoo-dev\od19_release\custom_addons` (เทียบ SHA256) → restart `8070` + verify → commit
- ต้องถือ lease: `git:worktree`, `db:odoo19_pdev`, `instance:8070` ผ่าน `agent-lock.ps1`

**หมายเหตุ convention:** โฟลเดอร์ wizard ของโปรเจกต์ใช้ `wizards/` (ไม่ใช่ `wizard/`)

---

## File Structure

**สร้างใหม่ — `custom_addons/od19_source_discount_allocation/`**

| ไฟล์ | หน้าที่ |
|---|---|
| `__manifest__.py` | metadata, depends, data list |
| `__init__.py` | import models, wizards |
| `models/__init__.py` | import ลำดับ model |
| `models/od19_source_discount_allocation.py` | Ledger model (source_ref, move_id, proportion, allocated_amount, …) |
| `models/od19_source_discount_mixin.py` | abstract mixin: ฟิลด์กองกลาง + สูตรปัน + helper |
| `models/purchase_order.py` | inherit PO → mixin + ปุ่ม/wizard |
| `models/sale_order.py` | inherit SO → mixin + ปุ่ม/wizard |
| `models/stock_picking.py` | inherit picking → mixin + ปุ่ม/wizard |
| `models/account_move.py` | ปลายทาง: ปันส่วน + กระจายลงบรรทัด + ปุ่ม |
| `models/account_move_line.py` | `od19_doc_discount_amt` / `od19_doc_discount_base` |
| `wizards/__init__.py` | import wizard |
| `wizards/od19_source_discount_wizard_line.py` | บรรทัด preview |
| `wizards/od19_source_discount_wizard.py` | กรอก/แก้/ปันส่วน |
| `wizards/od19_source_discount_wizard_views.xml` | form view ของ wizard |
| `views/purchase_order_views.xml` | กลุ่มส่วนลด + smart button |
| `views/sale_order_views.xml` | (สมมาตร AR) |
| `views/stock_picking_views.xml` | (สมมาตรรับ/ส่งของ) |
| `views/account_move_views.xml` | กลุ่ม readonly + ปุ่มปันส่วน + คอลัมน์บรรทัด |
| `security/ir.model.access.csv` | สิทธิ์ ledger + wizard |
| `tests/__init__.py` | import test modules |
| `tests/common.py` | helper สร้าง PO/SO/picking + บิล |
| `tests/test_allocation_math.py` | สูตรปัน + ดูดเศษ |
| `tests/test_allocation_ap.py` | AP: PO → 3 บิล |
| `tests/test_allocation_ar.py` | AR: SO → 2 บิล |
| `tests/test_allocation_tax_base.py` | ฐาน VAT/WHT หลังปัน |
| `tests/test_allocation_guards.py` | guard/edge cases |
| `i18n/th.po` | คำแปลไทย |

---

## Task 1: Scaffold โมดูล + manifest

**Files:**
- Create: `custom_addons/od19_source_discount_allocation/__manifest__.py`
- Create: `custom_addons/od19_source_discount_allocation/__init__.py`
- Create: `custom_addons/od19_source_discount_allocation/models/__init__.py`
- Create: `custom_addons/od19_source_discount_allocation/wizards/__init__.py`

- [ ] **Step 1:** เขียน `__manifest__.py` — `version 19.0.1.0.0`, `depends: account, purchase, stock, sale_management, od19_document_pull`, `data` เรียงตาม: security → wizards views → views
- [ ] **Step 2:** เขียน `__init__.py` (import models, wizards) และ `models/__init__.py`, `wizards/__init__.py` แบบว่างก่อน
- [ ] **Step 3:** verify: `python -c "import ast; ast.parse(open(...).read())"` ผ่านทุกไฟล์

---

## Task 2: Ledger model `od19.source.discount.allocation`

**Files:**
- Create: `models/od19_source_discount_allocation.py`

- [ ] **Step 1:** สร้าง model: `source_ref` (Reference required), `move_id`, `partner_id`/`company_id`/`currency_id`, `source_net`, `billed_amount`, `proportion`, `allocated_amount`, `is_final`, `state`, `note`, `allocated_at`, `allocated_by`
- [ ] **Step 2:** `_sql_constraints` UNIQUE(source_ref, move_id) + CHECK(allocated_amount >= 0)
- [ ] **Step 3:** default `allocated_at=fields.Datetime.now`, `allocated_by=env.user`; `company_id` related จาก move
- [ ] **Step 4:** verify: `python -c "import ast; ast.parse(...)"`

---

## Task 3: Abstract mixin `od19.source.discount.mixin` + สูตรปัน

**Files:**
- Create: `models/od19_source_discount_mixin.py`

- [ ] **Step 1:** ฟิลด์: `od19_src_discount_lumpsum`, `od19_src_discount_net` (compute), `od19_src_discount_allocated` (compute), `od19_src_discount_remaining` (compute), `od19_src_discount_state` (compute), `od19_src_discount_allocation_ids` (One2many + inverse source_ref)
- [ ] **Step 2:** contract methods (override ในแต่ละต้นทาง): `_od19_sdd_net_lines()` (บรรทัดที่เปิดบิลได้ + มูลค่าสุทธิ), `_od19_sdd_editable_states()`, `_od19_sdd_allocation_domain()`
- [ ] **Step 3:** helper `_od19_sdd_compute_allocated(source_net, billed_amt, lumpsum, already, remaining)` → dict `{proportion, allocated, is_final}` ตามสูตร §7.1 (round 2 ตำแหน่ง; บิลปิดยอดดูดเศษ)
- [ ] **Step 4:** helper `_od19_sdd_distribute_lines(allocated, line_nets)` → list ของ line_share (บรรทัดสุดท้ายดูดเศษ)
- [ ] **Step 5:** guard `_od19_sdd_check_editable()`
- [ ] **Step 6:** verify ast.parse

---

## Task 4: ต้นทาง PO / SO / picking

**Files:**
- Create: `models/purchase_order.py`, `models/sale_order.py`, `models/stock_picking.py`

- [ ] **Step 1:** `purchase.order`: `_inherit = ["purchase.order", "od19.source.discount.mixin"]`; implement `_od19_sdd_net_lines` = order_line ที่ `qty_to_invoice + qty_invoiced` มูลค่าสุทธิ `price_subtotal`; editable = `state in ('draft','sent','to approve','purchase')` ตามที่โปรเจกต์ใช้
- [ ] **Step 2:** `sale.order`: สมมาตร (ใช้ `_od19_sdd_net_lines` จาก sale.order.line `price_subtotal`)
- [ ] **Step 3:** `stock.picking`: ต้นทางจาก move_ids ที่ผูก purchase_line_id/sale_line_id (มูลค่าสุทธิจากบรรทัดอ้างอิง); editable = `state != 'cancel'`
- [ ] **Step 4:** verify ast.parse

---

## Task 5: ปลายทาง `account.move` + `account.move.line`

**Files:**
- Create: `models/account_move.py`, `models/account_move_line.py`

- [ ] **Step 1:** `account.move.line`: เพิ่ม `od19_doc_discount_amt` (Monetary), `od19_doc_discount_base` (Monetary)
- [ ] **Step 2:** `account.move`: `od19_src_discount_ids` (One2many inverse `move_id`), `od19_src_discount_total` (compute), `od19_src_discount_source_ref` (compute จากบรรทัด lineage), `od19_src_discount_remaining` (compute)
- [ ] **Step 3:** method `_od19_sdd_billed_amount()` — มูลค่าสุทธิของบรรทัดที่ดึงจาก source เข้าบิลนี้ (ใช้ lineage: `purchase_line_id`/`sale_line_ids`/`od19_source_picking_id`)
- [ ] **Step 4:** method `od19_action_allocate_source_discount()` — หา source ราก, คำนวณ allocated, สร้าง/อัปเดต ledger, กระจายลงบรรทัด (ปรับ `discount`), recompute
- [ ] **Step 5:** method `_od19_sdd_apply_lines(allocated)` — กระจายลงบรรทัด + เซ็ต `od19_doc_discount_amt`, `od19_doc_discount_base`, `discount`
- [ ] **Step 6:** hook `write`/`unlink` ของบรรทัด → recompute ledger (ถ้าถอนบรรทัด คืนยอดเข้า remaining)
- [ ] **Step 7:** verify ast.parse

---

## Task 6: Wizard กรอก/พรีวิว/ปันส่วน

**Files:**
- Create: `wizards/od19_source_discount_wizard_line.py`, `wizards/od19_source_discount_wizard.py`

- [ ] **Step 1:** `od19.source.discount.wizard.line`: wizard_id, res_name, net_amount, allocated_preview, selected
- [ ] **Step 2:** `od19.source.discount.wizard`: `source_ref`, `lumpsum`, `allocated`, `remaining`, `line_ids`, `note`; `_compute_preview()`
- [ ] **Step 3:** `action_allocate()` — เรียก allocate ของ move แล้วปิด wizard + notification
- [ ] **Step 4:** verify ast.parse

---

## Task 7: Views + Security

**Files:**
- Create: `views/*.xml` (5 ไฟล์), `wizards/od19_source_discount_wizard_views.xml`, `security/ir.model.access.csv`

- [ ] **Step 1:** views ต้นทาง PO/SO/picking: กลุ่มส่วนลด + smart button เปิด wizard
- [ ] **Step 2:** view `account.move`: กลุ่ม readonly (ส่วนลดที่ได้รับ/ต้นทาง/คงเหลือ) + ปุ่ม "ปันส่วนส่วนลดต้นทาง"
- [ ] **Step 3:** view wizard: header ปันส่วน/ยกเลิก + สรุป + ตาราง preview + note
- [ ] **Step 4:** `ir.model.access.csv`: ledger (read/write/create/unlink ให้ account.group_account_invoice + manager), wizard 2 ตัว
- [ ] **Step 5:** verify: XML well-formed (python xml.dom.minidom parse ทุกไฟล์)

---

## Task 8: Tests

**Files:**
- Create: `tests/__init__.py`, `tests/common.py`, `tests/test_allocation_math.py`, `tests/test_allocation_ap.py`, `tests/test_allocation_ar.py`, `tests/test_allocation_tax_base.py`, `tests/test_allocation_guards.py`

- [ ] **Step 1:** `common.py`: helper สร้างบริษัท/คู่ค้า/สินค้า/PO 3 บรรทัด net 100,000 + ส่วนลด 6,000
- [ ] **Step 2:** `test_allocation_math.py`: ตรวจ `_od19_sdd_compute_allocated` (40k/35k/25k → 2400/2100/1500) + ดูดเศษ
- [ ] **Step 3:** `test_allocation_ap.py`: PO → เปิด 3 บิล → allocated ตรง + remaining = 0 + ledger 3 แถว
- [ ] **Step 4:** `test_allocation_ar.py`: SO → 2 บิล
- [ ] **Step 5:** `test_allocation_tax_base.py`: หลังปัน → `price_subtotal` = เดิม − share; ภาษีตามฐานใหม่
- [ ] **Step 6:** `test_allocation_guards.py`: ปันซ้ำ idempotent · เกิน remaining · ถอนบรรทัดคืนยอด · ยกเลิกบิลคืนยอด · net=0
- [ ] **Step 7:** รัน: `.\run-tests.ps1 -Module od19_source_discount_allocation -Database odoo19_t_trae-od19_source_discount_allocation -HttpPort 8091` → **0 failed / 0 error**

---

## Task 9: S1 Delivery (อัตโนมัติหลังเทสต์ผ่าน)

**Files:** deploy ไป `C:\odoo-dev\od19_release\custom_addons\od19_source_discount_allocation`

- [ ] **Step 1:** ถือ lease `db:odoo19_pdev` + `instance:8070`
- [ ] **Step 2:** `-u od19_source_discount_allocation` ลง `odoo19_pdev` (0 error)
- [ ] **Step 3:** คัดลอกโมดูลขึ้น release + เทียบ SHA256 ต่อไฟล์ (ตรงกันทุกไบต์)
- [ ] **Step 4:** restart `8070` (เจาะจง PID) → verify LISTENING + `GET /web/login` = 200 (ถ้าไม่ขึ้น ต้องกู้กลับ)
- [ ] **Step 5:** commit แยกโดเมน (spec+plan เป็น docs commit; โมดูลเป็น feature commit)
- [ ] **Step 6:** รายงานผล + รอ S2 (+24 ชม. → puat/hist + push)
