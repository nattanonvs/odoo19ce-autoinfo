# -*- coding: utf-8 -*-
"""ประเมินการใช้งานจริงของบัญชี OD15 (รหัส 6 หลัก) ในผัง Odoo 19 — COA Cleanup (อ่านอย่างเดียว)

วัตถุประสงค์:
    ตอบคำถาม "ผัง Odoo 15 ที่ยกเข้ามา (รหัส 6 หลัก) ยังถูกใช้จริงตรงไหนบ้าง"
    เพื่อวางแผนย้อนกลับไปใช้ผัง Odoo 19 (l10n_th รหัสมีจุด) ล้วน

หลักการ:
    * อ่านอย่างเดียว 100% — ไม่มีการเขียน/แก้ข้อมูลใด ๆ (ไม่ใช้ ORM write, ไม่ใช้ SQL ที่เขียน)
    * ยึดมาตรฐานเดียวกับ migration/cleanup/remap_accounts.py:
        กลุ่ม 1 — ฟิลด์ stored many2one ที่ชี้มาที่ account.account (นับ config)
        กลุ่ม 2 — ฟิลด์ company_dependent (jsonb) ที่เก็บค่า id จริง
        กลุ่ม 3 — ir.default ที่ชี้มาที่ account.account
    * กลุ่มธุรกรรม — account_move_line (แยก posted / draft)

วิธีใช้ (รันจาก root ของโปรเจกต์ c:\\odoo-dev\\odoo19):

    Get-Content -Raw migration\\cleanup\\assess_coa_usage.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d <odoo19_pdev|odoo19_hist> --no-http

    # บันทึก CSV ไปที่ docs/ (ระบุ env OD19_ASSESS_CSV=1)
    $env:OD19_ASSESS_CSV = "1"
    Get-Content -Raw migration\\cleanup\\assess_coa_usage.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d <db> --no-http
    Remove-Item Env:\\OD19_ASSESS_CSV
"""
import os
import re
import json
import csv

WRITE_CSV = os.environ.get('OD19_ASSESS_CSV', '') == '1'
SIX_DIGIT = re.compile(r'^\d{6}$')

# โมเดลธุรกรรม — ไม่นับเป็น "config" (นับแยกในหมวด move line แล้ว)
TRANSACTIONAL_MODELS = {
    'account.move', 'account.move.line', 'account.payment',
    'account.bank.statement.line', 'account.partial.reconcile',
    'account.full.reconcile', 'account.analytic.line', 'account.analytic.account',
    'account.move.tax.invoice', 'account.move.template.line.run',
}

_FIELDS_CACHE = None


def log(msg):
    print("ASSESS| %s" % msg, flush=True)


def candidate_fields(env):
    """ฟิลด์ stored many2one ที่ relation = account.account (cache)."""
    global _FIELDS_CACHE
    if _FIELDS_CACHE is None:
        rows = env['ir.model.fields'].sudo().search_read(
            [('ttype', '=', 'many2one'),
             ('relation', '=', 'account.account'),
             ('store', '=', True)],
            ['model', 'name', 'company_dependent'])
        _FIELDS_CACHE = [r for r in rows if r['model'] in env]
    return _FIELDS_CACHE


def load_od15_accounts(env):
    """โหลดบัญชีรหัส 6 หลักทั้งหมด (ทั้ง active และ archive)."""
    Acct = env['account.account'].sudo().with_context(active_test=False)
    recs = Acct.search_read([], ['id', 'code', 'name', 'account_type', 'active'])
    out = {}
    for r in recs:
        code = (r.get('code') or '').strip()
        if SIX_DIGIT.match(code):
            out[r['id']] = {
                'id': r['id'],
                'code': code,
                'name_en': (r.get('name') or ''),
                'account_type': r.get('account_type') or '',
                'active': bool(r.get('active')),
                'move_lines': 0,
                'posted_lines': 0,
                'draft_lines': 0,
                'config_refs': 0,
                'ir_default_refs': 0,
                'jsonb_refs': 0,
            }
    return out


def scan_config_refs(env, ids):
    """นับจำนวน record (config) ที่ชี้มาที่บัญชี 6 หลัก แต่ละบัญชี — 3 กลุ่ม."""
    old_ids = set(ids)
    id_set = set(ids)
    fields = candidate_fields(env)
    per_account = {}   # {account_id: {'config': n, 'ir_default': n, 'jsonb': n}}

    def bump(aid, key):
        d = per_account.setdefault(aid, {'config': 0, 'ir_default': 0, 'jsonb': 0})
        d[key] += 1

    # กลุ่ม 1: ฟิลด์ปกติ
    for f in fields:
        if f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        if model in TRANSACTIONAL_MODELS:
            continue
        Model = env[model].sudo()
        try:
            recs = Model.with_context(active_test=False).search_read(
                [(fname, 'in', list(old_ids))], [fname])
        except Exception:
            continue
        for r in recs:
            val = r.get(fname)
            if not val:
                continue
            target = val[0] if isinstance(val, (list, tuple)) else val
            if isinstance(target, int) and target in id_set:
                bump(target, 'config')

    # กลุ่ม 2: company_dependent (jsonb)
    for f in fields:
        if not f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        if model not in env:
            continue
        table = env[model]._table
        try:
            env.cr.execute('SELECT id, "%s" FROM "%s" WHERE "%s" IS NOT NULL' % (fname, table, fname))
            data = env.cr.fetchall()
        except Exception:
            continue
        for _rid, val in data:
            if not isinstance(val, dict):
                continue
            for _comp, v in val.items():
                if isinstance(v, int) and v in id_set:
                    bump(v, 'jsonb')

    # กลุ่ม 3: ir.default
    env.cr.execute("SELECT id, field_id, company_id, json_value FROM ir_default")
    for _rid, fid, _comp, jval in env.cr.fetchall():
        if not fid:
            continue
        fld = env['ir.model.fields'].browse(fid)
        if fld.relation != 'account.account':
            continue
        try:
            val = json.loads(jval) if isinstance(jval, str) else jval
        except Exception:
            continue
        vals = val if isinstance(val, list) else [val]
        for one in vals:
            if isinstance(one, int) and one in id_set:
                bump(one, 'ir_default')

    return per_account


