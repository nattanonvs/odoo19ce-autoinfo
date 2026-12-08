# -*- coding: utf-8 -*-
r"""sim_replicate_sale_purchase15 — replicate ใบสั่งขาย/ใบสั่งซื้อ จริงของ Odoo 15 เข้า Odoo 19

เป้าหมาย
    ยก "ใบสั่งขาย (sale.order)" และ "ใบสั่งซื้อ (purchase.order)" ของระบบเดิม
    (od15_stage) พร้อม **บรรทัดจริงทุกบรรทัด** (สินค้า/จำนวน/ราคา/ส่วนลด/ภาษี)
    เข้า Odoo 19 ทุกสถานะ ทุกช่วงปี เพื่อให้รายงาน/หน้าจอฝั่งขาย-ซื้อให้ตัวเลขตรง v15

หลักการ
    * 1 ใบ od15 -> 1 ใบ od19 (sale.order / purchase.order) ชนิดเดิม
    * ยก **ทุกสถานะ** — แปลงชื่อสถานะที่ od19 ไม่มีให้เป็นค่าที่เทียบเท่า:
        sale:     done -> sale        (od19 ไม่มี 'done')
        purchase: done -> purchase, returned -> purchase
    * ยึด price_subtotal ของ od15 (ส่วนลดใน od15 ปนทั้ง % และจำนวนเงิน)
      -> ถ้าสูตร qty*price*(1-disc/100) ไม่เท่า price_subtotal ให้ใช้ qty=1,
         price=price_subtotal, disc=0 เพื่อให้ยอดบรรทัดตรงเป๊ะ
    * **ไม่ confirm** ใบสั่ง (ไม่ให้เกิด picking/invoice) — GL และ stock ถูก replicate
      แยกในขั้นตอนอื่น (กันข้อมูลซ้ำ) จึงเขียน state ตรง ๆ
    * ทุกใบผูก External ID __import15__.<model>.<TAG>_<od15 id> → รันซ้ำได้ (idempotent)

วิธีรัน (จาก root โปรเจกต์ c:\odoo-dev\odoo19):
    Get-Content -LiteralPath .\migration\simulate\sim_replicate_sale_purchase15.py -Raw |
        .\venv19\Scripts\python.exe .\odoo-bin shell -c .\odoo.conf `
        -d <odoo19_pdev|odoo19_puat|odoo19_hist> --no-http "--db-filter=^<odoo19_pdev|odoo19_puat|odoo19_hist>$"

ตัวแปรสภาพแวดล้อม
    MIG_DRY_RUN=1     ทดสอบโดยไม่เขียนจริง (สร้างใน savepoint แล้ว rollback)
    SP_PREFLIGHT=1    ตรวจความพร้อมเท่านั้น ไม่เขียน
    SP_RESET=1        ลบใบที่ replicate ไว้เดิมทั้งหมดก่อนเริ่ม
    SP_MODE           sale | purchase | both (ค่าเริ่มต้น both)
    SP_TAG            prefix External ID (ค่าเริ่มต้น sp15rep)
    SP_D1 / SP_D2     กรองช่วงวันที่สั่ง (เว้นว่าง = ทั้งหมด)
    SP_LIMIT          จำกัดจำนวนใบต่อชนิด (0 = ทั้งหมด)
    SP_BATCH          commit ทุกกี่ใบ (ค่าเริ่มต้น 200)
"""
import os
import sys
import re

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
MODE = os.environ.get('SP_MODE', 'both').strip().lower()
TAG = os.environ.get('SP_TAG', 'sp15rep')
LIMIT = int(os.environ.get('SP_LIMIT', '0') or '0')
BATCH = int(os.environ.get('SP_BATCH', '200') or '200')
D1 = (os.environ.get('SP_D1') or '').strip() or None
D2 = (os.environ.get('SP_D2') or '').strip() or None

DO_SALE = MODE in ('both', 'sale')
DO_PURCHASE = MODE in ('both', 'purchase')

# แปลงสถานะ od15 -> od19
SALE_STATE = {
    'draft': 'draft', 'sent': 'sent', 'sale': 'sale',
    'done': 'sale', 'cancel': 'cancel', 'returned': 'sale',
}
PURCH_STATE = {
    'draft': 'draft', 'sent': 'sent', 'to approve': 'to approve',
    'purchase': 'purchase', 'done': 'purchase', 'cancel': 'cancel',
    'returned': 'purchase',
}

