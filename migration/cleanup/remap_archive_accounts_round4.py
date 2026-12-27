# -*- coding: utf-8 -*-
"""COA Cleanup ชุดรวม (Remap 40 + Archive 119) — กลับไปใช้ผัง Odoo 19 l10n_th (<odoo19_pdev|odoo19_hist>)

ที่มา: docs/od19_coa_cleanup_review_20261222.md
      + docs/od19_coa_cleanup_usage_odoo19_pdev.csv (สคริปต์ assess_coa_usage.py)

เป้าหมาย: ล้างบัญชี 6 หลัก (OD15 ที่ยกมา) + บัญชีธนาคาร 7 หลักซ้ำ ออก → ใช้ผัง Odoo 19 l10n_th ล้วน
    * MUST-REMAP 6 หลัก 29 ตัว (มีธุรกรรม หรือถูกอ้างโดย config) → ย้าย ref ไปบัญชีปลายทาง
    * LEGACY-BANK 7 หลัก 11 ตัว (สำเนาซ้ำของบัญชีแบบมีจุด; เฉพาะ odoo19_hist) → ย้าย ref
    * UNUSED 119 ตัว (0 move line + 0 config) → Archive
    * รายงาน count ของสคริปต์นี้เป็นชุด "รวม" ของ Remap รอบ 1/2/3 + Archive รอบ 1/2 เดิม
      (ตรวจกับ pdev ล่าสุด 2026-12-22) — รันซ้ำได้อย่างปลอดภัย (idempotent)
      หมายเหตุ: กลุ่ม 7 หลักมีเฉพาะ hist; บน pdev จะ "ไม่พบ" และข้ามไป (no-op)

⚠ สถานะแผน: ยัง "รอฝ่ายบัญชีตรวจรับ" ตารางจับคู่ §2.2 (20 ตัว) และรายการ Archive §3
  สคริปต์นี้ค่าเริ่มต้นเป็น DRY-RUN — ยังไม่เขียนข้อมูลจริงจนกว่าจะสั่ง CONFIRM

หลักการ (เหมือน remap_accounts*.py / archive_removed_accounts*.py):
    * เขียนข้อมูลผ่าน ORM เท่านั้น (ไม่ใช้ SQL ตรงสำหรับการเขียน)
    * ค่าเริ่มต้นเป็น DRY-RUN (อ่านอย่างเดียว) — ต้องตั้ง OD19_REMAP_CONFIRM=1 จึงเขียนจริง
    * แตะเฉพาะ "ค่าตั้งต้น/config" 3 กลุ่ม:
        1) ฟิลด์ Many2one ปกติ (journal default/suspense, res.company,
           account.reconcile.model.line, account.tax.repartition.line, ...)
        2) ฟิลด์ company_dependent (jsonb) ที่เก็บบัญชีเดิมไว้จริง
        3) ir.default (ค่าตั้งต้นระบบ)
      ไม่แตะรายการบัญชีที่ลงไว้แล้ว (account.move.line / move) — ถ้าพบจะรายงานและข้าม
    * บัญชีเดิมไม่ถูกลบ — ตั้งสถานะ Archive (active=False) หลัง remap สำเร็จ
    * บัญชีปลายทางที่ต้องสร้างใหม่ (ยังไม่มีในผัง) สร้างให้อัตโนมัติก่อน remap

หมายเหตุสำคัญ (แก้แล้ว — 2026-12-27):
    บัญชี 213200 (Output VAT) / 114200 (Input VAT) เดิมถูก hardcode ไว้ในโมดูล
    custom_addons/od19_thai_tax_reports (models/account_tax.py) และมี <function>
    ใน data file ที่รันตอน install/upgrade — ได้แก้ให้โมดูลค้นบัญชีใหม่
    (2211.01 / 1151.01) ก่อน โดยคง fallback ไปรหัสเดิม 213200/114200 สำหรับ
    บริษัทที่ยังไม่ migrate แล้ว จึงไม่ตั้งค่ากลับเป็นรหัสเก่าอีก

วิธีใช้ (รันจาก root ของโปรเจกต์ c:\\odoo-dev\\odoo19):

    # 1) ดูผลที่จะเกิดขึ้น (ไม่เขียนจริง) — รันก่อนเสมอ
    Get-Content -Raw migration\\cleanup\\remap_archive_accounts_round4.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d odoo19_pdev --no-http

    # 2) เขียนจริง (ต้องยืนยัน) — pdev ก่อน แล้วค่อย hist
    $env:OD19_REMAP_CONFIRM = "1"
    Get-Content -Raw migration\\cleanup\\remap_archive_accounts_round4.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d odoo19_pdev --no-http
    Remove-Item Env:\\OD19_REMAP_CONFIRM

ตัวแปรสภาพแวดล้อม:
    OD19_REMAP_CONFIRM=1   ยืนยันการเขียนจริง (ถ้าไม่ตั้ง = DRY-RUN)
"""
import os
import json

