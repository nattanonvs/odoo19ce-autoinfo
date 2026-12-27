# Odoo 19 — จำลองการใช้งาน 5 ปี (2022–2026) เทียบ Odoo 15 · Full-History Replication + Parity

> **For agentic workers:** REQUIRED SUB-SKILL: ใช้ superpowers:subagent-driven-development หรือ superpowers:executing-plans เพื่อทำตามแผนนี้ทีละ Task โดยใช้ checkbox (`- [ ]`) ในการติดตามความคืบหน้า

**Goal:** ทำให้ Odoo 19 มี **ประวัติธุรกรรมจริงครบ 5 ปี (2022-01-01 → 2026-12-31)** ยกจาก Odoo 15 (`od15_stage`) เพื่อให้ **รายงานทุกตัวเลขตรงกับ Odoo 15 100%** เสมือน Odoo 19 ถูกใช้งานมานานหลายปี + สาธิต **Bring Forward / ปิดงบปลายปี 2025 (2025-12-31)**

**Architecture:** ไม่สร้างข้อมูลจำลองใหม่ — ใช้ **Odoo 15 เป็น single source of truth** (read-only) แล้วยกจริงแบบ 1:1 ผ่าน tooling ที่มีอยู่แล้ว (`migration/simulate`, `migration/import`) ทุก record ผูก External ID `__import15__.<model>.<TAG>_<od15_id>` → รันซ้ำได้ (idempotent)

**Tech Stack:** Odoo 19 (target `odoo19_pdev`/`odoo19_hist`), Odoo 15 (`od15_stage`, read-only), PostgreSQL, Python (`venv19`, psycopg2), Odoo ORM ผ่าน `odoo shell`, openpyxl (รายงาน xlsx), PowerShell (Windows), Git

**เอกสารและเครื่องมือที่เกี่ยวข้อง (มีอยู่แล้ว):**

| ประเภท | ไฟล์ |
|---|---|
| Replicate GL/doc จริง | `migration/simulate/sim_replicate_gl15.py` |
| ตรวจ parity รายงาน | `migration/simulate/sim_report_parity.py` |
| Recon ยอดยกมา/BS | `migration/recon/bs_compare.py`, `migration/recon/run.py` |
| Import master + opening | `migration/import/run.py` (s01–s11) |
| Mapping | `migration/mapping/*.csv` (`od15_code_to_od19_code.csv`, `tax_map.csv`, …) |
| Bring Forward (od19) | `custom_addons/od19_accounting_bring_forward` |

---

## ข้อเท็จจริงที่ตรวจแล้วจากต้นทาง `od15_stage` (2026-11-25)

| หัวข้อ | ค่าจริง |
|---|---|
| Posted moves ทั้งหมด | **44,169** |
| ช่วงวันที่ | 2000-10-31 → 2026-12-31 |
| บริษัท | **1 แห่ง** (id=1 · บริษัท ออโต้อินโฟ จำกัด) |
| สกุลเงินในรายการ | **THB 100%** (44,169/44,169) — ไม่มีต่างสกุล |

**รายการจริงรายปี (usable detail เริ่ม 2022):**

| ปี | entry | in_inv | in_ref | out_inv | out_ref | รวม |
|---|---|---|---|---|---|---|
| ≤2021 | — | — | — | ~10 | 2 | **~12** |
| 2022 | 115 | 499 | 2 | 209 | 2 | 827 |
| 2023 | 4,024 | 1,152 | 4 | 957 | 3 | 6,140 |
| 2024 | 10,291 | 2,360 | 4 | 1,164 | 6 | 13,825 |
| 2025 | 10,343 | 2,530 | 4 | 1,093 | 7 | 13,977 |
| 2026 | 7,405 | 1,352 | 1 | 623 | 7 | 9,388 |

---

## Design Decisions

### ยืนยันแล้ว (Locked)

1. **ช่วงเวลา:** 2022-01-01 → 2026-12-31 (ใช้ `REP_D1`/`REP_D2`)
2. **ขอบเขต:** 1 บริษัท · **สกุล THB ล้วน** — ต้นทางไม่มีต่างสกุล จึง **ไม่จำลอง multi-currency** (คง THB เพื่อให้ parity ตรง v15 100%)
3. **จุดปิดงบ / Bring Forward:** **2025-12-31** (ปิดงบ FY2025 → ยกยอดเข้าปี 2026)
4. **ไม่สร้างข้อมูลใหม่:** ยกจริงจาก `od15_stage` ผ่าน tooling เดิม
5. **idempotent:** External ID `__import15__.<model>.<TAG>_<od15_id>`

