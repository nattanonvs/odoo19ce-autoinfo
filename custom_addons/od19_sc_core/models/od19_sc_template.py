# -*- coding: utf-8 -*-
"""Designed Template — หัวเทมเพลต + ตัวสั่ง apply/rollback ของเอนจิน 5 มิติ."""
import base64
import json
import logging

from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

THEME_ASSET_NAME = "od19_sc_theme"
THEME_ATTACHMENT_NAME = "od19_sc_theme.css"


class Od19ScTemplate(models.Model):
    _name = "od19.sc.template"
    _description = "Service Center — Designed Template"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(help="Template Code, e.g. TA-01")
    department = fields.Char(help="Department/Business Unit e.g. TA, Service")
    header_title = fields.Char(string="Design Header Name")
    header_subtitle = fields.Char()
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    note = fields.Text()

    menu_node_ids = fields.One2many("od19.sc.menu.node", "template_id")
    field_def_ids = fields.One2many("od19.sc.field.def", "template_id")
    design_token_ids = fields.One2many("od19.sc.design.token", "template_id")
    formula_ids = fields.One2many("od19.sc.formula", "template_id")
    integration_ids = fields.One2many("od19.sc.integration.endpoint", "template_id")
    right_rule_ids = fields.One2many("od19.sc.right.rule", "template_id")
    revision_ids = fields.One2many("od19.sc.revision", "template_id")

    department_menu_id = fields.Many2one(
        "ir.ui.menu", string="Department Menu", readonly=True, ondelete="set null",
        help="The 'Department' menu level under the Service Center root - where all job menus attach")
    menu_group_ids = fields.Many2many(
        "res.groups", "od19_sc_template_menu_group_rel",
        "template_id", "group_id",
        string="Menu Access Groups",
        help="Groups allowed to see all menus of this department-level template "
        "(written to ir.ui.menu.group_ids of the department-level menu on materialize) — "
        "leave empty = everyone with Service Center access")

    menu_node_count = fields.Integer(compute="_compute_counts")
    field_def_count = fields.Integer(compute="_compute_counts")
    design_token_count = fields.Integer(compute="_compute_counts")
    formula_count = fields.Integer(compute="_compute_counts")
    integration_count = fields.Integer(compute="_compute_counts")
    right_rule_count = fields.Integer(compute="_compute_counts")

    @api.depends("menu_node_ids", "field_def_ids", "design_token_ids", "formula_ids",
                 "integration_ids", "right_rule_ids")
    def _compute_counts(self):
        for tpl in self:
            tpl.menu_node_count = len(tpl.menu_node_ids)
            tpl.field_def_count = len(tpl.field_def_ids)
            tpl.design_token_count = len(tpl.design_token_ids)
            tpl.formula_count = len(tpl.formula_ids)
            tpl.integration_count = len(tpl.integration_ids)
            tpl.right_rule_count = len(tpl.right_rule_ids)

    # ------------------------------------------------------------------
    # Snapshot / restore (revision)
    # ------------------------------------------------------------------
    _SNAPSHOT_FIELDS = {
        "od19.sc.menu.node": ["name", "sequence", "menu_type", "target_model", "view_mode",
                              "target_url", "client_tag", "active"],
        "od19.sc.field.def": ["mode", "target_model", "name", "field_description", "ttype",
                              "required", "readonly", "invisible", "help", "selection_values",
                              "relation", "sequence", "active"],
        "od19.sc.design.token": ["key", "value", "sequence", "active"],
        "od19.sc.formula": ["name", "target_model", "target_field", "expression", "trigger",
                            "cron_interval_number", "cron_interval_type", "sequence", "active"],
        "od19.sc.integration.endpoint": ["name", "direction", "url", "method", "headers",
                                         "payload_template", "auth_token_param", "schedule",
                                         "cron_interval_number", "cron_interval_type",
                                         "sequence", "active"],
        "od19.sc.right.rule": ["name", "sequence", "model_id", "group_ids",
                               "perm_read", "perm_write", "perm_create", "perm_unlink",
                               "active"],
    }

    @api.model
    def _rec_vals(self, record, field_names):
        vals = {}
        for fname in field_names:
            field = record._fields[fname]
            value = record[fname]
            if field.type == "many2one":
                vals[fname] = value.id if value else False
            elif field.type in ("one2many", "many2many"):
                vals[fname] = value.ids
            elif field.type in ("date", "datetime"):
                vals[fname] = str(value) if value else False
            else:
                vals[fname] = value
        return vals

    def _snapshot(self):
        self.ensure_one()
        data = {"meta": self.read(["name", "code", "department", "header_title", "header_subtitle", "note"])[0]}
        # menu nodes: keep hierarchy via index of parent in the (id-sorted) list
        nodes = self.menu_node_ids.sorted(lambda n: n.id)
        node_ids = nodes.ids
        menu_dump = []
        for node in nodes:
            vals = self._rec_vals(node, self._SNAPSHOT_FIELDS["od19.sc.menu.node"])
            vals["group_ids"] = node.group_ids.ids
            pid = node.parent_id.id
            vals["_parent_index"] = node_ids.index(pid) if pid in node_ids else False
            menu_dump.append(vals)
        data["od19.sc.menu.node"] = menu_dump
        for model_name in ("od19.sc.field.def", "od19.sc.design.token", "od19.sc.formula",
                           "od19.sc.integration.endpoint", "od19.sc.right.rule"):
            recs = self.env[model_name].with_context(active_test=False).search(
                [("template_id", "=", self.id)])
            data[model_name] = [self._rec_vals(r, self._SNAPSHOT_FIELDS[model_name]) for r in recs]
        return data

    def _restore_snapshot(self, data):
        self.ensure_one()
        for model_name in ("od19.sc.menu.node", "od19.sc.field.def", "od19.sc.design.token",
                           "od19.sc.formula", "od19.sc.integration.endpoint",
                           "od19.sc.right.rule"):
            self.env[model_name].with_context(active_test=False).search(
                [("template_id", "=", self.id)]).unlink()
        meta = data.get("meta") or {}
        self.write({
            "header_title": meta.get("header_title"),
            "header_subtitle": meta.get("header_subtitle"),
            "note": meta.get("note"),
        })
        node_recs = []
        for vals in data.get("od19.sc.menu.node", []):
            vals = dict(vals)
            parent_index = vals.pop("_parent_index", False)
            group_ids = vals.pop("group_ids", [])
            if parent_index is not False and parent_index is not None and parent_index < len(node_recs):
                vals["parent_id"] = node_recs[parent_index].id
            node = self.env["od19.sc.menu.node"].create(dict(vals, template_id=self.id))
            if group_ids:
                node.group_ids = [(6, 0, group_ids)]
            node_recs.append(node)
        for model_name in ("od19.sc.field.def", "od19.sc.design.token", "od19.sc.formula",
                           "od19.sc.integration.endpoint", "od19.sc.right.rule"):
            for vals in data.get(model_name, []):
                self.env[model_name].create(dict(vals, template_id=self.id))
        self._materialize_all()

    # ------------------------------------------------------------------
    # Public actions
    # ------------------------------------------------------------------
    def action_apply(self):
        """เก็บ revision แล้ว materialize ของจริงทุกมิติ."""
        for tpl in self:
            self.env["od19.sc.revision"].create({
                "template_id": tpl.id,
                "name": _("Snapshot before apply"),
                "snapshot": json.dumps(tpl._snapshot(), default=str),
            })
            tpl._materialize_all()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Service Center"),
                "message": _("Applied the designed template."),
                "type": "success",
                "sticky": False,
            },
        }

    def action_preview(self):
        """คืนคำอธิบายสิ่งที่จะถูกสร้าง/แก้ (ไม่ลงมือจริง)."""
        self.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Preview — %s") % (self.name or ""),
                "message": self._preview_message(),
                "type": "info",
                "sticky": True,
            },
        }

    def _preview_message(self):
        self.ensure_one()
        lines = [
            _("Menus: %s") % len(self.menu_node_ids),
            _("Fields: %s") % len(self.field_def_ids),
            _("Design tokens: %s") % len(self.design_token_ids),
            _("Formulas: %s") % len(self.formula_ids),
            _("Integrations: %s") % len(self.integration_ids),
            _("Rights rules: %s") % len(self.right_rule_ids),
        ]
        return "\n".join(lines)

    def _materialize_all(self):
        self.ensure_one()
        self._materialize_menu()
        self._materialize_field()
        self._materialize_theme()
        self._materialize_formula()
        self._materialize_integration()
        self._materialize_rights()
        return True

    def action_rollback_last(self):
        self.ensure_one()
        rev = self.env["od19.sc.revision"].search([("template_id", "=", self.id)], order="id desc", limit=1)
        if not rev:
            raise UserError(_("No revision available to roll back."))
        return rev.action_restore()

    # ------------------------------------------------------------------
    # Materializers
    # ------------------------------------------------------------------
    def _department_parent(self):
        """คืนเมนูชั้น 'แผนก' ใต้ราก Service Center (สร้าง/reuse แบบ idempotent).

        ทุกเมนูงานระดับบนสุดของเทมเพลตจะเกาะใต้เมนูนี้ เพื่อไม่ให้กระจายเป็น
        รากหลายอันบน navbar — โครงที่ได้คือ ราก → แผนก → งาน → action
        """
        self.ensure_one()
        root = self.env.ref("od19_sc_core.menu_od19_sc_root", raise_if_not_found=False)
        label = self.department or self.name or _("Service Center")
        # กลุ่มที่เห็นเมนูชั้นแผนก — กั้นทั้ง subtree เพราะเมนูลูกซ่อนตามเมนูแม่
        group_cmds = [(6, 0, self.menu_group_ids.ids)]
        menu = self.department_menu_id
        if menu and menu.exists():
            vals = {"name": label, "sequence": self.sequence, "group_ids": group_cmds}
            if root and menu.parent_id.id != root.id:
                vals["parent_id"] = root.id
            menu.write(vals)
            return menu
        vals = {"name": label, "sequence": self.sequence, "group_ids": group_cmds}
        if root:
            vals["parent_id"] = root.id
        menu = self.env["ir.ui.menu"].create(vals)
        self.department_menu_id = menu.id
        return menu

    def _materialize_menu(self):
        self.ensure_one()
        nodes = self.menu_node_ids.filtered(lambda n: n.active)
        if any(not node.parent_id for node in nodes):
            self._department_parent()
        ordered, seen = [], set()

        def visit(node):
            if node.id in seen:
                return
            if node.parent_id and node.parent_id.id not in seen:
                visit(node.parent_id)
            seen.add(node.id)
            ordered.append(node)

        for node in nodes.sorted(lambda r: (r.sequence, r.id)):
            visit(node)
        for node in ordered:
            node._materialize()

    def _materialize_field(self):
        self.ensure_one()
        for fd in self.field_def_ids.filtered("active"):
            fd._materialize()

    def _materialize_theme(self):
        self.ensure_one()
        css = self._build_theme_css()
        Attachment = self.env["ir.attachment"]
        att = Attachment.search([("name", "=", THEME_ATTACHMENT_NAME)], limit=1)
        vals = {
            "name": THEME_ATTACHMENT_NAME,
            "mimetype": "text/css",
            "public": True,
            "datas": base64.b64encode(css.encode("utf-8")),
        }
        if att:
            att.write(vals)
        else:
            att = Attachment.create(vals)
        path = "/web/content/%s/%s" % (att.id, THEME_ATTACHMENT_NAME)
        asset = self.env["ir.asset"].search([("name", "=", THEME_ASSET_NAME)], limit=1)
        asset_vals = {
            "name": THEME_ASSET_NAME,
            "bundle": "web.assets_backend",
            "directive": "append",
            "path": path,
            "active": True,
        }
        if asset:
            asset.write(asset_vals)
        else:
            self.env["ir.asset"].create(asset_vals)
        self.env.registry.clear_cache("assets")

    def _theme_tokens_block(self, indent="    "):
        """บรรทัด CSS ของ design token ทั้งหมดในเทมเพลตนี้."""
        self.ensure_one()
        lines = []
        for token in self.design_token_ids.sorted(lambda t: (t.sequence, t.id)):
            key = token.key if token.key.startswith("--") else "--%s" % token.key
            lines.append("%s%s: %s;" % (indent, key, token.value))
        return "\n".join(lines)

    def _build_theme_css(self):
        """สร้าง CSS โดยแยก scope ต่อแผนก เพื่อไม่ให้ token ชื่อซ้ำทับกัน.

        ``:root`` ใช้ค่าของเทมเพลตแรกเป็นค่ากลาง (fallback) แล้วแต่ละแผนก
        จะ override ผ่าน ``[data-sc-dept="<แผนก>"]`` ซึ่งถูกตั้งโดย JS hook
        ตาม action ที่เปิดอยู่
        """
        templates = self.search([("active", "=", True)], order="sequence, id")
        default_tpl = templates.filtered(lambda t: t.design_token_ids)[:1]
        blocks = []
        if default_tpl:
            blocks.append(":root {\n%s\n}" % default_tpl._theme_tokens_block())
        for tpl in templates:
            dept = (tpl.department or "").strip()
            if dept and tpl.design_token_ids:
                blocks.append('[data-sc-dept="%s"] {\n%s\n}' % (dept, tpl._theme_tokens_block()))
        css = "\n".join(blocks)
        if default_tpl and default_tpl.header_title:
            css += '\n.o_main_navbar .od19-sc-brand::after { content: "%s"; }\n' % default_tpl.header_title
        for tpl in templates:
            dept = (tpl.department or "").strip()
            if dept and tpl.header_title:
                css += ('\n[data-sc-dept="%s"] .o_main_navbar .od19-sc-brand::after '
                        '{ content: "%s"; }\n' % (dept, tpl.header_title))
        return css

    def _materialize_formula(self):
        self.ensure_one()
        for formula in self.formula_ids.filtered("active"):
            formula._materialize()

    def _materialize_integration(self):
        self.ensure_one()
        for endpoint in self.integration_ids.filtered("active"):
            endpoint._materialize()

    def _materialize_rights(self):
        """แปลงแถวสิทธิให้เป็น ir.model.access — ล้าง ACL ของแถวที่ปิดก่อน แล้วค่อยสร้างของที่เปิด."""
        self.ensure_one()
        # ต้องค้นด้วย active_test=False เพราะ right_rule_ids (O2M) กรองแถว inactive ออกอัตโนมัติ
        rules = self.env["od19.sc.right.rule"].with_context(active_test=False).search(
            [("template_id", "=", self.id)])
        inactive = rules.filtered(lambda rule: not rule.active)
        self.env["od19.sc.right.rule"]._unmaterialize_rules(inactive)
        for rule in rules.filtered("active"):
            rule._materialize()
