# -*- coding: utf-8 -*-
r"""sim_replicate_payment15 — สร้าง account.payment ย้อนหลัง 1:1 จาก od15 (Phase 5.2)

เป้าหมาย (ตามที่ผู้ใช้ยืนยัน "สร้าง account.payment ย้อนหลัง (1:1)")
    GL ของ od15 (ม.ค.–ส.ค. 2026) replicate ไปเป็น move ชนิด entry แล้ว แต่ 'ไม่มี'
    record account.payment od19 -> รายงานที่อ้าง account_payment (เช่น Jasper
    R-AC-001 payment_outbound_report) อ่านไม่เจอข้อมูล
    สคริปต์นี้สร้าง account.payment 1:1 ผูกกับ move ที่ replicate ไว้ (ผ่าน move_id)

หลักการ (ปลอดภัยกับ GL — ไม่สร้าง move ซ้ำ)
    * 1 payment od15 -> 1 account.payment od19
    * ส่ง 'move_id' ชี้ move ที่ replicate ไว้ (xmlid __import15__.account_move.<TAG>_<move15_id>)
      โดย 'ไม่ส่ง' line_ids/write_off_line_vals/force_balance
      -> Odoo 19 create() จะไม่ _generate_journal_entry() (ดู addons/account/models/account_payment.py:892)
    * payment_type/partner_type คงค่าจาก od15 (inbound/outbound · customer/supplier)
    * journal_id = สมุดรายวันของ move od19 (ธนาคาร/เงินสด) เพื่อให้ PML ตรงสมุด
    * payment_method_line_id: หา PML ของสมุดนั้นตาม code (manual/check_printing)
      ถ้าไม่พบ ปล่อยให้ Odoo คำนวณเอง (_compute_payment_method_line_id)
    * state: ส่ง 'in_process' (Odoo จะ refine เป็น 'paid' ตามการกระทบยอดจริง)
    * name: Odoo คำนวณจาก move.name อัตโนมัติ (_compute_name) — ไม่ตั้งเอง
    * เฉพาะ move od15 ที่ state=posted และมี move od19 ให้ผูก (cancel/draft = ข้าม)
    * ผูก External ID __import15__.account_payment.<PAY_TAG>_<od15 pay id> -> รันซ้ำได้

วิธีรัน (จาก root โปรเจกต์ c:\odoo-dev\odoo19):
    Get-Content -LiteralPath .\migration\simulate\sim_replicate_payment15.py -Raw |
        .\venv19\Scripts\python.exe -u .\odoo-bin shell -c .\odoo.conf `
        -d <odoo19_pdev|odoo19_hist> --no-http --db-filter=^<odoo19_pdev|odoo19_hist>$

ตัวแปรสภาพแวดล้อม
    MIG_DRY_RUN=1     ทดสอบโดยไม่เขียนจริง (สร้างใน savepoint แล้ว rollback)
    PAY_PREFLIGHT=1   ตรวจความพร้อม (coverage/สมุด/PML) เท่านั้น ไม่เขียน
    PAY_RESET=1       ลบ payment ที่ replicate ไว้เดิมทั้งหมดก่อนเริ่ม
    REP_D1 / REP_D2   ช่วงวันที่ (ค่าเริ่มต้น 2026-01-01 .. 2026-08-31)
    REP_TAG           prefix External ID ของ move ที่มีอยู่ (ค่าเริ่มต้น gl15rep)
    PAY_TAG           prefix External ID ของ payment (ค่าเริ่มต้น = REP_TAG)
    PAY_LIMIT         จำกัดจำนวนใบ (0 = ทั้งหมด) — เรียงตามวันที่
    PAY_BATCH         commit ทุกกี่ใบ (ค่าเริ่มต้น 200)
"""
import os
import sys

# --------------------------------------------------------------------------
# bootstrap migration/import (odoo shell ไม่มี __file__)
# --------------------------------------------------------------------------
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
    raise RuntimeError("ไม่พบโฟลเดอร์ migration/import — กำหนด MIG_IMPORT_DIR")


_ID = _bootstrap_import_dir()
if _ID not in sys.path:
    sys.path.insert(0, _ID)

import common  # noqa: E402
import legacy  # noqa: E402


