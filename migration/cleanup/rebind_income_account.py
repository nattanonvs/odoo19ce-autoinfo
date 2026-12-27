# -*- coding: utf-8 -*-
"""rebind_income_account — ผูกบัญชีรายได้เริ่มต้นของ Customer Invoices เป็น 4110.01

เปลี่ยน "ค่าตั้งต้น/config" ที่ปัจจุบันชี้ 4110.00 (รายได้จากการขาย) ให้ชี้
4110.01 (รายได้ขาย-ขาย) ตามคำยืนยันผู้ใช้ — ครอบคลุม 3 กลุ่ม:
    1) res.company.income_account_id           (บริษัท)
    2) account.journal.default_account_id       (สมุดรายวันขาย)
    3) product.category.property_account_income_categ_id
       (+ product.template.property_account_income_id ถ้ามีตั้งรายตัว)

บัญชีต้นทางที่รองรับ: 4110.00 และ 411100 (legacy 6 หลัก)
    — เผื่อ DB ที่ยังไม่ได้รัน remap round 2 (เช่น pdev ที่ยังชี้ 411100)
    — บน hist 411100 ถูก archive แล้วและไม่มีจุดอ้างอิง จึงไม่ถูกแตะ

หลักการ (เหมือน remap_accounts*.py):
    * เขียนข้อมูลผ่าน ORM เท่านั้น (ไม่ใช้ SQL ตรงสำหรับการเขียน)
    * ไม่แตะรายการที่ลงบัญชีแล้ว (account.move.line)
    * ค่าเริ่มต้นเป็น DRY-RUN — ต้องตั้ง OD19_REMAP_CONFIRM=1 จึงเขียนจริง

วิธีใช้ (รันจาก root ของโปรเจกต์ c:\\odoo-dev\\odoo19):

    # 1) ดูผล (ไม่เขียนจริง)
    Get-Content -Raw migration\\cleanup\\rebind_income_account.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d <db> --no-http

    # 2) เขียนจริง
    $env:OD19_REMAP_CONFIRM = "1"
    Get-Content -Raw migration\\cleanup\\rebind_income_account.py |
        venv19\\Scripts\\python.exe odoo-bin shell -c odoo.conf -d <db> --no-http
    Remove-Item Env:\\OD19_REMAP_CONFIRM
"""
import os

CONFIRM = os.environ.get('OD19_REMAP_CONFIRM', '') == '1'
DRY_RUN = not CONFIRM

SOURCE_CODES = ('4110.00', '411100')   # ต้นทาง (ค่าเดิม) -> ปลายทาง
TARGET_CODE = '4110.01'

# (model, field, is_company_dependent)
FIELDS = (
    ('res.company', 'income_account_id', False),
    ('account.journal', 'default_account_id', False),
    ('product.category', 'property_account_income_categ_id', True),
    ('product.template', 'property_account_income_id', True),
)


def log(msg):
    print("REBIND| %s" % msg, flush=True)


def _find(env, model, fname, old_id, company_dep):
    """คืนรายการ (rec) ที่ฟิลด์ชี้ไปบัญชีเดิม; จัดการฟิลด์ company_dependent ต่อบริษัท."""
    Model = env[model].sudo().with_context(active_test=False)
    if not company_dep:
        return [(None, r) for r in Model.search([(fname, '=', old_id)])]
    out = []
    for comp in env['res.company'].sudo().search([]):
        for r in Model.with_company(comp).search([(fname, '=', old_id)]):
            out.append((comp.id, r))
    return out


def main():
    env = globals()['env']  # noqa: F821 — มีให้โดย odoo shell
    db = env.cr.dbname
    log("ฐานข้อมูล: %s | โหมด: %s" % (db, "DRY-RUN (อ่านอย่างเดียว)" if DRY_RUN else "WRITE (เขียนจริง)"))

    Acct = env['account.account'].sudo().with_context(active_test=False)
    target = Acct.search([('code', '=', TARGET_CODE)], limit=1)
    if not target:
        log("!! ไม่พบบัญชีปลายทาง %s — หยุด" % TARGET_CODE)
        return
    sources = {a.id: a.code for code in SOURCE_CODES
               for a in [Acct.search([('code', '=', code)], limit=1)] if a}
    log("บัญชีต้นทางที่พบ: %s | ปลายทาง: %s (id=%d)" % (
        ", ".join("%s(id=%d)" % (c, i) for i, c in sources.items()),
        TARGET_CODE, target.id))

    planned = []
    for model, fname, company_dep in FIELDS:
        if model not in env:
            continue
        for old_id, old_code in sources.items():
            for comp_id, rec in _find(env, model, fname, old_id, company_dep):
                planned.append((model, fname, comp_id, rec.id, old_code))

    if not planned:
        log("ไม่พบจุดที่ต้องเปลี่ยน — ไม่มี config ชี้ %s" % "/".join(SOURCE_CODES))
        return

    for model, fname, comp_id, rid, old_code in planned:
        log("  %s.%s%s rec=%d : %s -> %s" % (
            model, fname, (" company=%d" % comp_id) if comp_id else "",
            rid, old_code, TARGET_CODE))

    if DRY_RUN:
        log("DRY-RUN — จะเปลี่ยน %d จุด (ตั้ง OD19_REMAP_CONFIRM=1 เพื่อเขียนจริง)" % len(planned))
        return

    done = 0
    for model, fname, comp_id, rid, old_code in planned:
        rec = env[model].sudo().browse(rid)
        if comp_id:
            rec = rec.with_company(comp_id)
        try:
            with env.cr.savepoint():
                rec.write({fname: target.id})
            done += 1
        except Exception as exc:
            lines = str(exc).strip().splitlines()
            log("!! เขียนไม่สำเร็จ %s.%s rec=%d: %s" % (
                model, fname, rid, (lines[0] if lines else exc)[:180]))
    env.cr.commit()
    log("เขียนสำเร็จ %d/%d จุด" % (done, len(planned)))


main()
