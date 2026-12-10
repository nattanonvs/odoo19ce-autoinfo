# -*- coding: utf-8 -*-
r"""Probe (READ-ONLY / dry-run): จับคู่ stock.quant ฝั่ง od15 ที่ผูก Bring Forward (BF#6)
เข้ากับ stock.quant ฝั่ง od19 ด้วย "natural key" = (product + location + lot + quantity)

เหตุผล: quant ฝั่ง od19 เกิดอัตโนมัติจาก stock.move.line.create() จึงไม่มี External ID
ทำให้จับคู่ผ่าน xmlid ไม่ได้ (นั่นคือเหตุผลที่ od19_bf_id = 0) ต้องใช้ natural key แทน

สคริปต์นี้ไม่เขียนข้อมูลใด ๆ (odoo shell rollback โดยปริยาย) — ใช้ประเมินว่า
ถ้าลงมือผูกจริง จะ map เจอกี่รายการจากทั้งหมด
"""
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

TAG = os.environ.get('SA_TAG', 'st15rep')


def _xmlid_rec(model, legacy_id):
    xmlid = common.get_xmlid(model, legacy_id)
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env[model].browse(rid) if rid else None  # noqa: F821


# --------------------------------------------------------------------------
# ฝั่ง od15
# --------------------------------------------------------------------------
print('=' * 78)
print('od15: Bring Forward + stock_quant ที่ผูกไว้')
print('=' * 78)
bf = legacy.fetch_one(
    "SELECT id, doc_no, date, state, journal_id, move_id "
    "FROM dtr_bring_forward ORDER BY id")
print('  BF =', bf)
if not bf:
    raise SystemExit('ไม่พบ dtr_bring_forward ฝั่ง od15')
BF_SRC = bf['id']

q15 = legacy.fetch_all(
    "SELECT q.id, q.product_id, pp.product_tmpl_id AS tmpl_id, q.location_id, "
    "       sl.usage AS usage, sl.complete_name AS loc_name, q.lot_id, q.quantity "
    "FROM stock_quant q "
    "JOIN stock_location sl ON sl.id = q.location_id "
    "LEFT JOIN product_product pp ON pp.id = q.product_id "
    "WHERE q.dtr_bring_forward_id = %(b)s ORDER BY q.id", {'b': BF_SRC})
print('  od15 quant ที่ผูก BF = %d รายการ' % len(q15))
by_usage = Counter(r['usage'] for r in q15)
print('  แยกตาม usage:', dict(by_usage))
print('  lot_id ที่ไม่ว่าง = %d | product ที่ map tmpl ได้ = %d'
      % (sum(1 for r in q15 if r['lot_id']),
         sum(1 for r in q15 if r['tmpl_id'])))

# --------------------------------------------------------------------------
# ฝั่ง od19
# --------------------------------------------------------------------------
print()
print('=' * 78)
print('od19: stock.quant ปัจจุบัน')
print('=' * 78)
cr = env.cr  # noqa: F821


def sql(query, params=None):
    cr.execute(query, params or ())
    cols = [d.name for d in cr.description]
    return [dict(zip(cols, row)) for row in cr.fetchall()]


linked19 = sql("SELECT count(*) AS n FROM stock_quant WHERE od19_bf_id IS NOT NULL")[0]['n']
print('  quant ที่ผูก od19_bf_id แล้ว = %d' % linked19)
bf19 = sql(
    "SELECT id, doc_no, date, state, mode, date_from, date_to, journal_id, move_id "
    "FROM od19_bring_forward ORDER BY id")
print('  od19.bring.forward = %d ใบ' % len(bf19))
for b in bf19:
    print('    ', b)

print()
print('  -- จำนวนเอกสารที่ link เข้า BF (od15 เทียบ od19) --')
od15_links = {
    'account.move.customer': "account_move.dtr_customer_bring_forward_id",
    'account.move.vendor': "account_move.dtr_vendor_bring_forward_id",
    'account.move.cust_cn': "account_move.dtr_customer_cn_bring_forward_id",
    'account.move.cust_dn': "account_move.dtr_customer_dn_bring_forward_id",
    'account.move.vendor_cn': "account_move.dtr_vendor_cn_bring_forward_id",
    'account.payment': "account_payment.dtr_bring_forward_id",
    'account.payment.receipt': "account_payment.dtr_receipt_bring_forward_id",
    'account.asset': "account_asset_asset.dtr_bring_forward_id",
    'stock.move': "stock_move.dtr_bring_forward_id",
    'stock.quant': "stock_quant.dtr_bring_forward_id",
}
n15 = {}
for label, expr in od15_links.items():
    tbl, col = expr.split('.')
    n15[label] = legacy.fetch_one(
        "SELECT count(*) AS n FROM %s WHERE %s IS NOT NULL" % (tbl, col))['n']