CONFIRM = os.environ.get('OD19_REMAP_CONFIRM', '') == '1'
DRY_RUN = not CONFIRM

# ---------------------------------------------------------------------------
# 1) ตารางจับคู่บัญชีเดิม -> บัญชีปลายทาง (29 รายการ ตามใบตรวจรับ 2026-12-22)
#    §2.1 อนุมัติแล้ว 9 (อ้าง Excel 20261105) + §2.2 เสนอใหม่ 20 (รออนุมัติ)
# ---------------------------------------------------------------------------
MAP = {
    # --- §2.1 อนุมัติแล้ว 9 -------------------------------------------------
    "111100": "1111.00",   # Cash on Hand            -> เงินสด
    "112100": "1130.00",   # Trade Receivables       -> ลูกหนี้การค้า
    "112101": "1130.00",   # Trade Receivables (POS) -> ลูกหนี้การค้า
    "113100": "1140.01",   # Goods for resale        -> สินค้าคงเหลือ
    "114200": "1151.01",   # Input VAT               -> ภาษีซื้อ
    "114300": "1153.04",   # WHT Creditable          -> ภาษีเงินได้ถูกหัก ณ ที่จ่าย (สร้างใหม่)
    "114400": "1153.01",   # VAT Receivable          -> ลูกหนี้กรมสรรพากร
    "114401": "1153.05",   # WHT Receivable          -> ภาษีหัก ณ ที่จ่ายรอเครดิต/ขอคืน (สร้างใหม่)
    "511100": "5110.00",   # Cost of Goods Sold      -> ต้นทุนขาย
    # --- §2.2 เสนอใหม่ 20 (รออนุมัติ) --------------------------------------
    "111201": "1116.00",   # Bank Suspense Account   -> เงินโอนระหว่างบัญชี
    "111202": "1116.00",   # Liquidity Transfer      -> เงินโอนระหว่างบัญชี
    "111203": "1112.00",   # Bank                    -> เงินฝากกระแสรายวัน
    "111205": "1116.00",   # Outstanding Payments    -> เงินโอนระหว่างบัญชี
    "212100": "2131.00",   # Trade Payables          -> เจ้าหนี้การค้า
    "212400": "2214.01",   # Advances from Customers -> รายได้รับล่วงหน้า
    "213200": "2211.01",   # Output VAT              -> ภาษีขาย
    "213301": "2211.04",   # Tax Withheld - PND 3    -> ภาษีหัก ณ ที่จ่าย-ภงด.3
    "213302": "2211.05",   # Tax Withheld - PND 53   -> ภาษีหัก ณ ที่จ่าย-ภงด.53
    "213400": "2211.07",   # VAT Payable             -> เจ้าหนี้กรมสรรพากร
    "213500": "2211.03",   # WHT Payable             -> ภาษีหัก ณ ที่จ่าย-ภงด.1-2
    "411100": "4110.01",   # Sales Revenue           -> รายได้ขาย-ขาย
    "411400": "4110.01.01",# Sales Discounts         -> ส่วนลดจ่ายขาย-ขาย
    "421300": "4200.00",   # Gain on Exchange Rate   -> กำไรจากอัตราแลกเปลี่ยน
    "421500": "5113.02",   # Purchase Discounts      -> ส่วนลดรับ
    "421600": "9990002",   # Cash Difference Income  -> Cash Difference Gain
    "511700": "5313.07",   # Freight & Transportation-> ค่าขนส่ง
    "611100": "5311.00",   # Employees compensation  -> เงินเดือนและสวัสดิการ
    "621200": "5130.00",   # Loss on Exchange Rate   -> ขาดทุนจากอัตราแลกเปลี่ยน
    "622200": "9990001",   # Cash Difference Loss    -> Cash Difference Loss
}

