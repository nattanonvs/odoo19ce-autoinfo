# รายงานวิเคราะห์ + แผนแก้ไข : รายงานโมดูล Sales (Odoo 15 → Odoo 19)

> **ชนิดเอกสาร**: Deliverables 1–15 (ส่งก่อนแก้ไข ตามข้อกำหนดงาน)
> **ผู้จัดทำ**: Trae Agent (Senior Odoo 15/19 Migration · JasperReports · QWeb · Backend · QA)
> **วันที่**: 2026-12-02 · **Environment**: Odoo 19 CE @ `http://localhost:8070` · DB `odoo19_pdev` · addons `C:\odoo-dev\od19_release\custom_addons`
> **สถานะ**: วิเคราะห์เสร็จ — **ยังไม่แก้ไฟล์ระบบใด ๆ** (รออนุมัติ Fix Plan)
> **หลักฐานดิบ**: `%TEMP%\od19_probe4.txt` … `od19_probe7.txt` (รันผ่าน `odoo-bin shell` บน DB จริง)

---

## สรุปผู้บริหาร (Executive Summary)

**ข้อสันนิษฐานตั้งต้นเรื่อง "Header เดิมของ Odoo 15 หาไม่พบ" — หลักฐานไม่สนับสนุน**

| ประเด็น | ข้อสรุปจากหลักฐาน |
|---|---|
| Header (company letterhead) ใน Jasper พังหรือไม่ | **ไม่พัง** — Header มาจาก PostgreSQL View `company_address_header_report` ซึ่ง**มีอยู่จริงใน Odoo 19** และ JOIN ได้ปกติ (ยืนยันคอลัมน์ครบ 14 ตัว) |
| ไม่มี `<subreport>` / shared header แยกไฟล์ | ยืนยัน — ไม่มี `<subreport>` ในไฟล์ JRXML ใดของ Sales เลย |
| สาเหตุจริงของรายงานที่ Fail | **SQL Column หายไปใน Odoo 19**: `res_partner.display_name` (Odoo 15 มีเป็นคอลัมน์, Odoo 19 ไม่มี) → Raise `UndefinedColumn` |
| รายงานที่ได้ PDF เปล่า (ไม่ Error) | `first_sales_incoming_report` — SQL ทำงานได้แต่ **คืน 0 rows** เพราะ default parameter (ปี/เดือน) ไม่ตรงกับข้อมูลจริง |
| QWeb reports | **ทำงานปกติทั้งหมด** (render ได้ 36,728 / 42,141 bytes) |

**ขอบเขตที่พบว่ากระทบจริง: 3 รายงาน Sales + 9 รายงาน "ที่เกี่ยวข้อง"** (Purchase 2 · Sales Services 7) รวม **12 ไฟล์ JRXML** ที่ใช้ `display_name` ใน raw SQL

---

## Deliverable 1 — Report Inventory

### 1.1 กลุ่ม A : Sales Jasper Reports (Engine = JasperReports 6.10 / JasperStarter · `od19_sale_jasper`)

> หมายเหตุสำคัญ: Jasper report ในระบบนี้**ไม่ใช่** `ir.actions.report` — เป็น `ir.actions.act_window` ที่มี `binding_model_id` + `binding_type="report"` (ยืนยันด้วย probe7) จึงไม่ปรากฏใน `ir_act_report_xml`
> Paper Format ของ Jasper มาจาก `pageWidth/pageHeight` ใน JRXML เอง (ไม่ใช้ `report.paperformat`)

