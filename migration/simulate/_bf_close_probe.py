# -*- coding: utf-8 -*-
r"""Probe (READ-ONLY / dry-run): ปิดงบ Bring Forward ปลายปี บน odoo19_hist
+ ตรวจ parity เทียบ od15 (GL งวดเดียวกัน)

Phase 4.2 + 4.3:
  - สร้าง od19.bring.forward ต่อปี (mode=auto, period = ทั้งปี) แล้ว action_gather() + action_compute()
  - เทียบยอด compute ต่อบัญชี กับ GL ฝั่ง od19 (เฉพาะ move_type ที่ BF ดึง)
  - เทียบ GL ต่อบัญชี ฝั่ง od15 กับ od19 (parity v15) — map บัญชีผ่านรหัส (od15_code_to_od19_code.csv)
  - เทียบยอดสะสม (cumulative) ถึงสิ้นปี od19 vs od15

odoo shell จะ rollback โดยปริยาย => ไม่มีการเขียนลง DB (safe dry-run)

ตัวแปรสภาพแวดล้อม
    BF_YEARS   ปีที่ทดสอบ คั่นด้วย ,   (ค่าเริ่มต้น 2025)

วิธีรัน (จาก root โปรเจกต์ c:\odoo-dev\odoo19):
    Get-Content -LiteralPath .\migration\simulate\_bf_close_probe.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d odoo19_hist --no-http "--db-filter=^odoo19_hist$" *> .\migration\simulate\_bf_close_probe2.log
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

TOL = 0.005
DOC_TYPES = ('out_invoice', 'in_invoice', 'out_refund', 'in_refund')
YEARS = [int(x) for x in os.environ.get('BF_YEARS', '2025').split(',') if x.strip()]


def log(*a):
    print('[bfprobe]', *a)


def acc_code(rec):
    return rec.code if rec else '?'


company = env.company  # noqa: F821
log('=== BF close probe ===', date.today().isoformat(), '| years =', YEARS)
log('db =', env.cr.dbname, '| company =', company.name, '(id=%s)' % company.id)  # noqa: F821
log('bring_forward_journal_id =',
    company.bring_forward_journal_id.display_name or '(ว่าง)')
BF = env['od19.bring.forward']  # noqa: F821
log('od19.bring.forward ที่มีอยู่ =', BF.search_count([]), 'ใบ')

# code15 -> code19  (ตาม sim_replicate_gl15.py)
AMAP = {k: (v.get('รหัส Odoo 19') or '').strip()
        for k, v in common.load_map('od15_code_to_od19_code.csv').items()}
# code19 -> od19 account id
ACC19 = {a.code: a.id for a in env['account.account'].search([])}  # noqa: F821
log('od19 account (code->id) =', len(ACC19), 'บัญชี | AMAP =', len(AMAP), 'แถว')

# --------------------------------------------------------------------------
# helper: GL ต่อบัญชี (od19) สำหรับ move_type ที่กำหนด
# --------------------------------------------------------------------------
def od19_gl(d1, d2, move_types=DOC_TYPES):
    rows = env['account.move.line'].read_group(  # noqa: F821
        [('move_id.state', '=', 'posted'), ('move_id.move_type', 'in', list(move_types)),
         ('date', '>=', d1), ('date', '<=', d2), ('company_id', '=', company.id)],
        ['debit:sum', 'credit:sum'], ['account_id'])
    out = {}
    for r in rows:
        if not r['account_id']:
            continue
        out[r['account_id'][0]] = (r['debit'] or 0.0, r['credit'] or 0.0)
    return out


# --------------------------------------------------------------------------
# helper: GL ต่อบัญชี (od15) map ผ่านรหัสบัญชี -> od19 account id
# --------------------------------------------------------------------------
_unmapped = {}


def od15_gl(d1, d2, move_types=DOC_TYPES):
    ph = ','.join(['%s'] * len(move_types))
    rows = legacy.fetch_all(
        "SELECT aa.code AS code15, SUM(aml.debit) AS d, SUM(aml.credit) AS c "
        "FROM account_move_line aml "
        "JOIN account_move am ON am.id = aml.move_id "
        "JOIN account_account aa ON aa.id = aml.account_id "
        "WHERE am.state = 'posted' AND am.move_type IN (%s) "
        "AND aml.date >= %%s AND aml.date <= %%s AND am.company_id = 1 "
        "GROUP BY aa.code" % ph,
        tuple(move_types) + (d1, d2))
    out = {}
    for r in rows:
        code15 = r['code15']
        code19 = AMAP.get(code15)
        rid = ACC19.get(code19) if code19 else None
        if rid:
            pd, pc = out.get(rid, (0.0, 0.0))
            out[rid] = (pd + float(r['d'] or 0.0), pc + float(r['c'] or 0.0))
        else:
            _unmapped[code15] = _unmapped.get(code15, 0) + 1
    return out


def cmp_map(label, a, b, show=12):
    """เทียบ 2 map {id: (D, C)} — คืน list ของ diffs"""
    diffs = []
    for k in set(a) | set(b):
        ad, ac = a.get(k, (0.0, 0.0))
        bd, bc = b.get(k, (0.0, 0.0))
        dd, dc = ad - bd, ac - bc
        if abs(dd) > TOL or abs(dc) > TOL:
            diffs.append((k, ad, ac, bd, bc, dd, dc))
    log('  [%s] บัญชีที่มีผลต่าง > %.3f = %d ใบ | Σ|ΔD|=%.4f Σ|ΔC|=%.4f'
        % (label, TOL, len(diffs), sum(abs(x[5]) for x in diffs), sum(abs(x[6]) for x in diffs)))
    return diffs


def dump(a_tag, b_tag, diffs, show=12):
    for d in diffs[:show]:
        log('       acct=%-10s %s(D/C)=%.2f/%.2f %s(D/C)=%.2f/%.2f Δ=(%.2f/%.2f)'
            % (acc_code(env['account.account'].browse(d[0])),  # noqa: F821
               a_tag, d[1], d[2], b_tag, d[3], d[4], d[5], d[6]))


# --------------------------------------------------------------------------
# ต่อปี: สร้าง BF (auto) → gather → compute
# --------------------------------------------------------------------------
for year in YEARS:
    d1 = date(year, 1, 1).isoformat()
    d2 = date(year, 12, 31).isoformat()
    log('')
    log('=' * 78)
    log('ปี %d — สร้าง BF(%s, mode=auto, period %s..%s)' % (year, d2, d1, d2))
    log('=' * 78)
    bf = BF.create({
        'date': d2,
        'mode': 'auto',
        'date_from': d1,
        'date_to': d2,
        'journal_id': company.bring_forward_journal_id.id or False,
    })
    log('  doc_no=%s state=%s lines(default)=%d' % (bf.doc_no, bf.state, len(bf.line_ids)))

    bf.action_gather()
    log('  -- gather (นับเอกสารที่ link) --')
    log('     customer_invoice     = %d' % len(bf.customer_invoice_ids))
    log('     vendor_bill          = %d' % len(bf.vendor_bill_ids))
    log('     customer_credit_note = %d' % len(bf.customer_credit_note_ids))
    log('     customer_debit_note  = %d' % len(bf.customer_debit_note_ids))
    log('     vendor_credit_note   = %d' % len(bf.vendor_credit_note_ids))
    log('     payment_receipt      = %d' % len(bf.payment_receipt_ids))
    log('     payment_send         = %d' % len(bf.payment_send_ids))
    log('     account_asset        = %d' % len(bf.account_asset_asset_ids))
    log('     stock_quant          = %d' % len(bf.stock_inventory_ids))

    bf.action_compute()
    tot_d = sum(l.compute_debit for l in bf.line_ids)
    tot_c = sum(l.compute_credit for l in bf.line_ids)
    n_active = len(bf.line_ids.filtered(
        lambda l: abs(l.compute_debit) > TOL or abs(l.compute_credit) > TOL))
    log('  -- compute: state=%s lines=%d | บรรทัดมียอด=%d' % (bf.state, len(bf.line_ids), n_active))
    log('     Σ compute D = %.4f | Σ compute C = %.4f | D-C = %.4f'
        % (tot_d, tot_c, tot_d - tot_c))

    bf_map = {l.account_id.id: (l.compute_debit, l.compute_credit)
              for l in bf.line_ids if l.account_id}

    g19 = od19_gl(d1, d2)
    g15 = od15_gl(d1, d2)
    log('  -- เทียบยอด (period %s..%s, move_type=%s) --' % (d1, d2, list(DOC_TYPES)))
    d_bf19 = cmp_map('BF.compute vs od19 GL', bf_map, g19)
    d_1915 = cmp_map('od19 GL vs od15 GL', g19, g15)
    dump('BF', 'od19', d_bf19)
    dump('od19', 'od15', d_1915)

    # ยอดสะสมถึงสิ้นปี (cumulative)
    log('  -- ยอดสะสมถึง %s (cumulative, doc-type) --' % d2)
    d_cum = cmp_map('cumulative od19 vs od15',
                    od19_gl('1900-01-01', d2), od15_gl('1900-01-01', d2))
    dump('od19', 'od15', d_cum)

if _unmapped:
    log('')
    log('!! od15 code ที่ map ไม่ได้ =', len(_unmapped))
    for k, v in sorted(_unmapped.items())[:40]:
        log('     code15=%s (x%d)' % (k, v))

log('')
log('หมายเหตุ: probe ไม่ commit (odoo shell rollback) — ไม่มีการเขียนลง DB')