def _bootstrap_od15_env():
    """อ่านค่าการเชื่อมต่อฝั่ง od15 จาก odoo.conf (ห้ามฝัง credential ในคำสั่งรัน)."""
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


# --------------------------------------------------------------------------
# พารามิเตอร์
# --------------------------------------------------------------------------
# ช่วงวันที่เป็น 'ตัวกรองเสริม' เท่านั้น — ตัวขับจริงคือ "move od19 ที่ replicate ไว้มีอยู่หรือไม่"
# (ค่าเริ่มต้น = ไม่กรองช่วง เพราะ GL replicate ครอบคลุมหลายปี ไม่ใช่แค่ 2026)
D1 = os.environ.get('PAY_D1', '')
D2 = os.environ.get('PAY_D2', '')
TAG = os.environ.get('REP_TAG', 'gl15rep')
PAY_TAG = os.environ.get('PAY_TAG', TAG)
LIMIT = int(os.environ.get('PAY_LIMIT', '0') or '0')
BATCH = int(os.environ.get('PAY_BATCH', '200') or '200')

_pm_cache = {}
_partner_cache = {}


# --------------------------------------------------------------------------
# ตัวช่วยอ้างอิง od19
# --------------------------------------------------------------------------
def move_xmlid(move15_id):
    return common.get_xmlid('account.move', '%s_%s' % (TAG, move15_id))


def pay_xmlid(pay15_id):
    return common.get_xmlid('account.payment', '%s_%s' % (PAY_TAG, pay15_id))


def find_od19_move(move15_id):
    xmlid = move_xmlid(move15_id)
    mid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env['account.move'].browse(mid) if mid else None  # noqa: F821


def partner19(legacy_id):
    if not legacy_id:
        return None
    if legacy_id in _partner_cache:
        return _partner_cache[legacy_id]
    xmlid = common.get_xmlid('res.partner', legacy_id)
    pid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    p = env['res.partner'].browse(pid) if pid else None  # noqa: F821
    _partner_cache[legacy_id] = p
    return p


def pml_for(journal, code):
    """หา payment.method.line ของสมุดรายวันนั้น ตาม code (manual/check_printing)."""
    if not journal:
        return None
    key = (journal.id, code or '')
    if key in _pm_cache:
        return _pm_cache[key]
    lines = env['account.payment.method.line'].search(  # noqa: F821
        [('journal_id', '=', journal.id)])
    res = None
    if lines and code:
        match = lines.filtered(
            lambda l: (l.payment_method_id.code or '') == code)  # noqa: E731
        res = match[0] if match else None
    _pm_cache[key] = res
    return res


# --------------------------------------------------------------------------
# ดึงประชากร od15
# --------------------------------------------------------------------------
def _date_clause():
    if D1 and D2:
        return "AND m.date BETWEEN %(d1)s AND %(d2)s", {'d1': D1, 'd2': D2}
    return "", {}


def fetch_payments(limit=0):
    clause, params = _date_clause()
    rows = legacy.fetch_all(
        "SELECT p.id, p.move_id, p.payment_type, p.partner_type, p.partner_id, "
        "       p.amount, p.payment_reference, pm.code AS pm_code, "
        "       m.date AS mdate, m.name AS mname, m.journal_id AS mjournal "
        "FROM account_payment p "
        "JOIN account_move m ON m.id = p.move_id "
        "JOIN account_payment_method pm ON pm.id = p.payment_method_id "
        "WHERE m.state = 'posted' %s "
        "ORDER BY m.date, p.id" % clause, params)
    if limit > 0:
        rows = rows[:limit]
    return rows