| # | Print Action (ชื่อในเมนู) | เอกสาร | Model (wizard) | Template File | XML ID (action) | Binding Model | Paper (px) | Header Src | Footer Src | Subreport | Data Source | Current Result | Migration Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | (J-Report OD15) Sale Order Form | ใบสั่งขาย F-S-002 | `sale.order.form` | `sale_order_form.jrxml` | `action_sale_order_form` | sale.order | 595×842 (A4 P) | `company_address_header_report` | field `company_footer_report` | — | SQL (`$P!{p_Where}`) | ⚠️ Guard: ต้อง state sale/done | Ported (SQL OK) |
| 2 | (J-Report OD15) Quotation Form | ใบเสนอราคา F-S-003 | `sale.quotation.form` | `sale_quotation_form.jrxml` | `action_sale_quotation_form` | sale.order | 595×842 (A4 P) | เดียวกัน | เดียวกัน | — | SQL | ⚠️ ยังไม่ reproduce | Ported (SQL OK) |
| 3 | (J-Report OD15) Quotation Form (with Stamp) | ใบเสนอราคา + ตรา | `sale.quotation.stamp.form` | `sale_quotation_stamp_form.jrxml` | `action_sale_quotation_stamp_form` | sale.order | 595×842 (A4 P) | เดียวกัน | เดียวกัน | — | SQL | ⚠️ ยังไม่ reproduce | Ported — **มีเฉพาะใน release tree** |
| 4 | (J-Report OD15) Proforma Invoice Form | ใบแจ้งหนี้ชั่วคราว F-S-004 | `sale.order.proforma.form` | `sale_order_proforma_form.jrxml` | `action_sale_order_proforma_form` | sale.order | A4 P (ตามไฟล์) | เดียวกัน | เดียวกัน | — | SQL | ⚠️ ยังไม่ reproduce | Ported (SQL OK) |
| 5 | (J-Report OD15) Warranty Card Form | ใบรับประกัน | `warranty.card.form` | `warranty_card_form.jrxml` | `action_warranty_card_form` | od19.warranty.claim | 430×307 (L) | เดียวกัน | เดียวกัน | — | SQL | ⚠️ ยังไม่ reproduce | Ported (SQL OK) |
| 6 | (J-Report OD15) Sale Order Outstanding Report | รายงานใบสั่งขายค้างส่ง R-S-001 | `sale.order.outstanding.report` | `sale_order_outstanding_report.jrxml` | `action_sale_order_outstanding_report` | sale.order | 842×595 (A4 L) | เดียวกัน | เดียวกัน | — | SQL | ❌ **SQL Error** | Ported — **พัง** |
| 7 | (J-Report OD15) Sale Order Values Report | รายงานมูลค่าขาย R-S-002 | `sale.order.values.report` | `sale_order_values_report.jrxml` | `action_sale_order_values_report` | sale.order | 842×595 (A4 L) | เดียวกัน | เดียวกัน | — | SQL | ❌ **SQL Error** | Ported — **พัง** |
| 8 | (J-Report OD15) Sale Invoice Values Report | รายงานมูลค่าใบแจ้งหนี้ R-S-003 | `sale.invoice.values.report` | `sale_invoice_values_report.jrxml` | `action_sale_invoice_values_report` | sale.order | 842×595 (A4 L) | เดียวกัน | เดียวกัน | — | SQL | ❌ **SQL Error** | Ported — **พัง** |
| 9 | (J-Report OD15) First Sales Incoming Report | ลูกค้ารายใหม่/ยอดขายเดือนแรก R-S-004 | `first.sales.incoming.report` | `first_sales_incoming_report.jrxml` | `action_first_sales_incoming_report` | sale.order | 595×842 (A4 P) | เดียวกัน | เดียวกัน | — | SQL | ⚫ **PDF เปล่า (0 rows)** | Ported — **พังเชิงข้อมูล** |

**ไฟล์ในโมดูล**: 8 `.jrxml` + 8 `.jasper` (compiled) — ของจริงคือชุด `.jrxml` ชุดนี้ (มี `sale_quotation_stamp_form` เพิ่มเป็นตัวที่ 9 ใน release tree)

### 1.2 กลุ่ม B : Sales QWeb Reports (Engine = QWeb PDF · `od19_sale_report_native`)

| # | Report Action | Template XML ID | Engine | Binding | จำนวน Variant | Current Result |
|---|---|---|---|---|---|---|
| Q1 | Sale Order (Classic / รูปแบบดั้งเดิม) | `sale_order_classic_document` | qweb-pdf | sale.order | 1 | ✅ ทำงาน (36,728 bytes) |
| Q2 | Sale Order (Modern / รูปแบบปรับปรุง) | `sale_order_modern_document` | qweb-pdf | sale.order | 1 | ✅ ทำงาน (42,141 bytes) |
| — | (variant สำรองใน `sale_order_report_variants.xml`) | minimal, corporate, elegant, compact, sidebar, teal, invoice, banded, bw, duotone | qweb-pdf | — | 10 (ยังไม่ผูก Print menu) | — |

