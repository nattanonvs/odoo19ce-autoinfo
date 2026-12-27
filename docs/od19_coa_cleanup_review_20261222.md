# ใบตรวจรับการกลับไปใช้ผังบัญชี Odoo 19 (COA Cleanup) — odoo19_pdev

- **วันที่**: 2026-12-22
- **ฐานข้อมูล**: `odoo19_pdev` (sandbox — ทำก่อน แล้วค่อยตาม `odoo19_hist`)
- **ที่มาข้อมูล**: `docs/od19_coa_cleanup_usage_odoo19_pdev.csv` (สคริปต์ `migration/cleanup/assess_coa_usage.py`, อ่านอย่างเดียว)
- **สถานะ**: **รอฝ่ายบัญชีตรวจรับ** — ยังไม่แก้ข้อมูลใด ๆ
- **เป้าหมาย**: ล้างบัญชี 6 หลัก (OD15) ออก → ใช้ผัง Odoo 19 l10n_th ล้วน

---

## 1. ภาพรวม

| กลุ่ม | จำนวน | ขอบเขต |
|---|---|---|
| บัญชี 6 หลักทั้งหมดในระบบ | 149 | pdev + hist |
| **ต้องย้าย (MUST-REMAP) 6 หลัก** | **29** | pdev + hist |
| เก็บกวาดได้ (UNUSED: ไม่มีธุรกรรม/ไม่มี config) | 119 | pdev + hist |
| พักไว้ (HOLD) — ยังไม่แตะ | 1 (`999999`) | pdev + hist |
| **ต้องย้าย (LEGACY-BANK) 7 หลัก** | **11** | เฉพาะ `odoo19_hist` (§4) |

> ปรับปรุง 2026-12-22 (รอบ 2): เดิมเสนอ archive 120 ตัว — แยก `999999` (Current Year Earnings, บัญชีมาตรฐาน Odoo) ออกเป็น HOLD จึง archive จริง **119** ตัว
> และเพิ่มกลุ่ม LEGACY-BANK 7 หลัก (เฉพาะ hist) อีก **11** ตัว

---

## 2. ตารางจับคู่บัญชี (Step 2)

### 2.1 อนุมัติแล้ว 9 รายการ (อ้างอิง Excel 20261105)

| บัญชีเดิม | ชื่อ (EN) | → ปลายทาง | ชื่อปลายทาง (TH) |
|---|---|---|---|
| 111100 | Cash on Hand | 1111.00 | เงินสด |
| 112100 | Trade Receivables | 1130.00 | ลูกหนี้การค้า |
| 112101 | Trade Receivables (POS) | 1130.00 | ลูกหนี้การค้า |
| 113100 | Goods for resale | 1140.01 | สินค้าคงเหลือ |
| 114200 | Input VAT | 1151.01 | ภาษีซื้อ |
| 114300 | WHT Creditable | 1153.04 | ภาษีเงินได้ถูกหัก ณ ที่จ่าย (สร้างใหม่) |
| 114400 | VAT Receivable | 1153.01 | ลูกหนี้กรมสรรพากร |
| 114401 | WHT Receivable | 1153.05 | ภาษีหัก ณ ที่จ่ายรอเครดิต/ขอคืน (สร้างใหม่) |
| 511100 | Cost of Goods Sold | 5110.00 | ต้นทุนขาย |

### 2.2 เสนอใหม่ 20 รายการ (รออนุมัติ)

