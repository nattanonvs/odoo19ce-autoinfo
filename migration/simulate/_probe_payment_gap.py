# -*- coding: utf-8 -*-
r"""_probe_payment_gap — ขนาดช่องว่าง account.payment (od15 vs od19)

od15: account_payment แยกปี/payment_type/journal
od19: account.payment แยกปี/type + ตัวอย่าง record ที่มี
พยายาม tie: move ที่ od15 เป็น payment (move_id ใน account_payment) -> od19 มี move นั้นไหม

วิธีรัน: Get-Content ... | python odoo-bin shell -d odoo19_hist ...
"""
import os
import sys


def _boot():
    here = os.getcwd()
    for _ in range(6):
        g = os.path.join(here, 'migration', 'import')
        if os.path.isfile(os.path.join(g, 'common.py')):
            return g
        p = os.path.dirname(here)
        if p == here:
            break
        here = p
    raise RuntimeError('no migration/import')


_ID = _boot()
if _ID not in sys.path:
    sys.path.insert(0, _ID)
import common  # noqa: E402
import legacy  # noqa: E402


def _env15():
    if os.environ.get('OD15_PASSWORD'):
        return
    conf = os.path.join(os.getcwd(), 'odoo.conf')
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


def main():
    common.init(env)  # noqa: F821
    _env15()
    common.set_step('pay-gap')
    common.log("payment gap od15 account_payment vs od19 account.payment (%s..%s)" % (D1, D2))

    common.log("== od15 account_payment แยกปี/type ==")
    for r in legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY') AS yr, p.payment_type AS pt, "
            "       count(*) AS n, sum(p.amount) AS amt "
            "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
            "WHERE m.date BETWEEN %(d1)s AND %(d2)s "
            "GROUP BY 1,2 ORDER BY 1,2", {'d1': D1, 'd2': D2}):
        common.log("   %s %-9s n=%-6s amt=%18.2f"
                   % (r['yr'], r['pt'], r['n'], float(r['amt'] or 0.0)))

    common.log("== od15 payment move (state=posted) แยกปี ==")
    for r in legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY') AS yr, count(*) AS n, "
            "       sum(m.amount_total) AS amt "
            "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
            "WHERE m.state='posted' AND m.date BETWEEN %(d1)s AND %(d2)s "
            "GROUP BY 1 ORDER BY 1", {'d1': D1, 'd2': D2}):
        common.log("   %s n=%-6s amt=%18.2f" % (r['yr'], r['n'], float(r['amt'] or 0.0)))

    common.log("== od19 account.payment แยกปี/type ==")
    for g in env['account.payment'].read_group(  # noqa: F821
            [('date', '>=', D1), ('date', '<=', D2)],
            ['amount:sum', '__count'], ['payment_type'], lazy=False):
        common.log("   %-9s n=%-6s amt=%18.2f"
                   % (g['payment_type'], g['__count'], float(g.get('amount', 0.0) or 0.0)))

    common.log("== od19 account.payment รายการทั้งหมด (id, name, date, partner, amt) ==")
    for r in env['account.payment'].search_read(  # noqa: F821
            [('date', '>=', D1), ('date', '<=', D2)],
            ['name', 'date', 'partner_id', 'amount', 'payment_type'], order='date'):
        common.log("   #%s %s %s %s %s" % (r['id'], r['name'], r['date'],
                                           r['partner_id'][1] if r['partner_id'] else '-',
                                           r['amount']))

    # od19: move ที่ผูก payment (ผ่าน move_id)
    pay_move_ids = env['account.payment'].search([  # noqa: F821
        ('date', '>=', D1), ('date', '<=', D2)]).mapped('move_id').ids
    common.log("== od19 payment move ids: %d ใบ ==" % len(pay_move_ids))
    # od19: จำนวน move ในสมุดธนาคาร/เงินสดที่ replicate (เทียบ od15 payment moves)
    common.log("== od19 entry moves ในธนาคาร/เงินสด (replicate) ต่อปี ==")
    bank_journals = env['account.journal'].search([  # noqa: F821
        ('type', 'in', ('bank', 'cash'))])
    for g in env['account.move'].read_group(  # noqa: F821
            [('state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2),
             ('journal_id', 'in', bank_journals.ids)],
            ['__count'], [], lazy=False):
        common.log("   entry ในธนาคาร/เงินสด (od19) n=%s" % g['__count'])


main()
