# -*- coding: utf-8 -*-
"""ตั้งค่าขอบเขตการค้นหาเริ่มต้นหลังติดตั้งโมดูล

สร้าง "ขอบเขตการค้นหา" ให้แอปที่พบบ่อย โดยเลือกเฉพาะโมเดลที่มีอยู่จริงในระบบ
(กัน error กรณีโมดูลนั้นๆ ไม่ได้ติดตั้ง) — ทั้งหมดแก้ไขได้ภายหลังผ่าน
Settings ▸ Technical ▸ ขอบเขตการค้นหาแถบแอป
"""

# (ชื่อขอบเขต, xmlid ของแอป, [(ประเภท, โมเดล, ฟิลด์ค้น, ฟิลด์แสดง, ฟิลด์รอง, สี)])
DEFAULT_SCOPES = [
    (
        "การขาย",
        "sale.sale_menu_root",
        [
            ("ลูกค้า", "res.partner", "name,ref", "name", "city", "#3b5bdb"),
            ("ใบเสนอราคา", "sale.order", "name,client_order_ref", "name", "partner_id", "#c0392b"),
            ("สินค้า", "product.product", "name,default_code", "name", "default_code", "#b7791f"),
            ("ใบแจ้งหนี้", "account.move", "name,ref", "name", "partner_id", "#2f6f4f"),
        ],
    ),
    (
        "การบัญชี",
        "account.menu_finance",
        [
            ("คู่ค้า", "res.partner", "name,ref", "name", "city", "#3b5bdb"),
            ("ใบแจ้งหนี้", "account.move", "name,ref", "name", "partner_id", "#2f6f4f"),
            ("การรับชำระ", "account.payment", "name,memo", "name", "partner_id", "#7048b6"),
            ("รายการบัญชี", "account.move.line", "name,ref", "name", "account_id", "#b7791f"),
        ],
    ),
    (
        "คลังสินค้า",
        "stock.menu_stock_root",
        [
            ("สินค้า", "product.product", "name,default_code", "name", "default_code", "#b7791f"),
            ("ใบรับ/ส่งสินค้า", "stock.picking", "name,origin", "name", "partner_id", "#2f6f4f"),
            ("คลัง", "stock.warehouse", "name,code", "name", "code", "#3b5bdb"),
        ],
    ),
]


def seed_default_scopes(env):
    """สร้างขอบเขตการค้นหาเริ่มต้น (idempotent — ข้ามตัวที่มีอยู่แล้ว)

    ตรวจการมีอยู่ของโมเดลผ่าน ``ir.model`` (ตารางใน DB) แทนการเช็ค registry
    เพราะตอน ``-u`` (migration) โมดูลนี้ถูกโหลด *ก่อน* sale/account/stock
    (ตำแหน่ง ~39/408) โมเดลของโมดูลเหล่านั้นจึงยังไม่อยู่ใน registry ของ process
    แต่แถว ``ir.model`` มีอยู่แล้วใน DB จากการติดตั้งครั้งก่อน
    """
    Scope = env["od19.taskbar.search.scope"]
    Line = env["od19.taskbar.search.scope.line"]
    IrModel = env["ir.model"]
    for name, app_xmlid, lines in DEFAULT_SCOPES:
        if Scope.search_count([("name", "=", name), ("app_xmlid", "=", app_xmlid)]):
            continue
        # จับคู่แต่ละบรรทัดกับ ir.model ที่มีจริงใน DB (ไม่ขึ้นกับลำดับการโหลด)
        resolved = []
        for label, model, search_fields, display_field, meta_field, color in lines:
            model_rec = IrModel.search([("model", "=", model)], limit=1)
            if model_rec:
                resolved.append(
                    (label, model_rec, search_fields, display_field, meta_field, color)
                )
        if not resolved:
            continue
        scope = Scope.create(
            {
                "name": name,
                "app_xmlid": app_xmlid,
                "sequence": (Scope.search_count([]) + 1) * 10,
            }
        )
        for index, (
            label,
            model_rec,
            search_fields,
            display_field,
            meta_field,
            color,
        ) in enumerate(resolved):
            Line.create(
                {
                    "scope_id": scope.id,
                    "sequence": (index + 1) * 10,
                    "label": label,
                    "model_id": model_rec.id,
                    "search_fields": search_fields,
                    "display_field": display_field,
                    "meta_field": meta_field,
                    "color": color,
                    "limit": 5,
                }
            )


def post_init_hook(env):
    """เรียกตอนติดตั้งโมดูลใหม่ (fresh install) เท่านั้น"""
    seed_default_scopes(env)