| บัญชีเดิม | ชื่อ (EN) | ประเภท | refs | → ปลายทาง | ชื่อปลายทาง (TH) | หมายเหตุ |
|---|---|---|---|---|---|---|
| 111201 | Bank Suspense Account | asset_current | 2 | 1116.00 | เงินโอนระหว่างบัญชี | พักรอสอบทานธนาคาร |
| 111202 | Liquidity Transfer | asset_current | 2 | 1116.00 | เงินโอนระหว่างบัญชี | โอนสภาพคล่องภายใน |
| 111203 | Bank | asset_cash | 1 | 1112.00 | เงินฝากกระแสรายวัน | ขึ้นกับสมุดรายวัน BNK1 |
| 111205 | Outstanding Payments | asset_current | 6 | 1116.00 | เงินโอนระหว่างบัญชี | รายการโอนรอเคลียร์ |
| 212100 | Trade Payables | liability_payable | 11 | 2131.00 | เจ้าหนี้การค้า |  |
| 212400 | Advances from Customers | liability_current | 1 | 2214.01 | รายได้รับล่วงหน้า | หรือ 2214.02 เงินมัดจำรับ |
| 213200 | Output VAT | liability_current | 8 | 2211.01 | ภาษีขาย |  |
| 213301 | Tax Withheld - PND 3 | liability_current | 8 | 2211.04 | ภาษีหัก ณ ที่จ่าย-ภงด.3 |  |
| 213302 | Tax Withheld - PND 53 | liability_current | 8 | 2211.05 | ภาษีหัก ณ ที่จ่าย-ภงด.53 |  |
| 213400 | VAT Payable | liability_payable | 1 | 2211.07 | เจ้าหนี้กรมสรรพากร | หรือ 2211.01 ภาษีขาย |
| 213500 | WHT Payable | liability_payable | 4 | 2211.03 | ภาษีหัก ณ ที่จ่าย-ภงด.1-2 | WHT ค้างจ่ายรวม |
| 411100 | Sales Revenue | income | 30 | 4110.01 | รายได้ขาย-ขาย | หรือ 4110.00 |
| 411400 | Sales Discounts | income | 1 | 4110.01.01 | ส่วนลดจ่ายขาย-ขาย | ประเภท income |
| 421300 | Gain on Exchange Rate | income_other | 1 | 4200.00 | กำไรจากอัตราแลกเปลี่ยน |  |
| 421500 | Purchase Discounts | income_other | 1 | 5113.02 | ส่วนลดรับ | เปลี่ยนประเภท income->expense |
| 421600 | Cash Difference Income | income_other | 2 | 9990002 | Cash Difference Gain |  |
| 511700 | Freight & Transportation | expense_direct_cost | 1 | 5313.07 | ค่าขนส่ง | ประเภท expense |
| 611100 | Employees compensation | expense | 1 | 5311.00 | เงินเดือนและสวัสดิการ |  |
| 621200 | Loss on Exchange Rate | expense | 1 | 5130.00 | ขาดทุนจากอัตราแลกเปลี่ยน |  |
| 622200 | Cash Difference Loss | expense | 2 | 9990001 | Cash Difference Loss |  |

> refs = จำนวนอ้างอิงรวม (move line + config) ที่จะถูกย้าย

---

## 3. บัญชี UNUSED — เสนอ Archive (รอตรวจก่อน)

บัญชีต่อไปนี้ **ไม่มีธุรกรรม (0 move line) และไม่มี config ref (0)** → เสนอตั้งสถานะ Archive (`active=False`) โดยไม่ลบ record

รวม **119 บัญชี**:

> **หมายเหตุ (HOLD)**: `999999` Current Year Earnings (`equity_unaffected`) เป็นบัญชีมาตรฐาน Odoo ที่ระบบใช้คำนวณกำไรสะสม/งบดุลอัตโนมัติ — **ไม่ archive** (พักไว้ใน `HOLD_CODES` ของสคริปต์)

