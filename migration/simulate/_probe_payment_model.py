# -*- coding: utf-8 -*-
r"""_probe_payment_model — ตรวจโมเดล account.payment ของ od19 + การ map od15 payment -> od19 move

อ่านอย่างเดียว (ไม่เขียน) ใช้ตัดสินแนวทางสร้าง account.payment ย้อนหลัง 1:1
    * ฟิลด์ของ account.payment (ttype/required/store/readonly/compute/related)
    * จำนวน payment/move ปัจจุบันของ DB ที่รัน
    * คอลัมน์ของ od15 account_payment
    * ตัวอย่าง od15 payment + ลอง map move_id -> od19 move ผ่าน External ID gl15rep_<id>

วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\_probe_payment_model.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http '--db-filter=^odoo19_hist$'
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


TAG = os.environ.get('REP_TAG', 'gl15rep')


def main():
    common.init(env)  # noqa: F821
    _env15()
    common.set_step('pay-model')
    common.log("DB=%s | TAG=%s" % (env.cr.dbname, TAG))  # noqa: F821

    common.log("== od19 account.payment ฟิลด์ทั้งหมด ==")
    F = env['ir.model.fields']  # noqa: F821
    for f in F.search([('model', '=', 'account.payment')], order='name'):
        common.log("  %-30s %-12s req=%-5s store=%-5s ro=%-5s compute=%s related=%s"
                   % (f.name, f.ttype, f.required, f.store, f.readonly,
                      f.compute or '-', f.related or '-'))

    common.log("== จำนวนปัจจุบัน (DB นี้) ==")
    common.log("  account.payment n=%d" % env['account.payment'].search_count([]))  # noqa: F821
    bank = env['account.journal'].search([('type', 'in', ('bank', 'cash'))])  # noqa: F821
    common.log("  entry moves bank/cash posted n=%d"
               % env['account.move'].search_count([  # noqa: F821
                   ('state', '=', 'posted'), ('journal_id', 'in', bank.ids)]))
    common.log("  all posted moves n=%d"
               % env['account.move'].search_count([('state', '=', 'posted')]))  # noqa: F821
    common.log("  move_type=entry posted n=%d"
               % env['account.move'].search_count([  # noqa: F821
                   ('state', '=', 'posted'), ('move_type', '=', 'entry')]))

    common.log("== od15 account_payment columns ==")
    cols = [c['column_name'] for c in legacy.fetch_all(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name='account_payment' ORDER BY ordinal_position")]
    common.log("  %s" % ','.join(cols))

    common.log("== ตัวอย่าง od15 payment (first 5) ==")
    rows = legacy.fetch_all(
        "SELECT p.id, p.payment_type, p.partner_type, p.partner_id, p.amount, "
        "       m.journal_id, p.move_id, p.payment_method_id, "
        "       m.name AS mname, to_char(m.date,'YYYY-MM-DD') AS mdate, "
        "       m.state AS mstate "
        "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
        "ORDER BY p.id LIMIT 5")
    for r in rows:
        common.log("  %s" % dict(r))

    common.log("== ทดสอบ map od15 payment.move_id -> od19 move (first 8) ==")
    imd = env['ir.model.data']  # noqa: F821
    rows = legacy.fetch_all(
        "SELECT p.id AS pay_id, p.move_id, to_char(m.date,'YYYY-MM-DD') AS mdate "
        "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
        "ORDER BY p.id LIMIT 8")
    for r in rows:
        xmlid = common.get_xmlid('account.move', '%s_%s' % (TAG, r['move_id']))
        rid = imd._xmlid_to_res_id(xmlid, raise_if_not_found=False)
        m = env['account.move'].browse(rid) if rid else None  # noqa: F821
        common.log("  pay#%s move15=%s(%s) -> xmlid=%s found=%s%s"
                   % (r['pay_id'], r['move_id'], r['mdate'], xmlid, bool(rid),
                      (' type=%s name=%s' % (m.move_type, m.name)) if m else ''))

    common.log("== นับ coverage: od15 payments ที่ map เจอ od19 move ==")
    allp = legacy.fetch_all(
        "SELECT p.id AS pay_id, p.move_id FROM account_payment p ORDER BY p.id")
    found = 0
    for r in allp:
        xmlid = common.get_xmlid('account.move', '%s_%s' % (TAG, r['move_id']))
        if imd._xmlid_to_res_id(xmlid, raise_if_not_found=False):
            found += 1
    common.log("  od15 payments=%d | map เจอ od19 move=%d | ไม่เจอ=%d"
               % (len(allp), found, len(allp) - found))

    common.log("== od15 payments by payment_type / state ==")
    for r in legacy.fetch_all(
            "SELECT p.payment_type, p.partner_type, count(*) n "
            "FROM account_payment p GROUP BY 1,2 ORDER BY n DESC"):
        common.log("   %s/%s n=%s" % (r['payment_type'], r['partner_type'], r['n']))
    for r in legacy.fetch_all(
            "SELECT m.state, count(*) n FROM account_payment p "
            "JOIN account_move m ON m.id=p.move_id GROUP BY 1 ORDER BY n DESC"):
        common.log("   move.state=%s n=%s" % (r['state'], r['n']))

    common.log("== od15 payment method tables ==")
    for tbl in ('account_payment_method', 'account_payment_method_line'):
        try:
            cols = [c['column_name'] for c in legacy.fetch_all(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name=%s ORDER BY ordinal_position", (tbl,))]
            common.log("  %s cols: %s" % (tbl, ','.join(cols)))
        except Exception as e:
            common.log("  %s cols ERR: %s" % (tbl, e))
    try:
        for r in legacy.fetch_all(
                "SELECT id, code, name, payment_type FROM account_payment_method ORDER BY id"):
            common.log("   PM %s" % dict(r))
    except Exception as e:
        common.log("  PM rows ERR: %s" % e)
    try:
        for r in legacy.fetch_all(
                "SELECT id, name, payment_method_id, journal_id FROM account_payment_method_line ORDER BY id"):
            common.log("   PML %s" % dict(r))
    except Exception as e:
        common.log("  PML rows ERR: %s" % e)
    common.log("== od15 payments by payment_method_id ==")
    for r in legacy.fetch_all(
            "SELECT p.payment_method_id, pm.code, pm.payment_type, count(*) n "
            "FROM account_payment p LEFT JOIN account_payment_method pm ON pm.id=p.payment_method_id "
            "GROUP BY 1,2,3 ORDER BY n DESC"):
        common.log("   pm=%s code=%s ptype=%s n=%s"
                   % (r['payment_method_id'], r['code'], r['payment_type'], r['n']))

    common.log("== od19 account.payment.method.line ==")
    for r in env['account.payment.method.line'].search([]):  # noqa: F821
        common.log("   od19 PML id=%s name=%s method=%s code=%s journal=%s"
                   % (r.id, r.name, r.payment_method_id.name,
                      r.payment_method_id.code, r.journal_id.name))
    common.log("== od19 account.payment (ปัจจุบัน 19 ใบ) ==")
    for r in env['account.payment'].search([], limit=20):  # noqa: F821
        common.log("   od19 pay id=%s name=%s type=%s ptype=%s amt=%s state=%s journal=%s move=%s imd=%s"
                   % (r.id, r.name, r.payment_type, r.partner_type, r.amount, r.state,
                      r.journal_id.code, r.move_id.name, r.move_id.id))  # noqa: F821



main()
