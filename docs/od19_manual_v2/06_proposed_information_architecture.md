# โครงสร้างคู่มือที่เสนอ — Proposed Information Architecture

> **Deliverable 6 ของ 16** · ต่อเนื่องจาก [04_role_inventory.md](04_role_inventory.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจ **ก่อน** จัดทำ Proposed TOC (Deliverable 7) และ Role-to-Process Matrix (Deliverable 5)
> **วันที่จัดทำ:** 2026-12-02 · **ผู้จัดทำ:** AI Agent (Trae) — รออนุมัติ
> **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)

---

## 1. หลักการออกแบบ (Design Principles)

งานนี้ออกแบบ IA ตามหลักการที่ผู้ใช้กำหนด:

> **"ผู้ใช้งานไม่ควรต้องรู้ก่อนว่างานอยู่ใน Module ใด แต่ควรค้นหาคู่มือจากบทบาท งาน หรือผลลัพธ์ที่ต้องการ"**

หลักย่อยที่ยึด:

| # | หลักการ | ผลต่อการออกแบบ |
|---|---|---|
| P1 | เริ่มจาก "ฉันมีหน้าที่อะไร" | Level 1 = Role/Position (ไม่ใช่ Module) |
| P2 | งานจริง > คำอธิบาย Feature ของ Module | Level 2 = Business Process, Level 3 = Task/Scenario |
| P3 | Single Source of Truth with Multiple Navigation Paths | เนื้อหาเป็นชิ้นเดียว มีเจ้าของเดียว แต่เข้าถึงได้หลายทาง |
| P4 | รองรับ multi-role | Task อ้างได้จากหลาย Role ผ่าน Cross-Reference |
| P5 | ต้องดูแลรักษาได้ | มี Content Owner + Revision + Deprecated Register |
| P6 | ต้องมีหลักฐานจากระบบจริง | ทุก Task อ้างโมดูล/เมนูจริง; ข้อที่ไม่ยืนยัน → Needs Verification |

---

## 2. โครงสร้าง 3 ระดับ (3-Level Structure)

```
Level 1: Role / Position          ← "ฉันคือใคร / มีหน้าที่อะไร"
   └── Level 2: Business Process   ← "งานหลักในหน้าที่ของฉัน"
          └── Level 3: Task / Scenario  ← "ขั้นตอนที่ต้องทำจริง"
```

### Level 1 — Role / Position (12 archetype)

อ้างจาก [04_role_inventory.md](04_role_inventory.md) §7 — 12 archetype ครอบคลุม 43 บทบาทจริง

### Level 2 — Business Process / Responsibility

กลุ่มงานต่อบทบาท (ตัวอย่างจากโจทย์ผู้ใช้ + Business Flow เดิม 7 เส้นทาง A–G)

### Level 3 — Task / Scenario

หน้าใช้งานจริงที่ผู้ใช้ทำตามได้ทีละขั้น — **มีเฉพาะที่ระบบยืนยันได้** และมีโครง 22 หัวข้อ (นิยามใน Deliverable 9)

---

## 3. ประเภทเนื้อหา (Content Type Taxonomy)

ต้องแยก **3 ประเภท** ให้ชัด เพื่อไม่ให้ปนกัน (แก้ปัญหาข้อ 7: "อธิบายภาพกว้าง ยังไม่ลงงานจริง")

| ประเภท | ใช้เมื่อ | โครงสร้าง | ตัวอย่าง |
|---|---|---|---|
| **T1 · Task Page** | งานที่ต้องทำตามขั้น | 22 หัวข้อ (Deliverable 9) | "ขออนุมัติวงเงินสินเชื่อลูกค้า" |
| **T2 · Process Overview** | ภาพรวมกลุ่มงาน | วัตถุประสงค์ · ใครทำ · ต้นน้ำ/ปลายน้ำ · Task ในกลุ่ม · Handoff | "กระบวนการขายครบวงจร" |
| **T3 · Reference Page** | ข้อมูลอ้างอิงคงที่ | ตาราง/สถานะ/ศัพท์ | "ตารางสถานะเอกสารขาย" · "Terminology" |

> **กฎ:** เนื้อหาวิธีทำ (how-to) อยู่ใน T1 เท่านั้น · T2 เป็นเพียง "แผนที่" ที่ลิงก์ไป T1 ห้ามอธิบายขั้นตอนซ้ำ

---

## 4. แบบจำลองการนำทาง (Navigation Model — 9 Entry Points)

คู่มือต้องค้นหาได้ 9 มุมมอง (ตามที่ผู้ใช้กำหนด) — ใช้ **ดัชนี (Index)** หลายชุดชี้ไปที่เนื้อหาเดียวกัน

| # | มุมมอง | หน้าดัชนี | ชี้ไปที่ |
|---|---|---|---|
| 1 | ตาม Role | `index/role-index.html` | 12 archetype → Process → Task |
| 2 | ตาม Job Position | `index/position-index.html` | ชื่อตำแหน่งงานจริง ↔ xml id |
| 3 | ตาม Business Process | `index/process-index.html` | Process หลักทั้งหมด |
| 4 | ตาม Task | `index/task-index.html` | รายการ Task ทั้งหมด (เรียงชื่อ) |
| 5 | ตาม Module | `index/module-index.html` | โมดูล `od19_*` → Task ที่ใช้โมดูลนั้น (Module Index เป็น **ดัชนีรอง**) |
| 6 | ตาม Menu | `index/menu-index.html` | เส้นทางเมนู → Task |
| 7 | ตาม Status | `index/status-index.html` | สถานะเอกสาร → Task ที่เกี่ยวข้อง |
| 8 | ตาม Error Message | `index/error-index.html` | ข้อความ error/validation → วิธีแก้ |
| 9 | ตาม Keyword | `index/keyword-index.html` + Search | คำค้น → Task/Reference |