| รหัส | ชื่อ (EN) | ประเภท | สถานะปัจจุบัน |
|---|---|---|---|
| 111002 | Bank Suspense Account | asset_current | active |
| 111101 | Standard Cash Journal Demo | asset_cash | active |
| 111200 | Bank Deposits | asset_cash | active |
| 111204 | Outstanding Receipts | asset_current | active |
| 111300 | Cash Equivalents | asset_cash | active |
| 112190 | Allowance for Doubtful Accounts | asset_current | active |
| 112200 | Other Receivables | asset_current | active |
| 113200 | Raw materials | asset_current | active |
| 113300 | Consumables | asset_current | active |
| 113400 | Work in Process | asset_current | active |
| 113900 | Allowance for Inventory Decline | asset_current | active |
| 114100 | Undue Input VAT | asset_current | active |
| 114500 | Prepaid CIT (PND 51) | asset_current | active |
| 115100 | Temporary Investments | asset_current | active |
| 115200 | Biological Assets (Current) | asset_current | active |
| 121100 | Investments in Associates | asset_non_current | active |
| 122100 | Investment Property | asset_non_current | active |
| 123100 | Land | asset_fixed | active |
| 123150 | Land Improvements | asset_fixed | active |
| 123151 | Accum. Depr. - Land Improvements | asset_fixed | active |
| 123200 | Buildings (Structure) | asset_fixed | active |
| 123201 | Accum. Depr. - Buildings | asset_fixed | active |
| 123210 | Building Installations | asset_fixed | active |
| 123211 | Accum. Depr. - Installations | asset_fixed | active |
| 123220 | Construction in Progress | asset_fixed | active |
| 123230 | Machinery & Tools | asset_fixed | active |
| 123231 | Accum. Depr. - Machinery | asset_fixed | active |
| 123240 | Major Spare Parts (Stand-by) | asset_fixed | active |
| 123241 | Accum. Depr. - Major Spares | asset_fixed | active |
| 123250 | Vehicles | asset_fixed | active |
| 123251 | Accum. Depr. - Vehicles | asset_fixed | active |
| 123260 | Vehicle Accessories | asset_fixed | active |
| 123261 | Accum. Depr. - Vehicle Acc. | asset_fixed | active |
| 123270 | Furniture & Fixtures | asset_fixed | active |
| 123271 | Accum. Depr. - Furniture | asset_fixed | active |
| 123280 | Technology & Computers | asset_fixed | active |
| 123281 | Accum. Depr. - Technology | asset_fixed | active |
| 123290 | Other Fixed Assets | asset_fixed | active |
| 123291 | Accum. Depr. - Other Assets | asset_fixed | active |
| 124100 | Computer Software | asset_non_current | active |
| 124101 | Accum. Amortization - Software | asset_non_current | active |
| 124200 | Goodwill | asset_non_current | active |
| 124201 | Accum. Amortization - Goodwill | asset_non_current | active |
| 211100 | Bank Overdrafts | liability_current | active |
| 211200 | Short-term Loans | liability_current | active |
| 212200 | Other Payables | liability_current | active |
| 212300 | Accrued Expenses | liability_current | active |
| 213100 | Undue Output VAT | liability_current | active |
| 213300 | Tax Withheld - PND 1 | liability_current | active |
| 213303 | Tax Withheld - PND 54 | liability_current | active |
| 213600 | Corporate Income Tax Payable | liability_current | active |
| 216100 | Provisions for Employee Benefits | liability_current | active |
| 221100 | Long-Term Loans | liability_non_current | active |
| 222100 | Employee Benefit Obligations | liability_non_current | active |
| 223100 | Deferred Income (Gov Grants) | liability_non_current | active |
| 311100 | Share Capital | equity | active |
| 321100 | Legal Reserve | equity | active |
| 321200 | Retained Earnings | equity | active |
| 411200 | Service Revenue | income | active |
| 411300 | Sales Returns and Allowances | income | active |
| 421100 | Interest Income | income_other | active |
| 421200 | Dividend Income | income_other | active |
| 421400 | Government Grant Income | income_other | active |
| 511200 | Cost of Services | expense_direct_cost | active |
| 511300 | Inventory Write-down | expense_direct_cost | active |
| 511400 | Import fees | expense_direct_cost | active |
| 511500 | Raw materials Used | expense_direct_cost | active |
| 511600 | General subcontracting | expense_direct_cost | active |
| 611200 | Commissions & Brokerage Fees | expense | active |
| 611300 | Social Security | expense | active |
| 611400 | Other personnel costs | expense | active |
| 611500 | Training and documentation | expense | active |
| 611600 | Royalties & License Fees | expense | active |
| 612100 | Land Improvements (Depr) | expense_depreciation | active |
| 612200 | Buildings (Depr) | expense_depreciation | active |
| 612300 | Building Installations (Depr) | expense_depreciation | active |
| 612400 | Machinery & Tools (Depr) | expense_depreciation | active |
| 612500 | Major Spare Parts (Depr) | expense_depreciation | active |
| 612600 | Vehicles (Depr) | expense_depreciation | active |
| 612650 | Vehicle Accessories (Depr) | expense_depreciation | active |
| 612700 | Furniture & Fixtures (Depr) | expense_depreciation | active |
| 612800 | Technology & Computers (Depr) | expense_depreciation | active |
| 612900 | Other Fixed Assets (Depr) | expense_depreciation | active |
| 612950 | Computer Software (Amt) | expense_depreciation | active |
| 612960 | Goodwill (Amt) | expense_depreciation | active |
| 613100 | Office Rent | expense | active |
| 613200 | Vehicle rent | expense | active |
| 613300 | Freight & Postage Expenses | expense | active |
| 614100 | Office Maintenance services | expense | active |
| 614200 | Vehicle maintenance | expense | active |
| 614300 | Studies & works | expense | active |
| 615100 | Accounting Fees | expense | active |
| 615200 | Legal expenses | expense | active |
| 615300 | Administration fees | expense | active |
| 615400 | Membership fees | expense | active |
| 615500 | Software Subscription | expense | active |
| 615801 | Fire Insurance | expense | active |
| 615802 | Professional Insurance | expense | active |
| 615803 | Legal protection Insurance | expense | active |
| 615804 | Professional Liability Insurance | expense | active |
| 617100 | Advertising | expense | active |
| 617200 | Business gift | expense | active |
| 618100 | Consumables | expense | active |
| 618200 | Office supplies | expense | active |
| 618300 | Office services | expense | active |
| 618400 | Water, electricity, gas | expense | active |
| 618500 | Phone & Internet | expense | active |
| 618600 | Fuel | expense | active |
| 618700 | Property tax | expense | active |
| 619101 | Flights | expense | active |
| 619102 | Hotels | expense | active |
| 619103 | Public Transportation | expense | active |
| 619104 | Other travel costs | expense | active |
| 619200 | Bar & Restaurant | expense | active |
| 619300 | Food: Reception & delivery | expense | active |
| 619900 | Donations | expense | active |
| 621100 | Interest Expense | expense | active |
| 622100 | Bank fees | expense | active |
| 631100 | Corporate Income Tax | expense | active |

