# -*- coding: utf-8 -*-
r"""sim_replicate_stock_asset15 — replicate สต็อก (moves/value/lots) + สินทรัพย์ถาวร จาก Odoo 15 เข้า Odoo 19

เป้าหมาย
    จำลองสภาพแวดล้อม Odoo 19 เสมือนใช้งานจริง 5 ปี (2022–2026) ให้ตัวเลข "สินค้าคงเหลือ"
    และ "สินทรัพย์ถาวร" ตรงกับระบบเดิม (od15_stage) เพื่อออกรายงาน MIS/Jasper เทียบกันได้

หลักการสำคัญ (ข้อเท็จจริงเชิงประจักษ์จาก probe11–21)
    * Odoo 19 CE ตัด `stock.valuation.layer` (SVL) ออก → ใช้ `stock.move.value` (Monetary)
      + `product.value` แทน. มูลค่าต่อ move จึงยกลอกจาก SVL ของ od15 (Σ value ต่อ move)
    * od19 company/category = valuation 'periodic' → move ที่สร้างด้วยมือ **ไม่สร้าง GL**
      (กัน double-count กับ GL ที่ replicate ไปแล้วในขั้นอื่น)
    * `stock.move.state` เป็น Selection readonly (ไม่ computed) → **ต้องสร้างด้วย state='done'**
    * กลไก valuation trigger: สร้าง move line → `_update_stock_move_value()` → `_set_value()`
      recompute `value` ทับ → **ต้อง `move.write({'value': ...})` หลังสร้าง line เป็นลำดับสุดท้าย**
    * ต้นทุนสินค้า (fifo) = ผลรวม move.value ของ moves ฝั่ง IN → ต้องสอดคล้อง SVL ของ od15
      จึงตั้ง `product.category.property_cost_method = 'fifo'` (คง valuation = periodic)
    * สินทรัพย์: ใช้ OCA `account_asset_management` (`account.asset` / `.line` / `.profile`)
      บรรทัดค่าเสื่อมใช้ `init_entry=True` (คิดยอดแต่ **ไม่ลง GL**) + `type='depreciate'`
      ระวัง `create()` เรียก `_create_first_asset_line()` สร้างบรรทัด type='create' อัตโนมัติ
      (บรรทัด type='create' ไม่ถูกนับใน `_compute_depreciation` → ไม่กระทบมูลค่าสุทธิ)

วิธีรัน (จาก root โปรเจกต์ c:\odoo-dev\odoo19):
    Get-Content -LiteralPath .\migration\simulate\sim_replicate_stock_asset15.py -Raw |
        .\venv19\Scripts\python.exe .\odoo-bin shell -c .\odoo.conf `
        -d <odoo19_pdev|odoo19_puat|odoo19_hist> --no-http "--db-filter=^<odoo19_pdev|odoo19_puat|odoo19_hist>$"

ตัวแปรสภาพแวดล้อม
    MIG_DRY_RUN=1     ทดสอบโดยไม่เขียนจริง (สร้างใน savepoint แล้ว rollback)
    SA_PREFLIGHT=1    ตรวจความพร้อมเท่านั้น ไม่เขียน
    SA_RESET=1        ลบ move/line/lot/asset ที่ replicate ไว้เดิมก่อนเริ่ม
    SA_MODE           stock | asset | both (ค่าเริ่มต้น both)
    SA_TAG            prefix External ID ฝั่งสต็อก (ค่าเริ่มต้น st15rep)
    SA_ATAG           prefix External ID ฝั่งสินทรัพย์ (ค่าเริ่มต้น as15rep)
    SA_D1 / SA_D2     กรองช่วงวันที่ move (เว้นว่าง = ทั้งหมด)
    SA_LIMIT          จำกัดจำนวน move ที่ replicate (0 = ทั้งหมด)
    SA_BATCH          commit ทุกกี่ move (ค่าเริ่มต้น 200)
    SA_SET_FIFO       1 = ตั้ง property_cost_method='fifo' ให้ทุกหมวด (ค่าเริ่มต้น 1)
"""
import os
import sys

# --------------------------------------------------------------------------
# bootstrap migration/import (odoo shell ไม่มี __file__)
# --------------------------------------------------------------------------
def _bootstrap_import_dir():
    cand = os.environ.get('MIG_IMPORT_DIR')
    if cand and os.path.isfile(os.path.join(cand, 'common.py')):
        return os.path.abspath(cand)
    here = os.getcwd()
    for _ in range(6):
        guess = os.path.join(here, 'migration', 'import')
        if os.path.isfile(os.path.join(guess, 'common.py')):
            return guess
        parent = os.path.dirname(here)
        if parent == here:
            break
        here = parent
    raise RuntimeError("ไม่พบโฟลเดอร์ migration/import — กำหนด MIG_IMPORT_DIR")


_ID = _bootstrap_import_dir()
if _ID not in sys.path:
    sys.path.insert(0, _ID)

import common  # noqa: E402
import legacy  # noqa: E402


