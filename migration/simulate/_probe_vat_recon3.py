# -*- coding: utf-8 -*-
r"""_probe_vat_recon3 — เจาะลึกทะเบียนภาษี od15(cash-basis) vs od19(accrual)

read-only ล้วน (psycopg2 บังคับ read-only ที่ฝั่ง od15; od19 อ่านผ่าน ORM เท่านั้น)

เป้าหมาย 3 ส่วน:
  1) only15 (dtr_vat มี, od19 register ไม่ลง) แยกหมวดต่อปี + ยอด VAT
       - entry posted (สมุดธนาคาร/เงินสดย่อย)  = VAT เกณฑ์เงินสด
       - ยกเลิก (cancel)                       = เอกสารที่ od15 ยกเลิกแต่ยังค้างใน dtr_vat
       - in/out_invoice posted                 = ใบกำกับที่ลง dtr_vat แต่ od19 ไม่ลงทะเบียน
  2) ความเคลื่อนไหวบัญชี VAT ต่อปี (ทั้งสองฝั่ง):
       od15/od19 : 2211-01(ขายจริง) 2211-02(ขายรอตัด) 1151-01(ซื้อจริง) 1151-02(ซื้อรอตัด)
       -> พิสูจน์ว่า 2211-02/1151-02 เป็น clearing (หมุนเข้า-ออก) และยอดโอนเข้า 2211-01 ต่อปี
  3) ไล่คู่ใบกำกับ <-> ใบเสร็จ <-> JE เคลียร์ ตัวอย่างจริง (sale/purchase ต่างปี)

วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\_probe_vat_recon3.py -Raw |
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


CODES = ['2211-01', '2211-02', '1151-01', '1151-02']


def acc15_id(code):
    r = legacy.fetch_one("SELECT id FROM account_account WHERE code=%s LIMIT 1", (code,))
    return r['id'] if r else None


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

    # ---- od19 register move ids (per type) ----
    cr.execute(
        "SELECT ti.move_id, t.type_tax_use "
        "FROM account_move_tax_invoice ti "
        "JOIN account_tax t ON t.id=ti.tax_line_id "
        "JOIN account_move m ON m.id=ti.move_id WHERE m.state='posted'")
    reg19 = {}
    for mid, use in cr.fetchall():
        o15id = mp.get(mid)
        if o15id is not None:
            reg19.setdefault(use, set()).add(o15id)

    # ---- od15 dtr_vat move ids (per type) ----
    rows = legacy.fetch_all(
        "SELECT v.move_id, v.vat_type FROM dtr_vat v WHERE v.move_id IS NOT NULL")
    reg15 = {}
    for r in rows:
        reg15.setdefault(r['vat_type'], set()).add(r['move_id'])

    # =====================================================================
    log("=== 1) only15 (dtr_vat มี, od19 register ไม่ลง) แยกหมวดต่อปี + ยอด VAT ===")
    for tuse in ('sale', 'purchase'):
        only15 = reg15.get(tuse, set()) - reg19.get(tuse, set())
        if not only15:
            continue
        ids = ','.join(str(i) for i in only15)
        # ดึง amount_vat ต่อ move + move_type/state
        rr = legacy.fetch_all(
            "SELECT to_char(v.vat_date,'YYYY') yr, "
            "       CASE WHEN m.state='cancel' THEN 'cancel' "
            "            WHEN m.move_type='entry' THEN 'entry' "
            "            WHEN m.move_type IN ('in_invoice','out_invoice') THEN 'invoice' "
            "            ELSE m.move_type END AS cat, "
            "       count(*) n, sum(v.amount_vat) vat "
            "FROM dtr_vat v LEFT JOIN account_move m ON m.id=v.move_id "
            "WHERE v.vat_type=%%s AND v.move_id IN (%s) "
            "GROUP BY 1,2 ORDER BY 1,2" % ids, (tuse,))
        tot, totvat = 0, 0.0
        log("   [%s] only15 รวม %d ใบ" % (tuse, len(only15)))
        for x in rr:
            log("      %s | %-14s n=%5s vat=%16.2f"
                % (x['yr'], x['cat'], x['n'], float(x['vat'] or 0)))
            tot += x['n']
            totvat += float(x['vat'] or 0)
        log("      ---- รวม n=%d vat=%.2f" % (tot, totvat))

    # =====================================================================
    log("")
    log("=== 2) ความเคลื่อนไหวบัญชี VAT ต่อปี (od15 vs od19) ===")
    # od15
    a15 = {}
    for c in CODES:
        aid = acc15_id(c)
        a15[c] = aid
        if not aid:
            log("   [od15] ไม่พบบัญชี %s" % c)
            continue
        rr = legacy.fetch_all(
            "SELECT to_char(m.date,'YYYY') yr, sum(l.debit) dr, sum(l.credit) cr, count(*) n "
            "FROM account_move_line l JOIN account_move m ON m.id=l.move_id "
            "WHERE m.state='posted' AND l.account_id=%(aid)s "
            "GROUP BY 1 ORDER BY 1", {'aid': aid})
        log("   --- od15 %s (id=%s) ---" % (c, aid))
        for x in rr:
            log("      %s  dr=%16.2f cr=%16.2f n=%5s"
                % (x['yr'], float(x['dr'] or 0), float(x['cr'] or 0), x['n']))
    # od19
    log("   --- od19 ---")
    for c in CODES:
        acc = env['account.account'].search([('code', '=', c)], limit=1)  # noqa: F821
        if not acc:
            log("   [od19] ไม่พบบัญชี %s" % c)
            continue
        recs = env['account.move.line'].search_read(  # noqa: F821
            [('account_id', '=', acc.id), ('parent_state', '=', 'posted')],
            ['debit', 'credit', 'date'])
        agg = {}
        for r in recs:
            y = (r['date'] or '')[:4]
            v = agg.setdefault(y, [0.0, 0.0, 0])
            v[0] += r['debit'] or 0.0
            v[1] += r['credit'] or 0.0
            v[2] += 1
        log("   --- od19 %s (id=%s) ---" % (c, acc.id))
        for y in sorted(agg):
            d, c2, n = agg[y]
            log("      %s  dr=%16.2f cr=%16.2f n=%5d" % (y, d, c2, n))

    # =====================================================================
    log("")
    log("=== 3) ไล่คู่ใบกำกับ <-> ใบเสร็จ <-> JE เคลียร์ (ตัวอย่างจริง) ===")
    # ดึง register rows od19 (ปี/type/ชื่อ/ยอด) แล้วหาคู่ clearing ฝั่ง od15
    cr.execute(
        "SELECT ti.move_id, t.type_tax_use, m.name, m.date, ti.balance, ti.report_date "
        "FROM account_move_tax_invoice ti "
        "JOIN account_tax t ON t.id=ti.tax_line_id "
        "JOIN account_move m ON m.id=ti.move_id "
        "WHERE m.state='posted' AND t.amount>0 "
        "ORDER BY m.date")
    regrows = []
    for mid, use, name, date, bal, rdate in cr.fetchall():
        regrows.append((mp.get(mid), use, name, date, float(bal or 0), rdate))

    # เลือกตัวอย่าง: sale 2 ใบ + purchase 2 ใบ (ใบแรกของปี 2024 และ 2026)
    for want_use, want_year in (('sale', 2024), ('sale', 2026),
                                ('purchase', 2024), ('purchase', 2026)):
        pick = None
        for r in regrows:
            if r[1] == want_use and r[5] and r[5].year == want_year and abs(r[4]) > 100:
                pick = r
                break
        if not pick:
            log("   (%s %s) ไม่พบตัวอย่าง" % (want_use, want_year))
            continue
        o15id, use, name, date, bal, rdate = pick
        log("   # %s %s : od19 register name=%s date=%s report_date=%s vat=%.2f (od15 move id=%s)"
            % (use, want_year, name, date, rdate, bal, o15id))
        # ใบกำกับฝั่ง od15: บรรทัด VAT/บัญชีที่กระทบ
        inv = legacy.fetch_all(
            "SELECT a.code, l.debit, l.credit, l.name "
            "FROM account_move_line l JOIN account_account a ON a.id=l.account_id "
            "WHERE l.move_id=%s AND (a.code LIKE '22%%' OR a.code LIKE '11%%' OR a.code LIKE '13%%') "
            "ORDER BY a.code", (o15id,))
        for x in inv:
            log("        [invoice JE] %s dr=%12.2f cr=%12.2f %s"
                % (x['code'], float(x['debit'] or 0), float(x['credit'] or 0), (x['name'] or '')[:30]))
        # หา JE เคลียร์ฝั่ง od15: บรรทัดที่ debit 2211-02/1151-02 ด้วยยอดเท่ากัน (ต่าง JE)
        dcode = '2211-02' if use == 'sale' else '1151-02'
        ccode = '2211-01' if use == 'sale' else '1151-01'
        clr = legacy.fetch_all(
            "SELECT m.id, m.name, m.date, ac.code, l.debit, l.credit "
            "FROM account_move_line l "
            "JOIN account_move m ON m.id=l.move_id "
            "JOIN account_account ac ON ac.id=l.account_id "
            "WHERE m.state='posted' AND ac.code=%s AND l.debit BETWEEN %s AND %s "
            "ORDER BY abs(l.debit-%s) LIMIT 5",
            (dcode, bal - 0.5, bal + 0.5, bal))
        for x in clr:
            log("        [clearing?] JE %s(%s) %s dr=%12.2f"
                % (x['name'], x['id'], x['date'], float(x['debit'] or 0)))
            # แสดงคู่ใน JE เดียวกัน
            pair = legacy.fetch_all(
                "SELECT ac.code, l.debit, l.credit FROM account_move_line l "
                "JOIN account_account ac ON ac.id=l.account_id WHERE l.move_id=%s "
                "AND ac.code IN (%s,%s)", (x['id'], dcode, ccode))
            for p in pair:
                log("             -> %s dr=%12.2f cr=%12.2f"
                    % (p['code'], float(p['debit'] or 0), float(p['credit'] or 0)))


main()