### 3.1 พักไว้ (HOLD) — ยังไม่แตะ

| รหัส | ชื่อ (EN) | ประเภท | เหตุผล |
|---|---|---|---|
| 999999 | Current Year Earnings | equity_unaffected | บัญชีมาตรฐาน Odoo (คำนวณกำไรสะสม/งบดุล) — ต้องยืนยันจากฝ่ายบัญชี/IT ก่อน |

---

## 4. บัญชี LEGACY-BANK 7 หลัก — เสนอ Remap (เฉพาะ `odoo19_hist`)

บัญชีรหัส 7 หลัก (ไม่มีจุด) ทั้งหมดถูกสร้างเมื่อ **2026-11-25** เป็นประเภท `asset_cash` และเป็น **สำเนาซ้ำ** ของบัญชีแบบมีจุดในผัง l10n_th (ชื่อ/เลขบัญชีธนาคารเดียวกัน) — มีเฉพาะใน `odoo19_hist` (บน `odoo19_pdev` ไม่พบ กลุ่มนี้จึงเป็น no-op)

| บัญชีเดิม | ชื่อ (EN) | → ปลายทาง | ชื่อปลายทาง |
|---|---|---|---|
| 1112001 | Cash(เงินสดย่อย) | 1111.01 | เงินสดย่อย |
| 1112002 | Kbank C/A 609-1-00004-9 | 1112.01 | เงินฝากกระแสรายวัน-Kbank 609-1-00004-9 |
| 1112003 | Kbank F/A 023-3-04435-0 | 1114.02 | เงินฝากประจำ-Kbank 023-3-04435-0 |
| 1112004 | Kbank S/A 609-2-00057-3 | 1113.01 | เงินฝากออมทรัพย์-Kbank 609-2-00057-3 |
| 1112005 | Kbank S/A 023-2-36473-4 | 1113.02 | เงินฝากออมทรัพย์-Kbank 023-2-36473-4 |
| 1112006 | Kbank F/A 609-3-00181-6 | 1114.01 | เงินฝากประจำ-Kbank 609-3-00181-6 |
| 1112007 | Kbank C/A 023-1-06082-0 | 1112.02 | เงินฝากกระแสรายวัน-Kbank 023-1-06082-0 |
| 1112009 | SCB S/A 140-2-13697-4 | 1113.03 | เงินฝากออมทรัพย์-SCB 140-2-13697-4 |
| 1112010 | UOB S/A 797-163-731-9 | 1113.04 | เงินฝากออมทรัพย์-UOB 797-163-731-9 |
| 1112011 | UOB C/A 797-3-63052-4 | 1112.03 | เงินฝากกระแสรายวัน-UOB 797-3-63052-4 |
| 1112012 | UOB F/A 797-0-03044-5 | 1114.03 | เงินฝากประจำ-UOB 797-003-044-5 |

> รวม **11 บัญชี** (เฉพาะ `odoo19_hist`) — ตรงกับ `MAP_LEGACY_BANK` ในสคริปต์ `remap_archive_accounts_round4.py`

**อ้างอิงในระบบ (`odoo19_hist`):**
- **สมุดรายวัน (journal `default_account_id`)**: `CA` → 1112001 · `PV` → 1112008 · `UOB45` → 1112012
- **รายการบัญชีที่ลงไว้แล้ว (move line)**: `1112002` = 2 บรรทัด · `1112004` = 3 บรรทัด (สคริปต์รายงานไว้; ไม่แก้ posted move line — จะย้ายเฉพาะ ref เชิง config)

**พักไว้ (HOLD) — ยังไม่แตะ:**
- `1112008` สมุดรายวันจ่าย (Payment Journal) — เป็น **placeholder** ที่สมุดรายวัน `PV` ชี้อยู่ (อยู่ใน `HOLD_CODES`) → ต้องตัดสินใจพร้อมการ retire journal `PV`
- `1111001` Petty Cash — **archive อยู่แล้ว** (active=f) จึงไม่ต้องดำเนินการ

> **หมายเหตุ**: `odoo19_pdev` มีเพียง `9990001`/`9990002` (l10n_th) ไม่มีกลุ่มธนาคาร 7 หลัก → ส่วนนี้มีผลเฉพาะ `odoo19_hist`