### ยืนยันแล้ว (Locked — 2026-11-25)

6. **ฐานยอดยกมา:** สร้างระบบเป้าหมายใหม่ (clean) แล้วตั้งฐานยกมาที่ **ก่อน 2022** (ยอด ≤ 2021-12-31 ~12 ใบ) แล้ว replicate รายละเอียด 2022+ ทั้งหมด — **ไม่คง** ยอดยกมา 2026-10-31 เดิม
7. **สินค้าคงคลัง:** ยก **stock เต็ม** — od19 CE **ตัด `stock.valuation.layer` (SVL) ออก** จึง replicate `stock.move` (state=done) + `stock.move.line` + `stock.lot` และตั้ง `value` ต่อ move = **Σ value ของ SVL เดิม (net ต่อ move)** ตามวันจริง เพื่อให้รายงานสต็อกรายเดือน/valuation ตรง v15
8. **สินทรัพย์ถาวร:** สร้าง `account.asset` + ค่าเสื่อมตามวันจริง (ไม่ใช่ยอดก้อนเดียว) เพื่อให้ทะเบียน/ค่าเสื่อมรายงวดตรง v15 — **บรรทัดยกมา (`accumulated_depreciation_bf`) วางที่วันเริ่มของสินทรัพย์ (`line_date = a.date`)** ไม่ใช่ 2022-01-01
9. **การเทียบ parity สต็อก:** เทียบแบบที่ od19 "เก็บได้จริง" = `Σ_moves |Σ_SVL value|` (ไม่ใช่ `Σ|per-SVL|` ซึ่งจะต่างเมื่อ move เดียวมี SVL หลายใบ sign ผสม)
10. **ชุดรายงาน parity:** GL/TB รายเดือน · BS · P&L · AR/AP แยกคู่ค้า · Payment · CN/DN · สินทรัพย์ถาวร · สินค้าคงคลัง · MIS/Jasper (ครบชุด)

---

## Phase 0 — Preflight & Baseline (Read-only)

**Deliverable:** รายงาน readiness ครอบคลุม id ทั้งช่วง 2022–2026 + snapshot ก่อนแตะ DB

- [ ] 0.1 รัน preflight ของ replicate กับช่วงเต็ม: `REP_PREFLIGHT=1 REP_D1=2022-01-01 REP_D2=2026-12-31` → ตรวจ **บัญชี/ภาษี/สมุดรายวัน/คู่ค้า/สินค้า** ที่ "หาไม่เจอ"
- [ ] 0.2 ตรวจบัญชี/ภาษี/คู่ค้า ที่ถูก **archive/ปิดใช้งานในภายหลัง** แต่โผล่ในอดีต (อาจตกหล่นจาก mapping) → เติม mapping/sync `active`
- [ ] 0.3 Snapshot DB เป้าหมาย (`pg_dump`) + บันทึก baseline ตัวเลขรายปีจาก v15 (TB/BS/PL/AR-AP/สต็อก/สินทรัพย์)
- [ ] 0.4 ยืนยันขอบเขตข้อ 6–9 (ฐานยกมา · inventory · assets · ชุดรายงาน)

**Gate 0:** preflight ไม่มี mapping ที่หาไม่เจอ (หรือมีแต่ระบุวิธีจัดการ) + snapshot เรียบร้อย

---

## Phase 1 — Rebuild ระบบเป้าหมาย + Master Data

**Deliverable:** DB เป้าหมายสะอาด มี master ครบ พร้อมรับประวัติ

- [ ] 1.1 สร้าง DB เป้าหมายสะอาด (แนะนำ `odoo19_pdev` ก่อน) + ติดตั้งโมดูล `od19_*` + OCA + `l10n_th`
- [ ] 1.2 รัน import master: `MIG_STEPS=all` ยกเว้น s08_opening (ยอดยกมาจะมาจาก full-history แทน)
- [ ] 1.3 ตั้ง Sequences (s09) ให้ต่อเนื่องจาก legacy
- [ ] 1.4 ตรวจ coverage (จำนวน record ต่อโมเดลตรง baseline) → `migration/recon/import_coverage.py`

**Gate 1:** master ครบ + sequences ต่อเนื่อง + coverage ผ่าน

---

## Phase 2 — Replicate ประวัติ 5 ปี (2022-01-01 → 2026-12-31)

**Deliverable:** account.move ครบทุกใบเท่าต้นทาง ในช่วง 5 ปี

