# AGENTS.md — กฎการทำงานของ AI Agent (Odoo 19 CE · AutoInfo)

> **EN**: Index only. Detailed rules live in `docs/agents/*.md`. · **TH**: ไฟล์นี้เป็น **ดัชนีเท่านั้น** กฎฉบับละเอียดอยู่ใน `docs/agents/*.md`

- **ผลบังคับใช้ (Scope)**: AI agent ทุกตัวที่ทำงานใน repository นี้ (Codex, Claude Code, Trae, Gemini ฯลฯ)
- **สถานะ (Status)**: **LOCKED** — agent **ห้ามแก้** ไฟล์นี้และไฟล์ใน `docs/agents/` เอง ต้องได้อนุมัติจากผู้ใช้เป็นรายครั้ง
- **Revision**: r10 (2026-12-18) — **ทุกลายการเปลี่ยนแปลง (install/update) ต้องมีผลกับ `odoo19_pdev` และ `odoo19_hist` พร้อมกันใน S1** · **ลบฐานข้อมูล `odoo19_puat` ออกจากระบบทั้งหมด** · **อนุญาตให้รีสตาร์ท Odoo / DB / PostgreSQL / service อื่นได้เอง ไม่จำกัดจำนวนครั้ง** (ย้ายออกจาก HARD LOCK) · **ยกเลิกตัวนับการติดตั้ง/อัปเดต 10 ครั้ง**
- **Revision history**: r9 (2026-11-26) S2 ติดตั้งลง `odoo19_hist` เพิ่มจาก `odoo19_puat` · r8 (2026-11-22) S1 ต้อง deploy โค้ดขึ้น release + restart `8070` ทันทีหลัง `-u` pdev (อัตโนมัติ) และถ้า start ไม่ขึ้นต้องกู้ server กลับมาให้ได้ · r7 (2026-11-21) S1 เดินอัตโนมัติทันทีหลังเทสต์ผ่าน (การถือ lease = ขั้นตอนปฏิบัติ; restart `8070` ยังเป็น Destructive) · r6 (2026-11-20) ยกเครื่องโครงสร้าง + Capability-based + Delivery Pipeline time-box · r5 (2026-11-19) pdev-first delivery · r4 (2026-11-19) worktree hygiene · r3 (2026-11-12) self install/update + counter · r2 (2026-11-10) Resource-Scoped Lease (แทน Single-writer)
- **Repository**: `nattanonvs/odoo19ce-autoinfo` · branch หลัก `19.0` · ฐานข้อมูลหลัก `odoo19_pdev` + `odoo19_hist` (**อัปเดตพร้อมกันทุกครั้งที่เปลี่ยนโค้ด**)

---

## สารบัญ (Index)

| ไฟล์ | เนื้อหา | เดิมคือ |
|---|---|---|
| [01-capabilities.md](docs/agents/01-capabilities.md) | 4 capability + ตารางคำสั่ง + การขออนุมัติ | §1 |
| [02-isolation.md](docs/agents/02-isolation.md) | AGENT_ID · worktree · port/DB · Pre-flight · ทดสอบขนาน | §0 §3 §6 §9 §12 |
| [03-lease.md](docs/agents/03-lease.md) | Resource Lease Protocol | §2 |
| [04-delivery.md](docs/agents/04-delivery.md) | Delivery Pipeline (time-box) · commit · push · deploy | §4 §5 §11 |
| [05-security.md](docs/agents/05-security.md) | Secrets · ห้ามแก้ core · ไฟล์ต้องห้าม commit | §7 §8 |
| [06-quality.md](docs/agents/06-quality.md) | Test gate · verify-before-claim · การรายงานผล | §10 |

---

## Capability (4 ระดับ)

