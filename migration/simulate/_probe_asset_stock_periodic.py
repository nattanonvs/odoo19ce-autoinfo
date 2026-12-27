# -*- coding: utf-8 -*-
r"""_probe_asset_stock_periodic — Phase 5.3 ตรวจ parity สินทรัพย์ + สินค้าคงคลัง "รายงวด" (รายเดือน)

เทียบ od15 vs od19 ที่ "วันสิ้นเดือน" ทุกเดือน 2022-01 .. 2026-12:
    * สินค้าคงคลัง: มูลค่าสะสม = Σ_{move.date <= month_end} |Σ_SVL value ต่อ move|
    * สินทรัพย์ถาวร: NBV = pv − bf(a.date <= จุดตัด) − dep(dep_date <= จุดตัด)

วิธีรัน: Get-Content ... | python odoo-bin shell -d odoo19_hist ...
"""
import calendar
import os
import sys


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

TAG = os.environ.get('SA_TAG', 'st15rep')
ATAG = os.environ.get('SA_ATAG', 'as15rep')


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


def _month_ends(d1y=2022, d2y=2026):
    out = []
    for y in range(d1y, d2y + 1):
        for m in range(1, 13):
            last = calendar.monthrange(y, m)[1]
            out.append('%04d-%02d-%02d' % (y, m, last))
    return out


def main():
    common.init(env)  # noqa: F821
    _env15()
    common.set_step('sa-periodic')
    common.log("parity สินทรัพย์+สินค้าคงคลัง รายเดือน (วันสิ้นเดือน) 2022-01..2026-12")

    # ---- สินค้าคงคลัง: มูลค่า SVL สะสมต่อเดือน --------------------------
    net_by_move = {}
    for r in legacy.fetch_all(
            "SELECT stock_move_id AS mid, sum(value) AS v "
            "FROM stock_valuation_layer WHERE stock_move_id IS NOT NULL GROUP BY stock_move_id"):
        net_by_move[r['mid']] = float(r['v'] or 0.0)
    od15_moves = []  # (date, value)
    for r in legacy.fetch_all(
            "SELECT m.id, m.date, pp.product_tmpl_id AS tmpl_id "
            "FROM stock_move m LEFT JOIN product_product pp ON pp.id=m.product_id "
            "WHERE m.state='done'"):
        od15_moves.append((str(r['date']), abs(net_by_move.get(r['id'], 0.0))))
    od15_moves.sort()

    imd = env['ir.model.data']  # noqa: F821
    st_xml = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', 'stock.move'),
                         ('name', 'like', '%s_%%' % TAG)])
    od19_moves = []
    for m in env['stock.move'].browse([x.res_id for x in st_xml]).read(['date', 'value']):  # noqa: F821
        od19_moves.append((str(m['date']), abs(m['value'] or 0.0)))
    od19_moves.sort()

    common.log("== สินค้าคงคลัง: มูลค่าสะสม ณ วันสิ้นเดือน (Δ = od19 - od15) ==")
    bad = 0
    i = j = 0
    cv15 = cv19 = 0.0
    ends = _month_ends()
    for end in ends:
        while i < len(od15_moves) and od15_moves[i][0] <= end:
            cv15 += od15_moves[i][1]
            i += 1
        while j < len(od19_moves) and od19_moves[j][0] <= end:
            cv19 += od19_moves[j][1]
            j += 1
        d = round(cv19 - cv15, 2)
        if abs(d) >= 1.0:
            bad += 1
            common.log("   %s od15=%16.2f od19=%16.2f Δ=%12.2f  <-- ต่าง" % (end, cv15, cv19, d))
    common.log("   สรุปสต็อก: เดือนที่ต่าง(≥1.0) = %d / %d" % (bad, len(ends)))

    # ---- สินทรัพย์: NBV ต่อเดือน -----------------------------------------
    as_xml = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', 'account.asset'),
                         ('name', 'like', '%s_%%' % ATAG)])
    assets = env['account.asset'].browse([x.res_id for x in as_xml])  # noqa: F821
    lines = env['account.asset.line'].search(  # noqa: F821
        [('asset_id', 'in', assets.ids), ('type', 'in', ('depreciate', 'remove'))])
    lines_by_asset = {}
    for l in lines:
        lines_by_asset.setdefault(l.asset_id.id, []).append((str(l.line_date), l.amount))

    common.log("== สินทรัพย์ถาวร: NBV ณ วันสิ้นเดือน (Δ = od19 - od15) ==")
    bad_a = 0
    for end in ends:
        r = legacy.fetch_one(
            "SELECT sum(a.value) AS pv, "
            "  sum(CASE WHEN a.date <= %(d)s THEN COALESCE(a.accumulated_depreciation_bf,0) ELSE 0 END) AS bf, "
            "  sum(COALESCE((SELECT sum(d.amount) FROM account_asset_depreciation_line d "
            "       WHERE d.asset_id=a.id AND d.move_check AND d.depreciation_date <= %(d)s),0)) AS dep "
            "FROM account_asset_asset a WHERE a.state IN ('open','close')", {'d': end})
        exp = float(r['pv'] or 0.0) - float(r['bf'] or 0.0) - float(r['dep'] or 0.0)
        got = 0.0
        for a in assets:
            if a.state not in ('open', 'close'):
                continue
            dep = sum(amt for (ld, amt) in lines_by_asset.get(a.id, []) if ld <= end)
            got += (a.purchase_value or 0.0) - dep
        d = round(got - exp, 2)
        if abs(d) >= 1.0:
            bad_a += 1
            common.log("   %s od15=%16.2f od19=%16.2f Δ=%12.2f  <-- ต่าง" % (end, exp, got, d))
    common.log("   สรุปสินทรัพย์: เดือนที่ต่าง(≥1.0) = %d / %d" % (bad_a, len(ends)))


main()
