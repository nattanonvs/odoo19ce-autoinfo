# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestOd19ScCore(TransactionCase):
    """Smoke tests: engine materializes to real Odoo records, with revisions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Template = cls.env["od19.sc.template"]

    def _make_template(self, **extra):
        vals = {
            "name": "Test Template",
            "code": "TEST-01",
            "department": "QA",
            "header_title": "QA Monitoring",
        }
        vals.update(extra)
        return self.Template.create(vals)

    def test_apply_creates_revision(self):
        template = self._make_template()
        self.assertFalse(template.revision_ids)
        template.action_apply()
        self.assertEqual(len(template.revision_ids), 1)

    def test_revision_restore(self):
        template = self._make_template()
        self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "name": "Root Menu",
            "menu_type": "group",
        })
        template.action_apply()
        before = self.env["od19.sc.menu.node"].search_count(
            [("template_id", "=", template.id)])
        self.assertEqual(before, 1)
        # snapshot was taken before apply time; restoring must not crash
        template.action_rollback_last()
        self.assertTrue(template.exists())

    def test_menu_node_materialized(self):
        template = self._make_template()
        node = self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "name": "QA Workbench",
            "menu_type": "group",
        })
        node._materialize()
        self.assertTrue(node.ir_menu_id)
        self.assertEqual(node.ir_menu_id.name, "QA Workbench")

    def test_menu_window_creates_action(self):
        template = self._make_template()
        node = self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "name": "Partners",
            "menu_type": "window",
            "target_model": "res.partner",
            "view_mode": "list,form",
        })
        node._materialize()
        self.assertTrue(node.ir_action_id)
        model_name, action_id = node.ir_action_id.split(",")
        self.assertEqual(model_name, "ir.actions.act_window")
        action = self.env["ir.actions.act_window"].browse(int(action_id))
        self.assertEqual(action.res_model, "res.partner")

    def test_unlink_cleans_materialized_menu_and_action(self):
        template = self._make_template()
        node = self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "name": "QA Report",
            "menu_type": "window",
            "target_model": "res.partner",
            "view_mode": "list,form",
        })
        node._materialize()
        menu = node.ir_menu_id
        model_name, action_id = node.ir_action_id.split(",")
        action = self.env[model_name].browse(int(action_id))
        self.assertTrue(menu.exists())
        self.assertTrue(action.exists())

        node.unlink()

        self.assertFalse(menu.exists())
        self.assertFalse(action.exists())

    def test_unlink_cleans_materialized_subtree(self):
        template = self._make_template()
        parent = self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "name": "QA Root",
            "menu_type": "group",
        })
        parent._materialize()
        child = self.env["od19.sc.menu.node"].create({
            "template_id": template.id,
            "parent_id": parent.id,
            "name": "QA Child",
            "menu_type": "group",
        })
        child._materialize()
        parent_menu, child_menu = parent.ir_menu_id, child.ir_menu_id
        self.assertEqual(child_menu.parent_id, parent_menu)

        # ลบเฉพาะพ่อ → ต้องเก็บกวาดเมนูของทั้ง subtree (ลูกถูกลบด้วย cascade ที่ DB)
        parent.unlink()

        self.assertFalse(parent_menu.exists())
        self.assertFalse(child_menu.exists())

    def test_theme_asset_created(self):
        template = self._make_template()
        self.env["od19.sc.design.token"].create({
            "template_id": template.id,
            "key": "--sc-primary",
            "value": "#123456",
        })
        template._materialize_theme()
        asset = self.env["ir.asset"].search([("name", "=", "od19_sc_theme")], limit=1)
        self.assertTrue(asset)
        self.assertEqual(asset.bundle, "web.assets_backend")

    def test_theme_css_scopes_tokens_per_department(self):
        template = self._make_template()  # department "QA"
        self.env["od19.sc.design.token"].create({
            "template_id": template.id,
            "key": "--sc-primary",
            "value": "#123456",
        })
        css = template._build_theme_css()
        self.assertIn('[data-sc-dept="QA"]', css)
        self.assertIn("--sc-primary: #123456;", css)

    def test_field_def_creates_manual_field(self):
        template = self._make_template()
        field_def = self.env["od19.sc.field.def"].create({
            "template_id": template.id,
            "mode": "create",
            "target_model": "res.partner",
            "name": "qa_note",
            "field_description": "QA Note",
            "ttype": "char",
        })
        field_def._materialize()
        self.assertTrue(field_def.ir_field_id)
        self.assertEqual(field_def.ir_field_id.name, "x_qa_note")
        self.assertEqual(field_def.ir_field_id.state, "manual")

    def test_selection_field_values(self):
        template = self._make_template()
        field_def = self.env["od19.sc.field.def"].create({
            "template_id": template.id,
            "mode": "create",
            "target_model": "res.partner",
            "name": "qa_stage",
            "field_description": "QA Stage",
            "ttype": "selection",
            "selection_values": "draft|Draft\ndone|Done",
        })
        field_def._materialize()
        values = field_def.ir_field_id.selection_ids.mapped("value")
        self.assertIn("draft", values)
        self.assertIn("done", values)

    # ------------------------------------------------------------------
    # Rights Engine — od19.sc.right.rule → ir.model.access
    # ------------------------------------------------------------------
    def _make_right_rule(self, template, **extra):
        vals = {
            "template_id": template.id,
            "model_id": self.env["ir.model"]._get("res.partner").id,
            "group_ids": [(6, 0, [self.env.ref("od19_sc_core.group_od19_sc_ta").id])],
            "perm_read": True,
            "perm_write": True,
        }
        vals.update(extra)
        return self.env["od19.sc.right.rule"].create(vals)

    def _acls_of(self, rule):
        return self.env["ir.model.access"].search([("od19_sc_right_rule_id", "=", rule.id)])

    def test_right_rule_materializes_acl(self):
        template = self._make_template()
        rule = self._make_right_rule(template)
        template._materialize_rights()
        acls = self._acls_of(rule)
        self.assertEqual(len(acls), 1)
        acl = acls[0]
        self.assertEqual(acl.model_id.model, "res.partner")
        self.assertEqual(acl.group_id, self.env.ref("od19_sc_core.group_od19_sc_ta"))
        self.assertTrue(acl.perm_read)
        self.assertTrue(acl.perm_write)
        self.assertFalse(acl.perm_create)
        self.assertFalse(acl.perm_unlink)
        self.assertEqual(rule.ir_access_ids, acls)

    def test_right_rule_idempotent_and_updates(self):
        template = self._make_template()
        rule = self._make_right_rule(template)
        template._materialize_rights()
        first_id = self._acls_of(rule).id
        # apply ซ้ำ → ต้องไม่สร้าง ACL ซ้อน
        template._materialize_rights()
        acls = self._acls_of(rule)
        self.assertEqual(len(acls), 1)
        # เปลี่ยนขอบเขต → ACL เดิมถูกอัปเดต (ไม่สร้างใหม่)
        rule.write({"perm_create": True, "perm_write": False})
        template._materialize_rights()
        acls = self._acls_of(rule)
        self.assertEqual(len(acls), 1)
        self.assertEqual(acls.id, first_id)
        self.assertTrue(acls.perm_create)
        self.assertFalse(acls.perm_write)

    def test_right_rule_multiple_groups(self):
        template = self._make_template()
        ta = self.env.ref("od19_sc_core.group_od19_sc_ta")
        sd = self.env.ref("od19_sc_core.group_od19_sc_sd")
        rule = self._make_right_rule(template, group_ids=[(6, 0, [ta.id, sd.id])])
        template._materialize_rights()
        acls = self._acls_of(rule)
        self.assertEqual(len(acls), 2)
        self.assertEqual(set(acls.mapped("group_id")), {ta, sd})

    def test_right_rule_removing_group_cleans_acl(self):
        template = self._make_template()
        ta = self.env.ref("od19_sc_core.group_od19_sc_ta")
        sd = self.env.ref("od19_sc_core.group_od19_sc_sd")
        rule = self._make_right_rule(template, group_ids=[(6, 0, [ta.id, sd.id])])
        template._materialize_rights()
        self.assertEqual(len(self._acls_of(rule)), 2)
        rule.write({"group_ids": [(6, 0, [ta.id])]})
        template._materialize_rights()
        acls = self._acls_of(rule)
        self.assertEqual(len(acls), 1)
        self.assertEqual(acls.group_id, ta)

    def test_right_rule_inactive_removes_acl(self):
        template = self._make_template()
        rule = self._make_right_rule(template)
        template._materialize_rights()
        self.assertEqual(len(self._acls_of(rule)), 1)
        rule.write({"active": False})
        template._materialize_rights()
        self.assertFalse(self._acls_of(rule))

    def test_right_rule_without_groups_creates_no_acl(self):
        template = self._make_template()
        rule = self._make_right_rule(template, group_ids=[(5, 0, 0)])
        template._materialize_rights()
        self.assertFalse(self._acls_of(rule))

    def test_right_rule_unlink_cascades_acl(self):
        template = self._make_template()
        rule = self._make_right_rule(template)
        template._materialize_rights()
        acl = self._acls_of(rule)
        self.assertTrue(acl.exists())
        rule.unlink()
        self.assertFalse(acl.exists())

    def test_snapshot_includes_right_rule(self):
        template = self._make_template()
        self._make_right_rule(template)
        data = template._snapshot()
        self.assertIn("od19.sc.right.rule", data)
        self.assertEqual(len(data["od19.sc.right.rule"]), 1)