od19_links = {
    'account.move.customer': 'od19_customer_bf_id',
    'account.move.vendor': 'od19_vendor_bf_id',
    'account.move.cust_cn': 'od19_customer_cn_bf_id',
    'account.move.cust_dn': 'od19_customer_dn_bf_id',
    'account.move.vendor_cn': 'od19_vendor_cn_bf_id',
    'account.payment': 'od19_bf_id',
    'account.payment.receipt': 'od19_receipt_bf_id',
    'account.asset': 'od19_bf_id',
    'stock.move': 'od19_bf_id',
    'stock.quant': 'od19_bf_id',
}
tbl19_map = {
    'account.move.customer': 'account_move',
    'account.move.vendor': 'account_move',
    'account.move.cust_cn': 'account_move',
    'account.move.cust_dn': 'account_move',
    'account.move.vendor_cn': 'account_move',
    'account.payment': 'account_payment',
    'account.payment.receipt': 'account_payment',
    'account.asset': 'account_asset',
    'stock.move': 'stock_move',
    'stock.quant': 'stock_quant',
}
for label in od15_links:
    n19 = sql("SELECT count(*) AS n FROM %s WHERE %s IS NOT NULL"
              % (tbl19_map[label], od19_links[label]))[0]['n']
    print('    %-26s od15=%-6d od19=%d' % (label, n15[label], n19))

q19 = sql("SELECT id, product_id, location_id, lot_id, quantity FROM stock_quant")
print('  stock.quant ทั้งหมด = %d รายการ' % len(q19))

# --------------------------------------------------------------------------
# ตัวแปลง natural key  od15 -> od19
# --------------------------------------------------------------------------
_loc_cache = {}
_prod_cache = {}
_lot_cache = {}


def od19_loc(usage):
    if usage not in _loc_cache:
        if usage in ('internal', 'inventory', 'production'):
            dom = [('usage', '=', usage), ('company_id', '!=', False)]
        elif usage in ('supplier', 'customer'):
            dom = [('usage', '=', usage), ('company_id', '=', False)]
        else:
            dom = [('usage', '=', usage)]
        _loc_cache[usage] = env['stock.location'].search(dom, order='id', limit=1)  # noqa: F821
    return _loc_cache[usage]


def od19_product(tmpl_id):
    if not tmpl_id:
        return None
    if tmpl_id not in _prod_cache:
        t = _xmlid_rec('product.template', tmpl_id)
        _prod_cache[tmpl_id] = (
            env['product.product'].with_context(active_test=False).search(  # noqa: F821
                [('product_tmpl_id', '=', t.id)], limit=1) if t else None)
    return _prod_cache[tmpl_id]


def od19_lot(lot15_id):
    if not lot15_id:
        return None
    if lot15_id not in _lot_cache:
        _lot_cache[lot15_id] = _xmlid_rec('stock.lot', '%s_%s' % (TAG, lot15_id))
    return _lot_cache[lot15_id]


# --------------------------------------------------------------------------
# สร้าง index ของ od19 quant: key = (product_id, location_id, lot_id)
# --------------------------------------------------------------------------
idx19 = defaultdict(list)
for r in q19:
    idx19[(r['product_id'], r['location_id'], r['lot_id'] or False)].append(r)

# --------------------------------------------------------------------------
# จับคู่
# --------------------------------------------------------------------------
reason = Counter()
groups = defaultdict(lambda: {'qty15': 0.0, 'n15': 0, 'key': None, 'src': []})
n_noprod = n_noloc = 0

for r in q15:
    p = od19_product(r['tmpl_id'])
    l = od19_loc(r['usage'])
    if not p:
        n_noprod += 1
        reason['no-product'] += 1
        continue
    if not l:
        n_noloc += 1
        reason['no-location'] += 1
        continue
    lot = od19_lot(r['lot_id'])
    key = (p.id, l.id, (lot.id if lot else False))
    g = groups[key]
    g['key'] = (p.display_name, l.complete_name, lot.name if lot else None)
    g['qty15'] += float(r['quantity'] or 0.0)
    g['n15'] += 1
    g['src'].append((r['id'], float(r['quantity'] or 0.0), r['loc_name'],
                     r['usage'], r['lot_id']))

matched = {k: v for k, v in groups.items() if k in idx19}
missing = {k: v for k, v in groups.items() if k not in idx19}