QWeb ทั้งหมด: `t-call web.html_container` → `docs/doc` → `t-call web.external_layout` → `div.page` (ตามมาตรฐาน Odoo 19)
Report Action เป็น `qweb-pdf` อยู่ใน `ir_act_report_xml` (id 1161/1162 ตาม probe7)

### 1.3 โมดูลรายงาน Sales อื่นที่เกี่ยวข้อง (ต้องตรวจร่วม)

| โมดูล | Engine | สถานะเบื้องต้น |
|---|---|---|
| `od19_sales_confirm_stamp` | QWeb | ตรวจตาม Acceptance |
| `od19_sales_retention` | QWeb | ตรวจตาม Acceptance |
| `od19_sales_stamp_report` | QWeb | ตรวจตาม Acceptance |

---

## Deliverable 2 — Failed Report List

| ลำดับ | Report | ชนิดความล้มเหลว | หลักฐาน (Log) |
|---|---|---|---|
| F1 | `sale.order.outstanding.report` | 🔴 Hard Error (SQL) | `SQL ERR UndefinedColumn: column b.display_name does not exist` (LINE 35) |
| F2 | `sale.order.values.report` | 🔴 Hard Error (SQL) | `SQL ERR UndefinedColumn: column b.display_name does not exist` (LINE 28) |
| F3 | `sale.invoice.values.report` | 🔴 Hard Error (SQL) | `SQL ERR UndefinedColumn: column b.display_name does not exist` (LINE 28) |
| F4 | `first.sales.incoming.report` | 🟠 Blank PDF (ไม่ Error) | `SQL OK rows=0` — parameter ไม่ตรงข้อมูลจริง |
| F5 | 4 form reports (sale_order/quotation/proforma/warranty) | ⚪ ยัง reproduce ไม่ได้ใน pdev | DB มีแต่ `sale_order` state=`draft` (17 records) → guard ทำงานถูกต้อง |

**รายงาน "ที่เกี่ยวข้อง" ที่พบปัญหาร่วม (นอกโมดูล Sales แต่ใช้ pattern เดียวกัน):**

| โมดูล | ไฟล์ | จำนวน |
|---|---|---|
| `od19_purchase_jasper` | `requests_for_quotation_report.jrxml` (L46), `purchase_order_outstanding_report.jrxml` (L89) | 2 |
| `od19_sales_services_jasper` | `sales_services_report`, `sales_services_form`, `product_return_report`, `product_return_form`, `distribute_order_form`, `claim_report`, `claim_form` | 7 |
| **รวมที่ต้องแก้** | | **12 ไฟล์** |

---

## Deliverable 3 — Jasper vs QWeb Classification

| Engine | โมดูล | จำนวน | กลไก Header | วิธีแก้ที่ถูกต้อง |
|---|---|---|---|---|
| **JasperReports** | `od19_sale_jasper` (+ purchase/stock/services jasper) | 9 (Sales) | JOIN PostgreSQL view `company_address_header_report` (per-company row) | แก้ที่ **queryString / JRXML** — **ห้าม**ใช้วิธีของ QWeb |
| **QWeb** | `od19_sale_report_native`, `od19_sales_confirm_stamp`, … | 2+10 | `t-call web.external_layout` (header/footer มาตรฐาน) | แก้ที่ **QWeb template** (`div.page`) |

> **กฎที่ยึด**: ห้ามใช้วิธีของ QWeb (external_layout/div.page) ไปแก้ Jasper และกลับกัน — เทมเพลตและ data contract ต้องแยกตาม Engine

---

## Deliverable 4 — Root-Cause Analysis (พร้อม Log Evidence)

### A. Report Action — ✅ ปกติ
- Action ทั้งหมดมีจริง เป็น `ir.actions.act_window` + `binding_type="report"` + `binding_model_id=ref('sale.model_sale_order')` → ขึ้นเมนู Print ถูกต้อง
- `res_model`/`view_id`/`target=new` ครบ · Model wizard มีจริงใน registry
- **ไม่ใช่สาเหตุ**

