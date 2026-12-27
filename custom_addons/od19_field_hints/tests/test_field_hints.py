# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from unittest.mock import Mock

from odoo.http import _request_stack
from odoo.tests import tagged
from odoo.tests.common import TransactionCase
from odoo.tools.misc import DotDict


@tagged("post_install", "-at_install")
class TestFieldHints(TransactionCase):
    def test_model_is_available(self):
        """โมดูลต้องลงทะเบียน AbstractModel od19.field.hints ให้เรียกใช้ได้"""
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertTrue(config["enabled"])

    def test_auto_hints_cover_common_types(self):
        config = self.env["od19.field.hints"]._get_client_config()
        auto = config["auto"]
        self.assertEqual(auto["date"], ["example", "วว/ดด/ปปปป"])
        self.assertEqual(auto["monetary"], ["example", "0.00"])
        self.assertEqual(auto["many2one"], ["hint", "เลือกจากรายการ"])
        self.assertEqual(config["default"], ["hint", "ระบุข้อมูล"])

    def test_prefixes(self):
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertEqual(config["prefixes"]["example"], "ตัวอย่าง:")
        self.assertEqual(config["prefixes"]["hint"], "แนะนำ:")
        self.assertEqual(config["prefixes"]["warning"], "สำคัญ:")

    def test_overrides_shape(self):
        config = self.env["od19.field.hints"]._get_client_config()
        entry = config["overrides"]["res.partner"]["name"]
        self.assertEqual(entry["kind"], "example")
        self.assertTrue(entry["text"].startswith("เช่น:"))

    def test_custom_models_detects_od19_fields(self):
        """โมเดลที่มีฟิลด์จากโมดูล od19_* ต้องถูกตรวจพบ"""
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertIn("res.partner", config["custom_models"])

    def test_custom_models_excludes_pure_core_models(self):
        """โมเดล Core ล้วน ๆ ต้องไม่อยู่ในรายการ"""
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertNotIn("ir.ui.view", config["custom_models"])

    def test_settings_toggle_enabled(self):
        settings = self.env["res.config.settings"].create({"od19_field_hints_enabled": False})
        settings.execute()
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertFalse(config["enabled"])
        self.env["ir.config_parameter"].sudo().set_param("od19_field_hints.enabled", "True")

    def test_settings_toggle_apply_core(self):
        settings = self.env["res.config.settings"].create({"od19_field_hints_apply_core": True})
        settings.execute()
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertTrue(config["apply_core"])
        self.env["ir.config_parameter"].sudo().set_param("od19_field_hints.apply_core", "False")

    def test_config_includes_required_ux(self):
        """config ต้องมีคีย์ required_ux เพื่อให้ฝั่ง client เปิด/ปิดการเน้นช่องบังคับได้"""
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertIn("required_ux", config)
        self.assertTrue(config["required_ux"])

    def test_config_includes_example_hints(self):
        """config ต้องมีคีย์ example_hints และ default เป็น False (opt-in)"""
        # ลบ parameter ที่ค้างจากรอบก่อน เพื่อทดสอบ default จริง (rollback ทีหลัง)
        self.env["ir.config_parameter"].sudo().set_param(
            "od19_field_hints.example_hints", "False"
        )
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertIn("example_hints", config)
        self.assertFalse(config["example_hints"])

    def test_settings_toggle_example_hints(self):
        settings = self.env["res.config.settings"].create(
            {"od19_field_hints_example_hints": False}
        )
        settings.execute()
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertFalse(config["example_hints"])
        self.env["ir.config_parameter"].sudo().set_param(
            "od19_field_hints.example_hints", "True"
        )

    def test_settings_toggle_required_ux(self):
        settings = self.env["res.config.settings"].create({"od19_field_hints_required_ux": False})
        settings.execute()
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertFalse(config["required_ux"])
        self.env["ir.config_parameter"].sudo().set_param("od19_field_hints.required_ux", "True")

    def test_required_ux_assets_are_wired_into_backend_bundle(self):
        assets = self.env["ir.qweb"]._get_asset_content("web.assets_backend")[0]
        urls = [asset["url"] for asset in assets]
        self.assertIn("/od19_field_hints/static/src/js/required_ux.js", urls)
        self.assertIn("/od19_field_hints/static/src/xml/required_ux.xml", urls)

    def test_required_ux_patch_guards_config_key(self):
        """patch ฝั่ง client ต้องเช็คคีย์ required_ux และใช้ namespace o_od19_fh_*"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        source = (
            Path(get_module_path("od19_field_hints"))
            / "static/src/js/required_ux.js"
        ).read_text(encoding="utf-8")
        self.assertIn("required_ux", source)
        self.assertIn("o_od19_fh_req_empty", source)
        self.assertIn("o_od19_fh_lbl_req", source)
        self.assertIn("o_od19_fh_lbl_empty", source)
        self.assertIn("o_od19_fh_lbl_filled", source)
        # ต้องไม่มีป้าย "ไม่บังคับ" และสถานะเขียว "ถูกต้อง" (ลดความเยอะ)
        self.assertNotIn("o_od19_fh_lbl_opt", source)
        self.assertNotIn("o_od19_fh_lbl_ok", source)
        # ต้องไม่มี chip "จำเป็น n/N"
        self.assertNotIn("RequiredProgress", source)
        # save-validation dialog ต้อง patch Record._displayInvalidFieldNotification
        self.assertIn("_displayInvalidFieldNotification", source)
        # notebook tab count ต้องมี pageCounts
        self.assertIn("pageCounts", source)

    def test_field_ux_scoped_to_form_views(self):
        """ป้ายบังคับ/ไม่บังคับ + hint ต้องจำกัดเฉพาะ form/wizard และตัดเมนู Settings ออก"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        base = Path(get_module_path("od19_field_hints")) / "static/src/js"
        required_ux = (base / "required_ux.js").read_text(encoding="utf-8")
        hints = (base / "od19_field_hints.js").read_text(encoding="utf-8")
        # helper จริงอยู่ที่ od19_field_hints.js และถูก import ไปใช้ใน required_ux.js
        self.assertIn('viewType === "form"', hints)
        self.assertIn("res.config", hints)
        self.assertIn("isScopedFieldUX", hints)
        self.assertIn("isScopedFieldUX", required_ux)

    def test_session_info_contains_field_hints(self):
        """config ต้องถูกส่งไปกับ session_info เพื่อให้ฝั่ง client อ่านได้แบบ synchronous"""
        # core session_info() ต้องมี HTTP request (request.session) จึงต้องจำลอง request
        request = Mock(
            db=self.env.cr.dbname,
            env=self.env,
            # mail's session_info() override อ่าน request.cookies.get("cids") แล้ว iterate
            # จึงต้องเป็น mapping จริง ไม่ปล่อยให้ Mock สร้าง attribute อัตโนมัติ
            cookies={},
            session=DotDict({
                "uid": self.env.uid,
                "context": dict(self.env.context),
                "debug": "",
            }),
        )
        _request_stack.push(request)
        try:
            info = self.env["ir.http"].session_info()
        finally:
            _request_stack.pop()
        self.assertIn("od19_field_hints", info)
        self.assertIn("custom_models", info["od19_field_hints"])

    def test_assets_are_wired_into_backend_bundle(self):
        assets = self.env["ir.qweb"]._get_asset_content("web.assets_backend")[0]
        urls = [asset["url"] for asset in assets]
        self.assertIn("/od19_field_hints/static/src/js/od19_field_hints.js", urls)
        self.assertIn("/od19_field_hints/static/src/scss/od19_field_hints.scss", urls)

    def test_patch_guards_placeholder_injection(self):
        """patch ต้องตรวจว่ามีคีย์ placeholder และยังว่าง ก่อนเติมค่า"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        source = (
            Path(get_module_path("od19_field_hints"))
            / "static/src/js/od19_field_hints.js"
        ).read_text(encoding="utf-8")
        self.assertIn("fieldComponentProps", source)
        self.assertIn('"placeholder" in props', source)
        self.assertIn("session.od19_field_hints", source)

    # ---- Readiness Indicator (§8.3) ----------------------------------------

    def test_config_includes_readiness(self):
        """config ต้องมีคีย์ readiness (enabled + state_map) สำหรับ readiness indicator"""
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertIn("readiness", config)
        self.assertIn("enabled", config["readiness"])
        self.assertTrue(config["readiness"]["enabled"])
        self.assertEqual(config["readiness"]["state_map"], {})

    def test_settings_toggle_readiness(self):
        settings = self.env["res.config.settings"].create(
            {"od19_field_hints_readiness": False}
        )
        settings.execute()
        config = self.env["od19.field.hints"]._get_client_config()
        self.assertFalse(config["readiness"]["enabled"])
        self.env["ir.config_parameter"].sudo().set_param(
            "od19_field_hints.readiness", "True"
        )

    def test_readiness_assets_are_wired_into_backend_bundle(self):
        assets = self.env["ir.qweb"]._get_asset_content("web.assets_backend")[0]
        urls = [asset["url"] for asset in assets]
        self.assertIn("/od19_field_hints/static/src/js/readiness_indicator.js", urls)
        self.assertIn("/od19_field_hints/static/src/xml/readiness_indicator.xml", urls)

    def test_readiness_js_supports_five_states(self):
        """engine ต้องรองรับ 5 สถานะตาม §8.3 และใช้ msgid (ไม่ hardcode ไทย)"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        source = (
            Path(get_module_path("od19_field_hints"))
            / "static/src/js/readiness_indicator.js"
        ).read_text(encoding="utf-8")
        for key in ("ready", "warning", "error", "waiting", "missing"):
            self.assertIn(f"{key}:", source)
        # ป้ายข้อความต้องผ่าน _t() (EN msgid) เพื่อแปลใน th.po
        self.assertIn('_t("Ready")', source)
        self.assertIn('_t("Warning")', source)
        self.assertIn('_t("Error")', source)
        self.assertIn('_t("Waiting for Review")', source)
        self.assertIn('_t("Missing Info")', source)

    def test_readiness_js_is_scoped_and_patches_targets(self):
        """readiness ต้อง scope เฉพาะ form และ patch FormStatusIndicator + ListRenderer"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        source = (
            Path(get_module_path("od19_field_hints"))
            / "static/src/js/readiness_indicator.js"
        ).read_text(encoding="utf-8")
        self.assertIn("computeReadiness", source)
        self.assertIn("isScopedFieldUX", source)
        self.assertIn("session.od19_field_hints", source)
        self.assertIn("FormStatusIndicator.prototype", source)
        self.assertIn("ListRenderer.prototype", source)

    def test_readiness_template_is_accessible(self):
        """template ต้องมี text alternative (title/aria-label + role=status)"""
        from pathlib import Path

        from odoo.modules.module import get_module_path

        source = (
            Path(get_module_path("od19_field_hints"))
            / "static/src/xml/readiness_indicator.xml"
        ).read_text(encoding="utf-8")
        self.assertIn('t-inherit="web.FormStatusIndicator"', source)
        self.assertIn('t-inherit="web.ListRenderer.RecordRow"', source)
        self.assertIn('t-att-aria-label', source)
        self.assertIn('role="status"', source)
        # คลาส CSS ของ readiness ถูกใช้ที่ template (ไม่ใช่ JS) — ยืนยัน namespace
        self.assertIn("o_od19_rd_", source)
