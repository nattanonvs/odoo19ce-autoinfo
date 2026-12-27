# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

{
    "name": "OD19 Purchase Demand Consolidation",
    "version": "19.0.1.0.0",
    "category": "Purchase/Purchase",
    "summary": "ศูนย์รวมความต้องการซื้อ — รวมใบขอซื้อที่อนุมัติแล้วหลายใบ/หลายแผนก "
    "เพื่อสร้างอำนาจต่อรองราคา แล้วออก RFQ แยกผู้ขายในคลิกเดียว",
    "author": "OD19",
    "license": "LGPL-3",
    "depends": [
        "purchase",
        "purchase_request",
        "od19_purchase_wizards",
        "od19_purchase_request_extend",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/purchase_demand_board_views.xml",
        "wizards/purchase_demand_vendor_discount_views.xml",
        "data/purchase_demand_menu.xml",
    ],
    "installable": True,
    "application": False,
}
