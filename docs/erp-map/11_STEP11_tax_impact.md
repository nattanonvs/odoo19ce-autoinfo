# ERP End-to-End Module Relationship Map — STEP 11: Tax Impact Mapping

> สถานะเอกสาร: **Active / Working** (STEP 11 เท่านั้น)
> ต่อจาก: [10_STEP10_security_internal_control.md](file:///c:/odoo-dev/odoo19/docs/erp-map/10_STEP10_security_internal_control.md)
> วันที่สำรวจ: 2026-12-08 · DB: `odoo19_pdev` · Odoo 19.0.1.3 CE
> หลักการ: ทุก mapping ดึงจาก DB จริง (`account_tax`, `account.tax.repartition.line`, `ir.act.report.xml`, custom tax models) — ไม่เดา

## 1. วิธีการ (Method)

STEP 11 ไล่สายภาษีไทยทั้งระบบ ตั้งแต่ transaction → account → report → แบบฟอร์มสรรพากร:

```
Transaction → account.tax → account.tax.repartition.line → account (VAT/WHT)
           → account.move.line_account_tax_rel → account.move.tax.invoice
           → report (ภ.พ.30/ภ.ง.ด.X/ภ.ธ.40) → แบบฟอร์มนำส่ง
Custom: od19.etax.* (e-Tax) · od19.account.{vat,wht}.clear.* (หักกลบ) · od19.deferred.tax.*
```

## 2. ภาพรวมภาษี — 6 ประเภทที่ระบบรองรับ (หลักฐานจาก DB)

| ประเภทภาษี | กลไก Odoo | บัญชีปลายทาง | แบบฟอร์ม | สถานะ |
|---|---|---|---|---|
| **VAT** (7%) | `account.tax` 2 ตัว (sale/purchase) | Output 213200 · Input 114200 | ภ.พ.30 | VERIFIED |
| **VAT Self-Assess** | `VAT 7% (Reverse Charge PP36)` | 213200 + 114200 | ภ.พ.36 | VERIFIED |
| **VAT Non-Deductible** | `VAT 7% (Non-Deductible)` | ลงเป็นต้นทุน (no tax acct) | ภ.พ.30 (ซื้อต้องห้าม) | VERIFIED |
| **WHT** (1/2/3/5%) | `account.tax` amount ติดลบ | 114300 / 213301 (PND3) / 213302 (PND53) | ภ.ง.ด.3/53 | VERIFIED |
| **SBT** (3% + Local 0.3%) | `account.tax` sale ×2 | ลงเป็นค่าใช้จ่ายภาษี | ภ.ธ.40 | VERIFIED |
| **อากรแสตมป์** | `od19.stamp.duty` + `od19.stamp.duty.rate` | custom | ทะเบียนอากรแสตมป์ | VERIFIED (model) |
| **PIT** (ภาษีบุคคลธรรมดา) | `personal.income.tax` (+rate) | — | ภ.ง.ด.1 | PARTIAL (1 record) |

## 3. VAT Chain — Output/Input → ภ.พ.30

```
ขาย   → 7% (sale)     → Output VAT → 213200 (liability) ─┐
ซื้อ   → 7% (purchase) → Input VAT  → 114200 (asset)     ─┼→ ภ.พ.30 → ชำระ/ยกไป
นำเข้า/บริการต่างประเทศ → PP36 → 213200 (out) + 114200 (in) │
ซื้อต้องห้าม → Non-Deductible → ลงเป็นต้นทุน               ─┘
```

**กลไกหักกลบ VAT (custom):** `od19.account.vat.clear.wizard` (journal_id, settlement_account_id, refund_account_id, date_to) + `od19.account.vat.clear.line` → หักกลบภาษีขาย-ซื้อ รายงวด และบันทึกบัญชี settled/refund

**Tax tags (ภ.พ.30 mapping):** `1. Sales amount` → `2. Less sales 0%` → `3. Less exempted` → `5. Output tax` → `6. Purchase deductible` → `7. Input tax` → `10. Excess carried forward` (จาก STEP 9)

## 4. WHT Chain — หัก ณ ที่จ่าย → ภ.ง.ด.3/53

```
ชำระเงิน → WHT 1/2/3/5%
  ├─ ฝั่งขาย (ถูกหัก)  → 114300 WHT Creditable (asset)
  └─ ฝั่งซื้อ (ต้องนำส่ง) → 213301 PND3 (บุคคล) / 213302 PND53 (นิติบุคคล)
        → account.withholding.move (cert_id, calendar_year, amount_income, amount_wht)
        → withholding_tax_code.income (รหัสเงินได้) → PND3/PND53 register
```

**หลักฐาน WHT config:**
- `account.withholding.move` = ทะเบียนหัก ณ ที่จ่ายต่อใบจ่าย (fields: `payment_id`, `move_id`, `wht_tax_id`, `cert_id`, `calendar_year`, `amount_income`, `amount_wht`, `is_pit`)
- `withholding.tax.code.income` = **4 รหัสเงินได้**: 40(1) 401N · 40(1)(2) 4012 · 40(2) ในประเทศ 402I · 40(2) ต่างประเทศ 402E (ฟอร์ม pnd1)
- `withholding.tax.cert` + `.line` = หนังสือรับรองการหักภาษี
- Custom: `od19.payment.wht.line` / `od19.payment.vat.line` (บรรทัดภาษีตอนจ่าย), `od19.ewht.submission` (นำส่ง e-WHT)

## 5. SBT Chain — ภาษีธุรกิจเฉพาะ → ภ.ธ.40 (และ ภาษีท้องถิ่น 0.3%)

`account.tax` sale: `ภาษีธุรกิจเฉพาะ 3% (SBT)` + `Local Tax 0.3%` → ลงเป็นค่าใช้จ่ายภาษี → `PP40 SBT Register (ภ.ธ.40)` · `SBC3 Financial Statement (ส.บช.3)`

## 6. อากรแสตมป์ (Stamp Duty)

Custom models: `od19.stamp.duty` (ใบแสตมป์) + `od19.stamp.duty.rate` (อัตราตามประเภทเอกสาร) → `Stamp Duty Register (ทะเบียนอากรแสตมป์)`

## 7. e-Tax (ใบกำกับภาษีอิเล็กทรอนิกส์)

Custom module `od19_etax_invoice` chains:

| model | บทบาท | key fields |
|---|---|---|
| `od19.etax.document` | เอกสาร e-Tax ต่อ account.move | move_id, document_type, type_code, purpose_code, global_id, state, xml/signed_xml/pdf_filename, digest, signer_subject, signer_serial, issue_datetime, signed_at |
| `od19.etax.certificate` | ใบรับรองดิจิทัลผู้ลงนาม | — |
| `od19.etax.import` + `.line` | นำเข้า e-Tax จากภายนอก | — |
| `od19.etax.submission` | การนำส่งสรรพากร | channel, state, reference, response_code, batch_filename, submitted_at, batch_exported_at, attempt_count |
| `od19.ewht.submission` | นำส่ง e-WHT | — |

`account.move.od19_etax_*` (enabled/state/document_ids/document_count) + `account.bank.statement.line.od19_etax_*`
`account.move.line.od19_vat_deductible` (boolean) = ทำเครื่องหมายภาษีซื้อที่ขอคืนได้

## 8. Deferred Tax (ภาษีรอตัดบัญชี)

Custom module: `od19.deferred.tax.worksheet` (journal_entry_id, date_from, date_to, posted_date, previous_worksheet_id) + `od19.deferred.tax.line`
Company defaults (STEP 9): `od19_deferred_tax_{asset,expense,liability}_account_id` (DTA/DTE/DTL) — ประกาศในโค้ด แต่ว่างใน DB

## 9. ทะเบียน/รายงานภาษีไทย — 16 รายงาน (หลักฐานจริง)

`od19_thai_tax_reports` define **16 QWeb-PDF reports** → [step11_thai_tax_reports.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step11_thai_tax_reports.csv)

| กลุ่ม | รายงาน |
|---|---|
| **VAT** | VAT Sales Register · VAT Purchase Register · PP30 Register · PP36 Register |
| **WHT** | WHT Register · PND3 Register · PND50 Register · PND51 Register · PND53 Register · PND54 Register · WHT Certificate |
| **SBT** | PP40 SBT Register (ภ.ธ.40) · SBC3 Financial Statement (ส.บช.3) |
| **อากรแสตมป์** | Stamp Duty Register |
| **งบการเงิน/เอกสาร** | NPAEs Financial Statement · Abbreviated Tax Invoice (ใบกำกับภาษีอย่างย่อ) |

**โมเดลที่ od19_thai_tax_reports extend:** `account.move`, `account.move.line`, `account.tax`, `account.withholding.tax`, `res.company`, `res.config.settings` + custom `thai.tax.report.wizard`, `od19.stamp.duty*`, `od19.deferred.tax*`

## 10. Findings (STEP 11)

| # | ประเด็น | หลักฐาน | สถานะ |
|---|---|---|---|
| 1 | VAT ลงบัญชีผ่าน repartition (213200/114200) ไม่ใช่ company default | `account_tax_repartition_line` | VERIFIED |
| 2 | WHT implement เป็น `account.tax` (amount ติดลบ) + `account.withholding.tax` | `account_tax` + `account.withholding.tax` | VERIFIED |
| 3 | WHT ฝั่งขาย → 114300 · ฝั่งซื้อ PND3 → 213301 · PND53 → 213302 | `account_tax_repartition_line` | VERIFIED |
| 4 | 16 Thai tax reports (ภ.พ.30/36, ภ.ง.ด.3/50/51/53/54, ภ.ธ.40, ส.บช.3, อากรแสตมป์) | `ir.actions.report` | VERIFIED |
| 5 | e-Tax chain ครบ (document → certificate → submission) | custom models | VERIFIED |
| 6 | VAT/WHT clear wizard + deferred tax worksheet | custom models | VERIFIED |
| 7 | WHT income code 4 รหัส (มาตรา 40) | `withholding.tax.code.income` | VERIFIED |
| 8 | VAT/WHT/deferred tax ยังไม่มีธุรกรรมจริง | 0 records ทุกตาราง | PARTIAL |

## 11. Unverified / Missing Info

| # | ประเด็น | ต้องทำ |
|---|---|---|
| 1 | ตัวอย่าง e-Tax submission จริง (response_code/state) | 0 records |
| 2 | อัตราอากรแสตมป์จริง (`od19.stamp.duty.rate`) | ยังไม่ดึง records |
| 3 | Deferred tax worksheet flow จริง | 0 records |
| 4 | WHT certificate ที่ออกจริง | 0 records |
| 5 | PIT rate bracket (`personal.income.tax.rate`) | ยังไม่ดึง |
| 6 | การ map tag → account ภ.พ.30 (repartition) | STEP 9 พบ tag อยู่บน repartition, ยังไม่ enumerate ครบ |

## 12. Confirmed Mapping (STEP 11)

| ID | ความสัมพันธ์ | หลักฐาน |
|---|---|---|
| C1 | 6 ประเภทภาษี: VAT7% / VAT PP36 / VAT Non-Deductible / WHT / SBT / อากรแสตมป์ (+PIT) | `account_tax` + custom models |
| C2 | Output VAT → 213200 · Input VAT → 114200 | `account_tax_repartition_line` |
| C3 | WHT: 114300 / 213301(PND3) / 213302(PND53) | `account_tax_repartition_line` |
| C4 | 16 Thai tax reports | `ir.actions.report` (od19_thai_tax_reports) |
| C5 | e-Tax chain: document → certificate → submission | custom models |
| C6 | VAT/WHT clearing wizard + deferred tax worksheet | custom models |
| C7 | WHT income code 4 รหัส (มาตรา 40) | `withholding.tax.code.income` |

## 13. แผน STEP 12: Master ERP Architecture (ฉบับรวม)

1. รวม 11 STEP เป็น **Master Map** เดียว: Business Process → Module → Menu → Model → Field → Relationship → Record → Accounting → Tax → Report
2. Dependency graph ของ custom module (จาก STEP 2)
3. End-to-End traceability matrix (Forward + Reverse)
4. รายการ Unverified ที่ยังต้องเก็บ
5. สรุปสถาปัตยกรรม + ข้อเสนอ

---

## ภาคผนวก: ไฟล์ข้อมูล (data)

- [step11_thai_tax_reports.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step11_thai_tax_reports.csv) — 16 รายงานภาษีไทย
- [step11_wht_income_codes.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step11_wht_income_codes.csv) — รหัสเงินได้หัก ณ ที่จ่าย
- [step9_tax_account_mapping.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step9_tax_account_mapping.csv) — ภาษี × บัญชี
- [step8_tax_catalog.csv](file:///c:/odoo-dev/odoo19/docs/erp-map/data/step8_tax_catalog.csv) — 22 ภาษี