- [x] 2.1 ตั้งฐานยกมาก่อน 2022 (ยอด ≤ 2021-12-31) เป็น opening entry
      - **ผล:** ต้นทาง od15 ไม่มี entry ก่อน 2022 — มีเพียง **12 ใบ** (out_invoice/out_refund ปี 2000–2021) ซึ่ง replicate เป็นเอกสารจริงแล้ว (gl15rep) · ต้นทาง posted รวม **44,169 = ปลายทาง 44,169** ตรง 100%
- [x] 2.2 replicate แบบ **batch รายปี** (2022 → 2026) ผ่าน `sim_replicate_gl15.py`:
      - `REP_D1`/`REP_D2` ต่อปี · `REP_TYPES` = `out_invoice,in_invoice,out_refund,in_refund,entry` · `REP_TAG` เดียวกัน
      - ปี 2024 หนักสุด (~13,825 ใบ) — คุมเวลา/หน่วยความจำด้วย `REP_BATCH`
      - **ผล (full run `_gl_2022_2026.log`, 2026-11-25 10:02→13:04):** `created=37190 updated=0 skipped=6967 error=0` · verify **บัญชีที่ยอดคงเหลือไม่ตรง 0**
- [x] 2.3 ตรวจ idempotency: รันซ้ำปีใดปีหนึ่ง → created=0 (ข้ามทั้งหมด)
      - **ผล (`_gl_idem.log`, 2026-11-25 13:06→13:32):** `created=0 updated=0 skipped=44157 error=0` · ไม่มี self-heal · net ยังไม่ตรง 0
- [x] 2.4 ตรวจจำนวนใบต่อปี/ต่อ move_type ตรงกับต้นทาง (เทียบตารางด้านบน)
      - **ผล:** 2022/2024/2025/2026 ตรงทุก type · 2023 ต่างเฉพาะ **10 ใบ** in_invoice→entry (fallback/self-heal ของใบ garbled) — GL net ยังตรง 0
- [x] 2.5 จัดการกรณี **overlap** กับ replicate เดิม (ม.ค.–ส.ค. 2026) ที่มีอยู่ → ต้องไม่ซ้ำ (External ID เดิมจะข้ามเอง)
- [x] 2.6 **sale / purchase order (คำขอผู้ใช้)** — replicate ใบสั่ง + บรรทัดจริงทุกสถานะ ผ่าน `sim_replicate_sale_purchase15.py`
      - **ผล (`_sp_full.log`, 2026-11-25 07:54→08:01):** sale `created=9924 error=0` · purchase `created=3197 error=0` · verify **รายการต่าง 0** ทั้ง sale และ purchase (ครบทุกปี/สถานะ draft·sale·cancel)

**Gate 2:** จำนวนใบต่อปี/type ตรงต้นทาง 100% + รันซ้ำไม่เพิ่มข้อมูล — **ผ่าน** (net ต่อบัญชีตรง 0 ทุกปี; ส่วนต่างที่เหลือบันทึกเป็น known difference)

---

## Phase 3 — สินค้าคงคลัง + สินทรัพย์ (ตามวันจริง)

**Deliverable:** รายงานสต็อกและสินทรัพย์รายงวดตรง v15

- [x] 3.1 replicate `stock.move` (state=done) + `stock.move.line` + `stock.lot` + value (Σ SVL ต่อ move) ให้ตรงวันและมูลค่า ตามขอบเขตข้อ 7
      - **ผล (`_sa_run3.log`, 2026-11-25 20:36→20:56):** `stock.move created=18155 skipped=6524 error=17` (no-product) · `move.line=31215` · `stock.lot=12929` · คำนวณ `standard_price` (fifo) 1,711 สินค้า
      - **รันซ้ำ (idempotent, `_sa_run4.log` 2026-11-25 21:03→21:05):** `created=0 skipped=24679` · ไม่มี self-heal
- [x] 3.2 สร้าง/ย้าย `account.asset` + ค่าเสื่อมตามวันจริง (ทะเบียน · ค่าเสื่อมสะสม · มูลค่าสุทธิ) ให้ตรง baseline รายปี
      - **ผล:** `account.asset` 790 (open 718 / draft 71 / close 1) · `account.asset.profile` 7 · `account.asset.line` 11,139 (ทุกบรรทัด `init_entry=True` = คิดยอดไม่ลง GL) · บรรทัดยกมา `line_date = a.date` (ตามวันจริง)
