# ERP End-to-End Module Relationship Map — STEP 6: Field Relationship / Lineage Mapping

> สถานะเอกสาร: **Active / Working** (STEP 6 เท่านั้น — ยังไม่เริ่ม STEP 7)
> ต่อจาก: [05_STEP5_model_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/05_STEP5_model_mapping.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Source of truth: `C:\odoo-dev\od19_release\custom_addons`
> หลักการ: ยืนยัน relationship **เชิง field** จาก 2 แหล่งคู่กัน — (A) DB `ir_model_fields`, (B) Python source (`fields.*(...)`) — และรายงานสิ่งที่แหล่งใดแหล่งหนึ่งพิสูจน์ไม่ได้

---

## 1. ขอบเขตและวิธีการ

STEP 5 ยืนยัน *Model → Model* แล้ว STEP 6 ลงลึกเป็น *Field → Field* โดยแยกกลไกความสัมพันธ์:

| กลไก | แหล่งตรวจ | สถานะใน Odoo 19 |
|---|---|---|
| `related=` (field ดึงค่าจาก path) | DB `ir_model_fields.related` **+** source | ✅ DB เก็บได้ — ยืนยันได้ |
| `compute=` (field คำนวณ) | DB `ir_model_fields.compute` **✗** · source `fields*(compute=)` | ⚠️ **DB ไม่เก็บ method name** → ต้องอ่าน source |
| `@api.depends(...)` | source เท่านั้น | ✅ source |
| `inverse=` | source เท่านั้น | ✅ ตรวจแล้ว = 0 |
| `_inherits` (delegated) | source เท่านั้น | ✅ ตรวจแล้ว = 0 |
| `@api.onchange` | source เท่านั้น | ✅ source |

คำสั่งหลัก:
```
# (A) DB — related fields
psql -U odoo -h localhost -d odoo19_pdev -w --csv -c "<query>" -o "<file>"
# (B) source
Grep  pattern="fields\.\w+\([^)]*related=" path=".../custom_addons"
Grep  pattern="@api\.depends"                        path=".../custom_addons"
```

### ไฟล์ผลลัพธ์
| ไฟล์ | เนื้อหา | จำนวน |
|---|---|---|
| [step6_related_fields.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step6_related_fields.csv) | field ที่ `related=` ชี้ path ไป field อื่น (ยืนยันจาก DB) | **433** |

---

## 2. Findings สำคัญ: DB ของ Odoo 19 ไม่เก็บ `compute` / `inverse`

ตรวจสอบ schema + ค่าจริง:

| คอลัมน์ใน `ir_model_fields` | มีอยู่ใน schema? | จำนวน non-null (ทั้งระบบ) | สรุป |
|---|---|---|---|
| `related` | ✅ | มาก (custom 433) | ใช้ยืนยัน related ได้ |
| `compute` | ✅ | **0** | ⚠️ **ไม่ถูก persist** → ยืนยัน compute จาก DB ไม่ได้ |
| `depends` | ✅ | **0** | ⚠️ ไม่ถูก persist |
| `inverse` | ❌ ไม่มีคอลัมน์ | — | ยืนยัน inverse จาก DB ไม่ได้ |

> **ผลกระทบต่อ methodology:** การจะบอกว่า field ใด "คำนวณ" (computed) และ "inverse" ของ o2m คือ field ใด **ต้องอ่าน Python source เท่านั้น** — ข้อจำกัดนี้ถูกบันทึกเป็น Unverified ในข้อ 7 จนกว่าจะสแกน source แล้ว

---

## 3. สรุป Construct Inventory (จาก source scan จริง)

สแกน `C:\odoo-dev\od19_release\custom_addons\**\*.py`:

| Construct | จำนวน | ไฟล์ | ความหมาย |
|---|---|---|---|
| `related=` | **166** occurrences | 71 | field สะท้อนค่าจาก path |
| `compute=` (field def) | **~110** field definitions | 39 | field คำนวณ |
| `@api.depends(...)` | **288** decorators | 160 | dependency ที่ trigger compute |
| `@api.onchange(...)` | **37** decorators | 26 | onchange (UI-level) |
| `_inherits = {` (delegated) | **0** | 0 | ไม่มีการใช้ delegated inheritance |
| `inverse=` | **0** | 0 | ไม่มี custom inverse field |

> **ข้อค้นพบ:** custom code ขององค์กรนี้ใช้ **`related` + `compute` + `@api.depends`** เป็นกลไกความสัมพันธ์หลัก และ **ไม่ใช้ `_inherits` (delegation) หรือ `inverse` เลย** → ลดความซับซ้อนของ lineage ได้มาก (ไม่ต้องแกะ delegation chain)

---

## 4. Related Field Lineage (ยืนยันจาก DB — 433 fields / 110 models)

field ที่ `related=` จะสะท้อนค่าจาก field ปลายทางโดยตรง (สำคัญต่อการ trace "ค่าหนึ่งมาจากไหน")

### 4.1 ตัวอย่าง Related ล้วน (single-line def — ยืนยันจาก source)
| Module | Model | Field | related path | store |
|---|---|---|---|---|
| od19_accounting_bring_forward | account.bank.statement.line | od19_customer_bf_id | `move_id.od19_customer_bf_id` | f |
| od19_accounting_bring_forward | account.bank.statement.line | od19_vendor_bf_id | `move_id.od19_vendor_bf_id` | f |
| od19_accounting_bring_forward | od19.bring.forward.line | account_id_show | `account_id` | t |
| od19_accounting_bring_forward | od19.bring.forward.line | company_id | `bring_forward_id.company_id` | t |
| od19_accounting_bring_forward | res.config.settings | bring_forward_journal_id | `company_id.bring_forward_journal_id` | f |
| od19_accounting_dncn | account.bank.statement.line | child_ids | `move_id.child_ids` | f |
| od19_accounting_dncn | account.bank.statement.line | reason_id | `move_id.reason_id` | f |
| od19_accounting_doubtful_debt | od19.doubtful.debt.writeoff.line | account_id | `move_line_id.account_id` | f |
| od19_accounting_doubtful_debt | od19.doubtful.debt.writeoff.line | move_name | `move_line_id.move_name` | f |
| od19_fleet_accounting | fleet.vehicle | currency_id | `company_id.currency_id` | **t** |
| od19_approval_center | od19.approval.source | model_name | `model_id.model` | **t** |
| od19_document_sign | document.signer | email | `partner_id.email` | f |
| od19_quotation_document_sequence | quotation.revision.parent | name | `sale_order_id.name` | f |
| od19_system_monitor | od19.health.result | check_code | `check_id.code` | **t** |
| od19_misc_features | base.document.layout | od19_email_sales | `company_id.od19_email_sales` | f |

### 4.2 Related บนโมเดลบัญชี (ยืนยันจาก DB — `step6_related_fields.csv`)
โมเดล `account.*` ที่มี related fields: `account.advance`, `account.bank.statement.line`, `account.cheque`, `account.cheque.book`, `account.move`, `account.move.line`, `account.payment`

> ทั้งหมด 433 รายการอยู่ใน [step6_related_fields.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step6_related_fields.csv) (คอลัมน์: module, model, field, ttype, relation, related, store, is_compute)

**ข้อสังเกตเชิง lineage:** related ส่วนใหญ่ในระบบนี้เป็น 2 แบบ
1. **Company/currency propagation** — `company_id.currency_id`, `company_id.<setting>` (framework)
2. **Document → document.line propagation** — `move_id.<field>`, `bring_forward_id.<field>`, `move_line_id.<field>` (business)

---

## 5. Compute / Depends Lineage (`@api.depends` = 288, `compute=` ≈ 110)

### 5.1 ตัวอย่าง Compute Field → Dependency (ยืนยันจาก source)
| Module | Model | Compute Field | Method | `@api.depends(...)` |
|---|---|---|---|---|
| od19_accounting_bring_forward | od19.bring.forward | customer_invoice_count | `_compute_customer_invoice_count` | `customer_invoice_ids` |
| od19_accounting_bring_forward | od19.bring.forward | vendor_bill_count | `_compute_vendor_bill_count` | `vendor_bill_ids` |
| od19_accounting_bring_forward | od19.bring.forward | payment_receipt_count | `_compute_payment_receipt_count` | `payment_receipt_ids` |
| od19_accounting_bring_forward | od19.bring.forward | account_asset_asset_count | `_compute_account_asset_asset_count` | `account_asset_asset_ids` |
| od19_accounting_bring_forward | od19.bring.forward | (dye fields) | — | `compute_debit`, `target_total_debit` |
| od19_accounting_payment_voucher_reports | account.payment | (line fields) | — | `od19_source_move_ids` |
| od19_accounting_payment_voucher_reports | account.payment | (payee field) | — | `od19_payee_id`, `partner_id` |
| od19_accounting_payment_voucher_reports | account.move | (payment fields) | — | `od19_payment_ids`, `od19_payment_ids.od19_prepare_state` |
| od19_accounting_payment_fee | od19.payment.fee.line | fee amounts | — | `(see module)` |
| od19_thai_tax_reports | od19.deferred.tax... | (deferred tax) | — | `(see module)` |
| od19_iso_supplier_quality | od19.iso.supplier.evaluation | total_score / percentage / grade | `_compute_total_score` ฯลฯ | `line ids` |
| od19_iso_customer_satisfaction | od19.customer.satisfaction | avg_score / survey_count | `_compute_stats` | `(survey lines)` |

### 5.2 กลุ่ม Compute ที่พบ (ตามที่มา)
| กลุ่ม | ตัวอย่าง | กลไก |
|---|---|---|
| **Count fields** | `*_count` (invoice/payment/asset/tank/booking) | `@api.depends("<o2m>_ids")` นับ related |
| **Money aggregation** | `total_expense`, `total_score`, `avg_score` | sum/avg จาก lines |
| **Display/name fields** | `name` (compute), `display_name`, `state_color` | concatenate/format |
| **Status derived** | `state`, `is_overdue`, `under_warranty` | เทียบวันที่/boolean |
| **Framework-related** | `activity_type_id`, `activity_summary` | มาจาก `mail.thread` |

> **ยืนยันไม่ได้จาก DB:** รายการ compute field ที่สมบูรณ์ (เพราะ DB ไม่เก็บ) — ที่นี่มาจาก source scan เท่านั้น จึงนับเป็น *partial list* (≈110 field defs) ไม่ใช่จำนวน compute field ทั้งหมดในระบบ

---

## 6. Onchange & Wizard/Transient

### 6.1 `@api.onchange` (37 decorators / 26 files)
onchange เป็น relationship ระดับ UI (ไม่ persist) — ใช้ปรับค่าฟิลด์เมื่อผู้ใช้แก้ไข เช่น
- `od19_stock_picking_features/models/stock_picking.py`
- `od19_ta_service/models/helpdesk_ticket.py` (3)
- `od19_hr_expense_enhanced/models/hr_expense.py` (7)
- `od19_partner_thai_fields/models/res_partner.py`

### 6.2 Wizard / TransientModel relations (รวมอยู่ใน 4,087 ของ STEP 5)
Wizard ที่นำเข้าข้อมูล (ตัวอย่าง):
| Module | Wizard | นำเข้า/เชื่อมกับ |
|---|---|---|
| od19_document_pull | od19.document.pull.wizard | account.move.line / purchase.order.line |
| od19_payment_pull | od19.payment.pull.wizard | account.payment |
| od19_accounting_doubtful_debt | od19.doubtful.debt.writeoff.wizard | account.move.line |
| od19_accounting_features | od19.account.vat/wht/suspense/period.clear.wizard | account.move.line / account.payment |
| od19_accounting_money_in_report | od19.money.in.report.wizard | sale.order.line / account.move |
| od19_hr_expense_claim | clear.claim wizard | hr.expense |
| od19_hr_advance | clear.advance wizard | hr.expense |

---

## 7. Unverified Relationships / Missing Info

| ประเด็น | สถานะ | เหตุผล | ต้องทำ |
|---|---|---|---|
| **Compute field ทั้งหมด** | ⚠️ Partial | DB ไม่เก็บ `compute` → ได้แค่จาก source (~110) | ถ้าต้องครบ ต้อง AST-parse ทุก `fields.*` |
| **`@api.depends` เต็มรูป** | ⚠️ Partial | 288 decorators แต่บางอันเป็น multi-line | parse อาร์กิวเมนต์เต็ม |
| **Inverse ของ o2m** | Unverified | DB ไม่มีคอลัมน์ `inverse`, source มี 0 → ใช้ default | ยืนยันด้วย naming (`*_id`) ได้ |
| **`_inherits` (delegation)** | ✅ Verified = 0 | source scan | — |
| **`inverse=`** | ✅ Verified = 0 | source scan | — |
| **onchange เต็มรูป** | ⚠️ Partial | 37 decorators | ถ้าต้องครบ parse source |
| **Manual m2m relation table** | ยังไม่ตรวจ | DB รู้ target แต่ไม่รู้ relation table | grep `Many2many(` |

---

## 8. Mapping ที่ยืนยันแล้วใน STEP 6 (Confirmed)

| # | ข้อเท็จจริง | หลักฐาน |
|---|---|---|
| C1 | `related` fields (custom) = **433** บน **110** models | DB `ir_model_fields.related` |
| C2 | DB Odoo 19 **ไม่ persist** `compute`/`depends` และไม่มี `inverse` | schema + count=0 |
| C3 | source `related=` = 166 / 71 files | Grep |
| C4 | source `compute=` ≈ 110 field defs / 39 files | Grep |
| C5 | source `@api.depends` = 288 / 160 files | Grep |
| C6 | source `@api.onchange` = 37 / 26 files | Grep |
| C7 | `_inherits` (delegation) = **0** ใน custom | Grep |
| C8 | `inverse=` = **0** ใน custom | Grep |

---

## 9. แผน STEP 7 (Document Flow)

STEP 5-6 ยืนยัน *โครงสร้าง* (Model/Field) ครบแล้ว — STEP 7 จะยืนยัน *การไหลของเอกสาร* (document flow) โดย:
1. เลือก business process จาก STEP 3 (ที่มีข้อมูลจริง) เช่น Quote→Order→Delivery→Invoice→Payment (O2C), PR→PO→Receipt→Bill→Payment (P2P)
2. Trace ด้วย field ที่ยืนยันแล้วใน STEP 5-6 (เช่น `sale.order` → `stock.picking` → `account.move` → `account.payment` ด้วย field relation จริง)
3. ยืนยันจุดที่ custom module "แทรก" เข้า flow (เช่น `od19.billing.request`, `od19.bring.forward`, `od19.sales.retention`)
4. ระบุ Accounting Impact ของแต่ละจุด (Deferred → STEP 8)
5. เก็บเป็น Document Flow Matrix (Markdown + diagram)