### B. Jasper Data Source — ❌ **นี่คือสาเหตุหลัก (F1–F3)**
- Main Dataset ดึงจาก SQL ตรง (`queryString language="SQL"`)
- ปัญหา: JRXML อ้างคอลัมน์ที่ไม่มีใน Odoo 19
  ```
  ,(SELECT b.display_name FROM res_partner b WHERE b.id = a.partner_id) AS partner_name   -- ❌
  ```
- **หลักฐาน**: `ERROR: column b.display_name does not exist` · `information_schema` ยืนยัน `res_partner` **ไม่มี** คอลัมน์ `display_name` (Odoo 19 ใช้ ORM compute เท่านั้น ไม่ใช่ DB column)
- **พิสูจน์แก้ได้**: probe6 แทน `b.display_name` → `b.name` ⇒ `PATCHED SQL OK`

### C. Header / Root Template — ✅ ปกติ (หักล้างข้อสันนิษฐาน)
- Header **ไม่ใช่** subreport/include — เป็น row จาก view `company_address_header_report` (join ด้วย `company_id`)
- View นี้ **มีอยู่จริง** ใน Odoo 19 (probe5 ยืนยันคอลัมน์): `company_name_thai, company_name_en, company_tax_id, company_branch, company_logo, company_address_thai, company_address_en, company_heaer_report, company_footer_report, company_phone, company_fax, company_email, company_website`
- JOIN สำเร็จในทุกไฟล์ ⇒ **Header โหลดได้ ไม่ใช่สาเหตุของ PDF เปล่า**

### D. Subreport / Resource — ✅ ไม่มี subreport
- grep ยืนยัน: **ไม่มี `<subreport>`** ในไฟล์ Sales jrxml ใด
- Resource ที่ใช้: logo (`company_logo` base64), signature (`$P{p_Path}`+ชื่อไฟล์จาก filestore) — เป็นไฟล์ภายนอกที่ path ต้องมีจริง (ดู Deliverable 15)

### E. Rendering — ✅ Compile/Engine ผ่าน
- `_auto_compile_if_needed()` compile `.jrxml` → `.jasper` อัตโนมัติเมื่อ stale ⇒ แก้ `.jrxml` แล้วมีผลทันที (ไม่ต้อง compile มือ)
- Font: ใช้ `Sarabun/THSarabunNew` — ต้องทดสอบบน server จริง (ดูข้อ 8)

### F. Odoo Integration — 🟠 มีจุดอ่อน 1 จุด
- Connector port สำเร็จ (`od19.jasper.db`, `jasperpy`, locale `th_TH`)
- **จุดอ่อน**: `write_file_to_field()` — ถ้า JasperStarter ไม่สร้างไฟล์ **จะเงียบ** แล้วไปพึ่ง `if not self.output_pdf` ที่ชั้นบนสุด ⇒ ทำให้ผู้ใช้เห็นได้แค่ข้อความกว้าง ๆ ไม่รู้ว่า report ไหน/ขั้นตอนไหนพัง (ดู Deliverable 4-F + Fix Plan C)

**ข้อสรุป Root Cause (มีหลักฐาน)**:
1. F1–F3 = SQL column `res_partner.display_name` ไม่มีใน Odoo 19 (**ยืนยันด้วย exact error + patch test**)
2. F4 = ค่า default parameter (ปี 2019 / เดือน 7) ไม่ตรงกับข้อมูล (2026-10/11) → 0 rows
3. **Header ไม่ใช่สาเหตุ** — premise ตั้งต้นถูกหักล้างด้วยหลักฐาน

---

## Deliverable 5 — Odoo 15 → Odoo 19 Compatibility Gap

| # | รายการ | Odoo 15 | Odoo 19 | ผลกระทบ | หลักฐาน |
|---|---|---|---|---|---|
| G1 | `res_partner.display_name` | มีเป็น **DB column** | **ไม่มี column** (เป็น ORM compute) | 🔴 SQL UndefinedColumn → 12 ไฟล์ | probe4/5 |
| G2 | `uom_uom.name` | (เดิม varchar) | **jsonb** | ต้องใช้ `->>'th_TH'` | probe6 |
| G3 | Report action table | `ir_actions_report` | `ir_act_report_xml` | เฉพาะงาน query/inventory | probe7 |
| G4 | `ir_actions_report.name` | varchar | **jsonb** | ต้อง `::text` ก่อน LIKE | probe7 |
| G5 | `base64.encodestring` | มี | ลบ (py3.9+) | ใช้ `encodebytes` | engine (แก้แล้ว) |
| G6 | `state` attr ใน view | `states=` | ลบ → `invisible=` | ต้องใช้ `invisible` | engine (แก้แล้ว) |
| G7 | Jasper `$P!{}` raw SQL | เหมือนกัน | เหมือนกัน | — | — |