def _bootstrap_od15_env():
    """อ่านค่าการเชื่อมต่อฝั่ง od15 จาก odoo.conf (ห้ามฝัง credential ในคำสั่งรัน)."""
    if os.environ.get('OD15_PASSWORD'):
        return
    conf = os.path.join(os.getcwd(), 'odoo.conf')
    if not os.path.isfile(conf):
        return
    cfg = {}
    with open(conf, 'r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith(';') or line.startswith('[') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            cfg[k.strip()] = v.strip()
    os.environ.setdefault('OD15_HOST', cfg.get('db_host', 'localhost'))
    os.environ.setdefault('OD15_PORT', cfg.get('db_port', '5432'))
    os.environ.setdefault('OD15_USER', cfg.get('db_user', 'odoo'))
    if cfg.get('db_password'):
        os.environ['OD15_PASSWORD'] = cfg['db_password']


# --------------------------------------------------------------------------
# พารามิเตอร์
# --------------------------------------------------------------------------
MODE = os.environ.get('SA_MODE', 'both').strip().lower()
TAG = os.environ.get('SA_TAG', 'st15rep')
ATAG = os.environ.get('SA_ATAG', 'as15rep')
LIMIT = int(os.environ.get('SA_LIMIT', '0') or '0')
BATCH = int(os.environ.get('SA_BATCH', '200') or '200')
D1 = (os.environ.get('SA_D1') or '').strip() or None
D2 = (os.environ.get('SA_D2') or '').strip() or None
SET_FIFO = os.environ.get('SA_SET_FIFO', '1') == '1'

DO_STOCK = MODE in ('both', 'stock')
DO_ASSET = MODE in ('both', 'asset')

# สถานะสินทรัพย์เดิม -> สถานะของ OCA account.asset
ASSET_STATE_MAP = {'draft': 'draft', 'open': 'open', 'close': 'close'}
# รอบการคิดค่าเสื่อม (เดือนของระบบเดิม) -> ตัวเลือกรอบของ OCA
ASSET_METHOD_PERIOD = {1: 'month', 3: 'quarter', 12: 'year'}
# วิธีคิดเวลา ('eom' เป็นค่าที่ระบบเดิมกำหนดเอง) -> ตัวเลือกของ OCA
ASSET_METHOD_TIME = {'year': 'year', 'number': 'number', 'eom': 'year', 'end': 'year'}

# วันสิ้นปีที่ใช้ตรวจเทียบ (Gate 3)
YEAR_ENDS = ['2022-12-31', '2023-12-31', '2024-12-31', '2025-12-31', '2026-12-31']

# แคชอ้างอิง od19
_c = {}
# ตารางอ้างอิงจาก od15
_OD15_UOM_NAME = {}
_OD15_LOC = {}


def _xmlid_rec(model, legacy_id, key=None):
    xmlid = common.get_xmlid(model, key if key is not None else legacy_id)
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env[model].browse(rid) if rid else None  # noqa: F821


def _filter_fields(model, vals):
    """คืนเฉพาะฟิลด์ที่มีอยู่จริงในโมเดล (กันฟิลด์ที่ od19 เปลี่ยนชื่อ/ตัดออก)."""
    return {k: v for k, v in vals.items() if model._fields.get(k) is not None}


# --------------------------------------------------------------------------
# ตัวช่วยอ้างอิง od19
# --------------------------------------------------------------------------
def product19(tmpl_id):
    """od15 product_tmpl_id -> od19 product.product (variant แรกของ template)."""
    if not tmpl_id:
        return None
    k = ('pr', tmpl_id)
    if k in _c:
        return _c[k]
    t = _xmlid_rec('product.template', tmpl_id)
    r = None
    if t:
        r = env['product.product'].with_context(active_test=False).search(  # noqa: F821
            [('product_tmpl_id', '=', t.id)], limit=1)
    _c[k] = r
    return r


def uom19(legacy_id):
    if not legacy_id:
        return None
    k = ('u', legacy_id)
    if k in _c:
        return _c[k]
    name15 = _OD15_UOM_NAME.get(legacy_id)
    r = None
    if name15:
        r = env['uom.uom'].with_context(active_test=False).search(  # noqa: F821
            [('name', '=', name15)], limit=1)
    _c[k] = r
    return r


def _od19_loc(usage, company):
    """หา stock.location ของ od19 ตาม usage (company=True ต้องมีบริษัท / False ต้องไม่มี)."""
    dom = [('usage', '=', usage)]
    if company is True:
        dom.append(('company_id', '!=', False))
    elif company is False:
        dom.append(('company_id', '=', False))
    return env['stock.location'].search(dom, order='id', limit=1)  # noqa: F821


def location19(legacy_id):
    """od15 stock_location.id -> od19 stock.location (จับคู่ตาม usage)."""
    if not legacy_id:
        return None
    k = ('loc', legacy_id)
    if k in _c:
        return _c[k]
    info = _OD15_LOC.get(legacy_id)
    r = None
    if info:
        u = info['usage']
        comp = bool(info['company_id'])
        if u == 'transit':
            r = _od19_loc('transit', comp)
        elif u == 'internal':
            r = _od19_loc('internal', True)
        elif u == 'inventory':
            r = _od19_loc('inventory', True)
        elif u == 'production':
            r = _od19_loc('production', True)
        elif u == 'supplier':
            r = _od19_loc('supplier', False)
        elif u == 'customer':
            r = _od19_loc('customer', False)
        elif u == 'view':
            r = _od19_loc('view', None)
    _c[k] = r
    return r


def lot19(legacy_id):
    if not legacy_id:
        return None
    k = ('lot', legacy_id)
    if k in _c:
        return _c[k]
    r = _xmlid_rec('stock.lot', legacy_id, key='%s_%s' % (TAG, legacy_id))
    _c[k] = r
    return r


def _account(od15_code):
    """od15 account code -> od19 account.account (ผ่าน External ID)."""
    if not od15_code:
        return None
    xmlid = common.get_xmlid('account.account', od15_code)
    aid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env['account.account'].browse(aid) if aid else None  # noqa: F821


def _journal(code):
    if not code:
        return None
    return env['account.journal'].search(  # noqa: F821
        [('code', '=', code), ('company_id', '=', env.company.id)], limit=1)  # noqa: F821


# --------------------------------------------------------------------------
# ตารางอ้างอิงจาก od15
# --------------------------------------------------------------------------
def load_od15_lookups():
    for r in legacy.fetch_all("SELECT id, name FROM uom_uom"):
        _OD15_UOM_NAME[r['id']] = r['name']
    for r in legacy.fetch_all("SELECT id, usage, company_id FROM stock_location"):
        _OD15_LOC[r['id']] = r


# --------------------------------------------------------------------------
# ดึงข้อมูลจาก od15
# --------------------------------------------------------------------------
def _move_date_where(params):
    where = []
    if D1:
        where.append("m.date >= %(d1)s")
        params['d1'] = D1
    if D2:
        where.append("m.date <= %(d2)s")
        params['d2'] = D2
    return (" AND " + " AND ".join(where)) if where else ""


def fetch_moves():
    """done stock.move เรียงตามวัน (IN/OUT สลับกันตามเวลาจริง)."""
    params = {}
    w = _move_date_where(params)
    sql = (
        "SELECT m.id, m.product_id, pp.product_tmpl_id AS tmpl_id, m.product_uom, "
        "       m.product_uom_qty, m.location_id, m.location_dest_id, m.state, m.date, "
        "       m.price_unit, m.is_inventory, m.origin, m.reference "
        "FROM stock_move m LEFT JOIN product_product pp ON pp.id = m.product_id "
        "WHERE m.state = 'done'" + w + " ORDER BY m.date, m.id")
    rows = legacy.fetch_all(sql, params)
    if LIMIT > 0:
        rows = rows[:LIMIT]
    return rows


def fetch_move_lines(move_ids=None):
    """done stock.move.line จัดกลุ่มตาม move_id."""
    sql = (
        "SELECT ml.id, ml.move_id, ml.product_id, pp.product_tmpl_id AS tmpl_id, "
        "       ml.product_uom_id, ml.qty_done, ml.lot_id, ml.location_id, "
        "       ml.location_dest_id, ml.date, ml.price_unit "
        "FROM stock_move_line ml "
        "JOIN stock_move m ON m.id = ml.move_id "
        "LEFT JOIN product_product pp ON pp.id = ml.product_id "
        "WHERE m.state = 'done' ORDER BY ml.move_id, ml.id")
    rows = legacy.fetch_all(sql)
    grouped = {}
    for r in rows:
        grouped.setdefault(r['move_id'], []).append(r)
    return grouped


def fetch_move_values():
    """Σ value ของ SVL ต่อ move (มูลค่าที่ต้องยก)."""
    rows = legacy.fetch_all(
        "SELECT stock_move_id AS mid, sum(value) AS val "
        "FROM stock_valuation_layer WHERE stock_move_id IS NOT NULL GROUP BY stock_move_id")
    return {r['mid']: float(r['val'] or 0.0) for r in rows}


def fetch_lots():
    sql = (
        "SELECT l.id, l.name, l.ref, l.product_id, pp.product_tmpl_id AS tmpl_id, "
        "       l.company_id, l.expiration_date, l.use_date "
        "FROM stock_production_lot l "
        "LEFT JOIN product_product pp ON pp.id = l.product_id ORDER BY l.id")
    return legacy.fetch_all(sql)


def fetch_asset_categories():
    sql = (
        "SELECT c.id, c.name, c.method, c.method_number, c.method_period, c.method_time, "
        "       aa.code AS asset_code, ad.code AS depr_code, "
        "       ae.code AS exp_code, j.code AS journal_code "
        "FROM account_asset_category c "
        "LEFT JOIN account_account aa ON aa.id = c.account_asset_id "
        "LEFT JOIN account_account ad ON ad.id = c.account_depreciation_id "
        "LEFT JOIN account_account ae ON ae.id = c.account_depreciation_expense_id "
        "LEFT JOIN account_journal j ON j.id = c.journal_id "
        "ORDER BY c.id")
    return legacy.fetch_all(sql)


def fetch_assets():
    sql = (
        "SELECT a.id, a.name, a.code, a.category_id, a.state, a.date, a.value, "
        "       COALESCE(a.accumulated_depreciation_bf, 0) AS acc_dep_bf "
        "FROM account_asset_asset a ORDER BY a.id")
    return legacy.fetch_all(sql)


def fetch_asset_dep_lines():
    """บรรทัดค่าเสื่อมเดิมทั้งหมด จัดกลุ่มตาม asset_id (มีทั้ง posted/planned)."""
    sql = (
        "SELECT d.id, d.asset_id, d.name, d.amount, d.depreciation_date, d.move_check "
        "FROM account_asset_depreciation_line d ORDER BY d.asset_id, d.sequence, d.id")
    rows = legacy.fetch_all(sql)
    grouped = {}
    for r in rows:
        grouped.setdefault(r['asset_id'], []).append(r)
    return grouped


# --------------------------------------------------------------------------
# ขั้นตอน (0) ตั้ง cost method = fifo
# --------------------------------------------------------------------------
def enable_fifo():
    """ตั้ง property_cost_method='fifo' ให้ทุกหมวดสินค้า (คง valuation = periodic).

    จำเป็นเพื่อให้ `product.total_value` / `_run_fifo` ทำงานกับ move.value ที่ยกมา
    """
    cats = env['product.category'].search([])  # noqa: F821
    changed = 0
    for c in cats:
        if c.property_cost_method != 'fifo':
            c.property_cost_method = 'fifo'
            changed += 1
    common.log("ตั้ง property_cost_method='fifo': %d/%d หมวด" % (changed, len(cats)))


# --------------------------------------------------------------------------
# ขั้นตอน (1) replicate stock.lot
# --------------------------------------------------------------------------
def phase_lots():
    common.set_step('sa.lots')
    rows = fetch_lots()
    common.log("เริ่ม replicate stock.lot %d รายการ | DRY_RUN=%s | TAG=%s" % (len(rows), common.DRY_RUN, TAG))
    stats = common.Stats('sa.lots')
    warnings = {}
    imd = env['ir.model.data']  # noqa: F821
    Lot = env['stock.lot']  # noqa: F821
    for i, r in enumerate(rows, 1):
        key = '%s_%s' % (TAG, r['id'])
        xmlid = common.get_xmlid('stock.lot', key)
        if imd._xmlid_to_res_id(xmlid, raise_if_not_found=False):
            stats.skipped += 1
            continue
        prod = product19(r['tmpl_id'])
        if not prod:
            stats.skipped += 1
            warnings['no-product'] = warnings.get('no-product', 0) + 1
            continue
        try:
            with env.cr.savepoint():  # noqa: F821
                vals = {
                    'name': (r['name'] or '/')[:255],
                    'ref': r['ref'] or False,
                    'product_id': prod.id,
                    'company_id': env.company.id,  # noqa: F821
                }
                if Lot._fields.get('expiration_date') and r['expiration_date']:
                    vals['expiration_date'] = r['expiration_date']
                if common.DRY_RUN:
                    stats.created += 1
                    raise _Rollback()
                lot = Lot.create(_filter_fields(Lot, vals))
                imd._update_xmlids(
                    [{'xml_id': xmlid, 'record': lot, 'noupdate': True}], update=True)
                stats.created += 1
        except _Rollback:
            pass
        except Exception as exc:  # noqa: BLE001
            stats.error += 1
            warnings['EXC'] = warnings.get('EXC', 0) + 1
            common.log("ล้มเหลว [stock.lot] %s: %s" % (r['name'], str(exc).splitlines()[0]))
            if os.environ.get('SA_TRACE') == '1':
                import traceback as _tb
                common.log(_tb.format_exc())
        if not common.DRY_RUN and BATCH and i % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("... lots %d/%d | %s" % (i, len(rows), stats.summary()))
    if not common.DRY_RUN:
        env.cr.commit()  # noqa: F821
    common.log("replicate [stock.lot]: %s" % stats.summary())
    if warnings:
        common.log("คำเตือน [stock.lot]: %s" % warnings)
    return stats


# --------------------------------------------------------------------------
# ขั้นตอน (2) replicate stock.move + stock.move.line
# --------------------------------------------------------------------------
def build_move(rec, lines, val, warns):
    prod = product19(rec['tmpl_id'])
    if not prod:
        warns.append('no-product:tmpl=%s' % rec['tmpl_id'])
        return 'no-product'
    src = location19(rec['location_id'])
    dst = location19(rec['location_dest_id'])
    if not src or not dst:
        warns.append('no-location')
        return 'no-location'
    uom = uom19(rec['product_uom']) or prod.uom_id

    mv_vals = {
        'origin': rec['origin'] or False,
        'product_id': prod.id,
        'product_uom_qty': float(rec['product_uom_qty'] or 0.0),
        'product_uom': uom.id,
        'location_id': src.id,
        'location_dest_id': dst.id,
        'state': 'done',
        'picked': True,
        'company_id': env.company.id,  # noqa: F821
        'date': rec['date'],
        'price_unit': float(rec['price_unit'] or 0.0),
        'is_inventory': bool(rec['is_inventory']),
        'value': val,
    }
    Move = env['stock.move']  # noqa: F821
    move = Move.create(_filter_fields(Move, mv_vals))

    # ---- บรรทัดเคลื่อนไหว ----
    for ml in lines:
        qty = float(ml['qty_done'] or 0.0)
        if qty == 0:
            # od19: stock.move.line.create() สำหรับ move state='done' จะเรียก
            # stock.quant._update_available_quantity(-quantity) แล้ว raise
            # ValidationError('Quantity or Reserved Quantity should be set.')
            # เมื่อ quantity=0 → ข้ามบรรทัดที่ไม่มีปริมาณ (SVL ของบรรทัดเหล่านี้ = 0
            # จึงไม่กระทบมูลค่าสต็อก)
            warns.append('zero-line')
            continue
        lsrc = location19(ml['location_id']) or src
        ldst = location19(ml['location_dest_id']) or dst
        luom = uom19(ml['product_uom_id']) or uom
        mlv = {
            'move_id': move.id,
            'product_id': prod.id,
            'product_uom_id': luom.id,
            'quantity': qty,
            'location_id': lsrc.id,
            'location_dest_id': ldst.id,
            'company_id': env.company.id,  # noqa: F821
            'picked': True,
            'date': ml['date'] or rec['date'],
        }
        if ml['lot_id']:
            lot = lot19(ml['lot_id'])
            if lot:
                mlv['lot_id'] = lot.id
            else:
                warns.append('no-lot')
        env['stock.move.line'].create(  # noqa: F821
            _filter_fields(env['stock.move.line'], mlv))  # noqa: F821

    # ---- เขียนมูลค่าทับ "หลัง" สร้าง line เสมอ (กันถูก recompute เป็น 0/std_price) ----
    move.invalidate_recordset()
    if abs((move.value or 0.0) - val) > 1e-6:
        move.write({'value': val})
    return move


def phase_moves():
    common.set_step('sa.moves')
    moves = fetch_moves()
    lines = fetch_move_lines()
    vals_by_move = fetch_move_values()
    total = len(moves)
    common.log("เริ่ม replicate stock.move %d รายการ | DRY_RUN=%s | TAG=%s" % (total, common.DRY_RUN, TAG))
    stats = common.Stats('sa.moves')
    warnings = {}
    imd = env['ir.model.data']  # noqa: F821
    for i, rec in enumerate(moves, 1):
        key = '%s_%s' % (TAG, rec['id'])
        xmlid = common.get_xmlid('stock.move', key)
        if imd._xmlid_to_res_id(xmlid, raise_if_not_found=False):
            stats.skipped += 1
        else:
            try:
                with env.cr.savepoint():  # noqa: F821
                    warns = []
                    svl = vals_by_move.get(rec['id'], 0.0)
                    val = abs(round(svl, 2))  # od19 เก็บค่าเป็นบวก (ทั้งฝั่งเข้า/ออก)
                    res = build_move(rec, lines.get(rec['id'], []), val, warns)
                    if isinstance(res, str):
                        stats.error += 1
                        warnings[res] = warnings.get(res, 0) + 1
                        raise _Rollback()
                    for w in warns:
                        warnings[w.split(':')[0]] = warnings.get(w.split(':')[0], 0) + 1
                    if common.DRY_RUN:
                        stats.created += 1
                        raise _Rollback()
                    imd._update_xmlids(
                        [{'xml_id': xmlid, 'record': res, 'noupdate': True}], update=True)
                    stats.created += 1
            except _Rollback:
                pass
            except Exception as exc:  # noqa: BLE001
                stats.error += 1
                warnings['EXC'] = warnings.get('EXC', 0) + 1
                common.log("ล้มเหลว [stock.move] id=%s: %s" % (rec['id'], str(exc).splitlines()[0]))
                if os.environ.get('SA_TRACE') == '1':
                    import traceback as _tb
                    common.log(_tb.format_exc())
        if not common.DRY_RUN and BATCH and i % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("... moves %d/%d | %s" % (i, total, stats.summary()))
        elif i % 1000 == 0:
            common.log("... moves %d/%d | %s" % (i, total, stats.summary()))
    if not common.DRY_RUN:
        env.cr.commit()  # noqa: F821
    common.log("replicate [stock.move]: %s" % stats.summary())
    if warnings:
        common.log("คำเตือน [stock.move]: %s" % warnings)
    return stats


def refresh_standard_prices():
    """คำนวณ standard_price ใหม่จาก move.value ที่ยกมา (fifo: total_value/qty_available)."""
    common.set_step('sa.std_price')
    Products = env['product.product']  # noqa: F821
    ids = set()
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', 'stock.move'),
                         ('name', 'like', '%s_%%' % TAG)])
    moves = env['stock.move'].browse([x.res_id for x in xmlids])  # noqa: F821
    ids = set(moves.mapped('product_id').ids)
    prods = Products.browse(list(ids))
    if common.DRY_RUN:
        common.log("[DRY-RUN] จะคำนวณ standard_price ให้ %d สินค้า" % len(prods))
        return
    try:
        prods._update_standard_price()
        env.cr.commit()  # noqa: F821
        common.log("คำนวณ standard_price ใหม่: %d สินค้า" % len(prods))
    except Exception as exc:  # noqa: BLE001
        common.log("คำเตือน: คำนวณ standard_price ล้มเหลว: %s" % str(exc).splitlines()[0])


