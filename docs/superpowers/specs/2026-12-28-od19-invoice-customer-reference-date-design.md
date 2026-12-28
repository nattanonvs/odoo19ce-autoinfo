# OD19 Invoice — Customer Reference Date (Design / Spec)

- **Date**: 2026-12-28
- **Module**: `od19_sale_customer_ref` (ขยายให้ครอบคลุม `account.move`)
- **Status**: Approved by user (2026-12-28)
- **Related constraint**: `project_memory` — บังคับใช้ `od19_client_order_ref_date` ใน `sale.order` **และ `account.move`** เมื่อมีการระบุ Customer Reference · ห้ามพิมพ์รหัสลูกค้า (`partner.ref`) ในรายงานฉบับพิมพ์

## 1. เป้าหมาย

1. ใบแจ้งหนี้ (`account.move` ประเภท `out_invoice` / `out_refund`) ต้องมีฟิลด์ **Customer Reference Date** จับคู่กับ **Customer Reference** (`ref`) เหมือนฝั่ง Sale Order
2. เอกสารที่พิมพ์ออกมาต้องแสดง **Customer Reference** และ **Customer Reference Date** ให้ครบทุกช่อง
3. ไม่แสดงรหัสลูกค้า (`partner.ref`) ในเอกสารพิมพ์ (ตาม constraint เดิม) — คงไว้เฉพาะ UI

## 2. ขอบเขต (Scope)

| งาน | รายละเอียด |
|---|---|
| ฟิลด์ | `account.move.od19_customer_ref_date` (Date, tracking) |
| Constraint | ตอน **post** ใบแจ้งหนี้ (`out_invoice`/`out_refund`) ถ้ามี Customer Reference แต่ไม่มีวันที่ → raise `UserError` |
| Auto-copy | สร้างใบแจ้งหนี้จาก Sale Order → copy `od19_client_order_ref_date` มาเป็น `od19_customer_ref_date` |
| UI | `account.view_move_form` → เพิ่มฟิลด์ต่อจาก `ref` ในกลุ่ม "Invoice" ของแท็บ Other Info |
| รายงาน QWeb | `account.report_invoice_document` → เพิ่มคอลัมน์ Customer Reference Date |
| รายงาน Jasper | `invoice_form.jrxml`, `credit_note_form.jrxml`, `debit_note_form.jrxml`, `tax_invoice_report.jrxml` → แสดง Customer Reference + Date, ตัด `partner.ref` (customer_code) |

## 3. รายละเอียดการออกแบบ

### 3.1 ฟิลด์ (`models/account_move.py`)

```python
od19_customer_ref_date = fields.Date(
    string="Customer Reference Date",
    tracking=True,
    help="Date on which the customer's reference / purchase order confirmation "
         "number (recorded in the 'Customer Reference' field) was received.",
)
```

### 3.2 Constraint ตอน post

- Override `AccountMove._post(self, soft=True)` → เรียก `_od19_check_customer_ref_date()` ก่อน `super()`
- เงื่อนไขบังคับ (helper `_od19_requires_customer_ref_date()`):
  - `move_type in ('out_invoice', 'out_refund')`
  - `ref` มีค่า
  - และ `ref` **ไม่ใช่ชื่อ Sale Order ต้นทาง** — เพราะ core `sale._prepare_invoice` ตั้ง `ref = client_order_ref or order.name` ทำให้ใบแจ้งหนี้ที่ไม่มี customer reference จริงจะได้ `ref` = เลข SO (False positive จึงต้องกันไว้)
- ถ้าตรงเงื่อนไขแต่ `od19_customer_ref_date` ว่าง → `UserError`

### 3.3 Auto-copy จาก Sale Order (`models/sale_order.py`)

- Override `SaleOrder._prepare_invoice()` → ถ้า `od19_client_order_ref_date` มีค่า ให้ใส่ `od19_customer_ref_date` ใน vals
- จำเป็นเพื่อให้ใบแจ้งหนี้ที่สร้างจาก SO (ซึ่ง core copy `ref` มาแล้ว) ผ่าน constraint ตอน post โดยไม่ต้องกรอกมือ

### 3.4 UI (`views/account_move_views.xml`)

- inherit `account.view_move_form`
- xpath: `//page[@id='other_tab']//group[@name='sale_info_group']/field[@name='ref']` position=`after` → เพิ่ม `<field name="od19_customer_ref_date"/>`

### 3.5 รายงาน QWeb (`report/account_invoice_report_inherit.xml`)

- inherit `account.report_invoice_document`
- เพิ่ม div คอลัมน์ `Customer Reference Date` ต่อจาก `div[@name='reference']`
- ปรับ `t-if` ของ `div[@id='informations']` ให้รวมเงื่อนไข `o.od19_customer_ref_date`

### 3.6 รายงาน Jasper

ต่อจากนี้ ทุกไฟล์:
- เพิ่มคอลัมน์ SQL: `invoice.ref` (customer reference) และ `invoice.od19_customer_ref_date`
- ประกาศ `<field>` ใน `<field name="...">`
- เพิ่ม text field แสดง "เลขที่อ้างอิงลูกค้า" + "วันที่อ้างอิงลูกค้า" (รูปแบบ `DD/MM/YYYY`)
- เอา display ของ `customer_code` (`partner.ref`) ออก
- คอมไพล์ `.jrxml` → `.jasper` ใหม่

### 3.7 i18n

- เพิ่ม msgid ภาษาอังกฤษใน `i18n/th.po` + คำแปลไทย

## 4. Acceptance Criteria

- [ ] `account.move` มีฟิลด์ `od19_customer_ref_date`
- [ ] post `out_invoice` ที่มี `ref` (ไม่ใช่เลข SO) แต่ไม่มีวันที่ → error
- [ ] post `out_invoice` ที่มี `ref` + วันที่ → ผ่าน
- [ ] ใบแจ้งหนี้จาก SO copy วันที่มา
- [ ] ฟอร์ม Invoice แสดงฟิลด์ข้าง Customer Reference
- [ ] รายงาน QWeb invoice แสดง Customer Reference Date
- [ ] Jasper invoice/CN/DN/tax invoice แสดง Customer Reference + Date และไม่แสดง `partner.ref`
- [ ] unit test ผ่านบน `odoo19_pdev` + `odoo19_hist`

## 5. บันทึกความเสี่ยง

- `ref` = เลข SO (False positive) → แก้ด้วย helper เทียบชื่อ SO
- Jasper layout มีการจัดวางแบบ absolute → เพิ่ม text field ต้องระวัง overlap
- ต้อง recompile `.jrxml` → `.jasper` (มี auto-compile ใน `od19.jasper.report` อยู่แล้ว)