# ---------------------------------------------------------------------------
# 1b) บัญชี LEGACY-BANK 7 หลัก (สำเนาซ้ำของบัญชีแบบมีจุด) — เฉพาะ odoo19_hist
#     สร้างรวดเดียว 2026-11-25 เป็นสำเนาซ้ำของบัญชีธนาคาร/เงินสดแบบมีจุด
#     จับคู่ตรงตัวได้ทุกตัว (เลขบัญชีธนาคารตรงกัน) → remap แล้ว archive ต้นทาง
#     * ไม่รวม 1111001 (Petty Cash, archive อยู่แล้ว)
#     * ไม่รวม 1112008 (ผูกกับ journal PV placeholder — พักไว้ใน HOLD_CODES)
# ---------------------------------------------------------------------------
MAP_LEGACY_BANK = {
    "1112001": "1111.01",   # Cash(เงินสดย่อย)        -> เงินสดย่อย
    "1112002": "1112.01",   # Kbank C/A 609-1-00004-9 -> เงินฝากกระแสรายวัน-Kbank 609-1-00004-9
    "1112003": "1114.02",   # Kbank F/A 023-3-04435-0 -> เงินฝากประจำ-Kbank 023-3-04435-0
    "1112004": "1113.01",   # Kbank S/A 609-2-00057-3 -> เงินฝากออมทรัพย์-Kbank 609-2-00057-3
    "1112005": "1113.02",   # Kbank S/A 023-2-36473-4 -> เงินฝากออมทรัพย์-Kbank 023-2-36473-4
    "1112006": "1114.01",   # Kbank F/A 609-3-00181-6 -> เงินฝากประจำ-Kbank 609-3-00181-6
    "1112007": "1112.02",   # Kbank C/A 023-1-06082-0 -> เงินฝากกระแสรายวัน-Kbank 023-1-06082-0
    "1112009": "1113.03",   # SCB S/A 140-2-13697-4   -> เงินฝากออมทรัพย์-SCB 140-2-13697-4
    "1112010": "1113.04",   # UOB S/A 797-163-731-9   -> เงินฝากออมทรัพย์-UOB 797-163-731-9
    "1112011": "1112.03",   # UOB C/A 797-3-63052-4   -> เงินฝากกระแสรายวัน-UOB 797-3-63052-4
    "1112012": "1114.03",   # UOB F/A 797-0-03044-5   -> เงินฝากประจำ-UOB 797-003-044-5
}

# รวมทุกตารางจับคู่ (6 หลัก + 7 หลัก) — ใช้เป็นตัวตั้งต้นของ scan/remap/archive
MAP = {**MAP, **MAP_LEGACY_BANK}

# บัญชีปลายทางที่ต้องสร้างใหม่ (ยังไม่มีในผังปัจจุบัน)
# หมายเหตุ: ชื่อไทยใช้ unicode escape เพื่อกันชื่อเสียหายเป็น '?' เมื่อรันผ่าน pipe/stdin
NEW_ACCOUNTS = {
    "1153.04": {"name": "\u0e20\u0e32\u0e29\u0e35\u0e40\u0e07\u0e34\u0e19\u0e44\u0e14\u0e49\u0e16\u0e39\u0e01\u0e2b\u0e31\u0e01\u0020\u0e13\u0020\u0e17\u0e35\u0e48\u0e08\u0e48\u0e32\u0e22",
                "account_type": "asset_current"},   # "ภาษีเงินได้ถูกหัก ณ ที่จ่าย"
    "1153.05": {"name": "\u0e20\u0e32\u0e29\u0e35\u0e2b\u0e31\u0e01\u0020\u0e13\u0020\u0e17\u0e35\u0e48\u0e08\u0e48\u0e32\u0e22\u0e23\u0e2d\u0e40\u0e04\u0e23\u0e14\u0e34\u0e15\u002f\u0e02\u0e2d\u0e04\u0e37\u0e19",
                "account_type": "asset_current"},   # "ภาษีหัก ณ ที่จ่ายรอเครดิต/ขอคืน"
}