# ภาษี: od15 name -> od19 tax name
TMAP = {k: (v.get('od19_tax_name') or '').strip()
        for k, v in common.load_map('tax_map.csv').items()}
# เงื่อนไขชำระ: od15 name -> od19 name
PTMAP = {k: (v.get('od19_term_name') or k).strip()
         for k, v in common.load_map('payment_term_map.csv').items()}
# หน่วยนับ: od15 name -> od19 name
UOMMAP = {k: (v.get('od19_uom') or k).strip()
          for k, v in common.load_map('uom_map.csv').items()}

SPECIAL_TAX = {'Undue VAT(P)7%': 'undue_vat_p_7'}

# แคช
_c = {}

# ลำดับ revision ต่อใบ (กัน unique ของ OCA sale_order_revision)
#   od15 มีชื่อใบซ้ำกันจริง -> od19 บังคับ (unrevisioned_name, revision_number, company_id)
#   จึงไล่ revision_number ขึ้นตามลำดับการพบชื่อเดิม (คำนวณล่วงหน้าแบบ deterministic)
_REV_SEQ = {'sale': {}, 'purchase': {}}


def _xmlid_rec(model, legacy_id):
    xmlid = common.get_xmlid(model, legacy_id)
    rid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
    return env[model].browse(rid) if rid else None  # noqa: F821


def _filter_fields(model, vals):
    """คืนเฉพาะฟิลด์ที่มีอยู่จริงในโมเดล (กันฟิลด์ที่ od19 เปลี่ยนชื่อ/ตัดออก)."""
    return {k: v for k, v in vals.items() if model._fields.get(k) is not None}


# --------------------------------------------------------------------------
# ตัวช่วยอ้างอิง od19
# --------------------------------------------------------------------------
def partner19(legacy_id):
    if not legacy_id:
        return None
    k = ('p', legacy_id)
    if k in _c:
        return _c[k]
    r = _xmlid_rec('res.partner', legacy_id)
    _c[k] = r
    return r


def product19(tmpl_id):
    if not tmpl_id:
        return None
    k = ('pr', tmpl_id)
    if k in _c:
        return _c[k]
    t = _xmlid_rec('product.template', tmpl_id)
    r = None
    if t:
        # ต้องมองเห็น variant ที่ถูก archive ด้วย (active_test=False) มิฉะนั้นสินค้า
        # ที่ถูกปิดใช้งานภายหลังแต่ถูกอ้างในใบสั่งเก่าจะหาไม่เจอ
        r = env['product.product'].with_context(active_test=False).search(  # noqa: F821
            [('product_tmpl_id', '=', t.id)], limit=1)
    _c[k] = r
    return r


def pricelist19(legacy_id):
    if not legacy_id:
        return None
    return _xmlid_rec('product.pricelist', legacy_id)


def user19(legacy_id):
    if not legacy_id:
        return None
    return _xmlid_rec('res.users', legacy_id)


def payment_term19(legacy_id):
    if not legacy_id:
        return None
    k = ('pt', legacy_id)
    if k in _c:
        return _c[k]
    name15 = _OD15_PT_NAME.get(legacy_id)
    r = None
    if name15:
        od19_name = PTMAP.get(name15, name15)
        r = env['account.payment.term'].search([('name', '=', od19_name)], limit=1)  # noqa: F821
    _c[k] = r
    return r


def uom19(legacy_id):
    if not legacy_id:
        return None
    k = ('u', legacy_id)
    if k in _c:
        return _c[k]
    name15 = _OD15_UOM_NAME.get(legacy_id)
    r = None
    if name15:
        od19_name = UOMMAP.get(name15, name15)
        r = env['uom.uom'].search([('name', '=', od19_name)], limit=1)  # noqa: F821
    _c[k] = r
    return r


