# รายงานตรวจสอบ worktree `od19_release` (dirty) — read-only audit

- **วันที่**: 2026-12-27
- **ผู้จัดทำ**: AI agent (Trae) · งาน Task4 ("ไม่แตะ รายงาน")
- **ขอบเขต**: **ตรวจสอบและรายงานเท่านั้น (read-only)** — ไม่แก้ไข/ไม่ commit/ไม่ reset worktree `od19_release`
- **แหล่งอ้างอิงกฎ**: `AGENTS.md` (LOCKED r10) · `docs/agents/04-delivery.md`

---

## 1. สรุปผู้บริหาร (Executive Summary)

worktree `od19_release` **dirty เป็นปกติของ "deploy mirror"** ไม่ใช่ความผิดพลาดที่ต้องกู้

- `od19_release` เป็น **path ที่ instance หลัก (port `8070`) โหลด addons** (`AGENTS.md` r10: "Release addons path … instance หลักโหลดจากที่นี่")
- S1 ของ Delivery Pipeline **copy โค้ดจาก worktree dev → `od19_release\custom_addons`** ทุกครั้งที่ deploy
- แต่ `od19_release` เป็น **git worktree บน branch เก่า** (`feature/od19_reporting_jasper-report-fixes` @ `20e76eeb480` · **ตามหลัง `origin/19.0` อยู่ 550 commits**) ⇒ ไฟล์บนดิสก์ (โค้ดที่ deploy ใหม่) จึงไม่ตรงกับ content ที่ commit ไว้ใน branch ⇒ ปรากฏเป็น modified/untracked จำนวนมาก
- **หลักฐาน**: hash ของไฟล์ตัวอย่างใน `od19_release` **ตรงกับ** worktree dev (3/4 MATCH) ⇒ ยืนยันว่าเป็นสำเนา mirror ของ dev
- **ข้อพึงระวังจริง (operational)**: มีบางไฟล์ที่ dev แก้หลัง deploy ครั้งล่าสุด ⇒ `8070` อาจรันโค้ดเก่ากว่าบางไฟล์ (ละเมิด invariant S1 "ไบต์ตรงกัน" จนกว่าจะ deploy รอบถัดไป)

**สรุปการตัดสินใจ**: คงไว้ตามเดิม (ไม่แตะ) — dirty นี้ไม่กระทบการทำงานของ instance; ส่วน hygiene/การ sync ให้ผู้ใช้พิจารณา (ดู §6)

---

## 2. ข้อมูลระบุตัวตน

| รายการ | ค่า |
|---|---|
| Path | `C:\odoo-dev\od19_release` |
| บทบาท | addons path ของ instance หลัก (port `8070`) |
| Type | git **worktree** (linked to repo `odoo19ce-autoinfo`) |
| Branch | `feature/od19_reporting_jasper-report-fixes` |
| HEAD | `20e76eeb480` — `feat(od19_asset_loan): add server-side confirm gate with actionable validation (P5)` |
| Worktree dev อ้างอิง | `C:\odoo-dev\odoo19` · branch `feature/od19_service_center_phase1-4` @ `f6d88f2af92` |

---

## 3. สถานะเทียบ `origin/19.0`

| ตัวชี้วัด | ค่า |
|---|---|
| นำหน้า `origin/19.0` (owns) | **3 commits** |
| ตามหลัง `origin/19.0` (missing) | **550 commits** |

**3 commits ที่ `od19_release` มีแต่ `origin/19.0` ยังไม่มี:**
```
20e76eeb480 feat(od19_asset_loan): add server-side confirm gate with actionable validation (P5)
9c7283fc78d fix(od19_reporting_jasper): render General Ledger instead of a blank page when no rows
d2e700af709 fix(od19_reporting_jasper): AR/AP partner flags + account-header financial statements
```
> ทั้ง 3 อยู่ในชุดงาน `od19_reporting_jasper` / `od19_asset_loan` — เป็นงานที่ยังไม่ merge เข้า `19.0`

---

## 4. สถิติความสกปรก (dirty state)

รวม **1,302 บรรทัด status** (`git status --porcelain`) ทั้งหมดอยู่ใต้ `custom_addons/`:

| ประเภท | จำนวน | หมายเหตุ |
|---|---:|---|
| Modified (`M`) | **1,046** | กระจายใน **93 โมดูล** |
| Untracked (`??`) | **254** | 38 = โมดูลใหม่ทั้งโฟลเดอร์ · 216 = ไฟล์เดี่ยวในโมดูลที่มีอยู่ |
| Deleted (`D`) | **2** | `od19_hr_advance/models/hr_expense.py` · `od19_hr_expense_thai/data/tier_definition_data.xml` |
| **รวม** | **1,302** | ไม่มี modified นอก `custom_addons/` |

**โมดูลที่ถูกแก้มากสุด (top 5):** `od19_user_guide_tours` (84) · `od19_reporting_jasper` (69) · `od19_etax_invoice` (63) · `od19_website` (26) · `od19_accounting_features` (23)