# --------------------------------------------------------------------------
# ขั้นตอน (3) replicate สินทรัพย์ถาวร
# --------------------------------------------------------------------------
def _purge_asset_seed(stats):
    """ล้างข้อมูลตัวอย่าง (seed) account.asset / .profile ก่อนนำเข้า."""
    imd = env['ir.model.data']  # noqa: F821

    def imported_ids(model):
        return set(imd.search(
            [('model', '=', model), ('module', '=', common.MODULE_PREFIX)]
        ).mapped('res_id'))

    Asset = env['account.asset'].with_context(  # noqa: F821
        active_test=False, _force_unlink=True)
    seed_assets = Asset.search([('id', 'not in', list(imported_ids('account.asset')))])
    if seed_assets:
        seed_assets.unlink()
        common.log("ล้างข้อมูลตัวอย่างสินทรัพย์: %d รายการ" % len(seed_assets))

    Profile = env['account.asset.profile'].with_context(  # noqa: F821
        active_test=False, _force_unlink=True)
    seed_profiles = Profile.search(
        [('id', 'not in', list(imported_ids('account.asset.profile')))])
    if seed_profiles:
        seed_profiles.unlink()
        common.log("ล้างข้อมูลตัวอย่างแผนผังสินทรัพย์: %d รายการ" % len(seed_profiles))


