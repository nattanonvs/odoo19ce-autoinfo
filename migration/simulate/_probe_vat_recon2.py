# -*- coding: utf-8 -*-
r"""_probe_vat_recon2 — วินิจฉัยผลต่างทะเบียนภาษี (ฉบับเทียบฐานวันที่ให้ตรงกัน)

read-only ล้วน

สมมติฐาน: ผลต่างส่วนหนึ่งมาจาก "วันลงทะเบียน" ไม่ตรงกัน (od15 vat_date vs od19 report_date
           vs od19 move date) ทำให้ move เดียวกันไปโผล่คนละปี -> only19/only15 ปลอม

วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\_probe_vat_recon2.py -Raw |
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

    # ---- map od19 account.move -> od15 id ----
    cr.execute("SELECT name, res_id FROM ir_model_data "
               "WHERE module='__import15__' AND model='account.move'")
    mp = {}
    for name, res_id in cr.fetchall():
        m = re.search(r'(\d+)$', name or '')
        if m:
            mp[res_id] = int(m.group(1))

    # ---- od19 register rows ----
    cr.execute(
        "SELECT ti.move_id, t.type_tax_use, m.move_type, "
        "       to_char(ti.report_date,'YYYY') AS ryr, "
        "       to_char(m.date,'YYYY') AS myr, ti.balance "
        "FROM account_move_tax_invoice ti "
        "JOIN account_move m ON m.id=ti.move_id "
        "JOIN account_tax t ON t.id=ti.tax_line_id "
        "WHERE m.state='posted'")
    o19 = []
    for mid, use, mtype, ryr, myr, bal in cr.fetchall():
        o15id = mp.get(mid)
        if o15id is None:
            continue
        o19.append((o15id, use, mtype, ryr, myr, float(bal or 0)))

    # ---- od15 dtr_vat rows ----
    rows = legacy.fetch_all(
        "SELECT v.move_id, v.vat_type, m.move_type, "
        "       to_char(v.vat_date,'YYYY') AS vyr, v.amount_vat "
        "FROM dtr_vat v LEFT JOIN account_move m ON m.id=v.move_id "
        "WHERE v.move_id IS NOT NULL")
    o15 = []
    for r in rows:
        o15.append((r['move_id'], r['vat_type'], r['move_type'],
                    r['vyr'], float(r['amount_vat'] or 0)))

    # =====================================================================
    log("=== A) เทียบระดับ (type) อย่างเดียว — ไม่สนปี (ตัด date-shift) ===")
    for tuse in ('sale', 'purchase'):
        a = set(x[0] for x in o19 if x[1] == tuse)
        b = set(x[0] for x in o15 if x[1] == tuse)
        only19 = a - b
        only15 = b - a
        vat19 = sum(x[5] for x in o19 if x[1] == tuse)
        vat15 = sum(x[4] for x in o15 if x[1] == tuse)
        log("   [%s] o19 moves=%d o15 moves=%d | only19=%d only15=%d"
            % (tuse, len(a), len(b), len(only19), len(only15)))
        log("        vat: od19=%16.2f od15=%16.2f diff=%16.2f"
            % (vat19, vat15, vat19 - vat15))
        # ลักษณะ move_type ของ only19/only15 (ฝั่ง od15)
        if only19:
            ids = ','.join(str(i) for i in list(only19)[:5000])
            rr = legacy.fetch_all(
                "SELECT move_type, state, count(*) n FROM account_move "
                "WHERE id IN (%s) GROUP BY 1,2 ORDER BY 3 DESC" % ids)
            log("        only19 (od19 reg, od15 ไม่มี dtr_vat เลย): %s"
                % '; '.join('%s/%s=%d' % (x['move_type'], x['state'], x['n']) for x in rr))
            vt = sum(x[5] for x in o19 if x[1] == tuse and x[0] in only19)
            log("        only19 vat รวม = %.2f" % vt)
        if only15:
            vt = sum(x[4] for x in o15 if x[1] == tuse and x[0] in only15)
            log("        only15 (od15 dtr_vat, od19 ไม่ลง) vat รวม = %.2f" % vt)
            vt_entry = sum(x[4] for x in o15 if x[1] == tuse and x[0] in only15
                           and x[2] == 'entry')
            log("        only15 ที่ move_type=entry = %.2f" % vt_entry)

    # =====================================================================
    log("")
    log("=== B) เทียบต่อปี โดยใช้ report_date (od19) vs vat_date (od15) ===")
    by19 = {}
    for x in o19:
        by19.setdefault((x[3], x[1]), 0.0)
        by19[(x[3], x[1])] += x[5]
    by15 = {}
    for x in o15:
        by15.setdefault((x[2] if False else x[3], x[1]), 0.0)  # key = vyr
        by15[(x[3], x[1])] += x[4]
    for yr in sorted(set(k[0] for k in by19) | set(k[0] for k in by15)):
        for tuse in ('purchase', 'sale'):
            a = by19.get((yr, tuse), 0.0)
            b = by15.get((yr, tuse), 0.0)
            if abs(a) >= 0.005 or abs(b) >= 0.005:
                log("   %s|%-9s od19=%16.2f od15=%16.2f diff=%16.2f"
                    % (yr, tuse, a, b, a - b))

    # =====================================================================
    log("")
    log("=== C) เทียบต่อปี โดยใช้ move date (od19) vs vat_date (od15) ===")
    by19m = {}
    for x in o19:
        by19m.setdefault((x[4], x[1]), 0.0)
        by19m[(x[4], x[1])] += x[5]
    for yr in sorted(set(k[0] for k in by19m) | set(k[0] for k in by15)):
        for tuse in ('purchase', 'sale'):
            a = by19m.get((yr, tuse), 0.0)
            b = by15.get((yr, tuse), 0.0)
            if abs(a) >= 0.005 or abs(b) >= 0.005:
                log("   %s|%-9s od19=%16.2f od15=%16.2f diff=%16.2f"
                    % (yr, tuse, a, b, a - b))

    # =====================================================================
    log("")
    log("=== D) only19 (ทั้งสอง type): ตรวจ od15 line tax 7% จริงหรือไม่ (สุ่ม 300) ===")
    a_all = set(x[0] for x in o19)
    b_all = set(x[0] for x in o15)
    only19 = list(a_all - b_all)
    if only19:
        sample = only19[:300]
        ids = ','.join(str(i) for i in sample)
        rr = legacy.fetch_all(
            "SELECT l.tax_line_id, t.amount AS tax_amount, count(*) n, "
            "       count(*) FILTER (WHERE l.tax_line_id IS NOT NULL) n_taxtot "
            "FROM account_move_line l "
            "LEFT JOIN account_tax t ON t.id=l.tax_line_id "
            "WHERE l.move_id IN (%s) AND l.tax_line_id IS NOT NULL "
            "GROUP BY 1,2 ORDER BY 3 DESC" % ids)
        log("   tax lines ที่เจอใน 300 moves ฝั่ง od15:")
        for x in rr:
            log("      tax_line_id=%s amount=%s n=%s" % (x['tax_line_id'], x['tax_amount'], x['n']))
        # มีกี่ move ที่ไม่มี tax_line เลย
        rr = legacy.fetch_all(
            "SELECT count(*) n FROM account_move m WHERE m.id IN (%s) "
            "AND NOT EXISTS (SELECT 1 FROM account_move_line l "
            "                WHERE l.move_id=m.id AND l.tax_line_id IS NOT NULL)" % ids)
        log("   ใน 300 moves นี้ ฝั่ง od15 มีไม่มี tax_line_id เลย = %s" % rr[0]['n'])

        # ลักษณะ move_type
        rr = legacy.fetch_all(
            "SELECT move_type, state, count(*) n FROM account_move "
            "WHERE id IN (%s) GROUP BY 1,2 ORDER BY 3 DESC" % ids)
        log("   move_type/state ของ 300 only19:")
        for x in rr:
            log("      %s/%s = %d" % (x['move_type'], x['state'], x['n']))


main()
