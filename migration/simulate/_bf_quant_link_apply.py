# -*- coding: utf-8 -*-
r"""APPLY (WRITE): ผูก stock.quant ฝั่ง od19 เข้า Bring Forward (od19_bf_id) ด้วย natural key

ต่อจาก _bf_quant_link_probe.py (dry-run) ซึ่งยืนยันแล้วว่า 387/388 od15 BF quant
map เข้า od19 quant ได้ครบ (product + location + lot) และปริมาณตรง/อธิบายได้ทั้งหมด

สคริปต์นี้ "เขียนจริง" (env.cr.commit) — ต้องถือ lease db:<db> ระหว่างรัน
ค่าเริ่มต้น: ไม่เขียน ถ้าไม่ได้ตั้ง BF_APPLY=1 (กันการรันพลาด)

ตัวแปรสภาพแวดล้อม
    BF_APPLY=1     ยืนยันให้เขียนจริง (ถ้าไม่ตั้ง = ทำแค่ dry-run แล้วจบ)
    BF_DOCNO       doc_no ของ BF ปลายทาง (ค่าเริ่มต้น BF/2022/12/0001)
    SA_TAG         prefix External ID ฝั่งสต็อก (ค่าเริ่มต้น st15rep)

วิธีรัน (จาก root โปรเจกต์ c:\odoo-dev\odoo19):
    $env:BF_APPLY=1
    Get-Content -LiteralPath .\migration\simulate\_bf_quant_link_apply.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http "--db-filter=^odoo19_hist$"
"""
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

TAG = os.environ.get('SA_TAG', 'st15rep')
DOCNO = os.environ.get('BF_DOCNO', 'BF/2022/12/0001')
APPLY = os.environ.get('BF_APPLY', '') == '1'

print('=' * 78)
print('BF quant link APPLY — doc_no=%s | apply=%s' % (DOCNO, APPLY))
print('=' * 78)


def _xmlid_rec(model, legacy_id):
    xmlid = common.get_xmlid(model, legacy_id)
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env[model].browse(rid) if rid else None  # noqa: F821


# --------------------------------------------------------------------------
# 1) BF ปลายทาง (od19)
# --------------------------------------------------------------------------
bf = env['od19.bring.forward'].search([('doc_no', '=', DOCNO)])  # noqa: F821
if len(bf) != 1:
    raise SystemExit('ต้องเจอ od19.bring.forward doc_no=%s พอดี 1 ใบ (เจอ %d)'
                     % (DOCNO, len(bf)))
bf = bf[0]
print('  BF od19 = id=%s doc_no=%s date=%s state=%s' % (bf.id, bf.doc_no, bf.date, bf.state))

already = env['stock.quant'].search_count(  # noqa: F821
    [('od19_bf_id', '=', bf.id)])
print('  quant ที่ผูก BF นี้แล้ว = %d' % already)

# --------------------------------------------------------------------------
# 2) ฝั่ง od15 — quant ที่ผูก BF
# --------------------------------------------------------------------------
bf15 = legacy.fetch_one("SELECT id FROM dtr_bring_forward ORDER BY id")
if not bf15:
    raise SystemExit('ไม่พบ dtr_bring_forward ฝั่ง od15')
q15 = legacy.fetch_all(
    "SELECT q.id, pp.product_tmpl_id AS tmpl_id, sl.usage AS usage, "
    "       q.lot_id, q.quantity "
    "FROM stock_quant q "
    "JOIN stock_location sl ON sl.id = q.location_id "
    "LEFT JOIN product_product pp ON pp.id = q.product_id "
    "WHERE q.dtr_bring_forward_id = %(b)s ORDER BY q.id", {'b': bf15['id']})
print('  od15 BF quant = %d รายการ' % len(q15))

# --------------------------------------------------------------------------
# 3) map natural key od15 -> od19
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


Quant = env['stock.quant'].with_context(active_test=False)  # noqa: F821
missing_bf = Quant.search([('od19_bf_id', '=', False)])
idx19 = defaultdict(list)
for r in missing_bf.read(['product_id', 'location_id', 'lot_id']):
    idx19[(r['product_id'][0], r['location_id'][0], r['lot_id'][0] if r['lot_id'] else False)] \
        .append(r['id'])
print('  od19 quant ที่ยังไม่ผูก BF = %d (สร้าง index แล้ว %d key)'
      % (len(missing_bf), len(idx19)))

target_ids = []
n_noprod = n_noloc = n_nomatch = 0
for r in q15:
    p = od19_product(r['tmpl_id'])
    if not p:
        n_noprod += 1
        continue
    l = od19_loc(r['usage'])
    if not l:
        n_noloc += 1
        continue
    lot = od19_lot(r['lot_id'])
    key = (p.id, l.id, (lot.id if lot else False))
    if key in idx19:
        target_ids.extend(idx19[key])
    else:
        n_nomatch += 1

print('  map product ไม่ได้ = %d | location ไม่ได้ = %d | ไม่เจอ quant od19 = %d'
      % (n_noprod, n_noloc, n_nomatch))
print('  เป้าหมาย quant od19 ที่จะผูก = %d รายการ' % len(target_ids))

if not APPLY:
    print()
    print('  [DRY-RUN] ไม่ได้เขียนจริง — ตั้ง BF_APPLY=1 เพื่อเขียน')
    raise SystemExit(0)

# --------------------------------------------------------------------------
# 4) เขียนจริง
# --------------------------------------------------------------------------
quants = env['stock.quant'].browse(target_ids)  # noqa: F821
quants.write({'od19_bf_id': bf.id})
env.cr.commit()  # noqa: F821

after = env['stock.quant'].search_count([('od19_bf_id', '=', bf.id)])  # noqa: F821
print()
print('  เขียนสำเร็จ — commit แล้ว')
print('  quant ที่ผูก BF นี้ = %d (ก่อนหน้า %d) → เพิ่ม %d'
      % (after, already, after - already))