def _sync_asset_profiles(stats):
    """สร้าง account.asset.profile จากหมวดหมู่สินทรัพย์เดิม (7 หมวด)."""
    profiles = {}
    for cat in fetch_asset_categories():
        asset_acc = _account(cat['asset_code'])
        depr_acc = _account(cat['depr_code'])
        exp_acc = _account(cat['exp_code'])
        journal = _journal(cat['journal_code'] or '')
        if not (asset_acc and depr_acc and exp_acc and journal):
            common.log("คำเตือน: หมวดหมู่สินทรัพย์ '%s' (id=%s) จับคู่บัญชี/สมุดรายวันไม่ครบ — ข้าม"
                       % (cat['name'], cat['id']))
            stats.error += 1
            continue
        try:
            period = ASSET_METHOD_PERIOD.get(int(cat['method_period'] or 0), 'month')
        except (TypeError, ValueError):
            period = 'month'
        vals = {
            'name': (cat['name'] or '').strip() or ('Category %s' % cat['id']),
            'account_asset_id': asset_acc.id,
            'account_depreciation_id': depr_acc.id,
            'account_expense_depreciation_id': exp_acc.id,
            'journal_id': journal.id,
            'method': cat['method'] or 'linear',
            'method_number': int(cat['method_number'] or 5),
            'method_period': period,
            'method_time': ASSET_METHOD_TIME.get(cat['method_time'] or 'year', 'year'),
            'prorata': True,
            'company_id': env.company.id,  # noqa: F821
        }
        key = '%s_cat_%s' % (ATAG, cat['id'])
        xmlid = common.get_xmlid('account.asset.profile', key)
        imd = env['ir.model.data']  # noqa: F821
        existing = imd._xmlid_to_res_id(xmlid, raise_if_not_found=False)
        Profile = env['account.asset.profile']  # noqa: F821
        if existing:
            rec = Profile.browse(existing)
            rec.write(_filter_fields(Profile, vals))
            stats.updated += 1
        else:
            if common.DRY_RUN:
                stats.skipped += 1
                profiles[cat['id']] = None
                continue
            rec = Profile.create(_filter_fields(Profile, vals))
            imd._update_xmlids(
                [{'xml_id': xmlid, 'record': rec, 'noupdate': True}], update=True)
            stats.created += 1
        profiles[cat['id']] = rec
    return profiles


