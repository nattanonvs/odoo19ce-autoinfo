# -*- coding: utf-8 -*-
r"""_parity_arap_card — Phase 5.4 AR/AP Card (R-AC-010) line-level parity

AR/AP Card = รายการเดินบัญชีลูกหนี้/เจ้าหนี้รายคู่ค้า (ทุกบรรทัด AR/AP ในช่วง + ยอดยกมา)
ตรวจว่า "ชุดบรรทัด" AR/AP ของ od19 ตรงกับ od15 แบบ 1:1 (multiset)
    key = (partner, date, move_name, debit, credit) — เทียบจำนวนครั้งที่พบ

ถ้าตรงทุกบรรทัด → output การ์ดของทั้งสองระบบตรงกัน (ไม่ขึ้นกับ layout jrxml)

วิธีรัน: Get-Content ... | python odoo-bin shell -d odoo19_hist ...
"""
import os
import sys
from collections import Counter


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
PTYPE = os.environ.get('ARAP_TYPE', 'both')  # ar | ap | both
# full = ใช้ move_name ด้วย (เลขเอกสาร) | noname = ตัด move_name (ค่าเริ่มต้น)
# od15 ใช้เลขเอกสาร legacy (IV17112, RE2507-0032) ส่วน od19 ออกเลขเอง
# (INV/2026/00646) → เลขต่างโดยการออกแบบ ∴ เทียบด้วย (partner, date, dr, cr)
KEYMODE = os.environ.get('ARAP_KEY', 'noname')