# ---------------------------------------------------------------------------
# 2) บัญชี UNUSED — Archive (0 move line + 0 config) ตามใบตรวจรับ §3
#    ตัด 999999 (Current Year Earnings) ออกจากชุดนี้อัตโนมัติ ดู HOLD_CODES
# ---------------------------------------------------------------------------
#    หมายเหตุ: "111204" (Outstanding Receipts) ถูกถอดออกจากชุดนี้ เพราะ odoo19_hist
#    มี move line จริง 9 รายการ (ประเมินบน pdev 0 รายการจึงพลาด) — ต้องตัดสินใจแยกก่อน
ARCHIVE_UNUSED = [
    # สินทรัพย์หมุนเวียน/ไม่หมุนเวียน
    "111002", "111101", "111200", "111300",
    "112190", "112200",
    "113200", "113300", "113400", "113900",
    "114100", "114500",
    "115100", "115200",
    # สินทรัพย์ระยะยาว / ที่ดินอาคารอุปกรณ์
    "121100", "122100",
    "123100", "123150", "123151", "123200", "123201", "123210", "123211",
    "123220", "123230", "123231", "123240", "123241", "123250", "123251",
    "123260", "123261", "123270", "123271", "123280", "123281", "123290", "123291",
    "124100", "124101", "124200", "124201",
    # หนี้สิน
    "211100", "211200", "212200", "212300", "213100", "213300", "213303",
    "213600", "216100", "221100", "222100", "223100",
    # ส่วนของเจ้าของ
    "311100", "321100", "321200",
    # รายได้
    "411200", "411300", "421100", "421200", "421400",
    # ต้นทุน/ค่าใช้จ่าย
    "511200", "511300", "511400", "511500", "511600",
    "611200", "611300", "611400", "611500", "611600",
    "612100", "612200", "612300", "612400", "612500", "612600", "612650",
    "612700", "612800", "612900", "612950", "612960",
    "613100", "613200", "613300",
    "614100", "614200", "614300",
    "615100", "615200", "615300", "615400", "615500",
    "615801", "615802", "615803", "615804",
    "617100", "617200",
    "618100", "618200", "618300", "618400", "618500", "618600", "618700",
    "619101", "619102", "619103", "619104", "619200", "619300", "619900",
    "621100", "622100", "631100",
]

# บัญชีที่ "พักไว้" — ต้องตัดสินใจก่อน archive (ไม่ทำอัตโนมัติ)
#   999999 Current Year Earnings (equity_unaffected) — บัญชีมาตรฐาน Odoo
#   ใช้คำนวณกำไรสะสม/งบดุล; archive อาจกระทบการปิดงบ → ต้องยืนยันจากฝ่ายบัญชี/IT ก่อน
#   1112008 สมุดรายวันจ่าย (Payment Journal) — placeholder ของ journal PV (hist เท่านั้น)
#   ต้องตัดสินใจพร้อมการ retire journal PV ก่อน จึงไม่ remap/archive อัตโนมัติ
HOLD_CODES = ["999999", "1112008"]

# Archive บัญชีเดิม (ต้นทาง) หลัง remap สำเร็จ
ARCHIVE_SOURCES = True

# โมเดลธุรกรรม (posted entries) — ห้าม remap อัตโนมัติ ถ้าพบให้รายงานและข้าม
#   account.move.tax.invoice : account_id เป็น related(stored) ของ move_line_id.account_id
#                              (ผูกกับ posted move) — ถ้า remap ตรงจะขัดกับ move line และถูก
#                              recompute ทับ จึงต้องข้าม
TRANSACTIONAL_MODELS = {
    'account.move', 'account.move.line', 'account.payment',
    'account.bank.statement.line', 'account.partial.reconcile',
    'account.full.reconcile', 'account.analytic.line', 'account.analytic.account',
    'account.move.tax.invoice',
}

