# -*- coding: utf-8 -*-
r"""Probe (READ-ONLY): นับเอกสารที่ผูกกับ Bring Forward — od15 BF id=6 vs od19 BF #12

ค้นคอลัมน์ link จริงจาก information_schema (ฝั่ง od15) แล้วนับจำนวนเอกสารที่ผูก
ฝั่ง od19 นับจาก One2many fields ของ od19.bring.forward
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402


def log(*a):
    print('[bflink]', *a)


BF15_ID = int(os.environ.get('BF15_ID', '6'))
BF19_ID = int(os.environ.get('BF19_ID', '12'))

# ---- od15: ค้น link columns ทุกตาราง ----
cols = legacy.fetch_all(
    "SELECT table_name, column_name FROM information_schema.columns "
    "WHERE column_name LIKE '%%bring_forward_id' AND table_schema='public' "
    "ORDER BY table_name, column_name")
log('=== od15 link columns (%d) ===' % len(cols))
o15 = {}
for c in cols:
    t, col = c['table_name'], c['column_name']
    try:
        n = legacy.fetch_one('SELECT count(*) AS n FROM "%s" WHERE "%s" = %%s' % (t, col),
                             (BF15_ID,))['n']
    except Exception as e:  # noqa: BLE001
        log('  %-28s %-34s ERROR %s' % (t, col, e))
        continue
    o15[(t, col)] = n
    log('  %-28s %-34s = %s' % (t, col, n))

# ---- od19: นับจาก One2many ----
log('')
log('=== od19 BF id=%s link counts ===' % BF19_ID)
BF = env['od19.bring.forward'].browse(BF19_ID)  # noqa: F821
o2m = [f for f in BF._fields.values() if f.type == 'one2many']
o19 = {}
for f in sorted(o2m, key=lambda x: x.name):
    try:
        n = len(BF.with_context(active_test=False)[f.name])
    except Exception as e:  # noqa: BLE001
        log('  %-28s ERROR %s' % (f.name, e))
        continue
    o19[f.name] = n
    log('  %-28s (%s) = %s' % (f.name, f.comodel_name, n))
try:
    n = env['stock.move'].search_count([('od19_bf_id', '=', BF19_ID)])  # noqa: F821
    o19['stock_move.od19_bf_id'] = n
    log('  %-28s (%s) = %s' % ('stock_move.od19_bf_id', 'stock.move', n))
except Exception as e:  # noqa: BLE001
    log('  stock_move ERROR %s' % e)

log('')
log('=== สรุป: od15 BF id=%s  <->  od19 BF id=%s ===' % (BF15_ID, BF19_ID))
for (t, col), n in sorted(o15.items()):
    log('  od15 %-26s %-30s = %s' % (t, col, n))
for k, n in sorted(o19.items()):
    log('  od19 %-26s %-30s = %s' % ('', k, n))

log('')
log('หมายเหตุ: probe ไม่ commit (odoo shell rollback)')
