# -*- coding: utf-8 -*-
r"""sim_replicate_recon15 — Phase 5.4 p54b+c: เติม invoice_date_due + replicate partial reconcile

ทำ 2 งานบนฐานข้อมูล od19 (odoo19_hist / odoo19_puat / odoo19_pdev):
  1) patch_due_dates()  — เขียน invoice_date_due ของ move ที่ replicate แล้ว ให้ตรง od15
        (เดิม Odoo19 fallback เป็น 'วันนี้' เพราะไม่ได้ส่งค่า -> aging เพี้ยน)
        กติกา: target = od15.invoice_date_due ถ้ามี มิฉะนั้น = od19 move.date
        (ทำให้ coalesce(invoice_date_due, date) ของรายงาน aging ให้ค่า = date เหมือน od15)
  2) replicate_partials() — สร้าง account.partial.reconcile ใน od19 ตาม od15
        map od15 aml -> od19 aml ผ่าน (move xmlid + account code + ยอด + partner)

อ่านอย่างเดียวเป็นค่าเริ่มต้น (MIG_DRY_RUN=1) — เขียนจริงต้องไม่ตั้ง MIG_DRY_RUN

ตัวแปรสภาพแวดล้อม
    MIG_DRY_RUN=1   ทดสอบไม่เขียน
    RECON_RESET=1   ลบ partial เดิมที่ผูก move import ก่อน (ค่าเริ่มต้น = ลบด้วย)
    RECON_DUE=0     ข้ามงาน due date
    RECON_PART=0    ข้ามงาน partial reconcile
    RECON_BATCH     commit ทุกกี่รายการ (ค่าเริ่มต้น 500)

วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\sim_replicate_recon15.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http --db-filter=^odoo19_hist$
"""
import os
import sys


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


TAG = os.environ.get('REP_TAG', 'gl15rep')
MIG_MODULE = common.MODULE_PREFIX
TOL = 0.02
BATCH = int(os.environ.get('RECON_BATCH', '500') or '500')
DO_DUE = os.environ.get('RECON_DUE', '1') != '0'
DO_PART = os.environ.get('RECON_PART', '1') != '0'
RESET = os.environ.get('RECON_RESET', '1') != '0'
DRY = common.DRY_RUN


# --------------------------------------------------------------------------
# สร้างแผนที่อ้างอิง (move / partner / account)
# --------------------------------------------------------------------------
def build_maps():
    imd = env['ir.model.data']  # noqa: F821
    m15_to_19 = {}
    for r in imd.search_read(
            [('module', '=', MIG_MODULE), ('model', '=', 'account.move'),
             ('name', 'like', '%s_%%' % TAG)], ['name', 'res_id']):
        tail = r['name'].rsplit('_', 1)[-1]
        if tail.isdigit():
            m15_to_19[int(tail)] = r['res_id']
    p19_to_15 = {}
    for r in imd.search_read(
            [('module', '=', MIG_MODULE), ('model', '=', 'res.partner')],
            ['name', 'res_id']):
        tail = r['name'].rsplit('.', 1)[-1]
        if tail.isdigit():
            p19_to_15[r['res_id']] = int(tail)
    p15_to_19 = {v: k for k, v in p19_to_15.items()}
    amap = {k: (v.get('รหัส Odoo 19') or '').strip()
            for k, v in common.load_map('od15_code_to_od19_code.csv').items()}
    acct_code19 = {a['id']: a['code']
                   for a in env['account.account'].search_read([], ['code'])}  # noqa: F821
    common.log("maps: move=%d partner=%d account-code=%d"
               % (len(m15_to_19), len(p15_to_19), len(amap)))
    return m15_to_19, p15_to_19, amap, acct_code19


# --------------------------------------------------------------------------
# 1) เติม invoice_date_due
# --------------------------------------------------------------------------
def patch_due_dates(m15_to_19):
    common.set_step('recon.due')
    common.log("--- (1) เติม invoice_date_due (DRY_RUN=%s) ---" % DRY)
    rows15 = legacy.fetch_all(
        "SELECT m.id, m.invoice_date_due, m.date FROM account_move m "
        "WHERE m.state='posted'")
    common.log("od15 posted moves = %d" % len(rows15))
    Move = env['account.move']  # noqa: F821
    changed = miss = same = 0
    n = 0
    for r in rows15:
        m19 = m15_to_19.get(r['id'])
        if not m19:
            miss += 1
            continue
        # target: ยึดของ od15 ถ้ามี ไม่งั้น = วันที่เอกสาร (ให้ coalesce = date เหมือน od15)
        target = r['invoice_date_due'] or r['date']
        move = Move.browse(m19)
        if move.invoice_date_due == target:
            same += 1
            continue
        changed += 1
        if not DRY:
            move.write({'invoice_date_due': target})
        n += 1
        if not DRY and n % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("   ... เขียนแล้ว %d ใบ" % n)
    if not DRY:
        env.cr.commit()  # noqa: F821
    common.log("due: ต้องแก้ %d | ตรงอยู่แล้ว %d | ไม่มี move คู่ %d" % (changed, same, miss))


