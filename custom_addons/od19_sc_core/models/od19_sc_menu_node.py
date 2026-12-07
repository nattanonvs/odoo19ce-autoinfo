# -*- coding: utf-8 -*-
"""Menu Engine — สร้าง/แก้เมนูจากข้อมูล (tree) ผ่าน ir.ui.menu + ir.actions.*"""
import json
import logging

from odoo import fields, models, _

_logger = logging.getLogger(__name__)


class Od19ScMenuNode(models.Model):
    _name = "od19.sc.menu.node"
    _description = "Service Center — Menu Node"
    _order = "template_id, sequence, id"

    template_id = fields.Many2one("od19.sc.template", required=True, ondelete="cascade")
    name = fields.Char(required=True, translate=True)
    parent_id = fields.Many2one(
        "od19.sc.menu.node", string="Parent Menu", ondelete="cascade",
        domain="[('template_id', '=', template_id)]")
    sequence = fields.Integer(default=10)
    menu_type = fields.Selection(
        [
            ("group", "Group (no action)"),
            ("window", "Open a model"),
            ("url", "Open a URL"),
            ("client", "Client action"),
        ],
        string="Type", default="group", required=True)
    target_model = fields.Char(string="Model", help="เช่น maintenance.equipment")
    view_mode = fields.Char(default="list,form")
    domain = fields.Char(
        help="ir.actions.act_window domain (Python list) — ใช้กรองข้อมูลของเมนู window "
        "เช่น [('od19_asset_class', '!=', 'company')]")
    target_url = fields.Char()
    client_tag = fields.Char(help="tag ของ ir.actions.client เช่น od19_sc.designer")
    group_ids = fields.Many2many("res.groups", string="Visible to groups")
    active = fields.Boolean(default=True)

    ir_menu_id = fields.Many2one("ir.ui.menu", readonly=True, ondelete="set null")
    ir_action_id = fields.Char(string="Materialized Action", readonly=True)

    def _materialize(self):
        self.ensure_one()
        menu = self.ir_menu_id
        if not menu or not menu.exists():
            menu = self.env["ir.ui.menu"].create({"name": self.name})
            self.ir_menu_id = menu.id
        if self.parent_id:
            parent_id = self.parent_id.ir_menu_id.id or False
        else:
            # เมนูระดับบนสุดของเทมเพลต → เกาะใต้เมนูชั้น 'แผนก' ใต้รากกลาง
            # (กันไม่ให้กระจายเป็นรากหลายอันบน navbar)
            parent_id = self.template_id._department_parent().id or False
        vals = {
            "name": self.name,
            "sequence": self.sequence,
            "active": self.active,
            "parent_id": parent_id,
        }
        action_ref = self._materialize_action()
        if action_ref is not False:
            vals["action"] = action_ref
        vals["group_ids"] = [(6, 0, self.group_ids.ids)]
        menu.write(vals)

    def _materialize_action(self):
        """สร้าง/อัปเดต action ปลายทาง แล้วคืน reference string (หรือ False = ไม่มี action)."""
        self.ensure_one()
        model = action = None
        if self.menu_type == "window" and self.target_model:
            model = "ir.actions.act_window"
            vals = {"name": self.name, "res_model": self.target_model,
                    "view_mode": self.view_mode or "list,form"}
            if self.domain:
                vals["domain"] = self.domain
            dept = (self.template_id.department or "").strip()
            if dept:
                # ให้ front-end รู้ว่ากำลังอยู่ในบริบทแผนกใด → scope ธีมต่อแผนก
                vals["context"] = json.dumps({"sc_dept": dept})
        elif self.menu_type == "url" and self.target_url:
            model = "ir.actions.act_url"
            vals = {"name": self.name, "url": self.target_url, "target": "self"}
        elif self.menu_type == "client" and self.client_tag:
            model = "ir.actions.client"
            vals = {"name": self.name, "tag": self.client_tag}
        if not model:
            return False

        if self.ir_action_id and "," in self.ir_action_id:
            existing_model, existing_id = self.ir_action_id.split(",")
            if existing_model == model:
                action = self.env[existing_model].browse(int(existing_id))
        if action and action.exists():
            action.write(vals)
        else:
            action = self.env[model].create(vals)
        ref = "%s,%s" % (model, action.id)
        self.ir_action_id = ref
        return ref

    # ------------------------------------------------------------------
    # Lifecycle — เก็บกวาดของจริงเมื่อโหนดถูกลบ
    # ------------------------------------------------------------------
    def _materialized_action(self):
        """คืน action record ที่ materialize ไว้ (จาก ref 'model,id') หรือ empty."""
        self.ensure_one()
        if self.ir_action_id and "," in self.ir_action_id:
            model_name, raw_id = self.ir_action_id.split(",", 1)
            if model_name in self.env:
                return self.env[model_name].browse(int(raw_id)).exists()
        return self.env["ir.actions.act_window"]

    def _collect_subtree(self):
        """self + โหนดลูกทั้งหมด (cascade ที่ DB จะไม่เรียก override ให้)."""
        nodes = self
        frontier = self.ids
        Node = self.env["od19.sc.menu.node"]
        while frontier:
            children = Node.search([("parent_id", "in", frontier)])
            if not children:
                break
            nodes |= children
            frontier = children.ids
        return nodes

    def _action_still_used(self, action):
        """True ถ้า action ยังถูกอ้างอิงที่อื่น (เมนู/โหนด/XML) — ห้ามลบ."""
        ref = "%s,%s" % (action._name, action.id)
        if self.env["od19.sc.menu.node"].search_count(
                [("ir_action_id", "=", ref), ("id", "!=", self.id)]):
            return True
        if self.env["ir.ui.menu"].search_count([("action", "=", ref)]):
            return True
        if self.env["ir.model.data"].search_count(
                [("model", "=", action._name), ("res_id", "=", action.id)]):
            return True
        return False

    def _unlink_materialized(self):
        """ลบเมนู/action จริงของโหนดนี้ ถ้าไม่มีใครอ้างอิง กันค้างบน navbar."""
        self.ensure_one()
        menu = self.ir_menu_id
        if menu.exists() and not menu.child_id:
            menu.unlink()
        action = self._materialized_action()
        if action and not self._action_still_used(action):
            action.unlink()

    def unlink(self):
        # ลบเมนู/action ของทั้ง subtree ก่อน — ลึกสุดก่อน เพื่อให้เมนูพ่อว่างลูก
        # แล้วลบได้ (ir.ui.menu.parent_id เป็น ondelete="restrict")
        tree = self._collect_subtree()

        def _depth(node):
            depth, parent = 0, node.parent_id
            while parent and parent in tree:
                depth, parent = depth + 1, parent.parent_id
            return depth

        for node in tree.sorted(key=_depth, reverse=True):
            node._unlink_materialized()
        return super().unlink()