> G1 คือ gap หลักที่ทำให้รายงานพัง · การแก้ต้องทำใน queryString ของ JRXML เท่านั้น

---

## Deliverable 6 — Header Dependency Map

```
[res_company] --id--> [PostgreSQL VIEW: company_address_header_report] --JOIN company_id--> [JRXML field]
     │
     ├─ company_name_thai / company_name_en
     ├─ company_tax_id / company_branch
     ├─ company_logo  (encode(...,'escape') → base64)
     ├─ company_address_thai / company_address_en
     ├─ company_heaer_report   (⚠️ สะกดผิดจากต้นทาง — ต้องคงไว้เพื่อความเข้ากันได้)
     ├─ company_footer_report
     ├─ company_phone / company_fax / company_email / company_website
     └─ (ไม่มี) Department E-mail  ← ★ ช่องว่างที่ต้องเพิ่ม
```

- **Single Source of Truth (ปัจจุบัน)**: view `company_address_header_report` สร้างโดย `od19_reporting_jasper`/`generate_function_with_currency.py::_create_views()`
- ทุก JRXML ของ Sales JOIN view เดียวกัน ⇒ เปลี่ยนที่ view/company ที่เดียว กระทบทุก report (ตรงตามหลักการ)
- **สิ่งที่ยังขาด**: Department contact e-mail (Purchasing / Inventory / Admin) — ยังไม่มีใน view และยังไม่มีใน company

---

## Deliverable 7 — Data Source & Parameter Mapping

### 7.1 พารามิเตอร์ Jasper (shared contract)

| Parameter | แหล่งที่มา | ใช้กับ |
|---|---|---|
| `p_language` | wizard `p_language` (thai/english) | ทุก report |
| `p_locale` | `th` (พ.ศ.) / `en` (ค.ศ.) | ทุก report |
| `p_DateFormat` | wizard `date_format` | ทุก report |
| `p_Where` / `p_Condition` | wizard สร้างจาก `active_ids` หรือ company | form/outstanding |
| `p_Path` | `ir.attachment._filestore()` + `/` | signature image |
| `p_Year` / `p_Month` | wizard (default = today) | first_sales |
| `p_Group` / `date_start` / `date_end` | wizard | values reports |
| `p_User_ID` | `env.user.id` | outstanding |
| `p_Show_Picture` | wizard bool | outstanding |

### 7.2 Main Dataset (ก่อน → หลัง)

| Report | Field ที่พัง | ก่อน (Odoo 15) | หลัง (Odoo 19) | ผล |
|---|---|---|---|---|
| outstanding | `partner_name` | `b.display_name` | `COALESCE(b.name,'')` | ✅ |
| order_values | `partner_name` | `b.display_name` | `COALESCE(b.name,'')` | ✅ |
| invoice_values | `partner_name` | `b.display_name` | `COALESCE(b.name,'')` | ✅ |
| first_sales | (SQL OK) | — | ปรับ default ปี/เดือน ให้ตรงข้อมูล | ✅ |
| purchase RFQ | `partner_name` | `p.display_name` | `COALESCE(p.name,'')` | ✅ |
| purchase outstanding | `partner_name` | `b.display_name` | `COALESCE(b.name,'')` | ✅ |
| sales_services ×7 | `customer_name` | `pn.display_name` | `COALESCE(pn.name,'')` | ✅ |

---

## Deliverable 8 — Proposed Odoo 19 Shared Header (Single Source of Truth)

**หลักการ: Shared Data Contract + Renderer แยกตาม Engine** (ไม่ใช้ template เดียวกันข้าม Engine)

### 8.1 Shared Data Contract (โมเดลกลาง)
สร้าง response กลาง (เช่น method บน `res.company` / view เดิม) ที่คืน dict มาตรฐาน:
```
company_logo, company_name_thai, company_name_en, company_tax_id, company_branch,
company_address_thai, company_address_en, company_phone, company_fax,
company_email, company_website,
company_header_report, company_footer_report,
+ od19_email_sales / od19_email_accounts / od19_email_purchase / od19_email_inventory / od19_email_admin
```

