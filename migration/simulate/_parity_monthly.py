# -*- coding: utf-8 -*-
r"""_parity_monthly — ตรวจ parity NET ต่อบัญชี "รายเดือน" od15 vs od19 ในครั้งเดียว

แนวคิดเดียวกับ sim_report_parity แต่ bucket ตามเดือน (YYYY-MM) เพื่อตรวจว่า
"ไม่มีเดือนใดที่ยอด NET ต่อบัญชีเพี้ยน" (risks Q2: float สะสมจาก typed invoice 5 ปี)

วิธีรัน (จาก root):
    Get-Content -LiteralPath .\migration\simulate\_parity_monthly.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http '--db-filter=^odoo19_hist$'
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
    raise RuntimeError("ไม่พบโฟลเดอร์ migration/import")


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


D1 = os.environ.get('REP_D1', '2022-01-01')
D2 = os.environ.get('REP_D2', '2026-12-31')

AMAP = {k: (v.get('รหัส Odoo 19') or '').strip()
        for k, v in common.load_map('od15_code_to_od19_code.csv').items()}

TOL = 0.05


def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    common.set_step('parity-monthly')
    common.log("parity รายเดือน NET ต่อบัญชี od15 vs od19 ช่วง %s .. %s" % (D1, D2))

    imp_move_ids = set(r['res_id'] for r in env['ir.model.data'].search_read(  # noqa: F821
        [('module', '=', '__import15__'), ('model', '=', 'account.move')], ['res_id']))
    rng_move_ids = set(env['account.move'].search([  # noqa: F821
        ('state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2)]).ids)
    stray_ids = sorted(rng_move_ids - imp_move_ids)
    common.log("   [กรอง] stray move %d ใบ" % len(stray_ids))

    # ---- od15: (period, code) -> net -------------------------------------
    exp = {}
    for r in legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY-MM') AS period, a.code AS code, "
            "       sum(l.debit) AS dr, sum(l.credit) AS cr "
            "FROM account_move_line l JOIN account_move m ON m.id=l.move_id "
            "JOIN account_account a ON a.id=l.account_id "
            "WHERE m.state='posted' AND m.date BETWEEN %(d1)s AND %(d2)s "
            "GROUP BY 1,2", {'d1': D1, 'd2': D2}):
        code19 = AMAP.get(r['code']) or ('??%s' % r['code'])
        key = (r['period'], code19)
        v = exp.get(key, 0.0)
        exp[key] = v + (float(r['dr'] or 0.0) - float(r['cr'] or 0.0))

    # ---- od19: (period, code) -> net -------------------------------------
    recs = env['account.move.line'].search_read(  # noqa: F821
        [('parent_state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2),
         ('move_id', 'not in', stray_ids)],
        ['account_id', 'debit', 'credit', 'date'])
    acc_ids = set(r['account_id'][0] for r in recs if r['account_id'])
    code_by_id = {a['id']: a['code'] for a in env['account.account'].browse(  # noqa: F821
        list(acc_ids)).read(['code'])}
    got = {}
    for r in recs:
        aid = r['account_id'][0] if r['account_id'] else None
        code19 = code_by_id.get(aid, '??')
        period = (r['date'] or '')[:7] if isinstance(r['date'], str) else str(r['date'])[:7]
        key = (period, code19)
        v = got.get(key, 0.0)
        got[key] = v + (float(r['debit'] or 0.0) - float(r['credit'] or 0.0))

    # ---- เปรียบเทียบต่อเดือน ---------------------------------------------
    periods = sorted(set(k[0] for k in exp) | set(k[0] for k in got))
    bad_periods = []
    total_cells = 0
    for p in periods:
        codes = set(k[1] for k in exp if k[0] == p) | set(k[1] for k in got if k[0] == p)
        diffs = []
        for c in codes:
            total_cells += 1
            e = round(exp.get((p, c), 0.0), 2)
            g = round(got.get((p, c), 0.0), 2)
            if abs(round(g - e, 2)) >= TOL:
                diffs.append((c, e, g, round(g - e, 2)))
        if diffs:
            bad_periods.append((p, diffs))
            common.log("   %s เดือนนี้ไม่ตรง %d บัญชี:" % (p, len(diffs)))
            for c, e, g, d in sorted(diffs, key=lambda x: -abs(x[3]))[:10]:
                common.log("     %-12s od15=%14.2f od19=%14.2f diff=%12.2f" % (c, e, g, d))

    common.log("== สรุป ==")
    common.log("   จำนวนเดือนทั้งหมด: %d | เซลล์(เดือน×บัญชี): %d | เดือนที่มีผลต่าง: %d"
               % (len(periods), total_cells, len(bad_periods)))
    common.log("   ผลลัพธ์: %s" % ('ผ่าน (ทุกเดือน diff < %.2f)' % TOL
                                   if not bad_periods else 'ยังมีผลต่าง'))


main()