# --------------------------------------------------------------------------
# Preflight — ตรวจความพร้อมก่อนรันจริง (ไม่เขียนข้อมูล)
# --------------------------------------------------------------------------
def preflight():
    common.set_step('pay15.preflight')
    rng = ('%s .. %s' % (D1, D2)) if (D1 and D2) else '(ทุกช่วงวันที่)'
    common.log("ตรวจความพร้อม: ช่วง %s | TAG=%s | PAY_TAG=%s" % (rng, TAG, PAY_TAG))
    pop = fetch_payments()
    common.log("  ประชากร od15 (posted): %d ใบ" % len(pop))

    # od15 payment แยกตามปี (จาก move date) — เพื่อความโปร่งใสของช่วงข้อมูล
    yc = legacy.fetch_all(
        "SELECT to_char(m.date,'YYYY') AS y, count(*) AS n "
        "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
        "WHERE m.state='posted' GROUP BY 1 ORDER BY 1")
    common.log("  od15 posted payments by year: %s"
               % {r['y']: r['n'] for r in yc})

    no_move = 0
    no_partner = 0
    pml_missing = {}
    j_counter = {}
    built = 0
    for rec in pop:
        mv = find_od19_move(rec['move_id'])
        if not mv:
            no_move += 1
            continue
        j = mv.journal_id
        jkey = '%s(%s)' % (j.display_name, j.code)
        j_counter[jkey] = j_counter.get(jkey, 0) + 1
        if not partner19(rec['partner_id']):
            no_partner += 1
        pml = pml_for(j, rec['pm_code'])
        avail = j._get_available_payment_method_lines(rec['payment_type'])  # noqa: F821
        if not pml and not avail:
            pml_missing[jkey] = pml_missing.get(jkey, 0) + 1
        built += 1

    common.log("  ผูก move od19 ได้: %d | หา move ไม่เจอ: %d" % (built, no_move))
    common.log("  หา partner ไม่เจอ: %d" % no_partner)
    common.log("  สมุดรายวันที่ใช้ (%d): %s" % (len(j_counter), j_counter))
    common.log("  สมุดที่ 'ไม่มี' PML ให้เลือก: %s" % (pml_missing or '-'))
    n_pay = env['ir.model.data'].search_count([  # noqa: F821
        ('module', '=', common.MODULE_PREFIX),
        ('model', '=', 'account.payment'),
        ('name', 'like', '%s_%%' % PAY_TAG)])
    common.log("  od19 payment ที่ replicate ไว้แล้ว (PAY_TAG=%s): %d ใบ" % (PAY_TAG, n_pay))
    common.log("  preflight เสร็จสิ้น")


# --------------------------------------------------------------------------
# Reset — ลบ payment ที่ replicate ไว้เดิมทั้งหมด
# --------------------------------------------------------------------------
def phase_reset():
    common.set_step('pay15.reset')
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([
        ('module', '=', common.MODULE_PREFIX),
        ('model', '=', 'account.payment'),
        ('name', 'like', '%s_%%' % PAY_TAG)])
    n = len(xmlids)
    common.log("reset: พบ payment ที่ replicate ไว้ %d ใบ — กำลังลบ" % n)
    if xmlids:
        pays = env['account.payment'].browse([x.res_id for x in xmlids])  # noqa: F821
        pays.unlink()
    imd.browse(xmlids.ids).unlink()
    common.log("reset: ลบแล้ว %d ใบ" % n)


# --------------------------------------------------------------------------
# สร้าง payment
# --------------------------------------------------------------------------
def build_payment(mv, rec):
    """คืน dict vals ของ account.payment หรือสตริงข้อผิดพลาด"""
    p = partner19(rec['partner_id'])
    vals = {
        'move_id': mv.id,
        'journal_id': mv.journal_id.id,
        'company_id': mv.company_id.id,
        'date': str(rec['mdate']),
        'payment_type': rec['payment_type'],
        'partner_type': rec['partner_type'],
        'partner_id': p.id if p else False,
        'amount': float(rec['amount'] or 0.0),
        'state': 'in_process',
        'payment_reference': (rec['payment_reference'] or mv.name or '')[:64] or False,
    }
    pml = pml_for(mv.journal_id, rec['pm_code'])
    if pml:
        vals['payment_method_line_id'] = pml.id
    # ต้องมี PML ให้เลือก (ทั้งจาก code และจาก available) ไม่งั้น constraint จะฟ้อง
    if not pml:
        avail = mv.journal_id._get_available_payment_method_lines(rec['payment_type'])  # noqa: F821
        if not avail:
            return 'no-pml:%s' % mv.journal_id.code
    return vals


# --------------------------------------------------------------------------
# Replicate
# --------------------------------------------------------------------------
class _Rollback(Exception):
    """สัญญาณ rollback ภายใน savepoint (ใช้ในโหมด dry-run / ข้ามใบ)."""
    pass


