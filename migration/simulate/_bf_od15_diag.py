# -*- coding: utf-8 -*-
r"""Diag: ตรวจฝั่ง od15 ว่าทำไม GL ต่อบัญชีของปี 2025 ออกมา 0
รันแบบ read-only ผ่าน odoo shell (rollback) — ใช้ legacy module เท่านั้น
"""
import os
import sys
sys.path.insert(0, os.path.join(os.getcwd(), 'migration', 'import'))
import common  # noqa: E402
import legacy  # noqa: E402

DOC_TYPES = ('out_invoice', 'in_invoice', 'out_refund', 'in_refund')
D1, D2 = '2025-01-01', '2025-12-31'


def log(*a):
    print('[diag]', *a)


log('columns of od15 account_move_line:')
for r in legacy.fetch_all(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name='account_move_line' ORDER BY ordinal_position"):
    log('   ', r['column_name'], r['data_type'])

log('')
log('od15 account_move columns (subset):')
for r in legacy.fetch_all(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name='account_move' AND column_name IN "
        "('move_type','state','date','company_id') ORDER BY column_name"):
    log('   ', r['column_name'])

log('')
n = legacy.fetch_one("SELECT count(*) AS n FROM account_move WHERE state='posted'")['n']
log('od15 posted moves (ทั้งหมด) =', n)
n2 = legacy.fetch_one(
    "SELECT count(*) AS n FROM account_move WHERE state='posted' "
    "AND move_type IN ('out_invoice','in_invoice','out_refund','in_refund')")['n']
log('od15 posted doc-type moves =', n2)
n3 = legacy.fetch_one(
    "SELECT count(*) AS n FROM account_move WHERE state='posted' AND date >= %(d1)s "
    "AND date <= %(d2)s", {'d1': D1, 'd2': D2})['n']
log('od15 posted moves ในช่วง 2025 =', n3)

n4 = legacy.fetch_one(
    "SELECT count(*) AS n FROM account_move_line aml JOIN account_move am ON am.id = aml.move_id "
    "WHERE am.state='posted' AND am.move_type IN ('out_invoice','in_invoice','out_refund','in_refund') "
    "AND am.company_id = 1 AND aml.date >= %(d1)s AND aml.date <= %(d2)s",
    {'d1': D1, 'd2': D2})['n']
log('od15 aml (ผ่านเงื่อนไข date=aml.date) =', n4)

n5 = legacy.fetch_one(
    "SELECT count(*) AS n FROM account_move_line aml JOIN account_move am ON am.id = aml.move_id "
    "WHERE am.state='posted' AND am.move_type IN ('out_invoice','in_invoice','out_refund','in_refund') "
    "AND am.company_id = 1 AND am.date >= %(d1)s AND am.date <= %(d2)s",
    {'d1': D1, 'd2': D2})['n']
log('od15 aml (ผ่านเงื่อนไข date=am.date) =', n5)

rows = legacy.fetch_all(
    "SELECT aml.account_id AS aid, SUM(aml.debit) AS d, SUM(aml.credit) AS c, count(*) AS n "
    "FROM account_move_line aml JOIN account_move am ON am.id = aml.move_id "
    "WHERE am.state='posted' AND am.move_type IN ('out_invoice','in_invoice','out_refund','in_refund') "
    "AND am.company_id = 1 AND aml.date >= %(d1)s AND aml.date <= %(d2)s "
    "GROUP BY aml.account_id ORDER BY SUM(aml.debit+aml.credit) DESC LIMIT 8",
    {'d1': D1, 'd2': D2})
log('od15 GROUP BY account_id (top 8):')
for r in rows:
    log('    aid=%s n=%s D=%.2f C=%.2f' % (r['aid'], r['n'], float(r['d'] or 0), float(r['c'] or 0)))

log('')
log('ทดสอบ xmlid mapping account.account (5 ตัวแรกจากผลข้างบน):')
for r in rows[:5]:
    xmlid = common.get_xmlid('account.account', r['aid'])
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    log('    od15 aid=%s -> xmlid=%s -> od19 rid=%s' % (r['aid'], xmlid, rid))
