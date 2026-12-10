# OD19 Service Center — Risk Register & Gap Analysis

- **วันที่:** 2026-12-08
- **รหัสงาน:** OD19-SC (Service Management workflow · PHASE 1–4)
- **สถานะ:** **จัดกากับความเสี่ยง (risk closure) + gap analysis** ก่อนเดิน S3 → PHASE 2–4
- **ผู้จัดทำ:** agent `trae-od19_sc_ta` (ตาม AGENTS.md r9)
- **อ้างอิง:** Task Spec §A–§AQ · [proposal](2026-11-26-od19-service-center-configurable-platform-proposal.md) · [AGENTS.md](../../../AGENTS.md)

---

## 1. ขอบเขต (Scope)

บันทึกความเสี่ยงและช่องว่าง (gap) ของ workflow บริการ Service Center ที่เริ่มจาก
**Helpdesk → Maintenance Request → (Inventory → Purchase → Cost)** และปิดความเสี่ยงที่
จัดการได้ทันทีภายในเซสชันนี้ ส่วนที่เหลือระบุเจ้าภาพ/เงื่อนไขให้ชัดเจน

---

## 2. ทะเบียนความเสี่ยง (Risk Register)

| ID | ความเสี่ยง | ระดับ | สถานะ | การจัดการ / หลักฐาน |
|---|---|---|---|---|
| **RB-01** | **Branch ปนงาน (catch-all)** — commit งาน service-center 7 รายการถูก push ต่อท้ายบน branch `feature/od19_misc_features-doc-email-layout` ซึ่งเป็น head ของ **PR #85 (od19_app_taskbar)** ของอีกงานหนึ่ง → S3 ของงานเราผูกกับ PR ที่ชื่อผิดวัตถุประสงค์ และถ้า PR #85 ถูกปิด งานบริการจะถูกสกัดไปด้วย | **สูง** | **ปิด (mitigated) ในเซสชันนี้** | สร้าง branch สะอาดเฉพาะงานบริการ + เปิด PR แยก (ดู §4) · branch ที่ปนคงเหลือไว้โดยไม่ rewrite history (เลี่ยง force-push = Destructive) |
| **RB-02** | ไม่มี stock integration — `maintenance.request.part` เก็บจำนวนเบิก/ใช้/คืนด้วยมือ ไม่มีที่มาของตัวเลขจาก `stock.move` (guardrail: stock เป็นแหล่งความจริง) | **สูง** | **ปิดแล้ว (PHASE 2 · S1)** | issue/return/scrap ผ่าน `stock.move` + availability + lot/serial (ดู §3 PHASE 2) — เทสต์ `test_service_parts_stock` ผ่าน · commit `127c5a200d8` |
| **RB-03** | ไม่มี procurement — อะไหล่ที่ไม่มีในคลังไม่มีการเชื่อม `purchase.*` | **กลาง** | **ปิดแล้ว (PHASE 3 · S1)** | `action_create_rfq` จากบรรทัดที่ขาดสต๊อก + `purchase.order.line` + smart button (ดู §3 PHASE 3) — เทสต์ `test_service_parts_purchase` ผ่าน · commit `127c5a200d8` |
| **RB-04** | ไม่มีการรวบต้นทุนบริการ (อะไหล่/แรงงาน/เดินทาง/ภายนอก) → วิเคราะห์กำไรสัญญา/อุปกรณ์ไม่ได้ | **กลาง** | **ปิดแล้ว (PHASE 4 · S1)** | labor model + rollup ต้นทุน + indicators (ดู §3 PHASE 4) — เทสต์ `test_service_costs_labor` ผ่าน · commit `127c5a200d8` |
| **R-SEC-01** | `maintenance.request.part` มี multi-company rule แต่ยังไม่มี **department scope** rule (ต่างจาก `maintenance.request`/`maintenance.equipment` ที่มีแล้ว) → พนักงานแผนกหนึ่งอาจเห็นบรรทัดอะไหล่ของอีกแผนก (ถ้าวางแผนกบนบรรทัด) | **กลาง** | **ตรวจแล้ว — ยอมรับได้** | บรรทัดอะไหล่ไม่มี `department_id` ของตัวเอง (สืบจากใบงาน) และเข้าถึงผ่าน ACL (ผู้ใช้คลัง/จัดซื้อ/ช่าง) — การรั่วข้ามแผนกจำกัดอยู่ที่ใบงานที่ตัวเองเห็นได้อยู่แล้ว ไม่เพิ่ม rule ที่อาจซ่อนของคลัง (สอดคล้องหมายเหตุใน manifest) |
| **R-SEC-02** | `service.site` มีเฉพาะ multi-company rule ยังไม่มี department scope | **ต่ำ** | **ยอมรับได้ (โดยเจตนา)** | Site เป็นข้อมูลลูกค้าระดับบริษัท ไม่ใช่ข้อมูลภายในแผนก — ซ่อนตามแผนกจะกระทบการใช้งานข้ามแผนก (ช่วยดูงานแทนกัน) |
| **R-INTEG-01** | retire/ทิ้ง lease/DB ค้าง: พบ stale lease `db:odoo19_t_trae-od19_sc_ta` (pid ตาย, age >ttl) ในเซสชันก่อน | **ต่ำ** | **ปิดแล้ว** | ปล่อย lease ด้วย `agent-lock.ps1 -Action Release` · ปัจจุบัน `Status` = ว่างทั้งหมด |
| **R1** (proposal) | ผู้ใช้ออกแบบเยอะจนรก/สับสน (Designer) | กลาง | ยังไม่มี (ยังไม่สร้าง Designer) | บังคับ template + naming convention + audit (เมื่อสร้าง `od19_sc_designer` — อยู่นอก PHASE 2–4) |
| **R2** (proposal) | เปลี่ยนชนิดฟิลด์แล้วข้อมูลหาย | สูง | ยังไม่มี | preview + backup + ยืนยัน 2 ขั้น + revision (Designer phase) |
| **R3** (proposal) | `safe_eval` ถูกใช้ผิด | กลาง | ยังไม่มี | จำกัด namespace/whitelist/log (Designer/Formula phase) |
| **R4** (proposal) | credential integration รั่ว | สูง | ยังไม่มี | เก็บใน env/`ir.config_parameter`, ไม่ commit (Integration phase) |
| **R5** (proposal) | template ผูกกับ DB เดียว | กลาง | ยังไม่มี | export/import เป็นไฟล์ (Template phase) |
| **R6** (proposal) | Designer ซับซ้อนทำไม่จบ | สูง | ยังไม่มี | ทยอยทีละหน้าจอ (Menu→Field→Theme→Formula→Integration) |
| **R7** (proposal) | ขอบเขตบานปลาย | สูง | **ควบคุมอยู่** | ยึดลำดับ PHASE 1→4 ของ Task Spec §AL · ส่งมอบทีละเฟส + เทสต์จริงทุกเฟส |
| **R-DATA-01** | O2M + `active` bug (One2many กรอง inactive) — เคยเป็นกับดักในเฟสก่อน | กลาง | **ปิด (แนวทาง)** | ใช้ `with_context(active_test=False).search(...)` ทุกที่ที่ O2M อาจมี record inactive |