_FIELDS_CACHE = None


def log(msg):
    print("COA4| %s" % msg, flush=True)


def account_by_code(env, code, active_test=True):
    """ค้นบัญชีตามรหัส (ค่าเริ่มต้นรวมบัญชีที่ archive แล้ว)."""
    Acct = env['account.account'].sudo().with_context(active_test=active_test)
    return Acct.search([('code', '=', code)], limit=1)


def candidate_fields(env):
    """รายชื่อฟิลด์ FK ที่ชี้มาที่ account.account (stored many2one) — cache ไว้ใช้ซ้ำ."""
    global _FIELDS_CACHE
    if _FIELDS_CACHE is None:
        rows = env['ir.model.fields'].sudo().search_read(
            [('ttype', '=', 'many2one'),
             ('relation', '=', 'account.account'),
             ('store', '=', True)],
            ['model', 'name', 'company_dependent'])
        # ข้ามโมเดลที่เป็น SQL view (_auto=False เช่น account.account.reconcile,
        # mis.cash_flow) — เขียนไม่ได้ (ไม่มีตารางจริง)
        _FIELDS_CACHE = [r for r in rows
                         if r['model'] in env
                         and getattr(env[r['model']], '_auto', True)]
    return _FIELDS_CACHE


def scan_references(env, old_codes):
    """สแกนหาการอ้างอิงบัญชีเดิมทั้ง 3 กลุ่ม — คืนรายการ hit (ยังไม่แก้อะไร).

    กลุ่มที่ 1: ฟิลด์ Many2one ปกติ (ผ่าน ORM search)
    กลุ่มที่ 2: ฟิลด์ company_dependent (jsonb) — อ่านค่าที่เก็บจริงด้วย SQL
    กลุ่มที่ 3: ir.default (ค่าตั้งต้นระบบ) — อ่านด้วย SQL
    """
    old_ids = list(old_codes)          # [account_id, ...]
    id_to_code = dict(old_codes)       # {account_id: code}
    fields = candidate_fields(env)
    hits = []

    # --- กลุ่มที่ 1: ฟิลด์ปกติ (ไม่ company_dependent) -----------------------
    scanned = 0
    for f in fields:
        if f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        Model = env[model].sudo()
        try:
            recs = Model.with_context(active_test=False).search_read(
                [(fname, 'in', old_ids)], ['id', fname])
            scanned += 1
            _collect(hits, 'field', model, fname, False, recs, id_to_code, None)
        except Exception:
            continue

    # --- กลุ่มที่ 2: company_dependent (jsonb) -------------------------------
    jsonb_hits = _scan_jsonb(env, fields, id_to_code)

    # --- กลุ่มที่ 3: ir.default ---------------------------------------------
    default_hits = _scan_ir_default(env, id_to_code)

    hits += jsonb_hits + default_hits
    log("สแกน: ฟิลด์ปกติ %d ครั้ง | jsonb(จริง) %d จุด | ir.default %d จุด → รวม %d จุด" % (
        scanned, len(jsonb_hits), len(default_hits), len(hits)))
    return hits


def _collect(hits, kind, model, fname, company_dependent, recs, id_to_code, company_id):
    """จัดกลุ่มผลลัพธ์ ORM เป็นรายการ hit (ต่อ 1 โมเดล/ฟิลด์/บัญชีเดิม)."""
    grouped = {}
    for r in recs:
        val = r.get(fname)
        if not val:
            continue
        target_id = val[0] if isinstance(val, (list, tuple)) else val
        grouped.setdefault(target_id, []).append(r['id'])
    for target_id, ids in grouped.items():
        hits.append({
            'kind': kind,
            'model': model,
            'field': fname,
            'company_dependent': company_dependent,
            'company_id': company_id,
            'old_id': target_id,
            'old_code': id_to_code.get(target_id, str(target_id)),
            'ids': ids,
        })


