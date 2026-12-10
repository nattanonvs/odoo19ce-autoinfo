# ทะเบียนบทบาท — Role Inventory

> **Deliverable 4 ของ 16** · ต่อเนื่องจาก [01_manual_audit_report.md](01_manual_audit_report.md) · [02_gap_analysis.md](02_gap_analysis.md) · [03_content_change_matrix.md](03_content_change_matrix.md)
> **สถานะ:** DRAFT r0 — รอผู้ใช้ตรวจและยืนยันรายชื่อบทบาทสุดท้าย **ก่อน** จัดทำ Proposed TOC (Deliverable 7) และ Role-to-Process Matrix (Deliverable 5)
> **วันที่จัดทำ:** 2026-12-02 · **ผู้จัดทำ:** AI Agent (Trae) — รออนุมัติ
> **ภาษาหลัก:** ไทย (Technical Term คงรูปอังกฤษ)
> **แหล่งข้อมูลอ้างอิง (Source of truth):** `docs/superpowers/programs/odoo19-enterprise/discovery/role-matrix.md` (43 บทบาท / 10 ครอบครัว) ซึ่งมีต้นทางจาก `custom_addons/od19_role_catalog/data/od19_roles_*.xml`

---

## 1. วัตถุประสงค์และวิธีใช้

Role Inventory คือ **ชั้นข้อมูลตั้งต้นของ IA ใหม่** (Level 1: Role) ใช้สำหรับ:

1. ยืนยันว่า "ระบบมีบทบาทอะไรจริง" ก่อนออกแบบโครงคู่มือ Role-Based
2. เป็นฐานเชื่อมกับ Proposed TOC (Deliverable 7) และ Role-to-Process Matrix (Deliverable 5)
3. ระบุขอบเขตสิทธิ์ (scope) และข้อห้าม SoD ที่ต้องเตือนผู้ใช้ในคู่มือ

> **สำคัญ:** ทะเบียนนี้ **ทบทวนจากไฟล์จริงเท่านั้น** ไม่ใช่การคาดเดา — ยังต้องให้ผู้ใช้อนุมัติรายชื่อ
> และต้องยืนยันว่าแต่ละบทบาทถูก **มอบให้พนักงานจริง** ในองค์กรแล้วหรือยัง (ดู §7)

---

## 2. หลักคิด 2 แกน (แกนบทบาท × แกนแผนก)

ระบบสิทธิ์แยกเป็น **2 แกนอิสระ** — คู่มือต้องอธิบายทั้งสองแกน เพราะผู้ใช้จะเข้าใจผิดบ่อย

| แกน | คุมอะไร | กลุ่มที่เกี่ยวข้อง |
|---|---|---|
| **บทบาท (Role / Function)** | "ทำอะไรได้" (อ่าน/สร้าง/แก้/อนุมัติ) | กลุ่มงานของบทบาท เช่น `sales_team.group_sale_manager` |
| **แผนก (Scope)** | "เห็นของใคร" (ของตัวเอง / ทุกแผนก) | `group_od19_department_scope`, `group_od19_department_all` |

**ค่าเริ่มต้น:** พนักงานทั่วไป (default) ติด `group_od19_department_scope` ผ่าน `role_employee_base` → **เห็นเฉพาะข้อมูลแผนกของตัวเอง**

**สัญลักษณ์ใน §4:**

- `⬛` = บทบาทนี้ได้ `group_od19_department_all` → **เห็นข้อมูลทุกแผนก**
- `(⬛)` = ได้ `group_od19_department_all` **โดยอ้อม** (ผ่าน `base.group_system` ซึ่ง imply ไว้ — ดู §6)
- `🔺` = จุดควบคุม **Separation of Duties (SoD)** — ห้ามมอบรวมกับบทบาทที่ระบุ (ดู §5)
- `—` = ถูกจำกัดด้วยแผนกของตัวเอง (scope ปกติ)

---

## 3. กลุ่มอ้างอิงกลาง (Layer 1 — `od19_security_roles`)

| กลุ่ม | ความหมาย |
|---|---|
| `group_od19_department_scope` | ถูกจำกัดการมองเห็นตามแผนกของตัวเอง (fail-safe: เอกสารที่ไม่ระบุแผนกเห็นได้) |
| `group_od19_department_all` | เห็นข้อมูลทุกแผนก ไม่ถูกจำกัดด้วย scope rule |
| `group_od19_role_manager` | จัดการบทบาทและมอบหมายบทบาทให้ผู้ใช้ |
| `group_od19_credit_approver` | อนุมัติวงเงินเครดิตลูกค้า (Right to Approve) |