def replicate_assets():
    common.set_step('sa.assets')
    if common.DRY_RUN:
        rows = fetch_assets()
        total = sum(float(r['value'] or 0.0) for r in rows)
        common.log("[DRY-RUN] สินทรัพย์: %d รายการ | มูลค่าทะเบียน=%.2f" % (len(rows), total))
        return
    _purge_asset_seed(common.Stats('sa.asset_purge'))
    stats = common.Stats('sa.assets')
    profiles = _sync_asset_profiles(stats)
    rows = fetch_assets()
    dep_map = fetch_asset_dep_lines()
    imd = env['ir.model.data']  # noqa: F821
    Asset = env['account.asset']  # noqa: F821
    Line = env['account.asset.line']  # noqa: F821
    total = 0.0
    line_count = 0
    for row in rows:
        profile = profiles.get(row['category_id'])
        if not profile:
            stats.error += 1
            common.log("คำเตือน: ไม่พบแผนผังสินทรัพย์สำหรับหมวดหมู่เดิม id=%s" % row['category_id'])
            continue
        key = '%s_%s' % (ATAG, row['id'])
        xmlid = common.get_xmlid('account.asset', key)
        if imd._xmlid_to_res_id(xmlid, raise_if_not_found=False):
            stats.skipped += 1
            continue
        value = float(row['value'] or 0.0)
        vals = {
            'name': (row['name'] or '').strip() or ('Asset %s' % row['id']),
            'code': (row['code'] or '').strip()[:32] or False,
            'purchase_value': value,
            'salvage_value': 0.0,
            'date_start': row['date'],
            'profile_id': profile.id,
            'company_id': env.company.id,  # noqa: F821
            'state': ASSET_STATE_MAP.get(row['state'], 'draft'),
        }
        try:
            with env.cr.savepoint():  # noqa: F821
                asset = Asset.create(_filter_fields(Asset, vals))
                # ค่าเสื่อมยกมา (accumulated_depreciation_bf) — คิดยอดไม่ลง GL
                bf = round(float(row['acc_dep_bf'] or 0.0), 2)
                if bf > 0:
                    Line.create({
                        'asset_id': asset.id, 'name': 'ยกมา', 'amount': bf,
                        'line_date': row['date'], 'init_entry': True, 'type': 'depreciate',
                    })
                    line_count += 1
                # บรรทัดค่าเสื่อมที่ลงบัญชีแล้ว (move_check) ตามวันจริง
                for d in dep_map.get(row['id'], []):
                    if not d['move_check']:
                        continue
                    amt = round(float(d['amount'] or 0.0), 2)
                    if amt == 0:
                        continue
                    Line.create({
                        'asset_id': asset.id,
                        'name': (d['name'] or '')[:255] or 'ค่าเสื่อม',
                        'amount': amt,
                        'line_date': d['depreciation_date'],
                        'init_entry': True,
                        'type': 'depreciate',
                    })
                    line_count += 1
                imd._update_xmlids(
                    [{'xml_id': xmlid, 'record': asset, 'noupdate': True}], update=True)
                stats.created += 1
                total += value
        except Exception as exc:  # noqa: BLE001
            stats.error += 1
            common.log("ผิดพลาด: สินทรัพย์ id=%s ('%s'): %s"
                       % (row['id'], row['name'], str(exc).splitlines()[0]))
            if os.environ.get('SA_TRACE') == '1':
                import traceback as _tb
                common.log(_tb.format_exc())
    env.cr.commit()  # noqa: F821
    common.log("สินทรัพย์: %s | บรรทัดค่าเสื่อม %d | มูลค่าทะเบียน=%.2f"
               % (stats.summary(), line_count, total))