**โมดูลใหม่ทั้งโฟลเดอร์ (38 dirs)** ตัวอย่าง: `od19_ar_ap_billing_summary/`, `od19_delivery_instruction/`, `od19_hr_expense_claim/`, `od19_payment_pull/`, `od19_sc_core/`, `od19_validation/`, `od19_system_monitor/`, `od19_stock_landed_cost/` ฯลฯ

**2 ไฟล์ที่ถูกลบ** — ตรวจแล้ว**หายทั้งใน `od19_release` และ worktree dev** ⇒ เป็นการลบที่ mirror กัน (ไม่ใช่การลบพลาดเฉพาะ release)

---

## 5. ธรรมชาติของ dirty — ทำไมจึงไม่ตรงกับ branch

`od19_release` ทำหน้าที่เป็น **deploy mirror**:

1. Branch ของ worktree นี้แก่กว่ามาก (ตามหลัง `19.0` 550 commits) ⇒ content ที่ branch commit ไว้เดิม ≠ โค้ดปัจจุบัน
2. S1 copy โค้ดใหม่จาก dev ลง `od19_release\custom_addons` ทับ ⇒ ไฟล์เหล่านี้กลายเป็น "modified" เทียบกับ branch
3. โฟลเดอร์/ไฟล์ที่ยังไม่มีใน branch แต่มีในโค้ดใหม่ ⇒ ปรากฏเป็น "untracked"

**หลักฐานยืนยัน (SHA-256 ของไฟล์บนดิสก์ เทียบ dev):**

| ไฟล์ | release | dev | ผล |
|---|---|---|---|
| `od19_website/views/website_brand.xml` | `53EA9F1A17` | `53EA9F1A17` | **MATCH** |
| `od19_website/tests/test_website.py` | `7436CEE884` | `7436CEE884` | **MATCH** |
| `od19_website/views/website_templates.xml` | `73835ECB9D` | `73835ECB9D` | **MATCH** |
| `od19_thai_tax_reports/models/account_tax.py` | `44313D7B84` | `0A3DF5862A` | **DIFFER** |

⇒ release โดยรวม = สำเนา dev (mirror) · ไฟล์ที่ DIFFER คือไฟล์ที่ **dev แก้หลัง deploy รอบล่าสุด** (ในตัวอย่างนี้ dev ยังมีสถานะ uncommitted `M` ต่อ `account_tax.py`)

---

## 6. ความเสี่ยงและข้อเสนอแนะ

| # | ประเด็น | ระดับ | ข้อเสนอแนะ |
|---|---|---|---|
| R1 | instance `8070` รันโค้ดเก่ากว่า dev บางไฟล์ (drift หลัง deploy) | ปานกลาง | deploy รอบถัดไป (S1) จะ sync กลับ — ยืนยัน "ไบต์ตรงกัน" ตามปกติ |
| R2 | worktree git ถูกใช้เป็น deploy target ⇒ dirty ถาวร แยกไม่ออกระหว่าง "deploy" กับ "แก้มือ" | ต่ำ (hygiene) | พิจารณาเปลี่ยน `od19_release` เป็น **ไดเรกทอรี plain (ไม่ใช่ git worktree)** หรือกำหนดรอบ `git reset` อย่างเป็นทางการ |
| R3 | branch ของ release แก่กว่า `19.0` 550 commits ⇒ ประวัติ git ของ release ใช้อ้างอิงไม่ได้ | ต่ำ | ถ้าต้องการ git history จริงจัง ให้ re-point release ไป branch ที่ใหม่ หรือใช้ plain dir |
| R4 | 2 ไฟล์ถูกลบ (`hr_expense.py`, `tier_definition_data.xml`) | ต่ำ | ลบตรงกับ dev แล้ว (mirror) — ไม่ต้องดำเนินการ |

> **ตามท่าทีที่ผู้ใช้กำหนด: "ไม่แตะ รายงาน"** ⇒ รายงานนี้เป็นการแจ้งข้อเท็จจริงเท่านั้น ไม่มีการแก้ไขใด ๆ ต่อ `od19_release`

---

## 7. ภาคผนวก — วิธีตรวจซ้ำ (read-only)

```powershell
# สถานะรวม
cd C:\odoo-dev\od19_release
git status --porcelain 2>$null | Measure-Object            # ~1302
git branch --show-current                                  # feature/od19_reporting_jasper-report-fixes
git rev-list --left-right --count origin/19.0...HEAD        # 550   3
git log --oneline origin/19.0..HEAD                         # 3 commits

# เทียบ content กับ dev (mirror check)
Get-FileHash custom_addons\<mod>\<file> -Algorithm SHA256
Get-FileHash C:\odoo-dev\odoo19\custom_addons\<mod>\<file> -Algorithm SHA256
```

- **ไม่ต้องถือ lease** (read-only)
- ค่าตัวเลขทั้งหมดในรายงานนี้ ณ **2026-12-27** · เปลี่ยนได้ตามการ deploy รอบใหม่