> **สรุป:** ความเสี่ยงระดับสูงที่ *ลงมือได้ทันที* (RB-01) ปิดในเซสชันนี้ · RB-02..04 ปิดด้วยการส่งมอบ PHASE 2–4 · ที่เหลือ (Designer R1–R7) อยู่นอกขอบเขต PHASE 2–4 และบันทึกไว้กับเจ้าภาพในอนาคต

---

## 3. Gap Analysis — Task Spec §A–§AQ เทียบกับสถานะจริง

| SPEC | เรื่อง | สถานะ | หมายเหตุ |
|---|---|---|---|
| §B | Site master (Customer → Site → Project) | ✅ PHASE 1 | `service.site` |
| §C | Equipment master (ประเภท/สถานะ/กรรมสิทธิ์) | ✅ PHASE 1 | `od19_service_equipment` |
| §J | Helpdesk intake (site/equipment/classification) | ✅ PHASE 1 | `helpdesk.ticket` extend |
| §K | Helpdesk → Maintenance (1:N) | ✅ PHASE 1 | `action_create_service_maintenance` |
| §L | Maintenance Request service fields | ✅ PHASE 1 | `maintenance.request` extend |
| §N | Service History (อ้างใบงานเดิม) | ✅ PHASE 1 | smart buttons |
| §O | Parts requirement lines | ✅ PHASE 1 | `maintenance.request.part` |
| §P–§U | **Stock flow** (availability/reserve/issue/return/scrap/lot) | ✅ **PHASE 2** | issue/return/scrap ผ่าน `stock.move` + lot/serial (commit `127c5a200d8`) |
| §V | **Cost** (อะไหล่/แรงงาน/เดินทาง/ภายนอก/รวม) | ✅ **PHASE 4** | `parts_cost/labor_cost/travel_cost/external_cost/total_service_cost` |
| §W | **Labor** (ช่าง × ชั่วโมง × อัตรา) | ✅ **PHASE 4** | `maintenance.request.labor` (+ACL + multi-company rule) |
| §X | Timing (diagnosis/service start/end) | ✅ PHASE 1 | เก็บเวลาแล้ว (KPI คำนวณใน §4) |
| §Y | Service states | ✅ PHASE 1 | `service_state` |
| §Z/§AA | Workflow buttons | ✅ PHASE 1 | ครบ |
| §AB | Testing block | ✅ PHASE 1 | |
| §AC–§AD | **Purchase integration** | ✅ **PHASE 3** | `action_create_rfq` + `purchase.order.line` + smart button |
| §AE | Smart buttons | ✅ | source ticket/equipment/parts + Transfers (§P) + Purchase (§AD) |
| §AJ | Validations (ความสอดคล้อง Customer/Site/Project/Equipment) | ✅ PHASE 1 | |
| §AK | Reports/Analytics | 🟡 PHASE 4 | ตัวชี้วัดวิเคราะห์ (failure count/90d, total service cost) — ยังไม่มี QWeb report |
| §AL | PHASE 1–4 sequencing | ✅ PHASE 1–4 ส่งมอบ S1 | commit `127c5a200d8` |
| §AP | 20 test scenarios | ✅ 64 tests ผ่าน · 0 failed (PHASE 1–4) | TEST 7,8,10,11,12,17 ปิดด้วย PHASE 2/3 |