def _scan_jsonb(env, fields, id_to_code):
    """สแกนฟิลด์ company_dependent (jsonb) — นับเฉพาะค่าที่ "เก็บจริง" เท่านั้น."""
    old_ids = set(id_to_code)
    hits = []
    for f in fields:
        if not f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        if model not in env:
            continue
        table = env[model]._table
        try:
            env.cr.execute(
                'SELECT id, "%s" FROM "%s" WHERE "%s" IS NOT NULL' % (fname, table, fname))
            data = env.cr.fetchall()
        except Exception:
            continue
        grouped = {}
        for rid, val in data:
            if not isinstance(val, dict):
                continue
            for comp, v in val.items():
                if isinstance(v, int) and v in old_ids:
                    grouped.setdefault((int(comp), v), []).append(rid)
        for (comp, v), ids in grouped.items():
            hits.append({
                'kind': 'jsonb',
                'model': model,
                'field': fname,
                'company_dependent': True,
                'company_id': comp,
                'old_id': v,
                'old_code': id_to_code[v],
                'ids': ids,
            })
    return hits


def _scan_ir_default(env, id_to_code):
    """สแกน ir.default — เฉพาะฟิลด์ที่ relation = account.account."""
    old_ids = set(id_to_code)
    hits = []
    env.cr.execute("SELECT id, field_id, company_id, json_value FROM ir_default")
    rows = env.cr.fetchall()
    for rid, fid, comp, jval in rows:
        if not fid:
            continue
        fld = env['ir.model.fields'].browse(fid)
        if fld.relation != 'account.account':
            continue
        try:
            val = json.loads(jval) if isinstance(jval, str) else jval
        except Exception:
            continue
        vals = val if isinstance(val, list) else [val]
        for one in vals:
            if isinstance(one, int) and one in old_ids:
                hits.append({
                    'kind': 'ir.default',
                    'model': fld.model,
                    'field': fld.name,
                    'company_dependent': False,
                    'company_id': comp,
                    'old_id': one,
                    'old_code': id_to_code[one],
                    'ids': [rid],
                })
    return hits


def _describe(h):
    """ข้อความอธิบาย hit 1 รายการ (ใช้ใน log) — ย่อรายการ id ที่ยาวเกิน 8 ตัว."""
    comp = (" company=%d" % h['company_id']) if h['company_id'] else ""
    ids = h['ids']
    ids_txt = str(ids) if len(ids) <= 8 else "%s … +%d" % (ids[:8], len(ids) - 8)
    return "%s → %s | [%s] %s.%s%s | %d รายการ | ids=%s" % (
        h['old_code'], MAP.get(h['old_code'], '?'), h['kind'],
        h['model'], h['field'], comp, len(ids), ids_txt)


def _apply_hit(env, h, new_id):
    """เขียนค่าใหม่ตามชนิดของ hit."""
    if h['kind'] == 'ir.default':
        env['ir.default'].set(h['model'], h['field'], new_id,
                              company_id=h['company_id'])
    elif h['kind'] == 'jsonb':
        env[h['model']].sudo().browse(h['ids']).with_company(
            h['company_id']).write({h['field']: new_id})
    else:  # ฟิลด์ปกติ
        env[h['model']].sudo().browse(h['ids']).with_context(
            active_test=False).write({h['field']: new_id})


def _move_line_counts(env, account_ids):
    """นับ move line (รวม draft) ต่อบัญชี — ใช้รายงานก่อน remap/archive."""
    if not account_ids:
        return {}
    env.cr.execute(
        "SELECT account_id, COUNT(*) FROM account_move_line "
        "WHERE account_id IN %s GROUP BY account_id", (tuple(account_ids),))
    return dict(env.cr.fetchall())