---

## 4. ทะเบียนบทบาททั้งหมด (43 บทบาท / 10 ครอบครัว)

> ชื่อบทบาทภาษาไทยเป็น **ชื่อที่เสนอสำหรับใช้ในคู่มือ** · `xml id` ใช้อ้างอิงทางเทคนิค (ลดความกำกวม)

### A. Governance / IT (3)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| A1 | ผู้จัดการระบบ | `role_system_manager` | `base.group_system`, `base.group_erp_manager`, `group_od19_department_all` | ⬛ | |
| A2 | ผู้ดูแลสิทธิ์การเข้าถึง | `role_access_administrator` | `group_od19_role_manager`, `base.group_user` | — | |
| A3 | ผู้ดูแลการเชื่อมต่อ | `role_integration_manager` | `od19_currency_rate_bot.group_currency_rate_bar_viewer` | — | |

### B. Sales (5)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| B1 | พนักงานขาย | `role_sales_user` | `sales_team.group_sale_salesman` | — | 🔺 |
| B2 | ผู้จัดการขาย | `role_sales_manager` | `sales_team.group_sale_manager` | — | 🔺 |
| B3 | ผู้อำนวยการขาย | `role_sales_director` | `od19_sales_oca_bridge_workflow.group_sale_director`, `sales_team.group_sale_manager` | — | 🔺 |
| B4 | ผู้ตรวจสอบเครดิต | `role_credit_reviewer` | `od19_sales_customer_risk_gate.group_od19_credit_reviewer`, `group_od19_credit_approver` | — | 🔺 **ห้ามให้กับพนักงานขาย** |
| B5 | เจ้าหน้าที่โครงการขาย | `role_sales_project_officer` | `project.group_project_user`, `sales_team.group_sale_salesman` | — | |

### C. Purchase (3)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| C1 | เจ้าหน้าที่จัดซื้อ | `role_purchase_user` | `purchase.group_purchase_user` | — | |
| C2 | ผู้จัดการจัดซื้อ | `role_purchase_manager` | `purchase.group_purchase_manager` | — | |
| C3 | ผู้อำนวยการจัดซื้อ | `role_purchase_director` | `od19_purchase_procurement_core.group_purchase_director` | — | |

### D. Inventory & Logistics (5)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| D1 | เจ้าหน้าที่คลัง | `role_warehouse_user` | `stock.group_stock_user` | — | |
| D2 | ผู้จัดการคลัง | `role_warehouse_manager` | `stock.group_stock_manager`, `group_od19_department_all` | ⬛ | |
| D3 | เจ้าหน้าที่เบิกจ่ายสินค้า | `role_goods_issue_operator` | `stock_request.group_stock_request_user` | — | |
| D4 | เจ้าหน้าที่ขนส่ง | `role_transportation_officer` | `stock.group_stock_user` | — | |
| D5 | ผู้ตรวจสอบสต็อก | `role_inventory_counter` | `stock.group_stock_user` | — | |

### E. Accounting & Finance (5)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| E1 | นักบัญชี | `role_accountant` | `account.group_account_user`, `group_od19_department_all` | ⬛ | |
| E2 | ผู้จัดการการเงิน | `role_finance_manager` | `account.group_account_manager`, `group_od19_department_all`, `group_od19_credit_approver` | ⬛ | 🔺 **ห้ามมอบพร้อมบทบาทขาย** |
| E3 | แคชเชียร์ / เงินสดย่อย | `role_cashier` | `account.group_account_invoice`, `account.group_account_user` | — | |
| E4 | เจ้าหน้าที่เช็ค | `role_cheque_officer` | `account.group_account_invoice`, `account.group_account_user` | — | |
| E5 | เจ้าหน้าที่ภาษีหัก ณ ที่จ่าย | `role_wht_officer` | `base.group_user`, `account.group_account_user` | — | |