def tax19(name15, is_purchase):
    if not name15:
        return None, None
    k = ('t', name15, bool(is_purchase))
    if k in _c:
        return _c[k]
    sp = SPECIAL_TAX.get(name15)
    if sp:
        xmlid = common.get_xmlid('account.tax', sp)
        tid = env['ir.model.data']._xmlid_to_res_id(xmlid, raise_if_not_found=False)  # noqa: F821
        if tid:
            res = (env['account.tax'].browse(tid), None)  # noqa: F821
            _c[k] = res
            return res
    use = 'purchase' if is_purchase else 'sale'
    name19 = TMAP.get(name15)
    if name19:
        t = env['account.tax'].search(  # noqa: F821
            [('name', '=', name19), ('type_tax_use', '=', use)], limit=1)
        if not t:
            t = env['account.tax'].search([('name', '=', name19)], limit=1)  # noqa: F821
        res = (t, None) if t else (None, 'no-tax:%s' % name19)
        _c[k] = res
        return res
    m = re.search(r'(\d+(?:\.\d+)?)%', name15 or '')
    if m:
        amount = float(m.group(1))
        t = env['account.tax'].search(  # noqa: F821
            [('amount', '=', amount), ('type_tax_use', '=', use)], limit=1)
        if not t:
            t = env['account.tax'].search([('amount', '=', amount)], limit=1)  # noqa: F821
        if t:
            _c[k] = (t, None)
            return t, None
    res = (None, 'no-tmap:%s' % name15)
    _c[k] = res
    return res


# --------------------------------------------------------------------------
# ตารางอ้างอิงจาก od15 (id -> name) สำหรับเงื่อนไขชำระ / หน่วยนับ
# --------------------------------------------------------------------------
_OD15_PT_NAME = {}
_OD15_UOM_NAME = {}


def load_od15_lookups():
    for r in legacy.fetch_all("SELECT id, name FROM account_payment_term"):
        _OD15_PT_NAME[r['id']] = r['name']
    for r in legacy.fetch_all("SELECT id, name FROM uom_uom"):
        _OD15_UOM_NAME[r['id']] = r['name']


# --------------------------------------------------------------------------
# ดึงข้อมูลจาก od15
# --------------------------------------------------------------------------
def _date_where(alias, params):
    where = []
    if D1:
        where.append("%s.date_order >= %%(%s_d1)s" % (alias, alias))
        params['%s_d1' % alias] = D1
    if D2:
        where.append("%s.date_order <= %%(%s_d2)s" % (alias, alias))
        params['%s_d2' % alias] = D2
    return (" AND " + " AND ".join(where)) if where else ""


def fetch_orders(model):
    """คืน list ของใบสั่ง (sale_order / purchase_order) เรียงตามวันที่."""
    params = {}
    w = _date_where('o', params)
    if model == 'sale':
        sql = (
            "SELECT o.id, o.name, o.state, o.date_order, o.partner_id, "
            "       o.partner_invoice_id, o.partner_shipping_id, o.pricelist_id, "
            "       o.user_id, o.payment_term_id, o.client_order_ref, o.origin, "
            "       o.note, o.validity_date, o.company_id "
            "FROM sale_order o WHERE true" + w + " ORDER BY o.date_order, o.id")
    else:
        sql = (
            "SELECT o.id, o.name, o.state, o.date_order, o.date_approve, o.partner_id, "
            "       o.partner_ref, o.origin, o.notes, o.user_id, o.payment_term_id, "
            "       o.company_id "
            "FROM purchase_order o WHERE true" + w + " ORDER BY o.date_order, o.id")
    rows = legacy.fetch_all(sql, params)
    if LIMIT > 0:
        rows = rows[:LIMIT]
    return rows


def fetch_lines(model):
    """คืน dict: order_id -> [บรรทัด...] (เรียงตาม sequence)."""
    params = {}
    w = _date_where('o', params)
    if model == 'sale':
        sql = (
            "SELECT l.id, l.order_id, l.sequence, l.product_id, "
            "       pp.product_tmpl_id AS tmpl_id, l.name, l.product_uom_qty AS qty, "
            "       l.product_uom, l.price_unit, l.discount, l.price_subtotal, l.display_type "
            "FROM sale_order_line l JOIN sale_order o ON o.id = l.order_id "
            "LEFT JOIN product_product pp ON pp.id = l.product_id "
            "WHERE true" + w + " ORDER BY l.order_id, l.sequence, l.id")
        rel_model, rel_fk = 'sale.order.line', 'sale_order_line_id'
    else:
        sql = (
            "SELECT l.id, l.order_id, l.sequence, l.product_id, "
            "       pp.product_tmpl_id AS tmpl_id, l.name, l.product_qty AS qty, "
            "       l.product_uom, l.price_unit, l.discount, l.price_subtotal, "
            "       l.display_type, l.date_planned "
            "FROM purchase_order_line l JOIN purchase_order o ON o.id = l.order_id "
            "LEFT JOIN product_product pp ON pp.id = l.product_id "
            "WHERE true" + w + " ORDER BY l.order_id, l.sequence, l.id")
        rel_model, rel_fk = 'purchase.order.line', 'purchase_order_line_id'

    rows = legacy.fetch_all(sql, params)
    if LIMIT > 0:
        keep = set(r['id'] for r in fetch_orders(model))
        rows = [r for r in rows if r['order_id'] in keep]
    grouped = {}
    for r in rows:
        grouped.setdefault(r['order_id'], []).append(r)

    # ภาษีต่อบรรทัด (จากตาราง rel)
    tax_map = {}
    rel_table = ('account_tax_sale_order_line_rel' if model == 'sale'
                 else 'account_tax_purchase_order_line_rel')
    tax_rows = legacy.fetch_all(
        "SELECT r.%s AS lid, t.name AS name FROM %s r "
        "JOIN account_tax t ON t.id = r.account_tax_id" % (rel_fk, rel_table))
    for r in tax_rows:
        tax_map.setdefault(r['lid'], []).append(r['name'])
    return grouped, tax_map


