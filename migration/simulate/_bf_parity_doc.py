# -*- coding: utf-8 -*-
r"""Probe (READ-ONLY): เทียบ Bring Forward document ตรง ๆ  od15 (dtr_bring_forward) vs od19 (od19.bring.forward)

Phase 4.1 + 4.3 — module/document parity:
  - เทียบหัวเอกสาร (doc_no / date / state / journal)
  - เทียบยอดต่อบัญชี: target_total_debit/credit, compute_debit/credit, difference_*
  - map บัญชี od15 -> od19 ผ่านรหัส (od15_code_to_od19_code.csv)

odoo shell rollback โดยปริยาย => ไม่เขียน DB

วิธีรัน:
    Get-Content -LiteralPath .\migration\simulate\_bf_parity_doc.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http "--db-filter=^odoo19_hist$"
"""
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

TOL = 0.005


def log(*a):
    print('[bfpar]', *a)


AMAP = {k: (v.get('รหัส Odoo 19') or '').strip()
        for k, v in common.load_map('od15_code_to_od19_code.csv').items()}

# --------------------------------------------------------------------------
# od15 side
# --------------------------------------------------------------------------
log('=== od15 dtr_bring_forward ===')
o15_hdr = legacy.fetch_all(
    "SELECT id, doc_no, name, date, state, journal_id, move_id "
    "FROM dtr_bring_forward ORDER BY id")
for h in o15_hdr:
    log('  id=%s doc_no=%s date=%s state=%s journal=%s move_id=%s'
        % (h['id'], h['doc_no'], h['date'], h['state'], h['journal_id'], h['move_id']))

# od15 per-account sums, keyed by od19 code
o15_lines = {}
for r in legacy.fetch_all(
        "SELECT bf.id AS bf_id, aa.code AS code15, "
        "       SUM(l.target_total_debit) AS td, SUM(l.compute_debit) AS cd, "
        "       SUM(l.difference_debit) AS dd, SUM(l.target_total_credit) AS tc, "
        "       SUM(l.compute_credit) AS cc, SUM(l.difference_credit) AS dc "
        "FROM dtr_bring_forward_line l "
        "JOIN dtr_bring_forward bf ON bf.id = l.dtr_bring_forward_id "
        "JOIN account_account aa ON aa.id = l.account_id "
        "GROUP BY bf.id, aa.code ORDER BY bf.id, aa.code"):
    code19 = AMAP.get(r['code15']) or ('??%s' % r['code15'])
    o15_lines.setdefault(r['bf_id'], {})[code19] = (
        float(r['td'] or 0), float(r['cd'] or 0), float(r['dd'] or 0),
        float(r['tc'] or 0), float(r['cc'] or 0), float(r['dc'] or 0))

# --------------------------------------------------------------------------
# od19 side
# --------------------------------------------------------------------------
log('')
log('=== od19 od19.bring.forward ===')
BF = env['od19.bring.forward']  # noqa: F821
o19_lines = {}
for bf in BF.search([], order='id'):
    log('  id=%s doc_no=%s date=%s state=%s mode=%s journal=%s move_id=%s lines=%d'
        % (bf.id, bf.doc_no, bf.date, bf.state, bf.mode,
           bf.journal_id.display_name, bf.move_id.id or False, len(bf.line_ids)))
    acc = {}
    for l in bf.line_ids:
        code = l.account_id.code if l.account_id else '?'
        acc[code] = (l.target_total_debit, l.compute_debit, l.difference_debit,
                     l.target_total_credit, l.compute_credit, l.difference_credit)
    o19_lines[bf.id] = acc

# --------------------------------------------------------------------------
# compare: od15 bf_id=6  <->  od19 bf (match by doc_no)
# --------------------------------------------------------------------------
log('')
log('=== เปรียบเทียบต่อบัญชี (match ด้วย doc_no) ===')
o19_by_docno = {bf.doc_no: bf.id for bf in BF.search([])}
for h in o15_hdr:
    o19_id = o19_by_docno.get(h['doc_no'])
    log('')
    log('--- od15 id=%s doc_no=%s  <->  od19 id=%s ---'
        % (h['id'], h['doc_no'], o19_id))
    a = o15_lines.get(h['id'], {})
    b = o19_lines.get(o19_id, {}) if o19_id else {}
    keys = sorted(set(a) | set(b))
    ndiff = 0
    for k in keys:
        av = a.get(k, (0, 0, 0, 0, 0, 0))
        bv = b.get(k, (0, 0, 0, 0, 0, 0))
        d = tuple(x - y for x, y in zip(av, bv))
        if any(abs(x) > TOL for x in d):
            ndiff += 1
            log('  %-10s od15(Td/Cd/Dd|Tc/Cc/Dc)=%.2f/%.2f/%.2f|%.2f/%.2f/%.2f '
                'od19=%.2f/%.2f/%.2f|%.2f/%.2f/%.2f Δ=%.2f/%.2f/%.2f|%.2f/%.2f/%.2f'
                % ((k,) + av + bv + d))
    log('  บัญชีทั้งหมด=%d | ต่าง>%.3f = %d' % (len(keys), TOL, ndiff))

log('')
log('หมายเหตุ: probe ไม่ commit (odoo shell rollback)')
