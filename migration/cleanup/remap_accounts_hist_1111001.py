# -*- coding: utf-8 -*-
"""Remap บัญชี 1111001 (Petty Cash) -> 1111.01 (เงินสดย่อย) ใน odoo19_hist

ที่มา: odoo19_hist มีบัญชีรหัส 7 หลัก "1111001" (Petty Cash, id=33560) ค้างอยู่
       ซึ่งถูกอ้างอิงที่จุดเดียวคือ journal PCV (Petty Cash) -> default_account_id
       บัญชีปลายทาง 1111.01 (เงินสดย่อย) มีอยู่จริงแล้ว (active, 5,700 move lines)
       บัญชีเดิมมี 0 transaction (0 move line) จึง remap + archive ได้อย่างปลอดภัย

หลักการ (เหมือน remap_accounts*.py):
    * เขียนผ่าน ORM เท่านั้น
    * ค่าเริ่มต้น DRY-RUN — ต้องตั้ง OD19_REMAP_CONFIRM=1 จึงเขียนจริง
    * ไม่แตะธุรกรรม (account.move.line) — ถ้าพบจะรายงานและข้าม
    * บัญชีเดิมไม่ถูกลบ — คงสถานะ Archive (active=False)

วิธีใช้ (รันจาก root ของโปรเจกต์ c:\\odoo-dev\\odoo19):
    # DRY-RUN
    Get-Content -Raw migration\\cleanup\\remap_accounts_hist_1111001.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d odoo19_hist --no-http

    # เขียนจริง
    $env:OD19_REMAP_CONFIRM = "1"
    Get-Content -Raw migration\\cleanup\\remap_accounts_hist_1111001.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d odoo19_hist --no-http
    Remove-Item Env:\\OD19_REMAP_CONFIRM
"""
import os
import json

CONFIRM = os.environ.get('OD19_REMAP_CONFIRM', '') == '1'
DRY_RUN = not CONFIRM

MAP = {
    "1111001": "1111.01",
}

ARCHIVE_SOURCES = True

TRANSACTIONAL_MODELS = {
    'account.move', 'account.move.line', 'account.payment',
    'account.bank.statement.line', 'account.partial.reconcile',
    'account.full.reconcile', 'account.analytic.line', 'account.analytic.account',
    'account.move.tax.invoice',
}

_FIELDS_CACHE = None


def log(msg):
    print("REMAP-HIST| %s" % msg, flush=True)


def account_by_code(env, code, active_test=True):
    Acct = env['account.account'].sudo().with_context(active_test=active_test)
    return Acct.search([('code', '=', code)], limit=1)


def candidate_fields(env):
    global _FIELDS_CACHE
    if _FIELDS_CACHE is None:
        rows = env['ir.model.fields'].sudo().search_read(
            [('ttype', '=', 'many2one'),
             ('relation', '=', 'account.account'),
             ('store', '=', True)],
            ['model', 'name', 'company_dependent'])
        _FIELDS_CACHE = [r for r in rows
                         if r['model'] in env
                         and getattr(env[r['model']], '_auto', True)]
    return _FIELDS_CACHE


def scan_references(env, old_codes):
    old_ids = list(old_codes)
    id_to_code = dict(old_codes)
    fields = candidate_fields(env)
    hits = []

    scanned = 0
    for f in fields:
        if f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        Model = env[model].sudo()
        try:
            recs = Model.with_context(active_test=False).search_read(
                [(fname, 'in', old_ids)], ['id', fname])
            scanned += 1
            _collect(hits, 'field', model, fname, False, recs, id_to_code, None)
        except Exception:
            continue

    jsonb_hits = _scan_jsonb(env, fields, id_to_code)
    default_hits = _scan_ir_default(env, id_to_code)

    hits += jsonb_hits + default_hits
    log("สแกน: ฟิลด์ปกติ %d ครั้ง | jsonb(จริง) %d จุด | ir.default %d จุด → รวม %d จุด" % (
        scanned, len(jsonb_hits), len(default_hits), len(hits)))
    return hits