# --------------------------------------------------------------------------
# สร้างบรรทัด
# --------------------------------------------------------------------------
def _line_vals(model, r, tax_map, warns, fallback_date):
    dt = r['display_type']
    if dt:
        # บรรทัดกลุ่ม/หมายเหตุ — od19 ไม่ให้มี product/price
        # แต่ purchase.order.line.product_qty เป็น required (DB NOT NULL)
        # จึงต้องส่ง 0.0 เสมอสำหรับบรรทัด display มิฉะนั้น insert จะล้มเหลว
        vals = {'display_type': dt, 'name': r['name'] or '', 'sequence': r['sequence'] or 0}
        if model == 'purchase':
            vals['product_qty'] = 0.0
        return vals
    prod = product19(r['tmpl_id'])
    if not prod:
        warns.append('no-product:tmpl=%s' % r['tmpl_id'])
        return None
    uom = uom19(r['product_uom']) or prod.uom_id
    if not uom:
        warns.append('no-uom:%s' % r['product_uom'])
        return None
    qty = float(r['qty'] if r['qty'] is not None else 1.0)
    pu = float(r['price_unit'] or 0.0)
    dc = float(r['discount'] or 0.0)
    sub = round(float(r['price_subtotal'] or 0.0), 2)
    recomputed = round(qty * pu * (1 - dc / 100.0), 2) if 0 <= dc <= 100 else None
    if recomputed != sub:
        qty, pu, dc = 1.0, sub, 0.0  # ยึด price_subtotal ของ od15
    tax_ids = []
    for tname in (tax_map.get(r['id']) or []):
        t, terr = tax19(tname, model == 'purchase')
        if t:
            tax_ids.append(t.id)
        else:
            warns.append(terr)
    vals = {
        'product_id': prod.id,
        'name': (r['name'] or '') or '/',
        'product_uom_id': uom.id,
        'price_unit': pu,
        'discount': dc,
        'tax_ids': [(6, 0, tax_ids)],
        'sequence': r['sequence'] or 0,
    }
    if model == 'purchase':
        vals['product_qty'] = qty
        vals['date_planned'] = r['date_planned'] or fallback_date
    else:
        vals['product_uom_qty'] = qty
    return vals


# --------------------------------------------------------------------------
# ลำดับ revision ล่วงหน้า (deterministic) สำหรับชื่อใบที่ซ้ำกัน
# --------------------------------------------------------------------------
def compute_rev_seq():
    for model in ('sale', 'purchase'):
        cnt = {}
        seq = _REV_SEQ[model]
        for o in fetch_orders(model):
            n = o['name']
            seq[o['id']] = cnt.get(n, 0)
            cnt[n] = cnt.get(n, 0) + 1


