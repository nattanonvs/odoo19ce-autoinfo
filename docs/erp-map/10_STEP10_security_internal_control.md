# ERP End-to-End Module Relationship Map — STEP 10: Security / Internal Control Mapping

> สถานะเอกสาร: **Active / Working** (STEP 10 เท่านั้น)
> ต่อจาก: [09_STEP9_financial_statement_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/09_STEP9_financial_statement_mapping.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Odoo 19.0.1.3 CE
> หลักการ: ทุกตัวเลขดึงจาก DB จริง (`res_groups`, `ir_model_access`, `ir_rule`, `ir_ui_menu_group_rel`) — ไม่เดา

## 1. วิธีการ (Method)

STEP 10 ตรวจ "ใครเห็น/แก้/อนุมัติ อะไร" ตาม 4 ชั้นของ Odoo security:

```
res.groups (บทบาท) → ir.model.access (ACL: crud ระดับ model)
                   → ir.rule (record rules: ระดับ row/company)
                   → ir_ui_menu_group_rel (menu visibility)
                   → view field groups (field-level, ดู STEP 5/6)
```

**ข้อค้นพบเชิง Schema Odoo 19:**
- `ir_ui_menu` **ไม่มีคอลัมน์ `groups_id`** แล้ว → ย้ายไปตาราง link **`ir_ui_menu_group_rel`**
- `ir_model_access.perm_*` เป็น boolean → aggregate ต้อง cast (`bool_or`)

## 2. บทบาท (Groups) — หลักฐานจริง

`res.groups` ที่สร้างโดย custom = **84 กลุ่ม** ใน 23 โมดูล:

| module | n_groups | บทบาท |
|---|---|---|
| **od19_role_catalog** | **44** | ศูนย์รวมบทบาทองค์กร (Role Catalog) |
| od19_security_roles | 4 | บทบาทความปลอดภัย |
| od19_document_hub | 3 | ศูนย์เอกสาร |
| od19_iso_print_control | 3 | ควบคุมการพิมพ์ ISO |
| od19_iso_dar | 3 | ISO/DAR |
| od19_accounting_payment_voucher_reports | 2 | ใบสำคัญจ่าย |
| od19_billing_request | 2 | คำขอออกบิล |
| od19_dashboard | 2 | แดชบอร์ด |
| od19_document_sign | 2 | ลงนามเอกสาร |
| od19_helpdesk_extension | 2 | Helpdesk |
| od19_meeting_room_booking | 2 | จองห้องประชุม |
| od19_recognition | 2 | ประกาศเกียรติคุณ |
| od19_system_monitor | 2 | เฝ้าระวังระบบ |
| od19_ta_asset | 2 | ทะเบียนทรัพย์สิน |
| อื่น ๆ (9 โมดูล × 1) | 9 | — |

### 2.1 Role Catalog (44 บทบาท) — [step10_role_catalog.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_role_catalog.csv)

ระบบมี **Role Catalog กลาง** ครอบคลุมบทบาทองค์กรครบ (ตั้งชื่อภาษาไทย) ตัวอย่าง:

| กลุ่มหน้าที่ | ตัวอย่างบทบาท |
|---|---|
| **บัญชี/การเงิน** | นักบัญชี · ผู้จัดการการเงิน · แคชเชียร์/เงินสดย่อย · เจ้าหน้าที่เช็ค · เจ้าหน้าที่ภาษีหัก ณ ที่จ่าย |
| **ขาย** | ผู้จัดการขาย · ผู้อำนวยการขาย · พนักงานขาย · เจ้าหน้าที่โครงการขาย · ผู้ตรวจสอบเครดิต |
| **จัดซื้อ** | ผู้จัดการจัดซื้อ · ผู้อำนวยการจัดซื้อ · เจ้าหน้าที่จัดซื้อ |
| **คลัง** | ผู้จัดการคลัง · เจ้าหน้าที่คลัง · ผู้ตรวจสอบสต็อก · เจ้าหน้าที่เบิกจ่ายสินค้า |
| **บุคคล** | ผู้จัดการบุคคล · เจ้าหน้าที่บุคคล · ผู้อนุมัติค่าใช้จ่าย (CEO) |
| **ISO/คุณภาพ** | ผู้ควบคุมเอกสาร ISO · ผู้ตรวจประเมินภายใน · ผู้ตรวจสอบคุณภาพ (QC) · ผู้รับผิดชอบความเสี่ยง · ผู้ดูแลคุณภาพผู้ขาย · กรรมการทบทวนฝ่ายบริหาร |
| **ระบบ/ไอที** | ผู้จัดการระบบ · ผู้ดูแลสิทธิ์การเข้าถึง · ผู้ดูแลการเชื่อมต่อ · ผู้ดูรายงาน (Jasper) |
| **อื่น ๆ** | ที่ปรึกษาบริการ · ผู้จัดการสัญญาบริการ · ผู้ดูแลยานพาหนะ · ผู้ดูแลห้องประชุม · เจ้าหน้าที่ขนส่ง |

> **C:** มีการออกแบบ ** segregation of duties** ผ่านบทบาทแยกชัด (เช่น ผู้จัดทำ/ผู้ตรวจสอบ/ผู้อนุมัติ แยกบทบาท) — เป็นหลักฐาน internal control ระดับโครงสร้าง

## 3. ACL (`ir.model.access`) — 630 rows / 94 โมดูล

Custom ACL rows = **630** (94 โมดูล) · สิทธิ์รวม:

| สิทธิ์ | จำนวน (grant) |
|---|---|
| read | 628 |
| write | 530 |
| create | 531 |
| unlink | 437 |

โมดูลที่มี ACL มากสุด: `od19_reporting_jasper` (90) · `od19_stock_jasper` (54) · `od19_accounting_features` (22) · `od19_thai_tax_reports` (16) · `od19_dashboard` (16) · `od19_system_monitor` (16)

> **C:** `unlink` (437) < `create` (531) → ออกแบบให้ **ลบได้น้อยกว่าสร้าง** (control ที่ดี)

## 4. Record Rules (`ir.rule`) — 103 rules

Custom record rules = **103** (ทั่วระบบ) โมดูลที่มีมากสุด:

| module | n_rules |
|---|---|
| od19_dashboard | 12 |
| od19_document_sign | 6 |
| od19_after_sales_reporting | 5 |
| od19_system_monitor | 5 |
| od19_announcement / od19_billing_request / od19_helpdesk_extension / od19_sales_reporting / od19_recognition | 4 |

> Record rules ใช้จำกัดการเห็นข้อมูลระดับ row (เช่น เฉพาะบริษัท/สาขา/เจ้าของเอกสาร) — ยืนยันว่ามี multi-layer control

## 5. Menu Visibility — [step10_custom_groups.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_custom_groups.csv)

| ตัวชี้วัด | ค่า |
|---|---|
| menu ทั้งหมดที่ restricted ด้วย groups | **432 menus** (525 rel rows) |
| ในจำนวนนั้นเป็น custom menu | **130 menus** |

## 6. Internal Control Highlights

| # | กลไก | หลักฐาน | ระดับ |
|---|---|---|---|
| 1 | Segregation of duties ผ่านบทบาทแยก (จัดทำ/ตรวจสอบ/อนุมัติ) | 44 roles ใน od19_role_catalog | Structural |
| 2 | Read-only audit models (ห้ามแก้/ลบ) | `od19.credit.gate.event`: `any_read=t`, write/create/unlink=**f** | Preventive |
| 3 | unlink น้อยกว่า create (ป้องกันลบหลักฐาน) | ACL 437 vs 531 | Preventive |
| 4 | Record rules 103 ตัว (จำกัด row) | `ir_model_access`/`ir_rule` | Preventive |
| 5 | Menu restriction 130 custom menus | `ir_ui_menu_group_rel` | Preventive |
| 6 | Approval / override tracking | `account.payment.od19_approved_by`, `od19_override_by`, `od19_override_reason`, `od19_approval_override` (STEP 8) | Detective |
| 7 | e-Tax / print control / document sign | od19_etax_* · od19_iso_print_control · od19_document_sign | Detective |

## 7. Findings (STEP 10)

| # | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| 1 | 84 custom groups (44 = Role Catalog กลาง) | `res.groups` | VERIFIED |
| 2 | 630 custom ACL rows / 94 โมดูล | `ir.model.access` | VERIFIED |
| 3 | 103 custom record rules | `ir.rule` | VERIFIED |
| 4 | `ir_ui_menu` ไม่มี `groups_id` → ใช้ `ir_ui_menu_group_rel` | `information_schema` | VERIFIED |
| 5 | 130 custom menus restricted | `ir_ui_menu_group_rel` | VERIFIED |
| 6 | มี read-only audit model (`od19.credit.gate.event`) | `ir.model.access` | VERIFIED |
| 7 | od19_role_catalog เป็น role framework แยกโมดูล | `ir_model_data` | VERIFIED |

## 8. Unverified / Missing Info

| # | ประเด็น | ต้องทำ |
|---|---|---|
| 1 | Field-level `groups` บน view (visible/invisible ตาม role) | parse XML view (STEP 5/6 เก็บ field, ยังไม่เก็บ `groups=`) |
| 2 | ความสัมพันธ์ role → implied groups (hierarchy) | `res_groups_implied_rel` |
| 3 | ผู้ใช้จริงที่ผูกกับแต่ละ role | `res_groups_users_rel` |
| 4 | Record rule domain จริงต่อ model | อ่าน `ir.rule.domain_force` |
| 5 | ACL ที่ grant เฉพาะเจาะจงต่อ custom accounting model | join กับ account.* |

## 9. Confirmed Mapping (STEP 10)

| ID | ความสัมพันธ์ | หลักฐาน |
|---|---|---|
| C1 | 84 custom groups · 44 = Role Catalog (od19_role_catalog) | `res.groups` |
| C2 | 630 custom ACL / 94 modules · read 628 / write 530 / create 531 / unlink 437 | `ir.model.access` |
| C3 | 103 custom record rules | `ir.rule` |
| C4 | Menu visibility ผ่าน `ir_ui_menu_group_rel` (432 restricted / 130 custom) | `ir_ui_menu_group_rel` |
| C5 | Role catalog = framework บทบาทองค์กรภาษาไทยครบทุกสายงาน | `res.groups` |
| C6 | มี read-only audit model + approval tracking (internal control) | `ir.model.access` + custom fields |

## 10. แผน STEP 11: Tax Impact Mapping

1. VAT chain: sales/purchase → tax repartition → Output/Input VAT (213200/114200) → Tax Report (ภ.พ.30)
2. WHT chain: 1/2/3/5% → 114300/213301/213302 → PND3/PND53
3. SBT: 3% + Local 0.3% → ภ.ธ.40
4. e-Tax: od19.etax.document → od19.etax.submission
5. Bring-forward: Excess VAT carried forward → od19.bring.forward

---

## ภาคผนวก: ไฟล์ข้อมูล (data)

- [step10_role_catalog.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_role_catalog.csv) — 44 บทบาทองค์กร
- [step10_custom_groups.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_custom_groups.csv) — โมดูล × จำนวน groups
- [step10_acl_summary.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_acl_summary.csv) — โมดูล × จำนวน ACL
- [step10_record_rules.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_record_rules.csv) — โมดูล × จำนวน record rules
- [step10_top_secured_models.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step10_top_secured_models.csv) — model × สิทธิ์ (crud)