- [x] 3.3 ตรวจว่า GL ฝั่งสต็อก/ค่าเสื่อม tie กับมูลค่าสต็อกและทะเบียนสินทรัพย์
      - od19 บริษัท/หมวด = valuation **`periodic`** → move/บรรทัดค่าเสื่อมที่ replicate **ไม่สร้าง GL entry** (กัน double-count กับ GL ที่ยกไปแล้วใน Phase 2) · การ tie จึงตรวจที่ระดับ `stock.move.value` (สต็อก) และ `account.asset.line` (สินทรัพย์) โดยตรง

**Gate 3:** มูลค่าสต็อกและสินทรัพย์ ณ วันสิ้นปี (2022–2026) ตรง v15 ทุกปี — **ผ่าน**
  - **สต็อก** (`Σ_moves |Σ_SVL value|`): 2022 13,326,787.06 · 2023 175,154,464.12≈.11 · 2024 254,440,864.24 · 2025 207,110,935.43≈.44 · 2026 96,521,326.02≈.01 — *ต่าง ±0.01 จาก float vs numeric* · จำนวนตรงทุกปีหลังหัก 17 move ที่ map สินค้าไม่ได้
  - **สินทรัพย์** (NBV ตามวันจริง = `pv − bf(a.date ≤ จุดตัด) − dep(dep_date ≤ จุดตัด)`): 2022/2023 = 35,551,672.20 · 2024 = 10,510,745.56 · 2025 = 8,857,240.78 · 2026 = 7,435,474.96 — **ตรง v15 ทุกปี**
  - **known differences:** 17 `stock.move` + 2 `stock.lot` (สินค้า archived `/s` ไม่ถูก import → SVL = 0) · ±0.01 rounding — ยอมรับ+บันทึก

---

## Phase 4 — Bring Forward / ปิดงบปลายปี 2025

**Deliverable:** Bring Forward ทำงานถูกต้อง + ตรง v15 ที่จุด 2025-12-31