# --------------------------------------------------------------------------
# Reset
# --------------------------------------------------------------------------
class _Rollback(Exception):
    pass


def phase_reset():
    """ลบข้อมูลที่ replicate ไว้เดิม (best-effort)

    ข้อจำกัดของ od19: `stock.move.line` state='done' มี @api.ondelete ห้ามลบผ่าน ORM
    และ `stock.lot` ถูกอ้างโดย stock.quant (FK) — ดังนั้น reset ฝั่งสต็อกจึงมักลบไม่ได้
    ทุกขั้นตอนห่อด้วย savepoint เพื่อไม่ให้ error ระดับ SQL abort transaction ทั้งก้อน
    และพึ่ง idempotency ของ xmlid ในการรันซ้ำ (สร้างเฉพาะส่วนที่ยังไม่มี)
    """
    common.set_step('sa.reset')
    imd = env['ir.model.data']  # noqa: F821
    # สต็อก: ลบ line ก่อน move จากนั้น lot
    for model in ('stock.move.line', 'stock.move', 'stock.lot'):
        xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                             ('model', '=', model),
                             ('name', 'like', '%s_%%' % TAG)])
        recs = env[model].browse([x.res_id for x in xmlids])  # noqa: F821
        n = len(recs)
        if not n:
            continue
        try:
            with env.cr.savepoint():  # noqa: F821
                recs.unlink()
                imd.browse(xmlids.ids).unlink()
            common.log("reset: [%s] ลบแล้ว %d รายการ" % (model, n))
        except Exception as exc:  # noqa: BLE001
            common.log("reset: [%s] ลบไม่สำเร็จ: %s" % (model, str(exc).splitlines()[0]))
    # สินทรัพย์
    for model in ('account.asset', 'account.asset.profile'):
        xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                             ('model', '=', model),
                             ('name', 'like', '%s_%%' % ATAG)])
        recs = env[model].with_context(  # noqa: F821
            active_test=False, _force_unlink=True).browse([x.res_id for x in xmlids])
        n = len(recs)
        if not n:
            continue
        try:
            with env.cr.savepoint():  # noqa: F821
                recs.unlink()
                imd.browse(xmlids.ids).unlink()
            common.log("reset: [%s] ลบแล้ว %d รายการ" % (model, n))
        except Exception as exc:  # noqa: BLE001
            common.log("reset: [%s] ลบไม่สำเร็จ: %s" % (model, str(exc).splitlines()[0]))


