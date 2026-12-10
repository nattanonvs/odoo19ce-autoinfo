# ตารางการเปลี่ยนแปลงเนื้อหา — Content Change Matrix

> **Deliverable 3 ของ 16** · ต่อเนื่องจาก [01_manual_audit_report.md](01_manual_audit_report.md) และ [02_gap_analysis.md](02_gap_analysis.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจ · **วันที่ตรวจสอบ:** 2026-12-02 · **ผู้ตรวจสอบ:** AI Agent (Trae) — รออนุมัติ

---

## 1. คำอธิบายสถานะ (Status Legend)

| สถานะ | ความหมาย |
|---|---|
| **Current** | ยังถูกต้องและใช้งานได้ — คงไว้ |
| **Update Required** | ยังใช้อยู่ แต่ข้อมูล/ชื่อ/ตำแหน่งเปลี่ยน → ต้องแก้ |
| **New** | ความสามารถใหม่ที่ต้องเพิ่ม |
| **Deprecated** | ไม่แนะนำให้ใช้แล้ว (แต่ยังมี) |
| **Removed** | ถูกนำออกจากระบบแล้ว |
| **Relocated** | ถูกย้ายไปตำแหน่ง/Workflow ใหม่ |
| **Needs Verification** | ข้อมูลไม่พอพิสูจน์ — ห้ามยืนยันจนตรวจในแอปจริง |

---

## 2. Content Change Matrix

> คอลัมน์ผู้ตรวจสอบทุกแถว = **AI Agent (Trae) · รอผู้ใช้อนุมัติ** (เพื่อความกระชับ ไม่พิมพ์ซ้ำทุกแถว)
> แหล่งอ้างอิงย่อ: `acct_menu_ovr` = `custom_addons/od19_accounting_reporting/views/account_menu_overrides.xml`; `parts/*` = `docs/od19_user_guide/parts/`; `manifests` = `custom_addons/*/__manifest__.py`

| ID | Manual Section เดิม | รายการเดิม | สถานะปัจจุบัน | สิ่งที่เปลี่ยนแปลง | รายการใหม่ที่ใช้แทน | แหล่งข้อมูลอ้างอิง | ผลกระทบต่อผู้ใช้ | การดำเนินการกับคู่มือ | วันที่ | ผู้ตรวจสอบ |
|---|---|---|---|---|---|---|---|---|---|---|
| CM-001 | ทุก part (โครงสร้างหลัก) | จัดหมวดตาม Module/Domain (18 parts) | Update Required | เปลี่ยนเป็น IA 3 ระดับ Role → Process → Task | Proposed IA (Deliverable 6) + Proposed TOC (Deliverable 7) | `parts/*`, Audit F-02 | ผู้ใช้ต้องเข้าจากบทบาท/งานแทนโมดูล | ออกแบบ IA ใหม่ + คง Module Index เป็นดัชนีรอง | 2026-12-02 | AI Agent (Trae)* |
| CM-002 | ส่วนที่ 3–4 (บัญชี) + ทุกจุดที่อ้างเมนู | เมนูรากแอป **"Invoicing / ออกใบแจ้งหนี้"** | Update Required | เปลี่ยนชื่อเป็น **"Accounting / การบัญชี"** + บังคับ label ไทย | Accounting (การบัญชี) | `acct_menu_ovr` L10–12, L38–39 | ขั้นตอนที่เขียน "ไปที่ Invoicing" หาเมนูไม่เจอ | แทนทุกครั้งที่อ้าง "Invoicing/ออกใบแจ้งหนี้" | 2026-12-02 | AI Agent (Trae)* |
| CM-003 | ส่วนที่ 3–4 (บัญชี) | เมนูย่อย **"Accounting / การบัญชี"** (ชื่อซ้ำกับราก) | Update Required | เปลี่ยนชื่อเป็น **"Accounting Entries / รายการบัญชี"** | Accounting Entries (รายการบัญชี) | `acct_menu_ovr` L19–21, L40–41 | ผู้ใช้สับสนเส้นทางเมนู | อัปเดตเส้นทางเมนูทุก Task บัญชี | 2026-12-02 | AI Agent (Trae)* |
| CM-004 | ส่วนที่ 3–4 / การตั้งค่า | ป้ายแอปในหน้า Settings = "Invoicing" | Update Required | เปลี่ยนเป็น **"Accounting"** (override `<app name="account">`) | Accounting (ใน Settings) | `acct_menu_ovr` L51–61 | ผู้ใช้หาตั้งค่าบัญชีไม่เจอใน Settings | อัปเดตคำอธิบายหน้า Settings | 2026-12-02 | AI Agent (Trae)* |
| CM-005 | ส่วนที่ 3–4 | ตำแหน่งเมนู Configuration ของแอปบัญชี | Relocated | ตั้ง `sequence=99` ให้อยู่ **ท้ายสุด** ของแอป | Configuration (ท้ายเมนู) | `acct_menu_ovr` L27–29 | ลำดับเมนูเปลี่ยน | ปรับภาพ/ลำดับเมนูในคู่มือ | 2026-12-02 | AI Agent (Trae)* |
| CM-006 | `ODOO19_USER_MANUAL_TH.md` (ทั้งเล่ม) | คู่มือ MD R01 · 6 กลุ่มงาน · 105 โมดูล | Deprecated | มีคู่มือชุด A (HTML, 18 parts, 138 anchors) ที่ใหม่กว่าและให้บริการในระบบ | คู่มือชุด A: `docs/od19_user_guide/parts/*` | Audit §4, E-5 | ผู้ใช้เปิดชุดเก่าแล้วได้ข้อมูลล้าสมัย | ขึ้นป้าย "Deprecated — ใช้คู่มือชุด A" + เก็บเป็นประวัติ | 2026-12-02 | AI Agent (Trae)* |
| CM-007 | (ไม่มีในคู่มือ) | — | New | Service Center ASC (เอนจินปรับแต่ง 5 มิติ) | ส่วน Service Center ใหม่ + Tasks | `od19_sc_core/__manifest__.py` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มบท/service center tasks | 2026-12-02 | AI Agent (Trae)* |
| CM-008 | (ไม่มีในคู่มือ) | — | New | ชุด `od19_sc_*` (designer/finance/hr/iso/portal/sd/ta) | Service Center subsections | `manifests` (od19_sc_*) | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-009 | (ไม่มีในคู่มือ) | — | New | TA Asset Register (`od19.ta.plant`/`od19.ta.tank`) | TA Asset tasks | `od19_ta_asset/__manifest__.py` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-010 | (ไม่มีในคู่มือ) | — | New | TA Service (บน OCA `helpdesk_mgmt`) | TA Service tasks | `od19_ta_service/__manifest__.py` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-011 | (ไม่มีในคู่มือ) | — | New | ยกยอดปิดงวด (Bring Forward) | Task บัญชี: ยกยอดปิดงวด | `od19_accounting_bring_forward/__manifest__.py` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-012 | (ไม่มีในคู่มือ) | — | New | ดึงใบวางบิล/ใบแจ้งหนี้เข้าใบสำคัญจ่าย (Payment Pull) | Task บัญชี: ดึงรายการค้างจ่าย | `od19_payment_pull/__manifest__.py` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-013 | (ไม่มีในคู่มือ) | — | New | เอกสารประกอบการเคลม (`od19_claim_document`) | Task บริการ/เอกสาร | `manifests` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-014 | (ไม่มีในคู่มือ) | — | New | งบการเงิน (`od19_mis_financial_statements`) | Task รายงานการเงิน | `manifests` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-015 | (ไม่มีในคู่มือ) | — | New | ควบคุมการพิมพ์ ISO (`od19_iso_print_control`) + รายงาน ISO (`od19_iso_reporting`) | Task ISO: ควบคุมการพิมพ์/รายงาน | `manifests` | ฟังก์ชันใหม่ยังไม่มีคู่มือ | เพิ่มเนื้อหา | 2026-12-02 | AI Agent (Trae)* |
| CM-016 | ส่วนที่ 1 (overview) | ระบุ "17 parts, 127 modules" (manifest ตัวให้บริการ) | Current | อัปเดตเป็น **19 parts / 152 modules** แล้ว (manifest `summary`/`description`) | คู่มือชุด A: `docs/od19_user_guide/parts/*` (19 parts) | `od19_user_guide_manual/__manifest__.py` | ตัวเลขในเอกสารไม่ตรง — แก้แล้ว | แก้ `summary`/`description` manifesto | 2026-12-08 | AI Agent (Trae)* |
| CM-017 | ทุก part | ศัพท์ไม่เป็นมาตรฐาน/มีสองภาษาในบรรทัดเดียว | Update Required | บังคับใช้ `docs/od19_terminology.csv` (38 คำ) | Terminology Dictionary (Deliverable 8) | `od19_terminology.csv`, `od19_language_standard_20261202.md` | ผู้ใช้เจอคำต่างกันในเรื่องเดียวกัน | ปรับศัพท์ทั้งเล่ม + ผูกดัชนีศัพท์ | 2026-12-02 | AI Agent (Trae)* |
| CM-018 | (ไม่มี) | — | New | ยังไม่มี Role Index / Module-to-Role Index / Cross-Reference Index | Index ชุดใหม่ (Deliverable 11–12) | Audit F-09 | ผู้ใช้ไม่มีทางเข้าแบบ Role-based | สร้าง index 3 ชุด | 2026-12-02 | AI Agent (Trae)* |
| CM-019 | ส่วนที่ 2 (Business Flow) | 8 เส้นทาง A–G + Handoff Matrix | Current | ยังใช้ได้ — เป็นทุนสำหรับ Task-Based | คงไว้ + แปลงเป็น Task-level | `parts/01_business_flow.html` | — | คงไว้, เชื่อมเป็น Cross-Reference | 2026-12-02 | AI Agent (Trae)* |

### 2.1 รายการที่ยังไม่ยืนยัน (Needs Verification — ยังไม่ใส่สถานะสุดท้าย)

| ID | รายการ | สถานะเบื้องต้น | เหตุผล | วิธีพิสูจน์ | วันที่ | ผู้ตรวจสอบ |
|---|---|---|---|---|---|---|
| CM-NV-01 | เมนู/เมนูย่อยจริงทั้งหมด (นอกจากบัญชี) | Needs Verification | ตรวจจาก XML ได้บางส่วน ไม่ครอบคลุม runtime label | ไล่ Menu tree ในแอปจริง + เทียบ XML | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-02 | Field Label / Field บังคับ / Selection ของฟอร์มสำคัญ | Needs Verification | ต้องดู runtime | ไล่ฟอร์มต่อ Task | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-03 | ปุ่ม (button) และสถานะ (state) ต่อ Workflow | Needs Verification | ต้องดู state + UI | อ่าน `fields.Selection` + view | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-04 | Validation / Warning / Error Message จริง | Needs Verification | ต้อง trigger จริง | ทดสอบใน DB ทดสอบ | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-05 | Approval Flow ต่อเอกสาร (จำนวนชั้น/ผู้อนุมัติ) | Needs Verification | มี Tier Validation แต่ต้องยืนยันต่อโมดูล | อ่าน tier definition + ทดสอบ | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-06 | Access Rights ที่ผูกกับแต่ละ Task | Needs Verification | มี role-matrix แต่ยังไม่ map ต่อ Task | อ่าน `security/*.csv` + record rules | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-07 | ภาพหน้าจอ/UI ปัจจุบัน | Needs Verification | คู่มือชุด A ไม่ใช้สกรีนช็อตเป็นแกน | ถ่ายภาพจริงเมื่อทำ Task | 2026-12-02 | AI Agent (Trae)* |
| CM-NV-08 | ฟังก์ชัน/กระบวนการที่ถูกยกเลิกหรือแทนที่ (Removed) | Needs Verification | ยังไม่พบหลักฐานชัด | ค้น changelog/spec + ยืนยันกับผู้ใช้ | 2026-12-02 | AI Agent (Trae)* |

> `*` = ผู้ตรวจสอบตามจริงต้องเป็น **เจ้าของเนื้อหา (Content Owner)** ของแต่ละโดเมน — จะกำหนดใน Deliverable 15 (Content Owner & Review Matrix)

---

## 3. สรุปจำนวนรายการตามสถานะ (ณ 2026-12-02)

| สถานะ | จำนวน (ยืนยันแล้ว) | หมายเหตุ |
|---|---|---|
| Update Required | 5 | CM-001, 002, 003, 004, 017 |
| Deprecated | 1 | CM-006 (คู่มือชุด B) |
| New | 10 | CM-007…015, 018 (+ G-17/G-18 ใน Gap) |
| Relocated | 1 | CM-005 |
| Current | 2 | CM-016, CM-019 |
| Removed | 0 | ยังไม่พบระดับโมดูล |
| Needs Verification | 8 | CM-NV-01…08 |

---

## 4. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — Phase 1 Content Change Matrix |