### F. After-Sales / Service (5)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| F1 | ที่ปรึกษาบริการ | `role_service_advisor` | `od19_helpdesk_extension.group_sales_service` | — | |
| F2 | ผู้ตรวจสอบคุณภาพ (QC) | `role_qc_inspector` | `base.group_user` | — | |
| F3 | ผู้ลงนามเอกสาร | `role_document_signer` | `od19_document_sign.group_od19_document_sign_user` | — | |
| F4 | ผู้จัดการลงนามเอกสาร | `role_document_signer_manager` | `od19_document_sign.group_od19_document_sign_manager` | — | |
| F5 | ผู้จัดการสัญญาบริการ | `role_service_manager` | `base.group_user`, `account.group_account_manager` | — | |

### G. Human Resources (4)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| G1 | เจ้าหน้าที่บุคคล | `role_hr_user` | `hr.group_hr_user` | — | |
| G2 | ผู้จัดการบุคคล | `role_hr_manager` | `hr.group_hr_manager`, `group_od19_department_all` | ⬛ | |
| G3 | ผู้ดูแลยานพาหนะ | `role_fleet_manager` | `fleet.fleet_group_manager` | — | |
| G4 | ผู้ดูแลห้องประชุม | `role_meeting_room_manager` | `od19_meeting_room_booking.group_meeting_room_manager` | — | |

### H. ISO / Quality / Risk (5)

> บทบาทกลุ่มนี้ imply `base.group_system` (ตาม ACL จริงของโมดูล ISO) จึงได้ `group_od19_department_all` **โดยอ้อม** → เห็นทุกแผนก (ดู §6)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| H1 | ผู้ควบคุมเอกสาร ISO | `role_document_controller` | `base.group_user`, `base.group_system` | (⬛) | |
| H2 | ผู้ตรวจประเมินภายใน | `role_internal_auditor` | `base.group_user`, `base.group_system` | (⬛) | |
| H3 | ผู้รับผิดชอบความเสี่ยง | `role_risk_owner` | `base.group_user`, `base.group_system` | (⬛) | |
| H4 | กรรมการทบทวนฝ่ายบริหาร | `role_management_review_member` | `base.group_user`, `base.group_system` | (⬛) | |
| H5 | ผู้ดูแลคุณภาพผู้ขาย | `role_supplier_quality_officer` | `base.group_user`, `base.group_system` | (⬛) | |

### I. Reporting & Dashboard (4)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| I1 | ผู้ใช้แดชบอร์ด | `role_dashboard_user` | `od19_dashboard.group_od19_dashboard_user` | — | |
| I2 | ผู้จัดการแดชบอร์ด | `role_dashboard_manager` | `od19_dashboard.group_od19_dashboard_manager` | — | |
| I3 | ผู้ดูรายงาน (Jasper) | `role_reporting_viewer` | `account.group_account_invoice` | — | |
| I4 | นักวิเคราะห์รายงาน | `role_reporting_analyst` | `group_od19_department_all`, `account.group_account_invoice` | ⬛ | |

### J. Support & Collaboration (บทบาทพื้นฐาน) (4)

| # | บทบาท (TH) | xml id | กลุ่ม Odoo ที่ให้ | แผนก | SoD |
|---|---|---|---|---|---|
| J1 | พนักงานทั่วไป | `role_employee_base` | `base.group_user`, `group_od19_department_scope` | — | `is_default = True` |
| J2 | ผู้ใช้ห้องประชุม | `role_meeting_room_user` | `od19_meeting_room_booking.group_meeting_room_user` | — | |
| J3 | ผู้ใช้ Helpdesk ภายใน | `role_helpdesk_internal` | `od19_helpdesk_extension.group_internal_helpdesk` | — | |
| J4 | ผู้ใช้ Knowledge | `role_knowledge_user` | `base.group_user`, `document_knowledge.group_document_user` | — | |

**รวม 43 บทบาท ใน 10 ครอบครัว (A–J)**

---

## 5. Separation of Duties (บังคับ — ต้องเตือนในคู่มือ)

| กติกา | บทบาท A | ห้ามมอบพร้อม | เหตุผล |
|---|---|---|---|
| **SoD-1 เครดิต** | `role_credit_reviewer` | `role_sales_user`, `role_sales_manager`, `role_sales_director`, `role_sales_project_officer` | ฝ่ายขายห้ามอนุมัติวงเงินเครดิตเอง |
| **SoD-2 เครดิต** | `role_finance_manager` (ได้ `group_od19_credit_approver`) | บทบาทขายใด ๆ ข้างต้น | "ไม่มีการอนุมัติเครดิต ไม่มีการขาย" |