# --------------------------------------------------------------------------
# Preflight
# --------------------------------------------------------------------------
def preflight():
    common.set_step('sa.preflight')
    common.log("ตรวจความพร้อม | MODE=%s | ช่วง %s..%s" % (MODE, D1 or 'ทั้ง', D2 or 'ทั้งหมด'))
    moves = fetch_moves()
    lines = fetch_move_lines()
    vals_by_move = fetch_move_values()
    miss_prod = miss_uom = miss_loc = 0
    with_svl = 0
    tot_val = 0.0
    for m in moves:
        if not product19(m['tmpl_id']):
            miss_prod += 1
        if not uom19(m['product_uom']):
            miss_uom += 1
        if not location19(m['location_id']) or not location19(m['location_dest_id']):
            miss_loc += 1
        if abs(vals_by_move.get(m['id'], 0.0)) > 1e-9:
            with_svl += 1
            tot_val += abs(vals_by_move.get(m['id'], 0.0))
    common.log("  stock.move (done) = %d | มี SVL = %d | มูลค่ารวม(abs) = %.2f"
               % (len(moves), with_svl, tot_val))
    common.log("  product ไม่เจอ %d | uom ไม่เจอ %d | location ไม่เจอ %d"
               % (miss_prod, miss_uom, miss_loc))
    miss_lot_prod = 0
    lots = fetch_lots()
    for r in lots:
        if not product19(r['tmpl_id']):
            miss_lot_prod += 1
    common.log("  stock.lot = %d | product ไม่เจอ %d | move.line = %d"
               % (len(lots), miss_lot_prod, sum(len(v) for v in lines.values())))
    # สินทรัพย์
    cats = fetch_asset_categories()
    assets = fetch_assets()
    deps = fetch_asset_dep_lines()
    n_dep = sum(len(v) for v in deps.values())
    n_dep_posted = sum(1 for v in deps.values() for d in v if d['move_check'])
    common.log("  asset.category = %d | asset = %d | dep line = %d (posted %d)"
               % (len(cats), len(assets), n_dep, n_dep_posted))
    common.log("  preflight เสร็จสิ้น")