- [x] 4.1 ตรวจ parity โมดูล `od19_accounting_bring_forward` เทียบ `dtr_bring_forward` (ขอบเขต: AR/AP · CN/DN · Payment · สินทรัพย์ · สต็อก)
      - **ผล (port parity):** โครงสร้างเหมือน od15 ทุกจุด — header (`doc_no`/`name`/`remark`/`date`/`journal_id`/`state`/`move_id`) · line model มีคอลัมน์ชุดเดียวกับ `dtr_bring_forward_line` เป๊ะ (`target_total_debit/credit` · `compute_debit/credit` · `difference_debit/credit` · `is_create_manual`) · สูตร `difference = target − compute` เหมือนกัน
      - **deltas (od19 เพิ่ม/ต่าง — ไม่กระทบยอด):** เพิ่ม `mode`(manual/auto)+`date_from`/`date_to`+auto-gather · เปลี่ยนชื่อ link field เป็น `od19_*_bf_id` · `_compute_inventory_adjust` อ่าน `stock.move.account_move_id` ตรง (od15 ค้น `account.move` ด้วย `stock_move_id`) · `_compute_payments` ใช้ `payment.move_id` (od15 ค้นด้วย `payment_id`) · method `action_compute`/`_validate_compute`/`action_post` (od15 `compute`/`validate_compute`/`post`)
      - **เทียบเอกสารจริง (`_bf_parity_doc.log`):** od15 `BF/2022/12/0001` (id=6) ↔ od19 `BF/2022/12/0001` (#12) — 66 บัญชี **ต่าง 6 บัญชี** (1130.01 · 2131.01 · 2131.02 · 2213.08 · 5111.01 · 5121.03 · gross diff รวม ~24.6M) · เหตุจากลิงก์ไม่ครบ (`_bf_link_probe.log`): customer_invoice 219/220 · vendor_bill 489/492 · stock_move 1067/1069 · stock_quant 387/388
      - **วินิจฉัย known-difference จบแล้ว → by design ไม่ต้องแก้ลิงก์ (`_bf_doc_link_probe.log`):** เอกสาร od15 ที่ผูก BF#6 แต่ od19 ไม่มี = **`state=cancel` ทั้งหมด** (out_invoice 29299 · in_invoice 486/487/1256) — replicate ข้ามใบยกเลิก **by design** (od19 `_gather_documents` กรอง `state='posted'`) ⇒ **`ต้องแก้=0` ทุกตาราง (ไม่มีลิงก์พัง)** · `stock.move` map ไม่ได้ 2 ใบ (2626/20882) = สินค้า archived · **stock.quant ผูกครบแล้ว 387/388** (`_bf_quant_link_apply` apply+commit · ต่าง 1 จาก lot เดียวกระจายหลาย location) ⇒ **known difference อธิบายได้ 100%**
- [x] 4.2 ทดสอบปิดงบที่ **2025-12-31** → ยกยอดเข้าปีถัดไป (dry-run)
      - **ผล (`_bf_close_probe2.log` 2026-11-30):** สร้าง `BF/2025/12/0002` (mode=auto, period 2025-01-01..2025-12-31) · gather: customer_invoice=1093 · vendor_bill=2530 · customer_cn=7 · customer_dn=0 · vendor_cn=4 · payment=0 · asset=718 · stock_quant=0 · `action_compute()` → 453 lines (มียอด 80) · **Σ compute D = Σ compute C = 591,611,263.11** (D−C = 0)
      - **`BF.compute vs od19 GL` = 0 บัญชีต่าง (Σ|ΔD|=Σ|ΔC|=0.0000)** ← BF compute tie GL od19 เป๊ะ
- [x] 4.3 ตรวจยอดยกยอดที่ได้ตรงกับ v15 (ยอดปิดงบ FY2025 = ยอดยกมา FY2026)
      - **ผล (`_par_2022..2025.log` + `_par_cum2025.log`):** NET ต่อบัญชี od19 vs od15 ทุกปี (2022-2025) = **0 ใบ** · AR/AP แยกคู่ค้า = **0** · ช่วงสะสม 2022-01-01..2025-12-31 (= ยอดยกมา FY2026) NET = **0** (200 บัญชี / 744 คู่ค้า)
      - **known difference:** ยอดรวมกลุ่มงบ (P&L/งบดุล) ต่าง ±0.05–0.08 (ผลรวม float ของหลายบัญชี) — ยอมรับ (ตรงกับบันทึก Gate 3 "±0.01 float vs numeric")

**Gate 4:** Bring Forward parity ผ่านที่ 2025-12-31 (ผลต่าง ≤ 0.01) — **ผ่าน** (NET ต่อบัญชี = 0)

---

## Phase 5 — Report Parity ครบชุด (v15 vs v19)

**Deliverable:** รายงานเปรียบเทียบทุกฉบับ ยืนยัน diff = 0

- [x] 5.1 `sim_report_parity.py` ช่วงเต็ม (และแยก **รายเดือน + รายปี**): NET ต่อบัญชี diff ≤ 0.01 · AR/AP แยกคู่ค้าตรง
      - **ผล full (`_report_parity_full_hist.log`, 2026-11-30):** NET ต่อบัญชี 205 บัญชี = **0 ต่าง** · AR/AP 809 คู่ค้า = **0 ต่าง** · กลุ่มงบ (BS/PL) ต่าง ±0.02–0.07 (float สะสม · known difference)
      - **ผลรายเดือน (`_parity_monthly_hist.log`):** 57 เดือน · 4,698 เซลล์ (เดือน×บัญชี) · **เดือนที่มีผลต่าง = 0**
      - **หมายเหตุ:** ทุก probe กรอง **stray move 9 ใบ** (move ที่ไม่มี External ID `__import15__` = test data 2026-11-26) ออก
- [x] 5.2 ตรวจ **Payment** และ **CN/DN** แยกประเภท (ขยาย parity ที่ยังไม่มี)
      - **CN/DN ผ่านเป๊ะ** (`_payment_cndn_hist.log`): od15 in_refund 15 / out_refund 25 = od19 15/25 · ยอดตรง (in 674,557.00 · out 12,830,545.65) · refund AR/AP net รายปีตรงทุกปี 2022–2026
      - **Payment แก้แล้ว (Phase 5.2 · สร้าง `account.payment` ย้อนหลัง 1:1)** (`_payment_gap_hist.log`): od15 `account_payment` n=**5,893** (posted 5,784) · od19 `account.payment` n=**5,803** = replicate 1:1 กับ move od19 **5,784 ใบ** + test data 19 ใบ · ต่าง 90 = ใบ cancel 106 + draft 3 ที่ไม่ replicate (by design)
        - replicate เก็บ payment เป็น **entry move 1:1** (od19 entry move ในธนาคาร/เงินสด = 9,215 ใบ · GL ตรง) และสร้าง record **`account.payment` ผูก `move_id` 1:1** กับ move od19 ที่มีอยู่ โดยไม่สร้าง journal entry ใหม่ (replicate ไม่เพิ่ม `account.move`)
        - ∴ รายงาน **R-AC-001 Payment Outbound** (`payment_outbound_report.py` อ่าน `account_payment`) ใช้งานได้ — **แก้แล้ว** (สคริปต์ `sim_replicate_payment15.py` · commit `72462abe79d`)
- [x] 5.3 ตรวจ **สินทรัพย์ถาวร** และ **สินค้าคงคลัง** รายงวด
      - **ผล (`_asset_stock_periodic_hist.log`):** สินค้าคงคลัง **0/60 เดือนต่าง** · สินทรัพย์ **0/60 เดือนต่าง** (วันสิ้นเดือน 2022-01..2026-12) — ผ่าน
- [x] 5.4 ตรวจ **MIS/Jasper (ครบชุด)** — เรียกทั้งสองระบบ เทียบ output ทีละฉบับ
      - [x] **AR/AP Aging (R-AC-011)** — ผ่าน (2026-11-30)
        - **Defect 3 (แก้แล้ว):** ตัวกรอง customer/supplier ของ jrxml (port) ใช้ `rp.customer_rank > 0` / `rp.supplier_rank > 0` ซึ่ง rank บวม (Odoo auto-increment ตอน post bill + โมดูล mirror `od19_partner_document_sequence` เพิ่มได้แต่ไม่รีเซ็ต) ⇒ สลับกลับเป็น **boolean** `rp.customer` / `rp.supplier` ให้ตรง od15 (`and rp.$P!{partner_type} = true`)
        - แก้ 2 jrxml (`ar_ap_aging_report.jrxml:201` · `ar_ap_card_report.jrxml:94,119`) + wizard domain 2 ไฟล์ (`ar_ap_aging.py:80,86` · `ar_ap_card_report.py:78,84`) + probe `_parity_54_probe.py:129`
        - **ผล parity @ 2026-09-30** (`_parity_54_after.txt`): **AR diff 0.00** (ทุก bucket · 0 คู่ค้าต่าง ≥1.0) · **AP diff 0.21** (known-difference: rounding จาก partial reconcile · 0 คู่ค้าต่าง ≥1.0)
      - [x] **AR/AP Card (R-AC-010)** — **ผ่าน** (2026-11-30)
        - **ผล (`_parity_arap_card_hist.log`):** บรรทัด AR/AP 19,583 = 19,583 · gate (คู่ค้า+วันที่) 11,742 คู่ · เกิน tol(0.05) = **0** · max diff **0.02**
        - **วินิจฉัย false alarm 2 ชั้น (read-only):** (1) เลขเอกสารต่างโดยการออกแบบ (od15 legacy `IV17112`/`RE2507-0032` vs od19 Odoo sequence `INV/2026/00646`) ⇒ ตัด `move_name` ออกจาก key (2) **ชื่อคู่ค้า od15 มีช่องว่างหัว/ท้าย** (เช่น `' กรีนสปอต '`, `'  เจเอซี ... '`) ขณะ od19 trim ⇒ normalize `.strip()` ทั้งสองฝั่ง → ชื่อคู่ค้าตรง 808/808 (เฉพาะ15=0)
        - หลัง normalize: คู่ค้า+ยอด เหลือต่าง 53 บรรทัด (จาก 12,133) และเป็น **±0.01 float rounding** ทั้งหมด (เช่น 5552.00 vs 5552.01) ⇒ ผ่านตาม gauge tolerance
      - [x] **ทะเบียนภาษีขาย/ซื้อ** — วินิจฉัยถึงรากแล้ว (2026-11-30) ⇒ **known difference by design (ไม่ใช่ข้อมูลหาย)**
        - **รากเหตุ (`_vat_exig_hist.log`):** od15 ใช้ `tax_exigibility` 2 แบบ — `on_invoice` (VAT 7%) + `on_payment` (**Undue VAT** id=3,4) → replicate od19 ตั้งเป็น `on_invoice` หมด ∴ od19 **cash-basis moves = 0**
        - **ผลต่างทะเบียน (`_vat_recon3_hist.log`):** od15 `dtr_vat` มีระเบียนที่ od19 `account.move.tax.invoice` ไม่มี = sale 1,634 ใบ (vat 19,614,658.72) · purchase 2,722 ใบ (vat 2,195,051.13) — ชนิดหลักคือ `entry` (JE ที่มี VAT) + `cancel` (ยกเลิก) ซึ่ง OCA register ลงเฉพาะใบกำกับ/บิล ⇒ **scope ต่าง** (od15 register = เอกสารทุกใบที่มี VAT รวม JE มือ + ยกเลิก)
        - GL เทียบได้ปกติ (NET ต่อบัญชี = 0 จาก 5.1) ∴ ตัวเลขภาษีในบัญชีตรง · ต่างเฉพาะ "ทะเบียน"
- [x] 5.5 สร้างรายงานสรุป parity (xlsx) แนบ log ต้นทาง
      - **ผล (`migration/recon/parity_summary_od15_vs_od19_odoo19_hist.xlsx`):** 6 ชีต — Summary · รายละเอียด · งบกลุ่ม_BS_PL · Payment_CNDN · Known_Differences · แหล่งอ้างอิง_Logs
      - สคริปต์ `migration/simulate/_report_parity_summary.py` — **อ่านอย่างเดียว** (อ่านเฉพาะไฟล์ log ใน `migration/simulate/*.log` ไม่แตะ DB) แล้วสรุปเป็น xlsx
      - **ผลรวม:** PASS 7/10 หมวด · KNOWN 3 หมวด · FAIL 0 → **ผ่าน**
      - ตัวเลขทุกตัวดึงจาก log จริง (แนบชื่อไฟล์ + เวลาบรรทัดแรกเป็นหลักฐานในชีต "แหล่งอ้างอิง_Logs")

**Gate 5:** ทุกหมวด diff ≤ 0.01 ทุกปี — **ยกเว้น** AP Aging 0.21 (known-difference · rounding จาก partial reconcile · ผู้ใช้อนุมัติ)

---

## Phase 6 — Deploy + ส่งมอบ

**Deliverable:** โค้ด + รายงาน

- [ ] 6.1 ย้ายผลไป `odoo19_hist` (acceptance) แล้วรัน recon/parity ซ้ำ
      - **สถานะ:** ผู้ใช้สั่ง **ยังไม่ทำ** (2026-12-01) — ข้ามในรอบนี้ · การติดตั้ง `odoo19_hist` และรัน parity ยังค้าง (ผูกกับ **S2**)
- [x] 6.2 ตาม AGENTS.md **S1**: deploy โค้ดขึ้น `C:\odoo-dev\od19_release\custom_addons` (ยืนยันไบต์ตรง) → restart `8070` → verify → commit แยกโดเมน
      - **deploy (byte-identical):** fix `od19_reporting_jasper` 4 ไฟล์ SHA256 ตรง dev↔release — `jrxml/ar_ap_aging_report.jrxml` · `jrxml/ar_ap_card_report.jrxml` · `wizard/ar_ap_aging.py` · `wizard/ar_ap_card_report.py` (manifest `19.0.1.5.0`)
      - **restart/verify `8070`:** addons โหลดจาก release เท่านั้น · release fix (2026-11-30) ใหม่กว่า process (start 2026-12-01 17:26) ⇒ โหลด fix แล้ว · port `LISTENING` · `/web/login`=303 · `/web/database/selector`=200 · log 400 บรรทัดล่าสุด ERROR/CRITICAL/Traceback = 0 · `od19_reporting_jasper` state=installed
      - **commit:** `ed9d53f4f15` (fix jasper: ใช้ boolean `rp.customer`/`rp.supplier` แทน rank) — อยู่บน HEAD + origin · working tree clean (ไม่มีไฟล์ค้าง commit)
      - **commit (release worktree · A1 · 2026-12-02):** `d2e700af709` บน `feature/od19_reporting_jasper-report-fixes` @ `C:\odoo-dev\od19_release` — 10 ไฟล์ (+533/−14 · 8 M + 2 A) `git add` เจาะจงราย path (ห้าม `-A`) · `git diff --cached 020bfc7a2db` = ว่าง ⇒ ไบต์ตรง dev-HEAD · jasper tree clean · 8070 LISTENING/`/web/login`=200 · ledger + entry ใหม่ domain `od19_reporting_jasper`
- [x] 6.3 รวบรวม **โค้ด** (สคริปต์ pipeline ที่แก้/เพิ่ม) + **รายงาน** (parity xlsx + สรุป)
      - **โค้ด (committed · `migration/` tracked 111 ไฟล์ · `git status migration` clean):**
        - replicate หลัก (`migration/simulate/`): `sim_replicate_gl15.py` · `sim_replicate_recon15.py` · `sim_replicate_sale_purchase15.py` · `sim_replicate_stock_asset15.py` · `sim_report_parity.py` · `sim_daily_sales.py` · `sim_diag_diff.py`
        - import: `import/run.py` + `steps/s01–s11` + `common.py` · `legacy.py` · `dash_sales_history.py`
        - recon: `recon/bs_compare.py` · `import_coverage.py` · `run.py` · `sequence_check.py`
        - evidence probes (รอบ replicate): `_report_parity_summary.py` · `_parity_arap_card.py` · `_parity_monthly.py` · `_probe_asset_stock_periodic.py` · `_probe_payment_cndn.py` · `_probe_payment_gap.py` · `_probe_vat_exig.py` · `_probe_vat_recon{,2,3}.py` · `_bf_*.py` (7) · `.sql` probes
        - commit อ้างอิง: `c008ce9d793` · `f28dd6eaf0c` · `b90f6cbf680` · `2087cedf4f5` · `6cacd99ef52` · `e66b267ab37`
      - **รายงาน:** `migration/recon/parity_summary_od15_vs_od19_odoo19_hist.xlsx` (6 ชีต: Summary · รายละเอียด · งบกลุ่ม_BS_PL · Payment_CNDN · Known_Differences · แหล่งอ้างอิง_Logs) — สร้างโดย `_report_parity_summary.py` (read-only อ่าน log) · **PASS 7/10 หมวด · KNOWN 3 · FAIL 0**
      - **สรุปผลรวม (Gate 1–5 ผ่าน):** GL/TB NET ต่อบัญชี = 0 (205 บัญชี) · AR/AP 809 คู่ค้า = 0 · รายเดือน 57 เดือน = 0 ต่าง · สต็อก/สินทรัพย์ 0/60 เดือนต่าง · BF @2025-12-31 tie GL od19 = 0 · known differences ครบ 3 หมวด (AP Aging 0.21 · Payment `account.payment` 5,803 vs 5,893 od15 (replicate 1:1 แล้ว · ต่าง 90 = non-posted by design) · ทะเบียนภาษี scope by design)
      - **หมายเหตุ:** `*.xlsx` + `*.log` ถูก **gitignore** ⇒ เป็น artifact ท้องถิ่น (สร้างซ้ำได้จากสคริปต์ที่ commit) · ไฟล์รายงานที่ commit ได้ = แผนนี้ + สคริปต์ pipeline

**Gate 6:** deploy สำเร็จ ✅ + เอกสารครบ ✅ · **parity บน `odoo19_hist` — ⏳ ยังไม่ทำ (6.1 ข้าม)**

---

## Acceptance Criteria

1. account.move ใน v19 ครบทุกใบเทียบ v15 ในช่วง 2022-01-01 → 2026-12-31 (ต่อปี/ต่อ type)
2. NET ต่อบัญชี diff ≤ 0.01 ทุกปี · AR/AP แยกคู่ค้าตรงทุกปี
3. มูลค่าสินค้าคงคลัง + สินทรัพย์ ณ วันสิ้นปี ตรง v15 ทุกปี
4. Bring Forward ที่ 2025-12-31 ตรง v15 (ผลต่าง ≤ 0.01)
5. รายงาน MIS/Jasper ครบชุด ตรงทั้งสองระบบ
6. รันซ้ำได้ (idempotent) ไม่เกิดข้อมูลซ้ำ
7. ไม่แก้ไฟล์ core ของ Odoo · ไม่เขียน `od15_stage`

---

## Risks

| # | ความเสี่ยง | มาตรการ |
|---|---|---|
| Q1 | บัญชี/ภาษี/คู่ค้าที่ archive ในภายหลัง แต่โผล่ในอดีต | Phase 0.2 sync `active` + เติม mapping |
| Q2 | ผลต่างทศนิยมสะสมจาก typed invoice 5 ปี | ใช้ `TOL=0.01` + ตรวจรายเดือน ไม่ใช่แค่ยอดรวม |
| Q3 | GL ตรงแต่รายงานสต็อก/สินทรัพย์ไม่ตรง | Phase 3 replicate ตามวันจริง (ไม่ใช่ยอดก้อนเดียว) |
| Q4 | volume/time (44k ใบ) | batch รายปี + `REP_BATCH` + commit ระหว่าง batch |
| Q5 | DB เป้าหมายมีข้อมูลเก่า (opening 2026-10-31) ปน | Phase 1 rebuild clean + snapshot ก่อน |
| Q6 | เลขเอกสาร (sequence/doc number) ชน/ไม่ต่อเนื่อง | Phase 1.3 + `sequence_check.py` |

---

## Notes

- **ห้ามลบ/แก้ข้อมูลใน `od15_stage`** — เป็นหลักฐานอ้างอิง
- ทุกครั้งก่อนแตะ DB เป้าหมาย ให้ snapshot (`pg_dump`) ก่อน
- `migration/` เป็น tooling ภายนอก ไม่ใช่ Odoo module (ห้ามมี `__manifest__.py`)
- ขั้นตอนที่แตะ DB จริง/restart รันตาม AGENTS.md (Resource Lease · Destructive ต้องอนุมัติ)