def scan_transaction_counts(env, ids):
    """คืน {account_id: (lines, posted, draft)} ด้วย SQL อ่านอย่างเดียว."""
    out = {}
    if not ids:
        return out
    env.cr.execute(
        """
        SELECT l.account_id,
               count(*),
               count(*) FILTER (WHERE m.state = 'posted'),
               count(*) FILTER (WHERE m.state = 'draft')
        FROM account_move_line l
        JOIN account_move m ON m.id = l.move_id
        WHERE l.account_id = ANY(%s)
        GROUP BY l.account_id
        """, (list(ids),))
    for aid, lines, posted, draft in env.cr.fetchall():
        out[aid] = (lines, posted, draft)
    return out


def main():
    env = globals()['env']  # noqa: F821 — มีให้โดย odoo shell
    dbname = env.cr.dbname
    log("ฐานข้อมูล: %s | โหมด: อ่านอย่างเดียว (READ-ONLY)" % dbname)

    accounts = load_od15_accounts(env)
    ids = list(accounts.keys())
    log("พบบัญชีรหัส 6 หลัก: %d (active=%d, archive=%d)" % (
        len(ids),
        sum(1 for a in accounts.values() if a['active']),
        sum(1 for a in accounts.values() if not a['active'])))
    if not ids:
        log("ไม่พบบัญชีรหัส 6 หลัก — จบการทำงาน")
        return

    # ธุรกรรม
    txn = scan_transaction_counts(env, ids)
    for aid, (lines, posted, draft) in txn.items():
        accounts[aid]['move_lines'] = lines
        accounts[aid]['posted_lines'] = posted
        accounts[aid]['draft_lines'] = draft

    # config refs
    refs = scan_config_refs(env, ids)
    for aid, d in refs.items():
        if aid in accounts:
            accounts[aid]['config_refs'] = d['config']
            accounts[aid]['ir_default_refs'] = d['ir_default']
            accounts[aid]['jsonb_refs'] = d['jsonb']

    # จัดประเภท
    rows = []
    for a in accounts.values():
        total_cfg = a['config_refs'] + a['ir_default_refs'] + a['jsonb_refs']
        if a['move_lines'] > 0 or total_cfg > 0:
            verdict = 'MUST-REMAP'
        else:
            verdict = 'UNUSED'
        a['total_cfg'] = total_cfg
        a['verdict'] = verdict
        rows.append(a)
    rows.sort(key=lambda r: (r['verdict'], r['code']))

    used = [r for r in rows if r['verdict'] == 'MUST-REMAP']
    unused = [r for r in rows if r['verdict'] == 'UNUSED']
    log("สรุป: MUST-REMAP %d | UNUSED (เก็บกวาดได้) %d" % (len(used), len(unused)))
    log("  - มีธุรกรรม (move line): %d" % sum(1 for r in rows if r['move_lines'] > 0))
    log("  - มี config ref (รวม ir.default/jsonb): %d" % sum(1 for r in rows if r['total_cfg'] > 0))
    log("  - ต้อง map บัญชีปลายทาง (ใช้จริง = ธุรกรรม หรือ config): %d" % len(used))

    log("--- รายการ MUST-REMAP (ต้อง map ไปผัง Odoo 19) ---")
    for r in used:
        log("  %s | %s | lines=%d(posted=%d) cfg=%d(ir=%d,jsonb=%d) | %s" % (
            r['code'], r['name_en'][:34], r['move_lines'], r['posted_lines'],
            r['total_cfg'], r['ir_default_refs'], r['jsonb_refs'], r['account_type']))

    log("--- รายการ UNUSED (archive ได้เลย) ---")
    for r in unused:
        log("  %s | %s | %s" % (r['code'], r['name_en'][:44], r['account_type']))

    if WRITE_CSV:
        path = os.path.join('docs', 'od19_coa_cleanup_usage_%s.csv' % dbname)
        with open(path, 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh)
            w.writerow(['code', 'name_en', 'account_type', 'active',
                        'move_lines', 'posted_lines', 'draft_lines',
                        'config_refs', 'ir_default_refs', 'jsonb_refs',
                        'total_cfg', 'verdict'])
            for r in rows:
                w.writerow([r['code'], r['name_en'], r['account_type'],
                            'yes' if r['active'] else 'no',
                            r['move_lines'], r['posted_lines'], r['draft_lines'],
                            r['config_refs'], r['ir_default_refs'], r['jsonb_refs'],
                            r['total_cfg'], r['verdict']])
        log("เขียน CSV: %s" % path)


main()