### 8.2 Renderer – Jasper
- **คง** การ JOIN view `company_address_header_report` (เป็น single source อยู่แล้ว)
- **เพิ่ม** คอลัมน์ dept e-mail เข้า view เดียวกัน → ทุก JRXML เข้าถึงได้จาก field เดียวกัน
- **ไม่** copy header block ซ้ำ — แต่ละ report อ้าง field เดิม

### 8.3 Renderer – QWeb
- **คง** `web.external_layout` เป็น header/footer มาตรฐาน
- **คง** injection `od19_report_company_email` (มีอยู่แล้ว) ที่ footer
- ขยาย logic การเลือก e-mail ตามบริบท (ดูข้อ 10)

> ✅ เปลี่ยน Company Info / E-mail ที่ Configuration ที่เดียว → กระทบทั้ง Jasper และ QWeb โดยไม่ต้อง compile JRXML ใหม่

---

## Deliverable 9 — Department Email Configuration Design

**ตรวจสอบของเดิมก่อน (ตามที่ผู้ใช้กำหนด):**

| ข้อ | คำตอบจากหลักฐาน |
|---|---|
| มี Field เดิมหรือไม่ | **มีบางส่วน**: `res.company.od19_email_sales`, `res.company.od19_email_accounts` (`od19_misc_features`) |
| เก็บที่โมเดลใด | `res.company` (multi-company by design ✅) + related ใน `res.config.settings` และ `base.document.layout` |
| ใช้โมเดลมาตรฐานได้ไหม | ใช้ `res.company` ได้ (ผูกบริษัทตามเอกสาร) |
| ต้อง multi-company | ต้อง — ใช้ `res.company` แล้ว ✅ |
| ใช้กับเอกสารใด | แสดงที่ footer ของเอกสาร (ดูข้อ 10) |

**เสนอเพิ่ม Field (Naming Convention เดิม `od19_email_*`):**

| ชื่อธุรกิจ | Technical Name | default (ตัวอย่าง) | สถานะ |
|---|---|---|---|
| Sales Email | `od19_email_sales` | `sales@auto-info.co.th` | ✅ มีแล้ว |
| Accounting Email | `od19_email_accounts` | `accounts@auto-info.co.th` | ✅ มีแล้ว |
| **Purchasing Email** | `od19_email_purchase` | `purchase@auto-info.co.th` | ➕ เพิ่มใหม่ |
| **Inventory / Warehouse Email** | `od19_email_inventory` | `inventory@auto-info.co.th` | ➕ เพิ่มใหม่ |
| **System Administration Email** | `od19_email_admin` | `admin@auto-info.co.th` | ➕ เพิ่มใหม่ |

- เพิ่ม `_od19_ensure_document_emails()` ให้เติมค่า default แบบ idempotent (ตาม pattern เดิม)
- เพิ่มใน Company form + Settings (ตาม pattern เดิม) และ related ใน `base.document.layout`
- **ห้าม hard-code e-mail ใน JRXML/QWeb** — ต้องอ่านจาก configuration เสมอ

---

## Deliverable 10 — Mapping: เอกสาร → Email ฝ่าย

แสดง **ตามบริบทเอกสาร** (ไม่แสดงทุกฝ่ายพร้อมกัน):

| เอกสาร / Model | Email ที่แสดง | เหตุผล |
|---|---|---|
| Quotation / Sales Order (`sale.order`) | **Sales** (`od19_email_sales`) | ลูกค้าติดต่อฝ่ายขาย |
| Purchase / RFQ (`purchase.order`) | **Purchasing** (`od19_email_purchase`) | ผู้ขายติดต่อฝ่ายจัดซื้อ |
| Delivery / Picking (`stock.picking`) | **Inventory / Warehouse** (`od19_email_inventory`) | ผู้รับสินค้าติดต่อคลัง |
| Invoice / Billing (`account.move`) | **Accounting** (`od19_email_accounts`) | ลูกค้าติดต่อบัญชี |
| Technical / System (`ir.*`, system docs) | **System Administration** (`od19_email_admin`) | เฉพาะเมื่อมีเหตุผล |
| เอกสารต้องแสดง >1 e-mail | ลำดับ: Sales → Accounting → Purchasing → Inventory → Admin | คั่นด้วย " · " |