# --------------------------------------------------------------------------
# Verify — เทียบสต็อก od15 vs od19 ต่อปี
# --------------------------------------------------------------------------
def verify_stock():
    common.set_step('sa.verify.stock')
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', 'stock.move'),
                         ('name', 'like', '%s_%%' % TAG)])
    mv = env['stock.move'].browse([x.res_id for x in xmlids])  # noqa: F821
    # od15 ต่อปี — เทียบแบบเดียวกับที่ od19 "เก็บได้จริง"
    #   * od19 CE ไม่มี stock.valuation.layer: เก็บ value = |Σ_SVL value| ต่อ move
    #     (net ต่อ move ไม่ใช่ Σ|per-SVL| ซึ่งจะต่างกันเมื่อ move เดียวมี SVL หลายใบ sign ผสม)
    #   * จำนวน: นับเฉพาะ move ที่ map สินค้าเข้า od19 ได้ (move ที่ map ไม่ได้จะไม่ถูกสร้าง)
    net_by_move = {}
    for r in legacy.fetch_all(
            "SELECT stock_move_id AS mid, sum(value) AS v "
            "FROM stock_valuation_layer WHERE stock_move_id IS NOT NULL GROUP BY stock_move_id"):
        net_by_move[r['mid']] = float(r['v'] or 0.0)
    exp = {}
    n_unmappable = 0
    for r in legacy.fetch_all(
            "SELECT m.id, pp.product_tmpl_id AS tmpl_id, to_char(m.date,'YYYY') AS yr "
            "FROM stock_move m LEFT JOIN product_product pp ON pp.id = m.product_id "
            "WHERE m.state='done'"):
        if not product19(r['tmpl_id']):
            n_unmappable += 1
            continue
        e = exp.setdefault(r['yr'], {'n': 0, 'v': 0.0})
        e['n'] += 1
        e['v'] += abs(net_by_move.get(r['id'], 0.0))
    # od19 ต่อปี
    got = {}
    for m in mv.read(['date', 'value']):
        yr = str(m['date'])[:4]
        g = got.setdefault(yr, {'n': 0, 'v': 0.0})
        g['n'] += 1
        g['v'] += abs(m['value'] or 0.0)
    common.log("เทียบ stock.move ต่อปี (จำนวน / มูลค่า = Σ_moves |Σ_SVL value|)")
    bad = 0
    for yr in sorted(set(exp) | set(got)):
        e = exp.get(yr, {'n': 0, 'v': 0.0})
        g = got.get(yr, {'n': 0, 'v': 0.0})
        flag = '' if (e['n'] == g['n'] and abs(e['v'] - g['v']) < 1.0) else '  <-- ต่าง'
        if flag:
            bad += 1
        common.log("  %s จำนวน od15=%5d od19=%5d | มูลค่า od15=%15.2f od19=%15.2f%s"
                   % (yr, e['n'], g['n'], e['v'], g['v'], flag))
    common.log("  move ที่ map สินค้าไม่ได้ (ยกเว้นออกจาก expected): %d" % n_unmappable)
    common.log("  สรุป stock.move: รายการต่าง %d" % bad)
    common.log("  stock.lot: od15=%d od19=%d"
               % (len(fetch_lots()),
                  len(imd.search([('module', '=', common.MODULE_PREFIX),
                                  ('model', '=', 'stock.lot'),
                                  ('name', 'like', '%s_%%' % TAG)]))))


# --------------------------------------------------------------------------
# Verify — เทียบมูลค่าสุทธิสินทรัพย์ (NBV) ต่อปี
# --------------------------------------------------------------------------
def _od15_asset_nbv(date):
    # นับ bf แบบ "ตามวันจริง" — หักเฉพาะสินทรัพย์ที่เริ่มใช้แล้ว (a.date <= จุดตัดยอด)
    # ตรงกับฝั่ง od19 ที่วางบรรทัดยกมาด้วย line_date = วันเริ่มของสินทรัพย์
    r = legacy.fetch_one(
        "SELECT sum(a.value) AS pv, "
        "       sum(CASE WHEN a.date <= %(d)s THEN COALESCE(a.accumulated_depreciation_bf,0) ELSE 0 END) AS bf, "
        "       sum(COALESCE((SELECT sum(d.amount) FROM account_asset_depreciation_line d "
        "            WHERE d.asset_id=a.id AND d.move_check AND d.depreciation_date <= %(d)s),0)) AS dep "
        "FROM account_asset_asset a WHERE a.state IN ('open','close')", {'d': date})
    pv = float(r['pv'] or 0.0)
    bf = float(r['bf'] or 0.0)
    dep = float(r['dep'] or 0.0)
    return pv - bf - dep


def verify_assets():
    common.set_step('sa.verify.asset')
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', 'account.asset'),
                         ('name', 'like', '%s_%%' % ATAG)])
    assets = env['account.asset'].browse([x.res_id for x in xmlids])  # noqa: F821
    lines = env['account.asset.line'].search(  # noqa: F821
        [('asset_id', 'in', assets.ids),
         ('type', 'in', ('depreciate', 'remove'))])
    common.log("เทียบมูลค่าสุทธิสินทรัพย์ (NBV) ณ วันสิ้นปี")
    bad = 0
    for d in YEAR_ENDS:
        exp = _od15_asset_nbv(d)
        got = 0.0
        for a in assets:
            if a.state not in ('open', 'close'):
                continue
            dep = sum(l.amount for l in lines
                      if l.asset_id.id == a.id and str(l.line_date) <= d)
            got += (a.purchase_value or 0.0) - dep
        flag = '' if abs(exp - got) < 1.0 else '  <-- ต่าง'
        if flag:
            bad += 1
        common.log("  %s od15=%15.2f od19=%15.2f%s" % (d, exp, got, flag))
    common.log("  สรุปสินทรัพย์: รายการต่าง %d" % bad)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    load_od15_lookups()
    common.log("sim_replicate_stock_asset15: เริ่ม | MODE=%s | DRY_RUN=%s | บริษัท %s"
               % (MODE, common.DRY_RUN, env.company.name))  # noqa: F821

    if os.environ.get('SA_PREFLIGHT') == '1':
        preflight()
        return

    if os.environ.get('SA_RESET') == '1' and not common.DRY_RUN:
        phase_reset()
        env.cr.commit()  # noqa: F821

    if DO_STOCK:
        if SET_FIFO:
            enable_fifo()
        phase_lots()
        phase_moves()
        refresh_standard_prices()
        verify_stock()
    if DO_ASSET:
        replicate_assets()
        verify_assets()
    common.log("sim_replicate_stock_asset15: เสร็จสิ้น")


main()