def phase_replicate():
    common.set_step('pay15.replicate')
    pop = fetch_payments(limit=LIMIT)
    total = len(pop)
    common.log("เริ่ม replicate %d ใบ | DRY_RUN=%s | PAY_TAG=%s" % (total, common.DRY_RUN, PAY_TAG))
    stats = common.Stats('pay15.replicate')
    warnings = {}
    processed = 0
    for rec in pop:
        xmlid = pay_xmlid(rec['id'])
        imd = env['ir.model.data']  # noqa: F821
        existing_id = imd._xmlid_to_res_id(xmlid, raise_if_not_found=False)
        if existing_id:
            stats.skipped += 1
            processed += 1
            continue
        try:
            with env.cr.savepoint():  # noqa: F821
                mv = find_od19_move(rec['move_id'])
                if not mv:
                    stats.skipped += 1
                    warnings['no-move'] = warnings.get('no-move', 0) + 1
                    raise _Rollback()
                if mv.state != 'posted':
                    stats.skipped += 1
                    raise _Rollback()
                vals = build_payment(mv, rec)
                if isinstance(vals, str):
                    stats.error += 1
                    tag = vals.split(':')[0]
                    warnings[tag] = warnings.get(tag, 0) + 1
                    raise _Rollback()
                if common.DRY_RUN:
                    stats.created += 1
                    raise _Rollback()
                pay = env['account.payment'].create(vals)  # noqa: F821
                imd._update_xmlids(
                    [{'xml_id': xmlid, 'record': pay, 'noupdate': True}], update=True)
                stats.created += 1
        except _Rollback:
            pass
        except Exception as exc:  # noqa: BLE001
            stats.error += 1
            warnings['EXC'] = warnings.get('EXC', 0) + 1
            common.log("ล้มเหลว pay#%s move15=%s: %s" % (
                rec['id'], rec['move_id'], str(exc).splitlines()[0]))
        processed += 1
        if not common.DRY_RUN and BATCH and processed % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("... %d/%d | %s" % (processed, total, stats.summary()))
        elif processed % 500 == 0:
            common.log("... %d/%d | %s" % (processed, total, stats.summary()))
    if not common.DRY_RUN:
        env.cr.commit()  # noqa: F821
    common.log("replicate: %s" % stats.summary())
    if warnings:
        common.log("คำเตือน/ข้อผิดพลาด: %s" % warnings)
    return stats


# --------------------------------------------------------------------------
# Verify — เทียบจำนวน/ยอดรวม payment od15 vs od19
# --------------------------------------------------------------------------
def verify():
    common.set_step('pay15.verify')
    clause, params = _date_clause()
    exp = legacy.fetch_all(
        "SELECT count(*) AS n, coalesce(sum(p.amount),0) AS amt "
        "FROM account_payment p JOIN account_move m ON m.id=p.move_id "
        "WHERE m.state='posted' %s" % clause, params)[0]
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([
        ('module', '=', common.MODULE_PREFIX),
        ('model', '=', 'account.payment'),
        ('name', 'like', '%s_%%' % PAY_TAG)])
    pays = env['account.payment'].browse([x.res_id for x in xmlids])  # noqa: F821
    got_n = len(pays)
    got_amt = sum(pays.mapped('amount'))
    common.log("  od15 posted payments: n=%s amt=%.2f" % (exp['n'], float(exp['amt'])))
    common.log("  od19 replicated pays : n=%d amt=%.2f" % (got_n, got_amt))
    common.log("  ต่าง: n=%d amt=%.2f" % (int(exp['n']) - got_n, float(exp['amt']) - got_amt))


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    common.log("sim_replicate_payment15: เริ่ม | %s .. %s | DRY_RUN=%s | บริษัท %s"
               % (D1, D2, common.DRY_RUN, env.company.name))  # noqa: F821

    if os.environ.get('PAY_PREFLIGHT') == '1':
        preflight()
        return

    if os.environ.get('PAY_RESET') == '1' and not common.DRY_RUN:
        phase_reset()
        env.cr.commit()  # noqa: F821

    phase_replicate()
    if not common.DRY_RUN:
        verify()


main()