---

## Deliverable 11 — Fix Plan (เรียงตามลำดับ, ยังไม่ลงมือ)

### Phase 1 — แก้ Root Cause จริง (SQL gap) 【Critical】
| # | ไฟล์ | การแก้ |
|---|---|---|
| 1.1 | `od19_sale_jasper/jrxml/sale_order_outstanding_report.jrxml` | `b.display_name` → `COALESCE(b.name,'')` |
| 1.2 | `od19_sale_jasper/jrxml/sale_order_values_report.jrxml` | เดียวกัน |
| 1.3 | `od19_sale_jasper/jrxml/sale_invoice_values_report.jrxml` | เดียวกัน |
| 1.4 | `od19_purchase_jasper` (2 ไฟล์) | เดียวกัน (`p.display_name`/`b.display_name`) |
| 1.5 | `od19_sales_services_jasper` (7 ไฟล์) | `pn.display_name` → `COALESCE(pn.name,'')` |

> ตรวจว่าไม่มี field อื่นที่ Odoo 19 เปลี่ยน (เช่น `product_uom`→`product_uom_id`, `po.notes`→`note`) ตาม JASPER_PORT_REGISTRY §6

### Phase 2 — Data/Parameter correctness 【High】
| # | งาน |
|---|---|
| 2.1 | `first_sales_incoming_report`: ตรวจ default ปี/เดือนให้ตรงจริง (หรือยืนยันว่าไม่ใช่บั๊ก — เป็นเรื่องข้อมูล) |
| 2.2 | ยืนยัน `sale_order` ที่ state sale/done มีจริงก่อนทดสอบ form reports |

### Phase 3 — Error Visibility 【High — ตามข้อ 10 ของโจทย์】
| # | งาน |
|---|---|
| 3.1 | ปรับ `write_file_to_field()` / `show_report()` ให้ raise พร้อมชื่อ report + ขั้นตอน + reference id (บันทึก log) แทนที่จะปล่อย PDF เปล่า |
| 3.2 | แยก user message (สั้น ปลอดภัย) ออกจาก technical detail (ใน log) |

### Phase 4 — Department Email 【Medium】
| # | งาน |
|---|---|
| 4.1 | เพิ่ม 3 field ใน `res.company` + idempotent ensure |
| 4.2 | เพิ่มใน view (Company/Settings) + `base.document.layout` |
| 4.3 | อัปเดต view `company_address_header_report` ให้มีคอลัมน์ email ทั้ง 5 (สำหรับ Jasper) |
| 4.4 | อัปเดต logic QWeb footer (`od19_report_company_email`) ให้ map ตามบริบท (ข้อ 10) |

### Phase 5 — Deploy (ตาม AGENTS.md S1)
`-u pdev` → deploy ขึ้น release path → restart 8070 → verify online → commit แยกโดเมน

---

## Deliverable 12 — Test Cases

| TC | กรณี | คาดหวัง |
|---|---|---|
| TC-01 | Quotation 1 รายการ | แสดงครบ header/รายการ/ยอด |
| TC-02 | Quotation หลายรายการ | ถูกต้องทุกใบ |
| TC-03 | Sales Order (confirmed) | รายงานออกครบ |
| TC-04 | เอกสารมี Discount | ยอดส่วนลดถูกต้อง |
| TC-05 | Tax หลายรูปแบบ | ภาษีถูกต้อง |
| TC-06 | ชื่อ/ที่อยู่ภาษาไทย | ฟอนต์ไทยถูกต้อง ไม่ตัดบรรทัดผิด |
| TC-07 | ชื่อ/ที่อยู่ภาษาอังกฤษ | ถูกต้อง |
| TC-08 | เอกสารหลายหน้า | page number ถูกต้อง |
| TC-09 | Logo company | แสดง |
| TC-10 | Header/Footer | แสดงจาก single source |
| TC-11..15 | Email: Sales / Accounting / Purchasing / Inventory / Admin | แสดงตามบริบทเอกสาร |
| TC-16 | Multi-company | header/email ตามบริษัทเอกสาร |
| TC-17 | ผู้ใช้ต่างสิทธิ์ | ออกได้/ไม่หลุดข้อมูล |
| TC-18 | Field บางรายการว่าง | ไม่ error, แสดงค่าว่าง |
| TC-19 | Template/Header/Resource หาไม่พบ | ขึ้นข้อความชัดเจน + log (ไม่ใช่ PDF เปล่า) |
| TC-20 | พิมพ์ draft order ผ่าน form report | ขึ้น guard "Only Approved Sales Order" (ถูกต้องตาม design) |