print()
print('=' * 78)
print('ผลการจับคู่ natural key')
print('=' * 78)
print('  od15 BF quant ทั้งหมด           = %d' % len(q15))
print('    - map product ไม่ได้ (no-template) = %d' % n_noprod)
print('    - map location ไม่ได้             = %d' % n_noloc)
print('  จำนวน key (product+loc+lot) ไม่ซ้ำ = %d' % len(groups))
print('    - เจอ quant od19 (matched)        = %d key (%d quant od15)'
      % (len(matched), sum(v['n15'] for v in matched.values())))
print('    - ไม่เจอ quant od19 (missing)     = %d key (%d quant od15)'
      % (len(missing), sum(v['n15'] for v in missing.values())))

# เทียบปริมาณ
eq = diff_ = 0
diffs = []
for k, v in matched.items():
    q19sum = sum(float(x['quantity'] or 0.0) for x in idx19[k])
    if abs(q19sum - v['qty15']) <= 0.0001:
        eq += 1
    else:
        diff_ += 1
        diffs.append((k, v, v['qty15'], q19sum))

print()
print('  เทียบปริมาณของ key ที่ matched:')
print('    - ปริมาณตรง (<= 0.0001) = %d key' % eq)
print('    - ปริมาณต่าง            = %d key' % diff_)

if diffs:
    print()
    print('  ตัวอย่าง key ที่ปริมาณต่าง (สูงสุด 15):')
    for _k, v, q15v, q19v in diffs[:15]:
        print('    od15=%-14.4f od19=%-14.4f | %s' % (q15v, q19v, v['key']))

    print()
    print('  -- วิเคราะห์สาเหตุ: od15 breakdown + od19 ทุก location ของ product+lot เดียวกัน --')
    for k, v, q15v, q19v in diffs[:15]:
        p_id, l_id, lot_id = k
        print('  KEY: %s' % (v['key'],))
        print('       od15: sum=%.4f n=%d' % (q15v, v['n15']))
        for src_id, sq, sloc, susage, slot in v['src']:
            print('           quant#%-6s qty=%-12.4f loc=%s (%s)'
                  % (src_id, sq, sloc, susage))
        all19 = [x for x in q19 if x['product_id'] == p_id
                 and (x['lot_id'] or False) == (lot_id or False)]
        print('       od19: sum(all loc)=%.4f n=%d'
              % (sum(float(x['quantity'] or 0.0) for x in all19), len(all19)))
        for x in all19:
            locrec = env['stock.location'].browse(x['location_id'])  # noqa: F821
            print('           quant#%-6s qty=%-12.4f loc=%s (%s)'
                  % (x['id'], float(x['quantity'] or 0.0),
                     locrec.complete_name, locrec.usage))

        lot15 = v['src'][0][4]
        all15 = legacy.fetch_all(
            "SELECT q.id, q.quantity, sl.usage, sl.complete_name AS loc, "
            "       q.dtr_bring_forward_id AS bfid, q.location_id "
            "FROM stock_quant q JOIN stock_location sl ON sl.id = q.location_id "
            "WHERE q.lot_id = %(lot)s ORDER BY q.id", {'lot': lot15})
        internal15 = sum(float(x['quantity'] or 0.0) for x in all15
                         if x['usage'] == 'internal')
        print('       od15 (ALL quants ของ lot นี้ ไม่จำกัด BF link): n=%d' % len(all15))
        for x in all15:
            mark = 'BF' if x['bfid'] else '  '
            print('           [%s] quant#%-6s qty=%-12.4f loc=%s (%s)'
                  % (mark, x['id'], float(x['quantity'] or 0.0),
                     x['loc'], x['usage']))
        print('       od15 internal รวม = %.4f' % internal15)

if missing:
    print()
    print('  ตัวอย่าง key ที่ไม่เจอ quant od19 (สูงสุด 15):')
    for k, v in list(missing.items())[:15]:
        print('    od15_qty=%-14.4f n15=%-3d | %s' % (v['qty15'], v['n15'], v['key']))

# --------------------------------------------------------------------------
# ตรวจปริมาณรวมทั้งสองฝั่ง (เพื่อยืนยัน "ตัวเลขตรง")
# --------------------------------------------------------------------------
sum15 = sum(float(r['quantity'] or 0.0) for r in q15)
sum19 = sum(float(x['quantity'] or 0.0) for k in matched for x in idx19[k])
print()
print('  ปริมาณรวม od15 BF quant = %.4f' % sum15)
print('  ปริมาณรวม od19 (matched) = %.4f' % sum19)
print('  ผลต่าง = %.4f' % (sum19 - sum15))

print()
print('หมายเหตุ: สคริปต์นี้ไม่ commit — odoo shell จะ rollback เมื่อจบ (ไม่มีการเขียนลง DB)')