> การตรวจอัตโนมัติอยู่ใน `od19_role_catalog/tests/test_role_catalog.py` (`test_no_sales_credit_overlap`)
> **คู่มือต้องมีกล่องเตือน SoD ในหน้า Task ที่เกี่ยวกับการขอ/อนุมัติวงเงินเครดิต และการปิดการขาย**

---

## 6. ข้อควรระวัง: `base.group_system` imply `group_od19_department_all`

ใน `od19_security_roles/security/od19_security_groups.xml` กลุ่ม `base.group_system` ถูกกำหนดให้ imply ทั้ง `group_od19_role_manager` และ `group_od19_department_all` ผลที่ตามมา:

- บทบาท ISO ทั้ง 5 (ครอบครัว H) imply `base.group_system` → **เห็นทุกแผนกโดยอัตโนมัติ** (ไม่ถูก scope rule จำกัด)
- `role_system_manager` และ `role_access_administrator` ที่ imply `base.group_system`/`group_od19_role_manager` ก็ได้ `group_od19_department_all` ด้วยเช่นกัน

> นี่เป็น **พฤติกรรมจริงของ ACL** ไม่ใช่ข้อบกพร่อง — คู่มือต้องอธิบายให้ชัด เพื่อไม่ให้ผู้ใช้เข้าใจผิดว่า "เห็นทุกแผนก" หมายถึง "มีสิทธิ์แก้ทุกอย่าง"

---

## 7. การเชื่อมบทบาทจริง (43) → กลุ่มผู้ใช้ตามงาน (Navigation Archetype)

ผู้ใช้กำหนด archetype ตัวอย่าง 9 บทบาท — ด้านล่างคือการ **เชื่อม** เข้ากับบทบาทจริงในระบบ (บาง archetype ต้องรวมหลาย xml id)

| Archetype (มุมมองคู่มือ) | บทบาทจริงที่เกี่ยวข้อง (xml id) | หมายเหตุ |
|---|---|---|
| **1. พนักงาน / Employee** | `role_employee_base` (default), `role_meeting_room_user`, `role_helpdesk_internal`, `role_knowledge_user` | บทบาทพื้นฐานที่ทุกคนมี |
| **2. หัวหน้างาน / Supervisor–Manager** | เป็น **บทบาทหน้าที่ข้ามครอบครัว** — ใครที่ได้ `*_manager` / `*_director` และมีสิทธิ์อนุมัติผ่าน Tier Validation | ไม่มี xml id เดี่ยว; ดู Task "อนุมัติ/ส่งกลับ" |
| **3. ฝ่ายขาย / Sales** | B1 `role_sales_user`, B2 `role_sales_manager`, B3 `role_sales_director`, B5 `role_sales_project_officer` | B4 credit_reviewer แยกเป็น "ผู้ตรวจสอบเครดิต" |
| **4. ฝ่ายจัดซื้อ / Purchasing** | C1 `role_purchase_user`, C2 `role_purchase_manager`, C3 `role_purchase_director` | |
| **5. โครงการ / วิศวกรรม / Project–Engineering** | B5 `role_sales_project_officer` (เท่านั้น), + ผู้ใช้ `project.group_project_user` | **ไม่มีบทบาทเฉพาะ "วิศวกร" ใน 43 บทบาท → NV-01** |
| **6. คลังสินค้า / Warehouse** | D1 `role_warehouse_user`, D2 `role_warehouse_manager`, D3 `role_goods_issue_operator`, D4 `role_transportation_officer`, D5 `role_inventory_counter` | |
| **7. บัญชี–การเงิน / Accounting–Finance** | E1 `role_accountant`, E2 `role_finance_manager`, E3 `role_cashier`, E4 `role_cheque_officer`, E5 `role_wht_officer` | + B4 credit_reviewer (ด้านเครดิต) |
| **8. บุคคล / HR** | G1 `role_hr_user`, G2 `role_hr_manager`, G3 `role_fleet_manager`, G4 `role_meeting_room_manager` | |
| **9. ผู้ดูแลระบบ / System Administrator** | A1 `role_system_manager`, A2 `role_access_administrator`, A3 `role_integration_manager` | |
| **10. บริการหลังการขาย / After-Sales** (archetype ที่ระบบมีเพิ่ม) | F1 `role_service_advisor`, F2 `role_qc_inspector`, F3 `role_document_signer`, F4 `role_document_signer_manager`, F5 `role_service_manager` | ผู้ใช้ไม่ได้ระบุ แต่มีจริงในระบบ |
| **11. ISO / คุณภาพ / ความเสี่ยง** (archetype ที่ระบบมีเพิ่ม) | H1…H5 | ผู้ใช้ไม่ได้ระบุ แต่มีจริง |
| **12. ผู้บริหาร & รายงาน / Executive–Reporting** (archetype ที่ระบบมีเพิ่ม) | I1…I4 | ผู้ใช้ไม่ได้ระบุ แต่มีจริง |

