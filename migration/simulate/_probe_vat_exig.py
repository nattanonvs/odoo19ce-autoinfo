# -*- coding: utf-8 -*-
r"""_probe_vat_exig — ตรวจ tax_exigibility (on_invoice/on_payment) สองฝั่ง

read-only ล้วน
วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\_probe_vat_exig.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http --db-filter=^odoo19_hist$
"""
import os
import sys


def _bootstrap_import_dir():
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


def log(m):
    print(m, flush=True)


def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()

    log("=== od19: account.tax (tax_exigibility) ===")
    for t in env['account.tax'].search([]):  # noqa: F821
        if t.amount in (7.0, 0.0):
            log("   id=%-5s use=%-9s amt=%-5s exig=%-11s cash_basis_acct=%s"
                % (t.id, t.type_tax_use, t.amount, t.tax_exigibility,
                   getattr(t, 'cash_basis_account_id', False) and t.cash_basis_account_id.code or '-'))

    log("")
    log("=== od19: บริษัท (tax settings) ===")
    for c in env['res.company'].search([]):  # noqa: F821
        log("   company=%s | has tax_cash_basis field=%s"
            % (c.name, 'tax_cash_basis' in c._fields))

    log("")
    log("=== od15: คอลัมน์ใน account_tax ที่เกี่ยวกับ exigibility/cash ===")
    cols = legacy.fetch_all(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='account_tax' AND (column_name LIKE '%%exig%%' "
        "  OR column_name LIKE '%%cash%%' OR column_name LIKE '%%basis%%') ORDER BY 1")
    log("   cols: %s" % [c['column_name'] for c in cols])

    log("")
    log("=== od15: account_tax (exigibility ถ้ามี) ===")
    has_exig = any(c['column_name'] == 'tax_exigibility' for c in cols)
    sel = "id, name, type_tax_use, amount"
    if has_exig:
        sel += ", COALESCE(tax_exigibility,'(null)') AS exig"
    rows = legacy.fetch_all("SELECT %s FROM account_tax ORDER BY id" % sel)
    for r in rows:
        log("   id=%-5s %-28s use=%-9s amt=%-6s exig=%s"
            % (r['id'], (r['name'] or '')[:28], r['type_tax_use'],
               r['amount'], r.get('exig', '-')))

    log("")
    log("=== od15: นับ account_move ที่มี cash basis (ถ้ามีคอลัมน์) ===")
    cols = legacy.fetch_all(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name='account_move' AND column_name LIKE '%%cash_basis%%'")
    log("   columns: %s" % [c['column_name'] for c in cols])
    log("")
    log("=== od19: นับ move ที่เป็น cash basis (tax_cash_basis_origin_move_id) ===")
    cr = env.cr  # noqa: F821
    cr.execute("SELECT count(*) FROM account_move WHERE tax_cash_basis_origin_move_id IS NOT NULL")
    log("   od19 cash-basis moves = %s" % cr.fetchone()[0])


main()