def _collect(hits, kind, model, fname, company_dependent, recs, id_to_code, company_id):
    grouped = {}
    for r in recs:
        val = r.get(fname)
        if not val:
            continue
        target_id = val[0] if isinstance(val, (list, tuple)) else val
        grouped.setdefault(target_id, []).append(r['id'])
    for target_id, ids in grouped.items():
        hits.append({
            'kind': kind, 'model': model, 'field': fname,
            'company_dependent': company_dependent, 'company_id': company_id,
            'old_id': target_id, 'old_code': id_to_code.get(target_id, str(target_id)),
            'ids': ids,
        })


def _scan_jsonb(env, fields, id_to_code):
    old_ids = set(id_to_code)
    hits = []
    for f in fields:
        if not f['company_dependent']:
            continue
        model, fname = f['model'], f['name']
        if model not in env:
            continue
        table = env[model]._table
        try:
            env.cr.execute(
                'SELECT id, "%s" FROM "%s" WHERE "%s" IS NOT NULL' % (fname, table, fname))
            data = env.cr.fetchall()
        except Exception:
            continue
        grouped = {}
        for rid, val in data:
            if not isinstance(val, dict):
                continue
            for comp, v in val.items():
                if isinstance(v, int) and v in old_ids:
                    grouped.setdefault((int(comp), v), []).append(rid)
        for (comp, v), ids in grouped.items():
            hits.append({
                'kind': 'jsonb', 'model': model, 'field': fname,
                'company_dependent': True, 'company_id': comp,
                'old_id': v, 'old_code': id_to_code[v], 'ids': ids,
            })
    return hits


def _scan_ir_default(env, id_to_code):
    old_ids = set(id_to_code)
    hits = []
    env.cr.execute("SELECT id, field_id, company_id, json_value FROM ir_default")
    rows = env.cr.fetchall()
    for rid, fid, comp, jval in rows:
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
            if isinstance(one, int) and one in old_ids:
                hits.append({
                    'kind': 'ir.default', 'model': fld.model, 'field': fld.name,
                    'company_dependent': False, 'company_id': comp,
                    'old_id': one, 'old_code': id_to_code[one], 'ids': [rid],
                })
    return hits


def _describe(h):
    comp = (" company=%d" % h['company_id']) if h['company_id'] else ""
    ids = h['ids']
    ids_txt = str(ids) if len(ids) <= 8 else "%s … +%d" % (ids[:8], len(ids) - 8)
    return "%s → %s | [%s] %s.%s%s | %d รายการ | ids=%s" % (
        h['old_code'], MAP.get(h['old_code'], '?'), h['kind'],
        h['model'], h['field'], comp, len(ids), ids_txt)


def _apply_hit(env, h, new_id):
    if h['kind'] == 'ir.default':
        env['ir.default'].set(h['model'], h['field'], new_id, company_id=h['company_id'])
    elif h['kind'] == 'jsonb':
        env[h['model']].sudo().browse(h['ids']).with_company(
            h['company_id']).write({h['field']: new_id})
    else:
        env[h['model']].sudo().browse(h['ids']).with_context(
            active_test=False).write({h['field']: new_id})