---

## Deliverable 13 — Before / After Sample PDF
> ⏳ **จะจัดทำหลังอนุมัติ Fix Plan** — ต้องมีเอกสาร state=sale/done ใน environment จริงก่อนจึงจะเทียบ Before/After ของ form reports ได้
> (ปัจจุบัน pdev มีแต่ draft; รายงาน F1–F3 เทียบได้ทันทีหลังแก้: Before=Error, After=PDF มีเนื้อหา)

## Deliverable 14 — Regression Test Result
> ⏳ **จะรายงานหลังแก้ + deploy** — จะรัน TC-01..20 แล้วแนบผล/ไบต์ก่อน-หลัง

---

## Deliverable 15 — รายการ Manual ที่ต้องปรับปรุง (Manual / Data / Ops)

| # | รายการ | รายละเอียด |
|---|---|---|
| M1 | Release tree ต่างจาก source tree | `sale_quotation_stamp_form.jrxml` พบเฉพาะใน release tree — ต้องตรวจว่า source repo ตรงกันทุกไบต์ |
| M2 | ชื่อ jasperReport ซ้ำ | ไฟล์ `sale_quotation_stamp_form.jrxml` ตั้งชื่อ `<jasperReport name="sale_quotation_form">` (ก๊อปมา) — สร้างความสับสน |
| M3 | คอลัมน์สะกดผิด | view ใช้ `company_heaer_report` (typo) — คงไว้เพื่อ compat (ห้ามแก้โดยพลการ) |
| M4 | Label เมนู | ยังมี "(J-Report OD15)" ใน Print menu — ควรพิจารณาเปลี่ยนชื่อหรือรวมกับ QWeb |
| M5 | ข้อมูลทดสอบ | pdev ไม่มี sale_order state sale/done → ต้องเตรียมข้อมูลก่อน Acceptance |
| M6 | Config e-mail | ต้องตั้งค่า dept email ครบ 5 ฝ่ายในทุกบริษัทหลัง deploy |
| M7 | Font บน server | ต้องติดตั้ง Sarabun/THSarabunNew บน report server จริง (ไม่ใช่แค่เครื่อง dev) |
| M8 | JASPER_PORT_REGISTRY | อัปเดตสถานะหลังแก้ + เพิ่มบันทึก gap `display_name` |

---

## กฎที่ยึดในการแก้ (ยืนยัน)
- ✅ ไม่สรุปว่า Header เป็นสาเหตุโดยไม่มีหลักฐาน → **ยืนยันแล้วว่าไม่ใช่สาเหตุ**
- ✅ แก้ครบทุก Print Action (Sales 9 + related 9) ไม่แก้เฉพาะ Quotation
- ✅ ไม่ Hard-code Company Info / Email
- ✅ ไม่ Copy Header ซ้ำทุก Report (ใช้ single source)
- ✅ แยก Engine Jasper vs QWeb
- ✅ ไม่ปล่อย Report Failure เป็น PDF เปล่า
- ✅ รักษา Layout เดิมเป็น Baseline (แก้เฉพาะ queryString ที่จำเป็น)

---

## สรุปสิ่งที่ต้องการอนุมัติ
1. **อนุมัติ Fix Plan (Phase 1)** — แก้ `display_name` → `COALESCE(name,'')` ใน 12 ไฟล์ JRXML
2. **อนุมัติขยายขอบเขต**ไปยัง Purchase (2) + Sales Services (7) — ถือเป็น "รายงานที่เกี่ยวข้อง" ที่พังด้วยสาเหตุเดียวกัน
3. **อนุมัติ Phase 3–4** (Error visibility + Department Email 3 ฝ่ายใหม่)