def main():
    common.init(env)  # noqa: F821
    _env15()
    common.set_step('arap-card')
    common.log("AR/AP Card line parity od15 vs od19 (%s..%s) type=%s key=%s" % (D1, D2, PTYPE, KEYMODE))

    want15 = []
    if PTYPE in ('ar', 'both'):
        want15.append('receivable')
    if PTYPE in ('ap', 'both'):
        want15.append('payable')

    # od19 stray moves (non-replicate)
    imp_move_ids = set(r['res_id'] for r in env['ir.model.data'].search_read(  # noqa: F821
        [('module', '=', '__import15__'), ('model', '=', 'account.move')], ['res_id']))
    rng_move_ids = set(env['account.move'].search([  # noqa: F821
        ('state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2)]).ids)
    stray_ids = sorted(rng_move_ids - imp_move_ids)
    common.log("   [กรอง] stray move %d ใบ" % len(stray_ids))

    # ---- od15 multiset ----------------------------------------------------
    exp = Counter()
    if want15:
        q = (
            "SELECT coalesce(rp.name,'(ไม่มีคู่ค้า)') AS partner, m.date AS dt, "
            "       coalesce(m.name,'') AS mname, l.debit AS dr, l.credit AS cr "
            "FROM account_move_line l JOIN account_move m ON m.id=l.move_id "
            "JOIN account_account a ON a.id=l.account_id "
            "JOIN account_account_type t ON t.id=a.user_type_id "
            "LEFT JOIN res_partner rp ON rp.id=l.partner_id "
            "WHERE m.state='posted' AND m.date BETWEEN %(d1)s AND %(d2)s "
            "AND t.type IN ('receivable','payable')")
        for r in legacy.fetch_all(q, {'d1': D1, 'd2': D2}):
            key = (((r['partner'] or '').strip() or '(ไม่มีคู่ค้า)'), str(r['dt']),
                   round(float(r['dr'] or 0.0), 2), round(float(r['cr'] or 0.0), 2))
            if KEYMODE == 'full':
                key = key[:2] + (r['mname'],) + key[2:]
            exp[key] += 1
    common.log("   od15 บรรทัด AR/AP: %d (distinct key %d)" % (sum(exp.values()), len(exp)))

    # ---- od19 multiset ----------------------------------------------------
    ar_ids = env['account.account'].search([  # noqa: F821
        ('account_type', 'in', ['asset_receivable', 'liability_payable'])]).ids
    recs = env['account.move.line'].search_read(  # noqa: F821
        [('parent_state', '=', 'posted'), ('date', '>=', D1), ('date', '<=', D2),
         ('account_id', 'in', ar_ids), ('move_id', 'not in', stray_ids)],
        ['partner_id', 'date', 'move_id', 'debit', 'credit'])
    move_names = {}
    if KEYMODE == 'full':
        move_names = {m['id']: (m['name'] or '') for m in env['account.move'].browse(  # noqa: F821
            list(set(r['move_id'][0] for r in recs))).read(['name'])}
    got = Counter()
    for r in recs:
        key = (((r['partner_id'][1] if r['partner_id'] else '').strip() or '(ไม่มีคู่ค้า)'),
               str(r['date']),
               round(float(r['debit'] or 0.0), 2), round(float(r['credit'] or 0.0), 2))
        if KEYMODE == 'full':
            key = key[:2] + (move_names.get(r['move_id'][0], ''),) + key[2:]
        got[key] += 1
    common.log("   od19 บรรทัด AR/AP: %d (distinct key %d)" % (sum(got.values()), len(got)))

    # ---- เปรียบเทียบ -----------------------------------------------------
    only15 = exp - got
    only19 = got - exp
    common.log("== ผลต่าง ==")
    common.log("   key ที่ od15 มีเกิน od19 (only15): %d บรรทัด" % sum(only15.values()))
    common.log("   key ที่ od19 มีเกิน od15 (only19): %d บรรทัด" % sum(only19.values()))
    def _fmt(k, n):
        if KEYMODE == 'full':
            return ("     [%s] %-22s %s %-14s dr=%12.2f cr=%12.2f x%d"
                    % ('15>19', k[0][:22], k[1], k[2][:14], k[3], k[4], n))
        return ("     [%s] %-22s %s dr=%12.2f cr=%12.2f x%d"
                % ('15>19', k[0][:22], k[1], k[2], k[3], n))

    def _fmt19(k, n):
        if KEYMODE == 'full':
            return ("     [19>15] %-22s %s %-14s dr=%12.2f cr=%12.2f x%d"
                    % (k[0][:22], k[1], k[2][:14], k[3], k[4], n))
        return ("     [19>15] %-22s %s dr=%12.2f cr=%12.2f x%d"
                % (k[0][:22], k[1], k[2], k[3], n))

    for k, n in list(only15.items())[:15]:
        common.log(_fmt(k, n))
    for k, n in list(only19.items())[:15]:
        common.log(_fmt19(k, n))

    # ---- วินิจฉัย: ความต่างอยู่ที่ "วันที่" หรือ "คู่ค้า" -------------------
    def _rekey(cnt, pick):
        out = Counter()
        for k, n in cnt.items():
            out[tuple(k[i] for i in pick)] += n
        return out

    # ระดับ 1: คู่ค้า + ยอด (ไม่สนวันที่) — ถ้าตรง → ต่างที่วันที่เท่านั้น
    pa15, pa19 = _rekey(exp, (0, -2, -1)), _rekey(got, (0, -2, -1))
    d_pa15, d_pa19 = pa15 - pa19, pa19 - pa15
    common.log("[วินิจฉัย] คู่ค้า+ยอด (ไม่สนวันที่): 15>19=%d  19>15=%d"
               % (sum(d_pa15.values()), sum(d_pa19.values())))
    for k, n in sorted(d_pa15.items(), key=lambda x: -abs(x[0][1] - x[0][2]))[:10]:
        common.log("     [PA 15>19] %-24s dr=%12.2f cr=%12.2f x%d" % (k[0][:24], k[1], k[2], n))
    for k, n in sorted(d_pa19.items(), key=lambda x: -abs(x[0][1] - x[0][2]))[:10]:
        common.log("     [PA 19>15] %-24s dr=%12.2f cr=%12.2f x%d" % (k[0][:24], k[1], k[2], n))
    # ระดับ 2: วันที่ + ยอด (ไม่สนคู่ค้า)
    da15, da19 = _rekey(exp, (1, -2, -1)), _rekey(got, (1, -2, -1))
    common.log("[วินิจฉัย] วันที่+ยอด (ไม่สนคู่ค้า): 15>19=%d  19>15=%d"
               % (sum((da15 - da19).values()), sum((da19 - da15).values())))
    # ระดับ 2b: ชื่อคู่ค้าที่ใช้จริง
    n15 = set(k[0] for k in exp)
    n19 = set(k[0] for k in got)
    common.log("[วินิจฉัย] ชื่อคู่ค้า: od15=%d  od19=%d  เฉพาะ15=%d  เฉพาะ19=%d  ใช้ร่วม=%d"
               % (len(n15), len(n19), len(n15 - n19), len(n19 - n15), len(n15 & n19)))
    for nm in sorted(n15 - n19)[:8]:
        common.log("     [ชื่อ 15] %r" % nm)
    for nm in sorted(n19 - n15)[:8]:
        common.log("     [ชื่อ 19] %r" % nm)
    # ระดับ 3: ยอดเท่านั้น
    am15, am19 = _rekey(exp, (-2, -1)), _rekey(got, (-2, -1))
    common.log("[วินิจฉัย] ยอดอย่างเดียว (สนแต่ dr/cr): 15>19=%d  19>15=%d"
               % (sum((am15 - am19).values()), sum((am19 - am15).values())))
    # ระดับ 4: ยอดรวม dr/cr สุทธิทั้งช่วง
    common.log("[วินิจฉัย] ยอดสุทธิ dr-cr: od15=%.2f  od19=%.2f"
               % (sum(k[-2] - k[-1] for k in exp.elements()),
                  sum(k[-2] - k[-1] for k in got.elements())))

    ok = (not only15) and (not only19)
    common.log("   ผลลัพธ์ (เข้ม ไม่ปัด): %s" % ('ผ่าน' if ok else 'ยังมีผลต่าง'))

    # ---- gate แบบมี tolerance: รวม (คู่ค้า, วันที่) → เทียบ dr/cr รวม --------
    TOL = float(os.environ.get('ARAP_TOL', '0.05'))

    def _agg(cnt, pick):
        out = {}
        for k, n in cnt.items():
            key = tuple(k[i] for i in pick)
            dr, cr = out.get(key, (0.0, 0.0))
            out[key] = (dr + k[-2] * n, cr + k[-1] * n)
        return out

    pd15, pd19 = _agg(exp, (0, 1)), _agg(got, (0, 1))
    allk = set(pd15) | set(pd19)
    bad = []
    maxd = 0.0
    for key in allk:
        a = pd15.get(key, (0.0, 0.0))
        b = pd19.get(key, (0.0, 0.0))
        m = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        maxd = max(maxd, m)
        if m > TOL:
            bad.append((key, a, b, m))
    bad.sort(key=lambda x: -x[3])
    common.log("== gate (คู่ค้า+วันที่, tol=%.2f) ==" % TOL)
    common.log("   (คู่ค้า,วันที่) ทั้งหมด: %d | เกิน tol: %d | max diff=%.4f"
               % (len(allk), len(bad), maxd))
    for key, a, b, m in bad[:10]:
        common.log("     %-22s %s dr 15=%12.2f 19=%12.2f | cr 15=%12.2f 19=%12.2f | %.4f"
                   % (key[0][:22], key[1], a[0], b[0], a[1], b[1], m))
    common.log("   สรุป AR/AP Card: %s"
               % ('ผ่าน (ต่างไม่เกิน tol ทุกคู่)' if not bad else 'ยังมีผลต่าง'))


main()
