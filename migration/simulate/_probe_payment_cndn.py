# -*- coding: utf-8 -*-
r"""_probe_payment_cndn — Phase 5.2 ตรวจ parity "Payment" และ "CN/DN" แยกประเภท

ตรวจ od15 vs od19:
    A) จำนวน + ยอดเอกสาร แยก move_type ต่อปี (ทั้งสองฝั่ง)
    B) Payment — od15 account_payment vs od19 account.payment (count/ยอด)
    C) CN/DN — out_refund/in_refund: จำนวน + ยอด (amount_total)
    D) กระทบ AR/AP ของ refund (debit-credit บนบัญชี receivable/payable)

วิธีรัน (จาก root):
    Get-Content -LiteralPath .\migration\simulate\_probe_payment_cndn.py -Raw |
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


def _has_table(name):
    r = legacy.fetch_all(
        "SELECT 1 FROM information_schema.tables WHERE table_name=%(t)s",
        {'t': name})
    return bool(r)


def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    common.set_step('pay-cndn')
    common.log("payment/CN-DN parity od15 vs od19 ช่วง %s .. %s" % (D1, D2))

    # --- A) od15 move_type breakdown ต่อปี ---------------------------------
    common.log("== A1) od15 posted move แยกปี/type ==")
    for r in legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY') AS yr, m.move_type AS mt, "
            "       count(*) AS n, sum(m.amount_total) AS amt "
            "FROM account_move m WHERE m.state='posted' "
            "  AND m.date BETWEEN %(d1)s AND %(d2)s "
            "GROUP BY 1,2 ORDER BY 1,2", {'d1': D1, 'd2': D2}):
        common.log("   %s %-12s n=%-6s amt=%18.2f"
                   % (r['yr'], r['mt'], r['n'], float(r['amt'] or 0.0)))

    # --- A) od19 replicate breakdown ต่อปี (เฉพาะ replicate) ---------------
    common.log("== A2) od19 (replicate) posted move แยกปี/type ==")
    for g in env['account.move'].read_group(  # noqa: F821
            [('state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2)],
            ['move_type', 'amount_total:sum', '__count'], ['move_type'], lazy=False):
        common.log("   %-12s n=%-6s amt=%18.2f"
                   % (g['move_type'], g['__count'], float(g.get('amount_total', 0.0) or 0.0)))

    # --- B) Payment --------------------------------------------------------
    common.log("== B) Payment ==")
    # od15: move ที่ผูก payment (account_move.payment_id หรือ account_payment.move_id)
    try:
        if _has_table('account_payment'):
            cols = [c['column_name'] for c in legacy.fetch_all(
                "SELECT column_name FROM information_schema.columns WHERE table_name='account_payment'")]
            common.log("   od15 account_payment columns: %s" % ','.join(sorted(cols)))
            ap = legacy.fetch_all(
                "SELECT count(*) AS n, coalesce(sum(amount),0) AS amt FROM account_payment")
            common.log("   od15 account_payment: n=%s amt=%s"
                       % (ap[0]['n'] if ap else 0, ap[0]['amt'] if ap else 0))
        else:
            common.log("   od15: ไม่มีตาราง account_payment")
    except Exception as e:  # noqa: BLE001
        common.log("   od15 account_payment error: %s" % e)
    # od15: นับ move ที่มี payment linkage (คอลัมน์บน account_move)
    try:
        mvcols = [c['column_name'] for c in legacy.fetch_all(
            "SELECT column_name FROM information_schema.columns WHERE table_name='account_move'")]
        pay_cols = [c for c in mvcols if 'payment' in c and c.endswith('_id')]
        common.log("   od15 account_move payment cols: %s" % ','.join(sorted(pay_cols)))
        for c in pay_cols:
            n = legacy.fetch_all(
                "SELECT count(*) AS n FROM account_move WHERE state='posted' "
                "AND date BETWEEN %(d1)s AND %(d2)s AND " + c + " IS NOT NULL",
                {'d1': D1, 'd2': D2})
            common.log("     %s IS NOT NULL -> n=%s" % (c, n[0]['n'] if n else 0))
    except Exception as e:  # noqa: BLE001
        common.log("   od15 account_move payment cols error: %s" % e)
    # od19 account.payment
    try:
        ap19 = env['account.payment'].search_count([  # noqa: F821
            ('date', '>=', D1), ('date', '<=', D2)])
        amt19 = sum(r['amount'] for r in env['account.payment'].search_read(  # noqa: F821
            [('date', '>=', D1), ('date', '<=', D2)], ['amount']))
        common.log("   od19 account.payment: n=%d amt=%.2f" % (ap19, amt19))
    except Exception as e:  # noqa: BLE001
        common.log("   od19 account.payment error: %s" % e)

    # --- C) CN/DN (out_refund/in_refund) ----------------------------------
    common.log("== C) CN/DN refund แยกปี ==")
    for r in legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY') AS yr, m.move_type AS mt, "
            "       count(*) AS n, sum(m.amount_total) AS amt "
            "FROM account_move m WHERE m.state='posted' "
            "  AND m.move_type IN ('out_refund','in_refund') "
            "  AND m.date BETWEEN %(d1)s AND %(d2)s "
            "GROUP BY 1,2 ORDER BY 1,2", {'d1': D1, 'd2': D2}):
        common.log("   od15 %s %-11s n=%-5s amt=%16.2f"
                   % (r['yr'], r['mt'], r['n'], float(r['amt'] or 0.0)))
    for g in env['account.move'].read_group(  # noqa: F821
            [('state', '=', 'posted'), ('move_type', 'in', ['out_refund', 'in_refund']),
             ('date', '>=', D1), ('date', '<=', D2)],
            ['amount_total:sum', '__count'], ['move_type'], lazy=False):
        common.log("   od19 %-11s n=%-5s amt=%16.2f"
                   % (g['move_type'], g['__count'], float(g.get('amount_total', 0.0) or 0.0)))

    # --- D) refund กระทบ AR/AP --------------------------------------------
    common.log("== D) refund กระทบ AR/AP (debit-credit) ==")
    r15 = legacy.fetch_all(
        "SELECT to_char(m.date,'YYYY') AS yr, sum(l.debit-l.credit) AS net "
        "FROM account_move_line l JOIN account_move m ON m.id=l.move_id "
        "JOIN account_account a ON a.id=l.account_id "
        "JOIN account_account_type t ON t.id=a.user_type_id "
        "WHERE m.state='posted' AND m.move_type IN ('out_refund','in_refund') "
        "  AND t.type IN ('receivable','payable') "
        "  AND m.date BETWEEN %(d1)s AND %(d2)s GROUP BY 1 ORDER BY 1", {'d1': D1, 'd2': D2})
    for r in r15:
        common.log("   od15 %s AR/AP net=%16.2f" % (r['yr'], float(r['net'] or 0.0)))
    ar_ids = env['account.account'].search([  # noqa: F821
        ('account_type', 'in', ['asset_receivable', 'liability_payable'])]).ids
    lines = env['account.move.line'].search_read(  # noqa: F821
        [('parent_state', '=', 'posted'),
         ('move_id.move_type', 'in', ['out_refund', 'in_refund']),
         ('account_id', 'in', ar_ids),
         ('date', '>=', D1), ('date', '<=', D2)],
        ['debit', 'credit', 'date'])
    b19 = {}
    for r in lines:
        yr = str(r['date'] or '')[:4]
        b19[yr] = b19.get(yr, 0.0) + (float(r['debit'] or 0.0) - float(r['credit'] or 0.0))
    for yr in sorted(b19):
        common.log("   od19 %s AR/AP net=%16.2f" % (yr, b19[yr]))


main()