# --------------------------------------------------------------------------
# สร้างใบสั่ง
# --------------------------------------------------------------------------
def build_order(model, rec, lines, tax_map, warns):
    p = partner19(rec['partner_id'])
    if not p:
        return 'no-partner:%s' % rec['partner_id']
    company = env['res.company'].browse(rec['company_id']) if rec.get('company_id') else env.company  # noqa: F821
    if not company.exists():
        company = env.company  # noqa: F821

    line_cmds = []
    for r in lines:
        lv = _line_vals(model, r, tax_map, warns, rec['date_order'])
        if lv:
            line_cmds.append((0, 0, lv))
    # หมายเหตุ: ใบสั่งเดิมบางใบ (โดยเฉพาะ draft/cancel) ไม่มีบรรทัดสินค้าจริง
    # ต้องสร้างใบเปล่าให้ได้เพื่อให้จำนวนใบต่อปี/สถานะตรงกับ od15

    if model == 'sale':
        od19_state = SALE_STATE.get(rec['state'], 'draft')
        hd = {
            'name': rec['name'],
            'date_order': rec['date_order'],
            'partner_id': p.id,
            'partner_invoice_id': (partner19(rec['partner_invoice_id']) or p).id,
            'partner_shipping_id': (partner19(rec['partner_shipping_id']) or p).id,
            'pricelist_id': (pricelist19(rec['pricelist_id']) or False) and pricelist19(rec['pricelist_id']).id,
            'user_id': (user19(rec['user_id']) or False) and user19(rec['user_id']).id,
            'payment_term_id': (payment_term19(rec['payment_term_id']) or False)
                                 and payment_term19(rec['payment_term_id']).id,
            'client_order_ref': rec['client_order_ref'] or False,
            'origin': rec['origin'] or False,
            'note': rec['note'] or False,
            'validity_date': rec['validity_date'] or False,
            'company_id': company.id,
            'order_line': line_cmds,
            # กัน unique ของ OCA sale_order_revision: ชื่อซ้ำ -> ไล่ revision_number
            'unrevisioned_name': rec['name'],
            'revision_number': _REV_SEQ['sale'].get(rec['id'], 0),
        }
        Order = env['sale.order']  # noqa: F821
    else:
        od19_state = PURCH_STATE.get(rec['state'], 'draft')
        hd = {
            'name': rec['name'],
            'date_order': rec['date_order'],
            'date_approve': rec['date_approve'] or rec['date_order'],
            'partner_id': p.id,
            'partner_ref': rec['partner_ref'] or False,
            'origin': rec['origin'] or False,
            'notes': rec['notes'] or False,
            'user_id': (user19(rec['user_id']) or False) and user19(rec['user_id']).id,
            'payment_term_id': (payment_term19(rec['payment_term_id']) or False)
                                 and payment_term19(rec['payment_term_id']).id,
            'company_id': company.id,
            'order_line': line_cmds,
        }
        Order = env['purchase.order']  # noqa: F821

    hd = _filter_fields(Order, hd)
    # ข้ามกลไก gate/guard ของโมดูลธุรกิจระหว่างย้ายข้อมูลประวัติ:
    #   install_demo                    -> od19_sales_customer_risk_gate
    #        (module มี escape hatch นี้อยู่แล้ว: ข้าม credit/blacklist gate
    #         สำหรับข้อมูลที่ไม่ได้สร้างโดยผู้ใช้ — ใช้กับ migration ได้ตรง ๆ)
    #   od19_skip_approval_invalidation -> od19_purchase_procurement_core
    ctx = dict(common.MIG_CONTEXT)
    ctx['install_demo'] = True
    ctx['od19_skip_approval_invalidation'] = True

    # สร้างด้วยสถานะ draft เสมอ:
    #   sale_stock.sale_order_line.create() เรียก _action_launch_stock_rule()
    #   เฉพาะบรรทัดที่ state == 'sale' -> ถ้าสร้างเป็น 'sale' ทันทีจะไปสร้าง
    #   picking และชน constraint DEPT ของ od19_delivery_label
    hd['state'] = 'draft'
    order = Order.with_context(**ctx).create(hd)

    # เขียนสถานะจริงทีหลัง — ตั้ง state ที่ระดับตาราง (SQL) เพื่อข้าม gate ธุรกิจ:
    #   * OCA base_tier_validation บังคับให้ draft/sent/waiting_approval -> sale
    #     ต้องผ่านการอนุมัติเสมอ (need_validation) และเวอร์ชันนี้ไม่มี context
    #     flag ให้ข้ามด่าน _tier_validation_check_state_on_write
    #   * sale_stock/purchase_stock สร้าง picking เมื่อยืนยันผ่าน workflow จริง
    # ใบสั่งเหล่านี้เป็น "ประวัติ" ที่ต้องคงสภาพเดิม (ไม่ต้องเดิน workflow)
    # จึง set state ตรง ๆ แล้วให้ ORM คำนวณฟิลด์ stored-computed ที่อ้าง state ใหม่
    if od19_state != 'draft':
        env.cr.execute(  # noqa: F821
            'UPDATE %s SET state = %%s WHERE id = %%s' % Order._table,
            (od19_state, order.id))
        if model == 'sale' and rec['state'] == 'done':
            env.cr.execute(  # noqa: F821
                'UPDATE %s SET locked = true WHERE id = %%s' % Order._table,
                (order.id,))
        order.invalidate_recordset()
        order.modified(['state'])
    return order