def main():
    env = globals()['env']  # noqa: F821
    dbname = env.cr.dbname
    log("ฐานข้อมูล: %s | โหมด: %s" % (
        dbname, "DRY-RUN (อ่านอย่างเดียว)" if DRY_RUN else "WRITE (เขียนจริง)"))

    # 1) หาบัญชีเดิม (รวม archive)
    old_accounts = {}
    for old_code in MAP:
        acct = account_by_code(env, old_code, active_test=False)
        if not acct:
            log("!! ไม่พบบัญชีเดิม %s — ข้าม" % old_code)
            continue
        old_accounts[acct.id] = old_code
    log("พบบัญชีเดิมที่จะ remap: %d/%d" % (len(old_accounts), len(MAP)))

    # ตรวจบัญชีปลายทาง
    for old_code, new_code in MAP.items():
        new_acct = account_by_code(env, new_code, active_test=True)
        if not new_acct:
            log("!! ไม่พบบัญชีปลายทาง %s (สำหรับ %s)" % (new_code, old_code))
        else:
            log("บัญชีปลายทาง %s (id=%d) พร้อมใช้" % (new_code, new_acct.id))

    # 2) สแกนการอ้างอิง
    hits = scan_references(env, old_accounts)

    ok_hits = [h for h in hits if h['model'] not in TRANSACTIONAL_MODELS]
    tx_hits = [h for h in hits if h['model'] in TRANSACTIONAL_MODELS]
    log("จุดอ้างอิง config ที่จะย้าย: %d จุด | ธุรกรรม (ข้าม): %d จุด" % (len(ok_hits), len(tx_hits)))
    for h in sorted(hits, key=lambda x: (x['old_code'], x['kind'], x['model'])):
        tag = " [ธุรกรรม-ข้าม]" if h['model'] in TRANSACTIONAL_MODELS else ""
        log("  %s%s" % (_describe(h), tag))
    if not hits:
        log("  (ไม่พบการอ้างอิงคงเหลือ)")

    if DRY_RUN:
        if ARCHIVE_SOURCES:
            log("จะ archive บัญชีเดิม %d ตัว (active=False) หลัง remap สำเร็จ" % len(old_accounts))
        log("DRY-RUN เสร็จ — ยังไม่แก้ข้อมูล (ตั้ง OD19_REMAP_CONFIRM=1 เพื่อเขียนจริง)")
        return

    # 3) remap จริง
    done = 0
    for h in ok_hits:
        new_rec = account_by_code(env, MAP[h['old_code']], active_test=True)
        if not new_rec:
            log("!! ข้าม: ไม่พบบัญชีปลายทางสำหรับ %s" % h['old_code'])
            continue
        try:
            with env.cr.savepoint():
                _apply_hit(env, h, new_rec.id)
            done += 1
            log("ย้าย %s.%s → %s | %d รายการ" % (
                h['model'], h['field'], MAP[h['old_code']], len(h['ids'])))
        except Exception as exc:
            lines = str(exc).strip().splitlines()
            log("!! ย้ายไม่สำเร็จ %s.%s → %s: %s" % (
                h['model'], h['field'], MAP[h['old_code']], (lines[0] if lines else exc)[:180]))
    env.cr.commit()
    log("remap สำเร็จ %d/%d จุด" % (done, len(ok_hits)))

    # 4) Archive บัญชีเดิม
    if ARCHIVE_SOURCES:
        archived = 0
        for acct_id, old_code in sorted(old_accounts.items()):
            acct = env['account.account'].sudo().browse(acct_id).exists()
            if not acct:
                continue
            try:
                with env.cr.savepoint():
                    acct.write({'active': False})
                archived += 1
                log("archive บัญชีเดิม %s (id=%d)" % (old_code, acct_id))
            except Exception as exc:
                lines = str(exc).strip().splitlines()
                log("!! archive ไม่สำเร็จ %s: %s" % (old_code, (lines[0] if lines else exc)[:180]))
        env.cr.commit()
        log("archive บัญชีเดิมสำเร็จ %d/%d" % (archived, len(old_accounts)))

    # 5) ตรวจหลังทำ
    left = scan_references(env, old_accounts)
    left_ok = [h for h in left if h['model'] not in TRANSACTIONAL_MODELS]
    log("หลัง remap — จุดอ้างอิง config คงเหลือ: %d จุด" % len(left_ok))
    for h in left_ok:
        log("  คงเหลือ: %s" % _describe(h))
    still_active = [c for c in MAP if account_by_code(env, c, active_test=True)]
    log("บัญชีเดิมที่ยัง active: %s" % (", ".join(still_active) if still_active else "— (ครบทุกตัว)"))
    log("เสร็จสิ้น (CONFIRM=1)")


main()