> **ข้อเสนอ:** ใช้ **12 archetype** เป็น Level 1 ของ Proposed TOC (Deliverable 7)
> แทนที่จะใช้ 43 บทบาทตรง ๆ — เพราะผู้ใช้ "จำบทบาทของตัวเองเป็นกลุ่มงาน" ได้ง่ายกว่า "จำ xml id"
> ส่วน 43 บทบาทคงไว้เป็น **Role Index** (ดัชนีอ้างอิงรอง) ตามหลัก "Single Source of Truth with Multiple Navigation Paths"

---

## 8. รองรับกรณีพนักงาน 1 คนมีหลายบทบาท

ตามที่ผู้ใช้กำหนด — คู่มือต้องรองรับ multi-role ผ่านกลไก:

1. **หน้า Role** แต่ละหน้าอ้าง "งานที่คุณอาจต้องทำ" จากหลาย process
2. **Cross-Reference** ระหว่าง archetype (เช่น เจ้าหน้าที่ขายที่ได้ `role_sales_project_officer` ต้องดูทั้ง "ฝ่ายขาย" และ "โครงการ")
3. **หน้าถัดไป/ก่อนหน้า** ในแต่ละ Task อ้างคู่บทบาทที่ส่งต่องานกัน (Handoff)
4. คู่มือไม่คัดลอกเนื้อหา Task ไปไว้หลายที่ — ใช้ลิงก์อ้าง (ดู Deliverable 6 §Cross-Reference)

---

## 9. รายการที่ยังต้องยืนยัน (Needs Verification)

| ID | ประเด็น | เหตุผล | วิธีพิสูจน์ |
|---|---|---|---|
| NV-01 | บทบาท "วิศวกร / Project Engineer" ที่ไม่มีใน 43 บทบาท — ใช้ `role_sales_project_officer` แทน หรือมีบทบาทอื่น | ไม่พบบทบาทเฉพาะใน role-matrix | ตรวจ `od19_role_catalog/data/*.xml` + สอบถามผู้ใช้ |
| NV-02 | บทบาทจริงที่ **มอบให้พนักงานแล้ว** (ใบงานผูกพนักงาน §4 ของ role-matrix ยังว่าง) | role-matrix ยัง Draft | ผู้ใช้กรอกใบงานผูกพนักงาน |
| NV-03 | บทบาท "ผู้อนุมัติ" (Approver) ที่ผูกกับ Tier Validation ต่อเอกสาร | ต้องอ่าน tier definition | อ่าน `od19_approval_center` + tier config |
| NV-04 | กลุ่ม ISO ทั้ง 5 ที่ได้ `base.group_system` — ธุรกิจยอมรับ "เห็นทุกแผนก" หรือไม่ | เป็นผลจาก ACL จริง | ยืนยันกับผู้ใช้ (มีผลต่อการเขียนคำเตือน) |
| NV-05 | มีบทบาทที่ตกหล่นจาก 43 (เช่น บทบาทที่เพิ่มหลังการทำ role-matrix) หรือไม่ | role-matrix อัปเดต 2026-10-24 | grep `od19_role_catalog/data/*.xml` เทียบจำนวน |

---

## 10. Revision Information

| เวอร์ชัน | วันที่ | ผู้จัดทำ | การเปลี่ยนแปลง |
|---|---|---|---|
| r0 | 2026-12-02 | AI Agent (Trae) | ฉบับร่างแรก — ทบทวน 43 บทบาท/10 ครอบครัวจาก role-matrix + เสนอ 12 archetype + SoD + จุด NV |
