# -*- coding: utf-8 -*-
r"""_probe_vat_recon — วินิจฉัยผลต่างทะเบียนภาษี od15 (dtr_vat) vs od19 (account_move_tax_invoice)

read-only ล้วน: ไม่เขียน DB ใด ๆ

วิธีรัน (จาก root โปรเจกต์):
    Get-Content -LiteralPath .\migration\simulate\_probe_vat_recon.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http --db-filter=^odoo19_hist$
"""
import os
import re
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


def log(msg):
    print(msg, flush=True)


def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    cr = env.cr  # noqa: F821

    log("=== 0) ตรวจความหมาย tax_line_id ใน account_move_tax_invoice (od19) ===")
    cr.execute("SELECT DISTINCT ti.tax_line_id AS tid, t.name, t.type_tax_use, t.amount "
               "FROM account_move_tax_invoice ti LEFT JOIN account_tax t ON t.id=ti.tax_line_id "
               "ORDER BY ti.tax_line_id")
    for r in cr.fetchall():
        log("   tax_line_id=%-6s name=%-18s use=%-9s amount=%s" % (
            r[0], (r[1] or '?'), r[2], r[3]))

    log("")
    log("=== 1) external id map (od19 account.move -> od15 id) ===")
    cr.execute("SELECT name, res_id FROM ir_model_data "
               "WHERE module='__import15__' AND model='account.move'")
    mp = {}
    odd = 0
    for name, res_id in cr.fetchall():
        m = re.search(r'(\d+)$', name or '')
        if m:
            mp[res_id] = int(m.group(1))
        else:
            odd += 1
    log("   mapped=%d  (parse fail=%d)" % (len(mp), odd))

    log("")
    log("=== 2) od19 register: นับต่อปี/type/move_type (balance รวม) ===")
    cr.execute(
        "SELECT t.type_tax_use, m.move_type, to_char(m.date,'YYYY') AS yr, "
        "       count(*) AS n, sum(ti.balance) AS vat "
        "FROM account_move_tax_invoice ti "
        "JOIN account_move m ON m.id=ti.move_id "
        "JOIN account_tax t ON t.id=ti.tax_line_id "
        "WHERE m.state='posted' "
        "GROUP BY 1,2,3 ORDER BY 3,1,2")
    o19_rows = cr.fetchall()
    for r in o19_rows:
        log("   %s|%-9s|%-12s|%6d|%16.2f" % (r[2], r[0], r[1], r[3], float(r[4] or 0)))

    log("")
    log("=== 3) od15 dtr_vat: นับต่อปี/vat_type/move_type (amount_vat รวม) ===")
    rows = legacy.fetch_all(
        "SELECT v.vat_type, m.move_type, to_char(v.vat_date,'YYYY') AS yr, "
        "       count(*) AS n, sum(v.amount_vat) AS vat, "
        "       count(*) FILTER (WHERE v.is_hide_in_tax_report) AS n_hidden, "
        "       count(*) FILTER (WHERE v.move_id IS NULL) AS n_nomove "
        "FROM dtr_vat v LEFT JOIN account_move m ON m.id=v.move_id "
        "GROUP BY 1,2,3 ORDER BY 3,1,2")
    for r in rows:
        log("   %s|%-9s|%-12s|%6d|%16.2f|hidden=%s|nomove=%s" % (
            r['yr'], r['vat_type'], r['move_type'], r['n'],
            float(r['vat'] or 0), r['n_hidden'], r['n_nomove']))

    log("")
    log("=== 4) set compare ต่อ (ปี, type): od19 move -> od15 id ===")
    # od19: set ของ od15 id ที่ od19 ลงทะเบียน
    cr.execute(
        "SELECT DISTINCT t.type_tax_use, to_char(m.date,'YYYY') AS yr, ti.move_id "
        "FROM account_move_tax_invoice ti "
        "JOIN account_move m ON m.id=ti.move_id "
        "JOIN account_tax t ON t.id=ti.tax_line_id "
        "WHERE m.state='posted'")
    o19set = {}
    for use, yr, mid in cr.fetchall():
        o15id = mp.get(mid)
        if o15id is None:
            continue
        o19set.setdefault((yr, use), set()).add(o15id)

    # od15: set ของ move id ใน dtr_vat
    rows = legacy.fetch_all(
        "SELECT DISTINCT v.vat_type, to_char(v.vat_date,'YYYY') AS yr, v.move_id "
        "FROM dtr_vat v WHERE v.move_id IS NOT NULL")
    o15set = {}
    for r in rows:
        o15set.setdefault((r['yr'], r['vat_type']), set()).add(r['move_id'])

    allk = sorted(set(o19set) | set(o15set))
    for k in allk:
        a = o19set.get(k, set())
        b = o15set.get(k, set())
        only19 = a - b
        only15 = b - a
        if not only19 and not only15:
            continue
        log("   %s|%-9s  o19=%4d o15=%4d  only19=%4d only15=%4d  (vat18=%s)" % (
            k[0], k[1], len(a), len(b), len(only19), len(only15),
            '' if not only19 else ''))
        # แสดงตัวอย่าง 12 id
        if only19:
            log("      only19 (od19 reg, od15 dtr_vat ไม่มี) first: %s"
                % ','.join(str(x) for x in sorted(only19)[:12]))
        if only15:
            log("      only15 (od15 dtr_vat มี, od19 ไม่ลง) first: %s"
                % ','.join(str(x) for x in sorted(only15)[:12]))

    log("")
    log("=== 5) เจาะ only19: ลักษณะเอกสารฝั่ง od15 (move_type/state/dtr_vat ใด ๆ) ===")
    # รวม only19 ทั้งหมด (ทุกปี/type) แล้วดู od15 move
    allonly19 = set()
    allonly15 = set()
    for k in allk:
        a = o19set.get(k, set())
        b = o15set.get(k, set())
        allonly19 |= (a - b)
        allonly15 |= (b - a)
    log("   รวม only19=%d  only15=%d" % (len(allonly19), len(allonly15)))

    def _in_clause(ids):
        return ','.join(str(i) for i in ids)

    if allonly19:
        rows = legacy.fetch_all(
            "SELECT m.move_type, m.state, count(*) AS n, "
            "  count(*) FILTER (WHERE EXISTS (SELECT 1 FROM dtr_vat d WHERE d.move_id=m.id)) AS has_any_dtr "
            "FROM account_move m WHERE m.id IN (%s) GROUP BY 1,2 ORDER BY 3 DESC"
            % _in_clause(allonly19))
        log("   [only19] od15 move_type/state:")
        for r in rows:
            log("      %-12s %-8s n=%d  has_any_dtr_vat=%s" % (
                r['move_type'], r['state'], r['n'], r['has_any_dtr']))

    if allonly15:
        rows = legacy.fetch_all(
            "SELECT m.move_type, m.state, count(*) AS n "
            "FROM account_move m WHERE m.id IN (%s) GROUP BY 1,2 ORDER BY 3 DESC"
            % _in_clause(allonly15))
        log("   [only15] od15 move_type/state:")
        for r in rows:
            log("      %-12s %-8s n=%d" % (r['move_type'], r['state'], r['n']))

    log("")
    log("=== 6) สรุปยอด VAT ต่อปี (od15 dtr_vat vs od19 register) ===")
    by15 = {}
    for r in legacy.fetch_all(
            "SELECT to_char(v.vat_date,'YYYY') AS yr, sum(v.amount_vat) AS vat "
            "FROM dtr_vat v GROUP BY 1"):
        by15[r['yr']] = float(r['vat'] or 0)
    by19 = {}
    for r in o19_rows:
        by19[r[2]] = by19.get(r[2], 0.0) + float(r[4] or 0)
    for yr in sorted(set(by15) | set(by19)):
        d = by19.get(yr, 0.0) - by15.get(yr, 0.0)
        log("   %s od15=%16.2f od19=%16.2f diff=%16.2f" % (
            yr, by15.get(yr, 0.0), by19.get(yr, 0.0), d))


main()