# --------------------------------------------------------------------------
# 2) replicate partial reconcile
# --------------------------------------------------------------------------
def replicate_partials(m15_to_19, p15_to_19, amap, acct_code19):
    common.set_step('recon.partial')
    common.log("--- (2) replicate account.partial.reconcile (DRY_RUN=%s) ---" % DRY)
    Partial = env['account.partial.reconcile']  # noqa: F821

    # 2.1 reset: ลบ partial ที่ผูก move ที่ import (debit หรือ credit ฝั่งใดฝั่งหนึ่ง)
    if RESET:
        imd = env['ir.model.data']  # noqa: F821
        xids = imd.search_read(
            [('module', '=', MIG_MODULE), ('model', '=', 'account.move'),
             ('name', 'like', '%s_%%' % TAG)], ['res_id'])
        move_ids = [x['res_id'] for x in xids]
        env.cr.execute(  # noqa: F821
            "SELECT DISTINCT p.id FROM account_partial_reconcile p "
            "JOIN account_move_line dl ON dl.id=p.debit_move_id "
            "WHERE dl.move_id = ANY(%(ids)s)", {'ids': move_ids})
        existing = [x[0] for x in env.cr.fetchall()]  # noqa: F821
        common.log("reset: ลบ partial เดิมที่ผูก move import = %d" % len(existing))
        if not DRY and existing:
            Partial.browse(existing).unlink()
            env.cr.commit()  # noqa: F821

    # 2.2 ดัชนี od19 line: (move19, code19) -> [ {id,dr,cr,p15} ]
    ref = legacy.fetch_all(
        "SELECT DISTINCT l.id, l.move_id, a.code AS code, l.partner_id, l.debit, l.credit "
        "FROM account_partial_reconcile p "
        "JOIN account_move_line l ON l.id IN (p.debit_move_id, p.credit_move_id) "
        "JOIN account_account a ON a.id=l.account_id")
    aml15 = {r['id']: r for r in ref}
    m19_ids = sorted(set(m15_to_19.get(r['move_id'])
                         for r in ref if m15_to_19.get(r['move_id'])))
    env.cr.execute(  # noqa: F821
        "SELECT id, move_id, account_id, partner_id, debit, credit "
        "FROM account_move_line WHERE move_id = ANY(%(ids)s)", {'ids': m19_ids})
    g19 = {}
    for aml_id, mid, aid, pid, dr, cr in env.cr.fetchall():  # noqa: F821
        code = acct_code19.get(aid, '?%s' % aid)
        g19.setdefault((mid, code), []).append({
            'id': aml_id, 'dr': round(float(dr or 0), 2), 'cr': round(float(cr or 0), 2),
            'p15': p15_to_19.get(pid)})

    def match15(aml_id):
        r = aml15.get(aml_id)
        if not r:
            return None
        m19 = m15_to_19.get(r['move_id'])
        if not m19:
            return None
        cand = g19.get((m19, amap.get(r['code'])), [])
        d = round(float(r['debit'] or 0), 2)
        c = round(float(r['credit'] or 0), 2)
        p19 = p15_to_19.get(r['partner_id'])
        e = [x for x in cand if x['dr'] == d and x['cr'] == c and x['p15'] == p19]
        if e:
            return e[0]['id']
        a = [x for x in cand if x['dr'] == d and x['cr'] == c]
        if len(a) == 1:
            return a[0]['id']
        if len(a) > 1:
            ap = [x for x in a if x['p15'] == p19]
            if len(ap) == 1:
                return ap[0]['id']
            return a[0]['id']
        near = sorted(cand, key=lambda x: abs(x['dr'] - d) + abs(x['cr'] - c))
        if near and (abs(near[0]['dr'] - d) + abs(near[0]['cr'] - c)) <= TOL:
            return near[0]['id']
        return None

    # 2.3 สร้าง
    parts = legacy.fetch_all(
        "SELECT p.id, p.debit_move_id AS dl, p.credit_move_id AS cl, p.amount, "
        "       p.debit_amount_currency AS dcur, p.credit_amount_currency AS ccur "
        "FROM account_partial_reconcile p")
    common.log("od15 partials = %d" % len(parts))
    created = skipped = err = 0
    skip_amt = 0.0
    n = 0
    for p in parts:
        d19 = match15(p['dl'])
        c19 = match15(p['cl'])
        if not d19 or not c19:
            skipped += 1
            skip_amt += float(p['amount'] or 0)
            continue
        amt = round(float(p['amount'] or 0), 2)
        if amt == 0:
            # partial ยอด 0 ไม่กระทบ aging -> ข้ามได้
            skipped += 1
            continue
        vals = {
            'debit_move_id': d19,
            'credit_move_id': c19,
            'amount': amt,
            'debit_amount_currency': round(float(p['dcur'] or 0), 2) or amt,
            'credit_amount_currency': round(float(p['ccur'] or 0), 2) or amt,
        }
        created += 1
        if DRY:
            continue
        try:
            with env.cr.savepoint():  # noqa: F821
                Partial.create(vals)
        except Exception as exc:  # noqa: BLE001
            err += 1
            if err <= 10:
                common.log("   สร้าง partial ล้มเหลว (od15 p=%s): %s"
                           % (p['id'], str(exc).splitlines()[0][:80]))
        n += 1
        if n % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("   ... สร้างแล้ว %d" % n)
    if not DRY:
        env.cr.commit()  # noqa: F821
    common.log("partials: สร้าง %d | ข้าม %d (amount รวม %.2f) | ผิดพลาด %d"
               % (created, skipped, skip_amt, err))
    env.cr.execute("SELECT count(*) FROM account_partial_reconcile")  # noqa: F821
    common.log("od19 partials รวมหลังรัน = %d" % env.cr.fetchone()[0])  # noqa: F821


def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    common.log("=== sim_replicate_recon15 | DRY_RUN=%s | RESET=%s | DUE=%s | PART=%s ==="
               % (DRY, RESET, DO_DUE, DO_PART))
    m15_to_19, p15_to_19, amap, acct_code19 = build_maps()
    if DO_DUE:
        patch_due_dates(m15_to_19)
    if DO_PART:
        replicate_partials(m15_to_19, p15_to_19, amap, acct_code19)
    common.log("เสร็จสิ้น")


main()
