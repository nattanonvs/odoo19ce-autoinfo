# ERP End-to-End Module Relationship Map — STEP 5: Model / Field Relationship Mapping

> สถานะเอกสาร: **Active / Working** (STEP 5 เท่านั้น — ยังไม่เริ่ม STEP 6)
> ต่อจาก: [04_STEP4_menu_mapping.md](file:///c:/odoo-dev/odoo19/docs/erp-map/04_STEP4_menu_mapping.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Source of truth: `C:\odoo-dev\od19_release\custom_addons` (release path)
> หลักการ: relationship ทุกเส้นมาจาก **`ir_model_fields` (DB structure จริง)** เท่านั้น — ไม่เดาจากชื่อโมดูล/ชื่อ field

---

## 1. ขอบเขตและวิธีการ (Method & Evidence)

STEP นี้ตอบคำถาม: **"โมเดลหนึ่งเชื่อมกับโมเดลใด ด้วย field ใด และเป็นความสัมพันธ์ชนิดใด"** โดยดึง *relational fields* จริงจาก schema

| มิติ | แหล่งหลักฐาน | วิธี |
|---|---|---|
| Relational fields ทั้งหมด | `ir_model_fields` (`ttype in m2o/o2m/m2m`) | join `ir_model_data` เพื่อรู้โมดูลเจ้าของ field |
| เฉพาะ custom | `ir_model_data.module like 'od19\_%'` | XMLID ระบุว่า field ถูกสร้างโดยโมดูล custom |
| Target model | `ir_model_fields.relation` | คอลัมน์ `relation` ของแต่ละ field |
| Related (non-stored) | `ir_model_fields.related` | ระบุว่าเป็น related field (synthetic) |
| Computed | `ir_model_fields.compute is not null` | ระบุว่า value มาจาก compute |
| Scope โมเดล | `step2_custom_owned_models.csv` (421 distinct models ที่ custom define/extend) | จาก STEP 2 |

คำสั่งหลัก (อ่านอย่างเดียว):
```
psql -U odoo -h localhost -d odoo19_pdev -w --csv -c "<query>" -o "<file>"
```

> **หมายเหตุ Odoo 19:** ตาราง `ir_model_fields` **ไม่มีคอลัมน์ `inverse`** (ต่างจากเวอร์ชันเก่า) — จึงไม่สามารถยืนยัน inverse relationship จาก DB ตรง ๆ ได้ (ดูข้อ 9)

### ไฟล์ผลลัพธ์
| ไฟล์ | เนื้อหา | จำนวน |
|---|---|---|
| [step5_field_relations.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step5_field_relations.csv) | relational fields ทั้งหมดของโมเดลที่ custom define/extend | **4,087** |
| [step5_custom_field_relations.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step5_custom_field_relations.csv) | relational fields ที่มี XMLID ใน `od19_*` | **2,508** |

---

## 2. สรุปภาพรวม (Summary)

| ตัวชี้วัด | ค่า | ที่มา |
|---|---|---|
| Relational fields (scope = โมเดล custom define/extend) | **4,087** | `step5_field_relations.csv` |
| โมเดลต้นทาง (source) ที่มี relation | **383** | distinct model |
| โมเดลปลายทาง (target) ทั้งหมด | **416** | distinct relation |
| Relational fields ที่สร้างโดยโมดูล custom | **2,508** | XMLID `od19_*` |
| โมเดล scope (custom define/extend) | **421** | STEP 2 |

### ชนิดความสัมพันธ์ (ttype) — เฉพาะ custom relations

| ttype | จำนวน | ความหมาย |
|---|---|---|
| `many2one` (m2o) | **1,813** | ชี้ไป 1 record ปลายทาง (FK) — ทิศทางหลัก |
| `one2many` (o2m) | **411** | virtual reverse ของ m2o ปลายทาง |
| `many2many` (m2m) | **284** | ตารางเชื่อมกลาง |
| **รวม** | **2,508** | |

### ปลายทางของ custom relations (จำแนกชนิด target)

| ชนิด target | จำนวน | ตัวอย่าง |
|---|---|---|
| **Framework target** (res.*, mail.*, ir.*) | **1,547** | res.users, res.partner, mail.message, res.company |
| **Standard business target** (account.*, sale.*, stock.* …) | **572** | account.account, account.move, sale.order, stock.picking |
| **Custom target** (`od19.*`) | **389** | od19.bring.forward, od19.sales.contract, od19.iso.document |

> **ข้อสังเกตสำคัญ:** custom relations ~62% ชี้ไปโมเดล framework (res.users/mail.*/res.company) ซึ่งสะท้อนว่าระบบ custom ต่อยอด *audit trail + approval + multi-company* อย่างหนัก ไม่ใช่การสร้างโครงสร้างข้อมูลใหม่ทั้งหมด

---

## 3. Target Model "Fan-in" (ปลายทางที่ถูกอ้างถึงมากสุด)

| Target model | จำนวน custom relations | กลุ่ม |
|---|---|---|
| `res.users` | 767 | Framework — ผู้ใช้/ผู้อนุมัติ/ผู้รับผิดชอบ |
| `res.partner` | 236 | Framework — คู่ค้า/ผู้ขาย/ลูกค้า/พนักงาน |
| `mail.message` | 114 | Framework — ประวัติข้อความ |
| `res.company` | 112 | Framework — multi-company |
| `od19.iso.document` | 97 | **Custom** — เอกสาร ISO |
| `mail.template` | 90 | Framework — เทมเพลตอีเมล |
| `account.account` | 79 | **Accounting** — ผังบัญชี |
| `rating.rating` | 58 | Framework — แบบประเมิน |
| `mail.followers` | 58 | Framework — ผู้ติดตาม |
| `res.currency` | 57 | Framework — สกุลเงิน |
| `mail.activity` | 49 | Framework — กิจกรรมที่ต้องทำ |
| `calendar.event` | 49 | Framework — นัดหมาย |
| `account.move` | 42 | **Accounting** — เอกสารบัญชี |
| `hr.department` | 38 | HR — แผนก |
| `account.journal` | 37 | **Accounting** —สมุดรายวัน |
| `od19.bring.forward` | 16 | **Custom** — ยอดยกมา |
| `sale.order` | 13 | Sales |
| `account.payment` | 12 | **Accounting** — การจ่ายเงิน |
| `hr.expense` | 10 | HR — ค่าใช้จ่าย |

> `od19.iso.document` เป็น custom model ที่ถูกอ้างถึงมากสุด (97) — เป็น "hub" ของระบบ ISO ทั้งหมด

---

## 4. Source Model ที่เพิ่มความสัมพันธ์มากสุด (custom field `od19_*`)

| Source model | custom relational fields | หมายเหตุ |
|---|---|---|
| `res.company` | 21 | ตั้งค่า/ค่าเริ่มต้นบริษัท |
| `account.payment` | 18 | ส่วนขยายการจ่ายเงิน (WHT/VAT/ผู้จัดทำ-อนุมัติ) |
| `res.config.settings` | 15 | settings |
| `sale.order` | 11 | เงื่อนไขการขาย/โครงการ |
| `account.move` | 11 | ยกมา/etax/retention/payee |
| `account.bank.statement.line` | 11 | กระทบยอดรายการเดินบัญชี |
| `res.users` | 8 | |
| `res.partner` | 7 | risk gate / ISO supplier / TA |
| `purchase.order` | 7 | term template / revision |
| `hr.expense` | 6 | expense claim / advance |
| `project.project` | 6 | |
| `stock.picking` | 4 | additional line / goods issue |
| `account.asset` | 4 | bring-forward / disposal |

---

## 5. Model Map Matrix — Key Business Objects

ตารางนี้แสดง **เฉพาะ custom fields (`od19_*`)** บนโมเดลธุรกิจหลัก — mapping แบบ Source Model → Field → ttype → Target Model → Module → ระดับบัญชี

### 5.1 สินทรัพย์ถาวร (Fixed Asset)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| account.asset | od19_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.asset | od19_disposal_move_id | m2o | account.move | od19_asset_disposal | Direct |
| account.asset | od19_supporting_move_ids | m2m | account.move | od19_asset_disposal | Direct |
| account.asset | od19_additional_bill_ids | m2m | account.move | od19_asset_disposal | Direct |
| account.move.line | od19_target_asset_id | m2o | account.asset | od19_asset_disposal | Direct |
| res.partner | od19_ta_merged_into_id | m2o | res.partner | od19_ta_asset | Indirect |
| res.partner | od19_ta_contact_plant_id | m2o | od19.ta.plant | od19_ta_asset | Indirect |
| res.partner | od19_ta_plant_ids | o2m | od19.ta.plant | od19_ta_asset | Indirect |

### 5.2 เอกสารบัญชี (account.move)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| account.move | od19_customer_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move | od19_customer_cn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move | od19_customer_dn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move | od19_vendor_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move | od19_vendor_cn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move | od19_etax_document_ids | o2m | od19.etax.document | od19_etax_invoice | Direct |
| account.move | od19_payee_id | m2o | res.partner | od19_accounting_features | Direct |
| account.move | od19_payer_id | m2o | res.partner | od19_accounting_features | Direct |
| account.move | od19_payment_ids | m2m | account.payment | od19_accounting_payment_voucher_reports | Direct |
| account.move | od19_retention_id | m2o | od19.sales.retention | od19_sales_retention | Direct |
| account.move | od19_revenue_line_id | m2o | od19.contract.revenue.line | od19_sales_contract_core | Direct |

### 5.3 รายการเดินบัญชี (account.bank.statement.line)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| account.bank.statement.line | od19_customer_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.bank.statement.line | od19_customer_cn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.bank.statement.line | od19_customer_dn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.bank.statement.line | od19_vendor_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.bank.statement.line | od19_vendor_cn_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.bank.statement.line | od19_etax_document_ids | o2m | od19.etax.document | od19_etax_invoice | Direct |
| account.bank.statement.line | od19_payee_id | m2o | res.partner | od19_accounting_features | Direct |
| account.bank.statement.line | od19_payer_id | m2o | res.partner | od19_accounting_features | Direct |
| account.bank.statement.line | od19_payment_ids | m2m | account.payment | od19_accounting_payment_voucher_reports | Direct |
| account.bank.statement.line | od19_retention_id | m2o | od19.sales.retention | od19_sales_retention | Direct |
| account.bank.statement.line | od19_revenue_line_id | m2o | od19.contract.revenue.line | od19_sales_contract_core | Direct |

### 5.4 การจ่ายเงิน (account.payment)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| account.payment | od19_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.payment | od19_receipt_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.payment | od19_prepayment_id | m2o | account.billing | od19_accounting_prepayment | Direct |
| account.payment | od19_fee_ids | o2m | od19.payment.fee.line | od19_accounting_payment_fee | Direct |
| account.payment | od19_vat_line_ids | o2m | od19.payment.vat.line | od19_accounting_features | Direct |
| account.payment | od19_wht_line_ids | o2m | od19.payment.wht.line | od19_accounting_features | Direct |
| account.payment | od19_wht_type_id | m2o | account.withholding.tax | od19_accounting_features | Direct |
| account.payment | od19_wht_move_id | m2o | account.move | od19_hr_expense_enhanced | Direct |
| account.payment | od19_wht_expense_account_id | m2o | account.account | od19_hr_expense_enhanced | Direct |
| account.payment | od19_wht_payable_account_id | m2o | account.account | od19_hr_expense_enhanced | Direct |
| account.payment | od19_source_move_ids | m2m | account.move | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_pending_reconcile_line_ids | m2m | account.move.line | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_approved_by | m2o | res.users | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_prepared_by | m2o | res.users | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_override_by | m2o | res.users | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_salesperson_id | m2o | res.users | od19_accounting_payment_voucher_reports | Direct |
| account.payment | od19_payee_id | m2o | res.partner | od19_accounting_features | Direct |
| account.payment | od19_payer_id | m2o | res.partner | od19_accounting_features | Direct |

### 5.5 ขาย (sale.order / sale.order.line)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| sale.order | od19_contract_id | m2o | od19.sales.contract | od19_sales_contract_core | Direct |
| sale.order | od19_evidence_ids | o2m | od19.billing.evidence | od19_sales_billing_evidence | Indirect |
| sale.order | od19_project_id | m2o | project.project | od19_sales_project_context | Indirect |
| sale.order | od19_project_owner_id | m2o | res.partner | od19_sales_project_context | Indirect |
| sale.order | od19_credit_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_delivery_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_validity_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_price_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_warranty_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_payment_product_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order | od19_payment_engineering_term_id | m2o | od19.sale.term.template | od19_sale_terms | Indirect |
| sale.order.line | od19_contract_activity_id | m2o | od19.sales.contract.activity | od19_sales_contract_core | Direct |

### 5.6 จัดซื้อ (purchase.order / purchase.order.line / purchase.request)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| purchase.order | od19_payment_term_id | m2o | od19.purchase.term.template | od19_purchase_terms | Indirect |
| purchase.order | od19_delivery_to_term_id | m2o | od19.purchase.term.template | od19_purchase_terms | Indirect |
| purchase.order | od19_shipment_term_id | m2o | od19.purchase.term.template | od19_purchase_terms | Indirect |
| purchase.order | od19_warranty_term_id | m2o | od19.purchase.term.template | od19_purchase_terms | Indirect |
| purchase.order | od19_weight_term_id | m2o | od19.purchase.term.template | od19_purchase_terms | Indirect |
| purchase.order | od19_revision_of_id | m2o | purchase.order | od19_purchase_revision | Indirect |
| purchase.order | od19_revision_ids | o2m | purchase.order | od19_purchase_revision | Indirect |
| purchase.order.line | od19_project_id | m2o | project.project | od19_purchase_procurement_core | Indirect |
| purchase.request | od19_issue_id | m2o | helpdesk.ticket | od19_purchase_request_extend | None |

### 5.7 ค่าใช้จ่าย / เบิกจ่าย (hr.expense)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| hr.expense | od19_claim_id | m2o | od19.expense.claim | od19_hr_expense_claim | Indirect |
| hr.expense | od19_hr_advance_id | m2o | od19.expense.claim | od19_hr_expense_claim | Indirect |
| hr.expense | od19_reimbursement_payment_id | m2o | account.payment | od19_hr_expense_thai | Direct |
| hr.expense | od19_mileage_vehicle_id | m2o | od19.employee.vehicle | od19_hr_expense_enhanced | Indirect |
| hr.expense | od19_delegate_approver_id | m2o | res.users | od19_hr_expense_enhanced | Indirect |
| hr.expense | od19_delegated_by_id | m2o | res.users | od19_hr_expense_enhanced | Indirect |

### 5.8 คลังสินค้า (stock.picking / stock.move)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| stock.picking | od19_additional_line_ids | o2m | od19.stock.picking.additional.line | od19_stock_picking_features | Indirect |
| stock.picking | od19_dept_manager_id | m2o | res.users | od19_stock_picking_features | Indirect |
| stock.picking | od19_sale_user_id | m2o | res.users | od19_stock_picking_features | Indirect |
| stock.picking | od19_goods_issue_department_id | m2o | hr.department | od19_goods_issue | Indirect |
| stock.move | od19_bf_id | m2o | od19.bring.forward | od19_accounting_bring_forward | Direct |
| account.move.line | od19_source_picking_id | m2o | stock.picking | od19_document_pull | Direct |
| account.move.line | od19_source_move_line_id | m2o | account.move.line | od19_document_pull | Direct |

### 5.9 คู่ค้า / บุคคล (res.partner / res.users)
| Source Model | Field | ttype | Target Model | Module | Acct |
|---|---|---|---|---|---|
| res.partner | od19_credit_currency_id | m2o | res.currency | od19_sales_customer_risk_gate | Indirect |
| res.partner | od19_credit_requested_by | m2o | res.users | od19_sales_customer_risk_gate | Indirect |
| res.partner | od19_credit_review_owner_id | m2o | res.users | od19_sales_customer_risk_gate | Indirect |
| res.partner | od19_iso_evaluation_ids | o2m | od19.iso.supplier.evaluation | od19_iso_supplier_quality | None |
| res.partner | od19_ta_merged_into_id | m2o | res.partner | od19_ta_asset | Indirect |

---

## 6. Custom Business Object Graph (`od19.*` ต้นทาง)

โมเดล custom ที่ define เอง (`_name` = `od19.*`) พร้อม target หลัก (ตัด target framework ออกเพื่อให้เห็นแกนธุรกิจ)

| Custom Model | #rels | Targets (ธุรกิจ) | โดเมน |
|---|---|---|---|
| `od19.expense.claim` | 17 | account.account, account.journal, account.move, account.payment, hr.employee, hr.expense, tier.review | HR/Accounting |
| `od19.sales.contract` | 13 | account.account, account.journal, project.project, sale.order, od19.contract.billing.line, od19.sales.retention | Sales |
| `od19.bring.forward` | 12 | account.asset, account.journal, account.move, account.payment, stock.quant | Accounting |
| `od19.iso.document` | 9 | od19.iso.dar, od19.iso.distribution.list, od19.iso.standard | ISO |
| `od19.iso.dar` | 9 | od19.iso.document, od19.iso.print.request, od19.iso.standard | ISO |
| `od19.product.return` | 9 | account.move, od19.warranty.claim, product.product, sale.order, stock.lot, stock.picking | After-sales |
| `od19.billing.request.line` | 8 | account.move.line, account.tax, product.product, purchase.order.line, sale.order.line, stock.move | Billing |
| `od19.hr.advance` | 8 | account.account, account.journal, account.move, account.payment, hr.employee | HR/Accounting |
| `od19.money.in.report.line` | 8 | account.move, account.move.line, product.category, product.product, project.project, sale.order | Accounting |
| `od19.sales.retention` | 8 | account.account, account.journal, account.move, od19.sales.contract | Sales/Accounting |
| `od19.stock.valuation.adjustment` | 7 | account.account, account.journal, account.move, product.product | Inventory/Accounting |
| `od19.deferred.tax.worksheet` | 6 | account.account, account.move | Accounting/Tax |
| `od19.qc.inspection` | 6 | od19.iso.nonconformity, product.product, stock.lot, stock.picking | Quality |
| `od19.transport.order` | 6 | fleet.vehicle, hr.employee, stock.picking, tier.review | Logistics |
| `od19.service.card` | 6 | contract.contract, product.product, sale.order, stock.lot | After-sales |
| `od19.billing.request` | 6 | account.move, hr.employee, od19.billing.evidence, od19.billing.request.line | Billing |
| `od19.doubtful.debt.writeoff` | 5 | account.account, account.journal, account.move | Accounting |
| `od19.doubtful.debt.provision` | 5 | account.account, account.journal, account.move | Accounting |
| `od19.hr.advance.clear` | 5 | account.account, account.journal, hr.expense, od19.hr.advance | HR/Accounting |
| `od19.expense.claim.clear` | 5 | account.account, account.journal, hr.expense, od19.expense.claim | HR/Accounting |

> **จุดเชื่อมกับ Accounting:** โมเดล custom ระดับธุรกิจจำนวนมากมี m2o ไป `account.move` / `account.account` / `account.journal` โดยตรง → เป็นโมดูลที่ **สร้างเอกสารบัญชีเอง** ไม่ใช่แค่พึ่ง Odoo standard

---

## 7. สรุปชนิดความสัมพันธ์ตามโครงสร้าง (Relationship Type Coverage)

| ชนิด | ตรวจพบ | หลักฐาน | หมายเหตุ |
|---|---|---|---|
| **Many2one (FK)** | 1,813 custom | `ttype='many2one'`, `relation` | ทิศทางหลักของความสัมพันธ์ |
| **One2many (reverse)** | 411 custom | `ttype='one2many'` | virtual, คู่กับ m2o ปลายทาง |
| **Many2many** | 284 custom | `ttype='many2many'` | ตารางเชื่อมกลาง (auto หรือ manual) |
| **Related (non-stored)** | พบ | `related` ไม่ว่าง | ค่าคำนวณผ่าน path — ตรวจได้จาก CSV |
| **Computed / computed-stored** | พบ | `compute is not null` | มี logic ใน Python — ต้องอ่าน source |
| **Delegated (`_inherits`)** | ต้องสแกน source | ไม่มีคอลัมน์บอกใน DB | ดูข้อ 9 |
| **Inheritance (`_inherit`)** | 217 models extend | STEP 2 + DB | ดู `step2_custom_inherited_models.csv` |

> **Inverse relationship:** Odoo 19 ไม่เก็บคอลัมน์ `inverse` ใน `ir_model_fields` → **ยืนยัน inverse จาก DB ไม่ได้** ต้องอ่าน `models/*.py`. ทิศทาง o2m ถูกยืนยันผ่านคู่ m2o ของปลายทางแทน (reverse ได้จาก `relation`).

---

## 8. Accounting Object Relations (ยืนยันแล้ว — Direct Impact)

จุดที่ข้อมูล **กระทบบัญชีโดยตรง** (custom define/extend `account.*`):

```
od19.bring.forward ──(m2o)──> account.move        [customer/vendor/cn/dn bf]
                  └─(m2o)──> account.payment      [receipt_bf]
                  └─(m2o)──> account.asset
                  └─(m2o)──> stock.quant

od19.etax.document <──(o2m)── account.move / account.bank.statement.line

od19.sales.retention <──(m2o)── account.move
                     <──(m2o)── account.bank.statement.line

od19.contract.revenue.line <──(m2o)── account.move / account.bank.statement.line

od19.payment.fee.line  / od19.payment.vat.line / od19.payment.wht.line ──(o2m)── account.payment
                                                                    (m2o)──> account.account / account.withholding.tax / account.move

od19.target_asset_id (account.move.line) ──(m2o)──> account.asset
od19.disposal_move_id / od19_supporting_move_ids / od19_additional_bill_ids (account.asset) ──> account.move
```

**สรุป:** custom accounting layer ต่อยอดจาก Odoo standard accounting โดยเพิ่ม "ยอดยกมา (bring-forward)", "e-Tax", "เงินประกันผลงาน (retention)", "ค่าธรรมเนียม/ภาษีหัก ณ ที่จ่ายรายการจ่าย" และ "การจำหน่ายสินทรัพย์"

---

## 9. Unverified Relationships / Missing Info (ต้องตรวจเพิ่ม)

| ประเด็น | สถานะ | เหตุผล | ต้องทำ |
|---|---|---|---|
| **Inverse fields** | Unverified | Odoo 19 `ir_model_fields` ไม่มีคอลัมน์ `inverse` | อ่าน `models/*.py` grep `inverse=` |
| **Delegated inheritance (`_inherits`)** | Unverified | ไม่มีใน DB structure | grep `_inherits` ใน source |
| **Computed/computed-stored fields** | ระบุ presence ได้ | รู้ว่า `compute is not null` แต่ไม่รู้ logic | STEP 6 อ่าน `@api.depends` |
| **Manual m2m relation tables** | Unverified | DB รู้ `relation` แต่ไม่รู้ relation table | grep `Many2many(` signature |
| **`base_automation`** | ยืนยัน = 0 rows (ว่าง) | ระบบไม่ใช้ Odoo Automated Actions | — |
| **SQL views / non-model tables** | ยังไม่ตรวจ | scope STEP 5 = `ir_model_fields` | พิจารณาใน STEP ถัดไป |
| **Transient (`wizard`) relations** | รวมอยู่ใน 4,087 | special = TransientModel | แยกได้ถ้าต้องการ |

---

## 10. แผน STEP 6 (Field Relationship รายละเอียด)

1. **อ่าน Python source** เพื่อยืนยัน: `inverse=`, `_inherits`, `@api.depends`, `compute=`, `onchange`, `related=`
2. **Field-level lineage:** Source Field → Target Field (ไม่ใช่แค่ Target Model) — โดยเฉพาะ relation ที่มี `related` path
3. **Compute field mapping:** field ใดคำนวณจาก field ใด (trace dependency graph)
4. **Wizard/Transient:** แยกความสัมพันธ์ของ wizard ที่นำเข้าข้อมูล
5. **เก็บเป็น Field Lineage Matrix** (Markdown + CSV) ต่อจาก `step5_custom_field_relations.csv`

---

## 11. Mapping ที่ยืนยันแล้วใน STEP 5 (Confirmed)

| # | Relationship | หลักฐาน |
|---|---|---|
| C1 | 4,087 relational fields / 383 source models / 416 target models | `step5_field_relations.csv` |
| C2 | 2,508 custom relational fields (m2o 1,813 / o2m 411 / m2m 284) | DB query ยืนยัน |
| C3 | custom relations ชี้ target: framework 1,547 / standard 572 / custom 389 | DB query ยืนยัน |
| C4 | `res.users` เป็น target อันดับ 1 (767) | DB query ยืนยัน |
| C5 | `od19.iso.document` เป็น custom hub (97) | DB query ยืนยัน |
| C6 | `account.move` รับ custom relation 11 field, `account.payment` 18 field | DB query ยืนยัน |
| C7 | 20+ custom business objects สร้าง m2o ตรงไป `account.move`/`account.account` | ข้อ 6 |
| C8 | `base_automation` = 0 rows | DB query ยืนยัน |