> **หมายเหตุ:** Module Index **คงไว้เป็นดัชนีอ้างอิงรอง** (ตามที่ผู้ใช้กำหนด) — ไม่ใช่โครงสร้างหลัก

---

## 5. Single Source of Truth + Cross-Reference

### 5.1 กฎเจ้าของเนื้อหา (Content Ownership)

- เนื้อหาแต่ละ Task **มีเจ้าของเดียว** (Content Owner ตาม Deliverable 15)
- Role/Process ต่าง ๆ ที่ต้องใช้ Task นั้น **ลิงก์** ไม่ **คัดลอก**

### 5.2 รูปแบบการอ้างอิง (Cross-Reference Types)

| รหัส | ความหมาย | ใช้เมื่อ |
|---|---|---|
| `→ see` | "ดูเพิ่มเติมที่" | เนื้อหาเกี่ยวข้องแต่ไม่ใช่ขั้นตอนหลัก |
| `⤵ next` | "งานถัดไป" | Handoff ไป Role/Process ถัดไป |
| `⤴ prev` | "รับมาจาก" | งานก่อนหน้า |
| `⚠ shared` | "Task นี้ใช้ร่วมกับ Role อื่น" | Task เดียว หลาย Role ใช้ |
| `❗ SoD` | "ข้อควรระวัง SoD" | จุดแยกหน้าที่ |
| `❓ NV` | "ยังต้องยืนยัน" | ข้อมูลรอตรวจ |

### 5.3 Anchor Convention (สำหรับเชื่อมลิงก์)

- Task anchor: `#t-<role-slug>-<task-slug>` เช่น `#t-sales-quote-approve`
- Process anchor: `#p-<role-slug>-<process-slug>`
- คงสอดคล้องกับโครง HTML parts เดิม (`id="..."`) เพื่อ migrate ได้

---

## 6. การให้บริการและการจัดเก็บ (Delivery & Storage)

IA ใหม่ต้อง **อยู่ร่วมกับกลไกเดิม** ที่ให้บริการผ่าน route `/od19/guide` (โมดูล `od19_user_guide_manual`)

| ประเด็น | แนวทางที่เสนอ |
|---|---|
| ที่เก็บเนื้อหา | คงโครง `docs/od19_user_guide/parts/*.html` (มี CSS/search/meta block อยู่แล้ว) |
| ส่วนที่เพิ่ม | เพิ่ม parts ใหม่สำหรับ Role/Process/Task + โฟลเดอร์ `index/` |
| meta block | ใช้ `<!--Part id=... title=... icon=... sub=...-->` ต่อจากของเดิม |
| การนำทาง | เพิ่มหน้า "เลือกบทบาทของฉัน" เป็นหน้าแรก (Landing) |
| Search | คง search เดิม + เพิ่ม tag ใน block เพื่อให้ค้นตาม Role/Process ได้ |

> **ข้อควรระวัง:** การเปลี่ยนไฟล์ใน `od19_user_guide_manual` เป็น **Shared-Resource** ต้องถือ lease `instance:8070` (ตาม `AGENTS.md`) — แต่การจัดทำ **เอกสารออกแบบ** (ไฟล์ชุดนี้) เป็น Write-Scope ไม่ต้อง lease

---

## 7. แผนผัง IA (มุมมองรวม)

```
[Landing: "ฉันมีหน้าที่อะไร"] 
        │
        ├─ เลือก Role (12 archetype)
        │        └─ Process (Level 2)
        │               └─ Task (T1, 22 หัวข้อ)
        │                      ↕ Cross-Ref (see/next/prev/shared)
        │
        └─ เลือกช่องทางอื่น (9 Entry Points)
                 ├─ Process Index
                 ├─ Task Index
                 ├─ Module Index (รอง)
                 ├─ Menu Index
                 ├─ Status Index
                 ├─ Error Index
                 └─ Keyword/Search
```

---

## 8. ความเชื่อมโยงกับ Deliverables ถัดไป

| Deliverable | ใช้ IA นี้อย่างไร |
|---|---|
| 5 · Role-to-Process Matrix | เติมรายละเอียด Permission/Input/Output ต่อ Task |
| 7 · Proposed TOC | แปลง IA เป็นสารบัญจริง (Role→Process→Task) |
| 9 · Content Template | นิยาม 22 หัวข้อของ T1 |
| 11 · Cross-Reference Index | รวม `see/next/prev/shared` ทั้งหมด |
| 12 · Module-to-Role Index | แปลง Module Index (ดัชนีรอง) |
| 15 · Content Owner Matrix | ผูกเจ้าของต่อ Task |

---

## 9. รายการที่ยังต้องยืนยัน (Needs Verification)

| ID | ประเด็น | วิธีพิสูจน์ |
|---|---|---|
| NV-IA-01 | Landing page + หน้า index ใหม่ จะให้บริการผ่าน route เดิม `/od19/guide` ได้หรือต้องแก้ view/menu | อ่าน `od19_user_guide_manual/views/guide_menus.xml` |
| NV-IA-02 | จำนวน Task จริงต่อ Role (จะทราบเมื่อทำ Deliverable 5) | จัดทำ Role-to-Process Matrix |
| NV-IA-03 | การค้นตาม Status/Error ต้องดึงข้อมูลจริงจากโมดูลไหน | อ่าน `fields.Selection` + ข้อความ validate |

---

## 10. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — เสนอ IA 3 ระดับ, 12 archetype, 3 ประเภทเนื้อหา, 9 entry points, cross-ref model |