| Capability | ตัวอย่าง | Gate |
|---|---|---|
| **Read** | อ่าน/grep/glob, `git status·log·diff·show·fsck·branch -a` | ไม่ต้องอนุมัติ · ขนานไม่จำกัด |
| **Write-Scope** | แก้ `custom_addons/`·`docs/`·config ใน worktree ตัวเอง; commit/push branch ตัวเอง | ทำได้เองหลังผ่าน Pre-flight |
| **Shared-Resource** | เขียน/`-u` บน DB แชร์ (`odoo19_pdev`, `odoo19_hist`), port `8070`, **รีสตาร์ท Odoo/PostgreSQL/service อื่น**, `git worktree/gc`, ไฟล์ hot (`AGENTS.md`, `odoo.conf`, `run-tests.ps1`) | **ต้องถือ lease** |
| **Destructive** | `push --force` · push เข้า `19.0/main` · amend/rebase/`reset --hard` · `git config` · `stash drop`/`clean -fdx` · `.git/hooks/` | **HARD LOCK** อนุมัติรายครั้ง |

> **รีสตาร์ทไม่ใช่ Destructive อีกต่อไป (r10)**: การรีสตาร์ท Odoo instance (`8070`), PostgreSQL service, database และ service อื่น ๆ เพื่อให้การเปลี่ยนแปลงมีผล **ทำได้เอง ไม่จำกัดจำนวนครั้ง ไม่ต้องขออนุมัติ** (ย้ายจาก Destructive → Shared-Resource) โดยต้อง verify ว่า instance กลับมา online และถ้าไม่ขึ้นต้องกู้กลับมาให้ได้เสมอ ดู [01-capabilities.md §4](docs/agents/01-capabilities.md)

---

## พอร์ต / DB

| การใช้งาน | ค่า | หมายเหตุ |
|---|---|---|
| Odoo dev/prod (แชร์) | `8070` | restart ได้เอง (verify online / กู้คืนให้ได้เสมอ) |
| Test ต่อ agent | `8081`–`8099` | ผูกกับ AGENT_ID ห้ามซ้ำ |
| DB หลัก (แชร์) | `odoo19_pdev`, `odoo19_hist` | ต้องถือ lease ถ้าเขียน · **S1 อัปเดตทั้งคู่ทันทีพร้อมกัน** |
| DB ทดสอบส่วนตัว | `odoo19_t_<AGENT_ID>` | สร้างจาก template ของตัวเอง |
| Release addons path | `C:\odoo-dev\od19_release\custom_addons` | instance หลักโหลดจากที่นี่ |

---

## Delivery Pipeline อย่างย่อ (time-box)

1. **S1**: แก้/สร้างโมดูล + **Test ผ่าน** → ติดตั้ง/อัปเดต `odoo19_pdev` **และ `odoo19_hist`** → **deploy โค้ดขึ้น `C:\odoo-dev\od19_release\custom_addons` (ยืนยันไบต์ตรงกัน) → restart `8070` → verify online (ถ้า start ไม่ขึ้น ต้องกู้กลับมาให้ได้)** → commit (แยกโดเมน) **ทันทีโดยไม่ต้องขออนุมัติ** (ถือ lease `db:odoo19_pdev` + `db:odoo19_hist` + `instance:8070` เป็นขั้นตอนปฏิบัติ ไม่ใช่การขออนุมัติ)
2. **S2**: **+24 ชม.** ไม่มีคำสั่ง/ผลตรวจ → ถือว่าผ่าน → **push**
3. **S3**: **+24 ชม.** ไม่มีคำสั่ง → ถือว่าผ่าน → **เปิด PR** (feature/* → `19.0`) แล้ว **รออนุมัติ merge**
4. **S4**: merge เข้า `19.0` แล้ว **+7 วัน** → ตรวจไฟล์ตรงกันทุกไบต์ → **auto-cleanup** ลบ source branch/worktree + ไฟล์ TEST + DB TEST

> รายละเอียด pipeline, ledger และ override อยู่ที่ [04-delivery.md](docs/agents/04-delivery.md)