def archive_accounts(env, codes, log_prefix=""):
    """Archive บัญชีตามรหัส (idempotent) — คืน (archived_count, already_count, missing)."""
    to_archive, already, missing = [], [], []
    for code in codes:
        acct = account_by_code(env, code, active_test=False)
        if not acct:
            missing.append(code)
            continue
        (to_archive if acct.active else already).append((code, acct.id))

    archived = 0
    for code, aid in sorted(to_archive):
        acct = env['account.account'].sudo().browse(aid).exists()
        if not acct or not acct.active:
            continue
        try:
            with env.cr.savepoint():
                acct.write({'active': False})
            archived += 1
            log("%sarchive %s (id=%d)" % (log_prefix, code, aid))
        except Exception as exc:
            lines = str(exc).strip().splitlines()
            log("%s!! archive ไม่สำเร็จ %s: %s" % (
                log_prefix, code, (lines[0] if lines else exc)[:180]))
    return archived, len(already), missing


def main():
    env = globals()['env']  # noqa: F821 — ตัวแปร env มีให้โดย odoo shell
    dbname = env.cr.dbname
    log("ฐานข้อมูล: %s | โหมด: %s" % (
        dbname, "DRY-RUN (อ่านอย่างเดียว)" if DRY_RUN else "WRITE (เขียนจริง)"))
    log("จะ remap: %d บัญชี | จะ archive (UNUSED): %d บัญชี | พักไว้: %d บัญชี" % (
        len(MAP), len(ARCHIVE_UNUSED), len(HOLD_CODES)))

    # --- 0) สร้างบัญชีปลายทางใหม่ (ถ้ายังไม่มี) ------------------------------
    for code, meta in NEW_ACCOUNTS.items():
        existing = account_by_code(env, code, active_test=True)
        if existing:
            log("บัญชีปลายทาง %s มีอยู่แล้ว (id=%d) — ใช้ของเดิม" % (code, existing.id))
            continue
        if DRY_RUN:
            log("[DRY-RUN] จะสร้างบัญชีใหม่ %s (%s, %s)" % (
                code, meta['name'], meta['account_type']))
        else:
            acct = env['account.account'].sudo().create({
                'code': code,
                'name': meta['name'],
                'account_type': meta['account_type'],
                'company_ids': [(6, 0, env['res.company'].sudo().search([]).ids)],
            })
            log("สร้างบัญชีใหม่ %s (id=%d)" % (code, acct.id))

    # --- 1) หาบัญชีเดิมทุกตัว + รายงานธุรกรรมที่มีอยู่ -------------------------
    old_accounts = {}   # {account_id: code}  — เฉพาะที่ต้อง remap
    archive_sources = {}  # {account_id: code} — source ทั้งหมดที่จะ archive
    for old_code in MAP:
        acct = account_by_code(env, old_code, active_test=False)
        if not acct:
            log("!! ไม่พบบัญชีเดิม %s — ข้าม" % old_code)
            continue
        archive_sources[acct.id] = old_code
        if acct.active:
            old_accounts[acct.id] = old_code
    log("พบบัญชีเดิมที่จะ remap: %d/%d (active) | จะ archive source: %d" % (
        len(old_accounts), len(MAP), len(archive_sources)))

    # ธุรกรรมประวัติศาสตร์ของบัญชีที่ต้อง remap (ไม่ได้ถูกย้าย — เก็บไว้เป็นประวัติ)
    ml_counts = _move_line_counts(env, list(old_accounts))
    with_ml = sorted((archive_sources[a], n) for a, n in ml_counts.items() if n)
    if with_ml:
        log("บัญชีที่จะ remap ที่มี move line เดิม (ประวัติคงอยู่ ไม่ถูกย้าย): %s" % (
            ", ".join("%s=%d" % (c, n) for c, n in with_ml)))
    else:
        log("บัญชีที่จะ remap: ไม่มี move line เดิม")

    # ตรวจว่าบัญชีปลายทางมีจริงครบ
    missing_target = sorted({new for new in MAP.values()
                             if not account_by_code(env, new, active_test=True)})
    if missing_target:
        log("!! บัญชีปลายทางที่ยังไม่มี: %s" % ", ".join(missing_target))
    else:
        log("บัญชีปลายทางมีครบทุกตัว")

    # --- 2) สแกนการอ้างอิง ---------------------------------------------------
    hits = scan_references(env, old_accounts)

    # --- 3) รายงานผลที่จะทำ --------------------------------------------------
    ok_hits = [h for h in hits if h['model'] not in TRANSACTIONAL_MODELS]
    tx_hits = [h for h in hits if h['model'] in TRANSACTIONAL_MODELS]
    log("จุดอ้างอิง config ที่จะย้าย: %d จุด | ธุรกรรม (ข้าม): %d จุด" % (
        len(ok_hits), len(tx_hits)))
    for h in sorted(hits, key=lambda x: (x['old_code'], x['kind'], x['model'])):
        tag = " [ธุรกรรม-ข้าม]" if h['model'] in TRANSACTIONAL_MODELS else ""
        log("  %s%s" % (_describe(h), tag))
    if not hits:
        log("  (ไม่พบการอ้างอิงคงเหลือ)")

    remaining = sorted({h['old_code'] for h in ok_hits})
    log("บัญชีเดิมที่ยังมีจุดอ้างอิง (config): %s" % (
        ", ".join(remaining) if remaining else "—"))

    if DRY_RUN:
        log("จะ archive บัญชี source หลัง remap: %d ตัว" % len(archive_sources))
        log("จะ archive บัญชี UNUSED: %d ตัว" % len(ARCHIVE_UNUSED))
        log("พักไว้ (ต้องตัดสินใจ): %s" % ", ".join(HOLD_CODES))
        log("DRY-RUN เสร็จ — ยังไม่แก้ข้อมูล (ตั้ง OD19_REMAP_CONFIRM=1 เพื่อเขียนจริง)")
        return

    # --- 4) remap จริง -------------------------------------------------------
    done_fields = 0
    for h in ok_hits:
        new_rec = account_by_code(env, MAP[h['old_code']], active_test=True)
        if not new_rec:
            log("!! ไม่พบบัญชีปลายทาง %s สำหรับ %s — ข้าม" % (MAP[h['old_code']], h['old_code']))
            continue
        try:
            with env.cr.savepoint():
                _apply_hit(env, h, new_rec.id)
            done_fields += 1
        except Exception as exc:
            lines = str(exc).strip().splitlines()
            log("!! ย้ายไม่สำเร็จ %s.%s → %s: %s" % (
                h['model'], h['field'], MAP[h['old_code']], (lines[0] if lines else exc)[:180]))
    env.cr.commit()
    log("remap สำเร็จ %d/%d จุด" % (done_fields, len(ok_hits)))

    # --- 5) Archive บัญชี source (หลัง remap) --------------------------------
    if ARCHIVE_SOURCES:
        n, already, missing = archive_accounts(env, list(MAP.keys()), log_prefix="[source] ")
        env.cr.commit()
        log("archive source สำเร็จ %d | archive อยู่แล้ว %d | ไม่พบ %d" % (
            n, already, len(missing)))

    # --- 6) Archive บัญชี UNUSED --------------------------------------------
    n, already, missing = archive_accounts(env, ARCHIVE_UNUSED, log_prefix="[unused] ")
    env.cr.commit()
    log("archive UNUSED สำเร็จ %d | archive อยู่แล้ว %d | ไม่พบ %d" % (
        n, already, len(missing)))

    # --- 7) ตรวจสอบหลังทำ ----------------------------------------------------
    left = scan_references(env, old_accounts)
    left_ok = [h for h in left if h['model'] not in TRANSACTIONAL_MODELS]
    log("หลัง remap — จุดอ้างอิง config คงเหลือ: %d จุด" % len(left_ok))
    for h in left_ok:
        log("  คงเหลือ: %s" % _describe(h))
    still_active = [c for c in list(MAP.keys()) + ARCHIVE_UNUSED
                    if account_by_code(env, c, active_test=True)]
    log("บัญชี 6 หลักที่ยัง active คงเหลือ: %s" % (
        ", ".join(still_active) if still_active else "— (ครบทุกตัว)"))
    log("พักไว้ (ยัง active): %s" % ", ".join(
        c for c in HOLD_CODES if account_by_code(env, c, active_test=True)))
    log("เสร็จสิ้น (CONFIRM=1)")


main()
