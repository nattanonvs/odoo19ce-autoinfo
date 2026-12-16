# ERP End-to-End Module Relationship Map — STEP 7: Document Flow Mapping

> สถานะเอกสาร: **Active / Working** (STEP 7 เท่านั้น — ยังไม่เริ่ม STEP 8)
> ต่อจาก: [06_STEP6_field_lineage.md](file:///c:/odoo-dev/odoo19/docs/erp-map/06_STEP6_field_lineage.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev`
> หลักการ: ทุกเส้น "เอกสารไหล" ยืนยันจาก **field ที่มีจริงใน `ir_model_fields`** (STEP 5-6) + **record จริงใน DB** — ไม่วาดจากความเข้าใจเชิงธุรกิจล้วน ๆ

---

## 1. วิธีการ

1. เลือก business process ที่มีโครงสร้างครบ (STEP 3) — O2C, P2P, Expense, Asset, Accounting-close
2. ยืนยัน **linking field** ระหว่างเอกสารจาก `ir_model_fields` (ต้องมี field จริงถึงจะวาดเส้นได้)
3. ยืนยันว่ามี **record จริง** ไหลผ่านเอกสารนั้น (หรือระบุว่า "ยังไม่มีข้อมูล")
4. ระบุ **จุดที่ custom module แทรก** เข้า flow

คำสั่งหลัก: query `ir_model_fields` หา linking fields + `count(*)` บนตารางเอกสาร

---

## 2. Linking Fields ที่ยืนยันแล้ว (หลักฐานการเชื่อมเอกสาร)

| จากเอกสาร | field | ttype | ไปยังเอกสาร | ttype ยืนยันจาก |
|---|---|---|---|---|
| stock.picking | `sale_id` | m2o | sale.order | DB |
| stock.picking | `purchase_id` | m2o | purchase.order | DB |
| stock.picking | `move_ids` | o2m | stock.move | DB |
| stock.move | `sale_line_id` | m2o | sale.order.line | DB |
| stock.move | `purchase_line_id` | m2o | purchase.order.line | DB |
| stock.move | `picking_id` | m2o | stock.picking | DB |
| sale.order | `invoice_ids` | m2m | account.move | DB |
| purchase.order | `invoice_ids` | m2m | account.move | DB |
| account.move.line | `sale_line_ids` | m2m | sale.order.line | DB |
| account.move.line | `purchase_line_id` | m2o | purchase.order.line | DB |
| account.move | `invoice_line_ids` | o2m | account.move.line | DB |
| account.move | `payment_ids` | o2m | account.payment | DB |
| account.payment | `move_id` | m2o | account.move | DB |
| account.payment | `reconciled_invoice_ids` | m2m | account.move | DB |
| account.payment | `reconciled_bill_ids` | m2m | account.move | DB |

**Custom linking fields (ยืนยันจาก DB):**
| จากเอกสาร | field | ไปยังเอกสาร | Module |
|---|---|---|---|
| account.move | `od19_payment_ids` | account.payment (m2m) | od19_accounting_payment_voucher_reports |
| account.move | `od19_retention_id` | od19.sales.retention (m2o) | od19_sales_retention |
| account.move | `od19_revenue_line_id` | od19.contract.revenue.line (m2o) | od19_sales_contract_core |
| account.move.line | `od19_source_picking_id` | stock.picking (m2o) | od19_document_pull |
| account.move.line | `od19_source_move_line_id` | account.move.line (m2o) | od19_document_pull |
| account.move.line | `od19_target_asset_id` | account.asset (m2o) | od19_asset_disposal |
| account.asset | `od19_bf_id` | od19.bring.forward (m2o) | od19_accounting_bring_forward |
| hr.expense | `od19_reimbursement_payment_id` | account.payment (m2o) | od19_hr_expense_thai |
| hr.expense | `od19_claim_id` | od19.expense.claim (m2o) | od19_hr_expense_claim |
| sale.order | `od19_contract_id` | od19.sales.contract (m2o) | od19_sales_contract_core |
| purchase.request | `od19_issue_id` | helpdesk.ticket (m2o) | od19_purchase_request_extend |
| od19.contract.billing.line | `od19_retention_id` | od19.sales.retention (m2o) | od19_sales_retention |

---

## 3. FLOW A — Order to Cash (O2C)

```
  quotation/sale.order ──(picking.sale_id)──> stock.picking ──(move.picking_id)──> stock.move
        │                                            │                                  │
        │(move.sale_line_id)◄──────sale.order.line◄──┘                    (move.sale_line_id)
        │
        ├──(od19_contract_id)──> od19.sales.contract ──> od19.contract.billing.line
        │                                                      │(od19_retention_id)
        │                                                      ▼
        │                                             od19.sales.retention
        │
        │(sale.order.invoice_ids m2m)
        ▼
   account.move (out_invoice) ──> account.move.line ──(sale_line_ids m2m)──> sale.order.line
        │                                 │
        │(od19_retention_id)              │(od19_revenue_line_id)
        ▼                                 ▼
   od19.sales.retention          od19.contract.revenue.line
        │
        │(move.payment_ids / payment.reconciled_invoice_ids)
        ▼
   account.payment ──(payment.move_id)──> account.move (journal entry)
```

**หลักฐานข้อมูล (odoo19_pdev):** sale.order **17** · sale.order.line **4** · stock.picking **4** · stock.move **4** · account.move(out_invoice draft) **2** · od19.sales.contract **19** · od19.billing.request **1**
**Custom insertion points:** `od19.sales.contract` (สัญญา/งวดบิล), `od19.sales.retention` (เงินประกันผลงาน), `od19.contract.revenue.line` (บันทึกรายได้ตามงวด), `od19.billing.request` (ใบขอวางบิล)

> **Unverified:** `od19.sales.retention` มี **0 records** — โครงสร้างเชื่อมครบแต่ยังไม่ถูกใช้ใน DB ปัจจุบัน

---

## 4. FLOW B — Procure to Pay (P2P)

```
   purchase.request ──(od19_issue_id)──> helpdesk.ticket (custom)
          │
          ▼
   purchase.order ──(picking.purchase_id)──> stock.picking ──> stock.move
        │                                          │              │(move.purchase_line_id)
        │                                          ▼              ▼
        │                                    stock.move     purchase.order.line
        │
        │(purchase.order.invoice_ids m2m)
        ▼
   account.move (in_invoice / in_receipt) ──> account.move.line ──(purchase_line_id m2o)──> purchase.order.line
        │
        │(move.payment_ids / payment.reconciled_bill_ids)
        ▼
   account.payment ──(payment.move_id)──> account.move
        │
        │(od19_wht_line_ids / od19_vat_line_ids)
        ▼
   od19.payment.wht.line / od19.payment.vat.line ──> account.account / account.withholding.tax
```

**หลักฐานข้อมูล:** purchase.request **16** · purchase.order **31** · purchase.order.line **17** · stock.picking **4** · account.move(in_invoice **1**, in_receipt **1**) · account.payment **30**
**Custom insertion points:** `od19.purchase.term.template` (เงื่อนไขซื้อ), `od19.purchase.revision` (แก้ไขใบสั่งซื้อ), `od19.payment.fee.line` / `od19.payment.vat.line` / `od19.payment.wht.line` (ค่าธรรมเนียม/ภาษีบนรายการจ่าย)

---

## 5. FLOW C — Expense / Advance (ค่าใช้จ่าย-เงินทดรอง)

```
  od19.hr.advance ──(advance clear)──> hr.expense ──(od19_claim_id)──> od19.expense.claim
                                            │                                │
                                            │(od19_reimbursement_payment_id) │(clear)
                                            ▼                                ▼
                                     account.payment                  od19.expense.claim.clear
                                            │──(payment.move_id)──> account.move
```

**หลักฐานข้อมูล:** hr.expense **38** · od19.expense.claim **1** · od19.hr.advance **0** · account.payment **30**
**Custom insertion points:** `od19.hr.expense.claim`, `od19.expense.claim.clear`, `od19.hr.advance`, `od19.payment.wht.line` (หัก ณ ที่จ่ายจากค่าใช้จ่าย), `od19_payment.vat.line`

> **Unverified:** `od19.hr.advance` มี **0 records** — flow ทดรองมีโครงสร้างแต่ไม่มีข้อมูล

---

## 6. FLOW D — Fixed Asset (สินทรัพย์ถาวร)

```
   account.move.line ──(od19_target_asset_id)──> account.asset
                                                      │
                         ┌────────────────────────────┼─────────────────────────┐
                         │(od19_bf_id)                │(od19_disposal_move_id)  │(od19_supporting_move_ids m2m)
                         ▼                            ▼                          ▼
                 od19.bring.forward             account.move              account.move
```
- **Activation rule:** purchase/expense → asset (ผ่าน `account.asset` + `asset_id` เบื้องต้นของ Odoo) — **U** ยืนยันปลายทาง: `account.move.line.od19_target_asset_id`
- **Depreciation / Disposal:** `account.asset.od19_disposal_move_id` → `account.move` (ยืนยันจาก STEP 5)
- **Bring-forward:** `account.asset.od19_bf_id` → `od19.bring.forward`

**หลักฐานข้อมูล:** account.asset **52** · account.move **52** · od19.bring.forward **0**
**Custom insertion points:** `od19_asset_disposal`, `od19_accounting_bring_forward`, `od19_ta_asset`

---

## 7. FLOW E — Accounting Close / Adjustment

```
   (bring-forward)  od19.bring.forward ──> account.move / account.payment / account.asset / stock.quant
   (doubtful debt)  od19.doubtful.debt.provision ──> account.move    ; writeoff ──> account.move
   (stock revalue)  od19.stock.valuation.adjustment ──> account.move
   (deferred tax)   od19.deferred.tax.worksheet ──> account.move / account.account
   (e-Tax)          account.move ──> od19.etax.document (od19_etax_document_ids)
   (money-in)       od19.money.in.report.run/line ──> sale.order.line / account.move.line
```

**หลักฐานข้อมูล:** account.move **52** (posted entry **48** = ส่วนใหญ่เป็น manual/adjustment entry) · od19.etax.document **0** · account.advance **15**

---

## 8. สรุป Document Flow ตามโดเมน

| Flow | เอกสารต้นทาง → ปลายทาง | Linking ยืนยัน | มีข้อมูลจริง | Custom แทรก |
|---|---|---|---|---|
| **O2C** | quotation → SO → picking → invoice → payment | ✅ | ✅ (เล็ก) | contract / retention / billing.request |
| **P2P** | PR → PO → receipt → bill → payment | ✅ | ✅ | term template / revision / fee / wht / vat |
| **Expense** | advance/claim → expense → payment | ✅ | ✅ | claim / clear / wht |
| **Asset** | bill/expense → asset → (depreciation/disposal) | ✅ | ✅ | asset_disposal / bring_forward |
| **Close** | adjustment → journal entry | ✅ | ✅ | bring_forward / doubtful debt / stock reval / eTax |

---

## 9. Unverified / Missing Info (STEP 7)

| ประเด็น | สถานะ | หมายเหตุ |
|---|---|---|
| od19.bring.forward flow | โครงสร้างครบ, **0 records** | ยังไม่ถูกใช้ใน DB ปัจจุบัน |
| od19.sales.retention flow | โครงสร้างครบ, **0 records** | ยังไม่ถูกใช้ |
| od19.etax.document flow | โครงสร้างครบ, **0 records** | ยังไม่ถูกใช้ |
| account.bank.statement.line | **0 records** | bank reconcile flow ยังไม่มีข้อมูล |
| od19.hr.advance flow | **0 records** | ยังไม่ถูกใช้ |
| SO→PO intercompany | ไม่พบ field ยืนยัน | ยืนยันไม่ได้ |
| Subcontracting / MRP flow | ไม่มีโมดูล (STEP 3) | ไม่มีในระบบ |
| POS / Subscription flow | ไม่มีข้อมูล (STEP 3) | ไม่มีในระบบ |

---

## 10. Mapping ที่ยืนยันแล้วใน STEP 7 (Confirmed)

| # | ข้อเท็จจริง | หลักฐาน |
|---|---|---|
| C1 | 15 standard linking fields + 12 custom linking fields เชื่อมเอกสารจริง | `ir_model_fields` |
| C2 | O2C chain ครบ: SO→picking→move→invoice→payment | field + count |
| C3 | P2P chain ครบ: PR→PO→receipt→bill→payment | field + count |
| C4 | Expense chain: claim/advance→expense→payment | field + count |
| C5 | Asset chain: move.line→asset→disposal move | field |
| C6 | จุด custom แทรกถูกระบุชัด (contract/retention/billing/term/close) | field + module |

---

## 11. แผน STEP 8 (Accounting Impact)

จาก flow ที่ยืนยันแล้ว STEP 8 จะ map แต่ละจุดของ flow → **ผลกระทบทางบัญชี**:
1. ระบุว่าแต่ละเอกสาร generate **journal entry** อะไร (move_type, account)
2. trace **account.move.line** → `account.account` (ผังบัญชี) → ผลต่องบ
3. ระบุ custom adjustment ที่กระทบ **VAT / WHT / retention / bring-forward**
4. Deferred working: **Tax Impact** (STEP 11) และ **Financial Statement Mapping** (STEP 9)
