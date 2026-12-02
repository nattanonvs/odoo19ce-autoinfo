# -*- coding: utf-8 -*-
r"""Probe (READ-ONLY / dry-run): หาเอกสารที่ od15 ผูกกับ BF#6 แต่ od19 ยังไม่ผูก BF#12

ครอบคลุม: customer_invoice / vendor_bill / customer_cn / customer_dn / vendor_cn / stock_move
แสดงว่าแต่ละใบ map เข้า od19 ได้หรือไม่ (ผ่าน External ID) เพื่อประเมินว่าผูกเพิ่มได้ครบไหม

External ID:
    account.move -> __import15__.account_move.gl15rep_<od15 id>
    stock.move   -> __import15__.stock_move.st15rep_<od15 id>

สคริปต์นี้ไม่เขียนข้อมูลใด ๆ (odoo shell rollback โดยปริยาย)

env vars
    BF15_ID   id ของ dtr_bring_forward ฝั่ง od15 (ค่าเริ่มต้น 6)
    BF19_ID   id ของ od19.bring.forward ฝั่ง od19 (ค่าเริ่มต้น 12)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

BF15 = int(os.environ.get('BF15_ID', '6'))
BF19 = int(os.environ.get('BF19_ID', '12'))
MOVE_TAG = os.environ.get('REP_TAG', 'gl15rep')
MOVE_TAG_S = os.environ.get('SA_TAG', 'st15rep')


def resolve(model, key):
    xmlid = common.get_xmlid(model, key)
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env[model].browse(rid) if rid else None  # noqa: F821


print('=' * 78)
print('Probe: เอกสารผูก BF ครบหรือไม่  (od15 BF=%d  <->  od19 BF=%d)' % (BF15, BF19))
print('=' * 78)

MOVES = [
    ('customer', 'dtr_customer_bring_forward_id', 'od19_customer_bf_id'),
    ('vendor', 'dtr_vendor_bring_forward_id', 'od19_vendor_bf_id'),
    ('cust_cn', 'dtr_customer_cn_bring_forward_id', 'od19_customer_cn_bf_id'),
    ('cust_dn', 'dtr_customer_dn_bring_forward_id', 'od19_customer_dn_bf_id'),
    ('vendor_cn', 'dtr_vendor_cn_bring_forward_id', 'od19_vendor_cn_bf_id'),
]

for label, col15, col19 in MOVES:
    rows = legacy.fetch_all(
        "SELECT id, move_type, name, state FROM account_move "
        "WHERE %s = %%s ORDER BY id" % col15, (BF15,))
    ok = wrongbf = missing = 0
    fixable = []
    lost = []
    for r in rows:
        rec = resolve('account.move', '%s_%s' % (MOVE_TAG, r['id']))
        if not rec:
            missing += 1
            lost.append((r['id'], r['name'], r['move_type'], r['state']))
            continue
        cur = rec[col19].id if rec[col19] else False
        if cur == BF19:
            ok += 1
        else:
            wrongbf += 1
            fixable.append((r['id'], r['name'], r['move_type'], rec.state,
                            'cur_bf=%s' % cur, 'od19_id=%s' % rec.id, rec.name))
    print('[account_move.%s] od15=%d | ผูกแล้ว=%d | ต้องแก้=%d | ไม่มีใน od19=%d'
          % (label, len(rows), ok, wrongbf, missing))
    for d in fixable[:20]:
        print('      FIX  ', d)
    for d in lost[:20]:
        print('      LOST ', d)

# stock.move
rows = legacy.fetch_all(
    "SELECT id, name, state FROM stock_move WHERE dtr_bring_forward_id = %s ORDER BY id",
    (BF15,))
ok = wrongbf = missing = 0
fixable = []
lost = []
for r in rows:
    rec = resolve('stock.move', '%s_%s' % (MOVE_TAG_S, r['id']))
    if not rec:
        missing += 1
        lost.append((r['id'], r['name'], r['state']))
        continue
    cur = rec['od19_bf_id'].id if rec['od19_bf_id'] else False
    if cur == BF19:
        ok += 1
    else:
        wrongbf += 1
        fixable.append((r['id'], r['name'], rec.state, 'cur_bf=%s' % cur, 'od19_id=%s' % rec.id))
print('[stock.move] od15=%d | ผูกแล้ว=%d | ต้องแก้=%d | ไม่มีใน od19=%d'
      % (len(rows), ok, wrongbf, missing))
for d in fixable[:30]:
    print('      FIX  ', d)
for d in lost[:30]:
    print('      LOST ', d)

print()
print('หมายเหตุ: probe ไม่ commit (odoo shell rollback)')
