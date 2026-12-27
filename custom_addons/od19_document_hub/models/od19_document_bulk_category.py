# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

import collections

from odoo import fields, models
from odoo.tools import sql


class Od19DocumentBulkCategory(models.TransientModel):
    _name = "od19.document.bulk.category.wizard"
    _description = "จัดหมวดเอกสารเป็นชุด"

    category_id = fields.Many2one(
        "od19.document.category", "หมวดเอกสาร", required=True, ondelete="restrict",
    )

    def init(self):
        """สร้างตารางคืนเมื่อตรวจพบว่าตารางหายไป

        ``registry.check_tables_exist()`` เรียก ``init()`` ของโมเดลที่ไม่มีตาราง
        แต่ค่าเริ่มต้นของ ``init()`` เป็น no-op ทำให้ตารางไม่ถูกสร้างและเกิด log
        ERROR "Model ... has no table." ซ้ำ — override นี้สั่ง ``_auto_init()``
        ให้สร้างตาราง (พร้อมคอลัมน์และ foreign key) กลับมาจริง
        """
        if sql.table_exists(self.env.cr, self._table):
            return

        pool = self.pool
        # _auto_init() ต้องใช้ state ที่ init_models() เตรียมไว้ (post-init queue
        # และ foreign keys) ซึ่งไม่มีเมื่อ init() ถูกเรียกเดี่ยว ๆ จึงเตรียมชั่วคราว
        own_state = not hasattr(pool, '_post_init_queue')
        if own_state:
            pool._post_init_queue = collections.deque()
            pool._foreign_keys = {}
            pool._is_install = False
        try:
            self._auto_init()
            while pool._post_init_queue:
                pool._post_init_queue.popleft()()
            pool.check_foreign_keys(self.env.cr)
        finally:
            if own_state:
                del pool._post_init_queue
                del pool._foreign_keys
                del pool._is_install

    def action_apply(self):
        self.ensure_one()
        attachments = self.env["ir.attachment"].browse(
            self.env.context.get("active_ids", []),
        )
        if attachments:
            attachments.write({"od19_category_id": self.category_id.id})
        return {"type": "ir.actions.act_window_close"}