---

## 4. RB-01 — การจัดการ branch ปน (Branch Hygiene Closure)

**ปัญหา:** branch `feature/od19_misc_features-doc-email-layout` มี commit 2 กลุ่มปนกัน —
`od19_app_taskbar` (PR #85 ของอีกงาน) + service-center 7 commit ของเรา

**การจัดการ (ไม่ rewrite history / เลี่ยง Destructive):**

1. สร้าง branch สะอาด `feature/od19_service_center_phase1-4` จาก commit ก่อนหน้า app_taskbar
   (`4a1c92cc366` = merge of PR #84) แล้ว **cherry-pick** เฉพาะ 7 commit งานบริการ
2. push + เปิด **PR แยก** (base `19.0`) → S3 ของงานบริการได้ PR ที่ชื่อตรงวัตถุประสงค์
3. **ไม่** force-push/reset branch ที่ปน (เป็น Destructive, HARD LOCK) — PR #85 คงเหลือตามเดิม
   เมื่อ PR แยกของงานบริการ merge เข้า `19.0` แล้ว เนื้อหาใน PR #85 จะกลายเป็น superset ที่ไม่ขัดแย้ง
4. บันทึกใน ledger ว่าจุดตั้งต้น service = `4a1c92cc366` + ช่วง commit งานบริการ

> ทางเลือกที่ต้องอนุมัติรายครั้ง (ถ้าต้องการจัดบ้านให้เนี๊ยบ): `reset --hard 14dd522c74b` +
> `push --force-with-lease` บน branch ที่ปน เพื่อให้ PR #85 เหลือแต่งาน taskbar — **ยังไม่ทำ**
> เพราะเป็น Destructive HARD LOCK

---

## 5. แผนเดินหน้า (Next Steps)

1. ✅ Risk closure (เอกสารนี้) — RB-02/03/04 ปิด
2. ✅ S3 — branch สะอาด `feature/od19_service_center_phase1-4` + PR #86 (ฐาน `19.0`)
3. ✅ PHASE 2 — Inventory Integration (§P–§U) + เทสต์ (0 failed)
4. ✅ PHASE 3 — Purchase Integration (§AC–§AD) + เทสต์ (0 failed)
5. ✅ PHASE 4 — Cost & Analytics (§V/§W/§AK) + เทสต์ (0 failed)
6. ✅ S1 delivery — `-u odoo19_pdev` + deploy release + restart 8070 + commit `127c5a200d8`
7. ⏳ S2 (+24 ชม.) — ติดตั้ง `odoo19_puat` + `odoo19_hist` + push
8. ⏳ S3 (+24 ชม.) — อัปเดต PR #86 แล้วรออนุมัติ merge