# --------------------------------------------------------------------------
# Preflight
# --------------------------------------------------------------------------
def preflight():
    common.set_step('sp.preflight')
    common.log("ตรวจความพร้อม | MODE=%s | ช่วง %s..%s" % (MODE, D1 or 'ทั้ง', D2 or 'ทั้งหมด'))
    for model in (('sale', 'purchase') if MODE == 'both' else (MODE,)):
        orders = fetch_orders(model)
        lines, tax_map = fetch_lines(model)
        by_state = {}
        miss_p = miss_prod = miss_uom = 0
        for o in orders:
            by_state[o['state']] = by_state.get(o['state'], 0) + 1
            if not partner19(o['partner_id']):
                miss_p += 1
        for oid, ls in lines.items():
            for r in ls:
                if r['display_type']:
                    continue
                if not product19(r['tmpl_id']):
                    miss_prod += 1
                if not uom19(r['product_uom']):
                    miss_uom += 1
        common.log("  [%s] ใบสั่ง %d ใบ | สถานะ %s" % (model, len(orders), by_state))
        common.log("  [%s] บรรทัด %d | partner ไม่เจอ %d | product ไม่เจอ %d | uom ไม่เจอ %d"
                   % (model, sum(len(v) for v in lines.values()), miss_p, miss_prod, miss_uom))
        # ภาษี
        mtax = {}
        for lid, names in tax_map.items():
            for n in names:
                mtax[n] = mtax.get(n, 0) + 1
        bad = []
        for n in sorted(mtax):
            t, err = tax19(n, model == 'purchase')
            if not t:
                bad.append('%s x%d' % (n, mtax[n]))
        common.log("  [%s] ภาษีที่ใช้ %d ชนิด | หาไม่เจอ %d: %s" % (model, len(mtax), len(bad), bad))
    common.log("  preflight เสร็จสิ้น")


# --------------------------------------------------------------------------
# Reset
# --------------------------------------------------------------------------
def phase_reset():
    common.set_step('sp.reset')
    imd = env['ir.model.data']  # noqa: F821
    for model, Model in (('sale.order', env['sale.order']),  # noqa: F821
                         ('purchase.order', env['purchase.order'])):  # noqa: F821
        xmlids = imd.search([
            ('module', '=', common.MODULE_PREFIX),
            ('model', '=', model),
            ('name', 'like', '%s_%%' % TAG)])
        recs = Model.browse([x.res_id for x in xmlids])
        n = len(recs)
        if not n:
            continue
        # ยกเลิกก่อนลบ (บางใบ locked) แล้วลบ
        recs.filtered(lambda r: r.state not in ('cancel',)).write({'state': 'cancel'})
        recs.unlink()
        imd.browse(xmlids.ids).unlink()
        common.log("reset: [%s] ลบแล้ว %d ใบ" % (model, n))


# --------------------------------------------------------------------------
# Replicate
# --------------------------------------------------------------------------
class _Rollback(Exception):
    pass


def phase_replicate(model):
    common.set_step('sp.%s' % model)
    orders = fetch_orders(model)
    lines, tax_map = fetch_lines(model)
    total = len(orders)
    common.log("เริ่ม replicate [%s] %d ใบ | DRY_RUN=%s | TAG=%s" % (model, total, common.DRY_RUN, TAG))
    stats = common.Stats('sp.%s' % model)
    warnings = {}
    imd = env['ir.model.data']  # noqa: F821
    xml_model = 'sale.order' if model == 'sale' else 'purchase.order'
    Model = env[xml_model]  # noqa: F821
    for i, rec in enumerate(orders, 1):
        key = '%s_%s' % (TAG, rec['id'])
        xmlid = common.get_xmlid(xml_model, key)
        existing_id = imd._xmlid_to_res_id(xmlid, raise_if_not_found=False)
        if existing_id:
            stats.skipped += 1
        else:
            try:
                with env.cr.savepoint():  # noqa: F821
                    warns = []
                    order = build_order(model, rec, lines.get(rec['id'], []), tax_map, warns)
                    if isinstance(order, str):
                        stats.error += 1
                        warnings[order.split(':')[0]] = warnings.get(order.split(':')[0], 0) + 1
                        raise _Rollback()
                    for w in warns:
                        warnings[w.split(':')[0]] = warnings.get(w.split(':')[0], 0) + 1
                    if common.DRY_RUN:
                        stats.created += 1
                        raise _Rollback()
                    imd._update_xmlids(
                        [{'xml_id': xmlid, 'record': order, 'noupdate': True}], update=True)
                    stats.created += 1
            except _Rollback:
                pass
            except Exception as exc:  # noqa: BLE001
                stats.error += 1
                warnings['EXC'] = warnings.get('EXC', 0) + 1
                common.log("ล้มเหลว [%s] %s: %s" % (model, rec['name'], str(exc).splitlines()[0]))
                if os.environ.get('SP_TRACE') == '1':
                    import traceback as _tb
                    common.log(_tb.format_exc())
        if not common.DRY_RUN and BATCH and i % BATCH == 0:
            env.cr.commit()  # noqa: F821
            common.log("... %d/%d | %s" % (i, total, stats.summary()))
        elif i % 500 == 0:
            common.log("... %d/%d | %s" % (i, total, stats.summary()))
    if not common.DRY_RUN:
        env.cr.commit()  # noqa: F821
    common.log("replicate [%s]: %s" % (model, stats.summary()))
    if warnings:
        common.log("คำเตือน/ข้อผิดพลาด [%s]: %s" % (model, warnings))
    return stats


# --------------------------------------------------------------------------
# Verify — เทียบจำนวนใบต่อปี/สถานะ od15 vs od19
# --------------------------------------------------------------------------
def verify(model):
    common.set_step('sp.verify.%s' % model)
    table = 'sale_order' if model == 'sale' else 'purchase_order'
    xml_model = 'sale.order' if model == 'sale' else 'purchase.order'
    state_map = SALE_STATE if model == 'sale' else PURCH_STATE
    rows = legacy.fetch_all(
        "SELECT to_char(date_order,'YYYY') AS yr, state, count(*) AS n "
        "FROM %s GROUP BY 1,2" % table)
    exp = {}
    for r in rows:
        if D1 and (r['yr'] < D1[:4]):
            continue
        if D2 and (r['yr'] > D2[:4]):
            continue
        st = state_map.get(r['state'], r['state'])
        k = (r['yr'], st)
        exp[k] = exp.get(k, 0) + r['n']
    # od19 นับจาก XMLID ที่ replicate ไว้
    imd = env['ir.model.data']  # noqa: F821
    xmlids = imd.search([('module', '=', common.MODULE_PREFIX),
                         ('model', '=', xml_model),
                         ('name', 'like', '%s_%%' % TAG)])
    recs = env[xml_model].browse([x.res_id for x in xmlids])  # noqa: F821
    got = {}
    for r in recs.read(['date_order', 'state']):
        yr = str(r['date_order'])[:4]
        k = (yr, r['state'])
        got[k] = got.get(k, 0) + 1
    common.log("เทียบจำนวนใบ [%s] ต่อปี/สถานะ" % model)
    bad = 0
    for k in sorted(set(exp) | set(got)):
        e, g = exp.get(k, 0), got.get(k, 0)
        flag = '' if e == g else '  <-- ต่าง'
        if flag:
            bad += 1
        common.log("  %s %-10s od15=%5d od19=%5d%s" % (k[0], k[1], e, g, flag))
    common.log("  สรุป [%s]: รายการต่าง %d" % (model, bad))


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    common.init(env)  # noqa: F821
    _bootstrap_od15_env()
    load_od15_lookups()
    compute_rev_seq()
    common.log("sim_replicate_sale_purchase15: เริ่ม | MODE=%s | DRY_RUN=%s | บริษัท %s"
               % (MODE, common.DRY_RUN, env.company.name))  # noqa: F821

    if os.environ.get('SP_PREFLIGHT') == '1':
        preflight()
        return

    if os.environ.get('SP_RESET') == '1' and not common.DRY_RUN:
        phase_reset()
        env.cr.commit()  # noqa: F821

    if DO_SALE:
        phase_replicate('sale')
    if DO_PURCHASE:
        phase_replicate('purchase')

    verify('sale')
    verify('purchase')
    common.log("sim_replicate_sale_purchase15: เสร็จสิ้น")


main()
