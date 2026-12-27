# -*- coding: utf-8 -*-
"""Portal tests for the ATG customer portal (``od19_ta_portal``).

ครอบคลุม 4 ฟีเจอร์ของพอร์ทัล:
* ลูกค้า read-only เห็นเฉพาะไซต์/ถัง/อุปกรณ์ของบริษัทตน (isolation ข้ามบริษัท)
* รายงาน ATG coverage
* สร้างคำขอ service (``helpdesk.ticket``)
* export ทะเบียนอุปกรณ์ / ประวัติงาน (CSV)
"""

import hashlib
import hmac
import time

from odoo.exceptions import AccessError
from odoo.http import CSRF_TOKEN_SALT, STORED_SESSION_BYTES
from odoo.tests.common import HttpCase, TransactionCase, tagged


class TaPortalCommon:
    """Fixtures ร่วม: ลูกค้า 2 ราย แยกรายละ 1 ไซต์ (ถัง/อุปกรณ์)."""

    @classmethod
    def _setup_portal_data(cls):
        cls.group_portal = cls.env.ref("base.group_portal")

        cls.partner_a = cls.env["res.partner"].create({
            "name": "TA Customer A",
            "is_company": True,
            "email": "ta-a@example.com",
        })
        cls.partner_b = cls.env["res.partner"].create({
            "name": "TA Customer B",
            "is_company": True,
            "email": "ta-b@example.com",
        })

        cls.plant_a = cls.env["od19.ta.plant"].create({
            "name": "Plant A",
            "code": "TA-A",
            "partner_id": cls.partner_a.id,
            "province": "Bangkok",
        })
        cls.plant_b = cls.env["od19.ta.plant"].create({
            "name": "Plant B",
            "code": "TA-B",
            "partner_id": cls.partner_b.id,
        })

        cls.tank_a = cls.env["od19.ta.tank"].create({
            "plant_id": cls.plant_a.id,
            "tag": "TK-A1",
            "area": "movement",
        })
        cls.tank_a2 = cls.env["od19.ta.tank"].create({
            "plant_id": cls.plant_a.id,
            "tag": "TK-A2",
            "area": "offsite",
        })
        cls.tank_b = cls.env["od19.ta.tank"].create({
            "plant_id": cls.plant_b.id,
            "tag": "TK-B1",
        })

        # ไซต์ A มี 2 ถัง แต่ติด ATG แค่ 1 ถัง -> coverage 50%
        cls.equipment_a = cls.env["maintenance.equipment"].create({
            "name": "ATG A1",
            "od19_ta_plant_id": cls.plant_a.id,
            "od19_ta_tank_id": cls.tank_a.id,
            "od19_ta_is_ta": True,
            "od19_ta_model_code": "MD-A1",
            "od19_ta_state": "in_service",
        })
        cls.equipment_b = cls.env["maintenance.equipment"].create({
            "name": "ATG B1",
            "od19_ta_plant_id": cls.plant_b.id,
            "od19_ta_tank_id": cls.tank_b.id,
            "od19_ta_is_ta": True,
        })

        cls.login_a = "od19_ta_portal_a"
        cls.login_b = "od19_ta_portal_b"
        cls.user_a = cls._make_portal_user(cls.login_a, cls.partner_a)
        cls.user_b = cls._make_portal_user(cls.login_b, cls.partner_b)

    @classmethod
    def _make_portal_user(cls, login, commercial_partner):
        user = cls.env["res.users"].create({
            "name": login,
            "login": login,
            "password": login,
            "group_ids": [(6, 0, [cls.group_portal.id])],
        })
        user.partner_id.parent_id = commercial_partner.id
        return user


@tagged("post_install", "-at_install")
class TestTaPortalAccess(TaPortalCommon, TransactionCase):
    """isolation ระดับ ORM (ir.rule) — ลูกค้าเห็นเฉพาะข้อมูลบริษัทตน."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_portal_data()

    def test_reads_only_own_plants(self):
        seen = self.env["od19.ta.plant"].with_user(self.user_a).search([])
        self.assertIn(self.plant_a, seen)
        self.assertNotIn(self.plant_b, seen)

    def test_cannot_read_other_plant(self):
        with self.assertRaises(AccessError):
            self.plant_b.with_user(self.user_a).read(["name"])

    def test_reads_only_own_tanks(self):
        seen = self.env["od19.ta.tank"].with_user(self.user_a).search([])
        self.assertIn(self.tank_a, seen)
        self.assertNotIn(self.tank_b, seen)

    def test_reads_only_own_equipment(self):
        seen = (
            self.env["maintenance.equipment"]
            .with_user(self.user_a)
            .search([("od19_ta_is_ta", "=", True)])
        )
        self.assertIn(self.equipment_a, seen)
        self.assertNotIn(self.equipment_b, seen)

    def test_coverage_pct(self):
        # ไซต์ A: 2 ถัง ติด ATG 1 -> 50% · ไซต์ B: 1 ถัง ติด ATG 1 -> 100%
        self.assertEqual(self.plant_a.od19_ta_coverage_pct, 50.0)
        self.assertEqual(self.plant_b.od19_ta_coverage_pct, 100.0)


@tagged("post_install", "-at_install")
class TestTaPortalHttp(TaPortalCommon, HttpCase):
    """เส้นทาง HTTP ของพอร์ทัล (เข้าด้วยผู้ใช้พอร์ทัลของบริษัท A)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_portal_data()

    def setUp(self):
        super().setUp()
        self.authenticate(self.login_a, self.login_a)

    def _csrf_token(self):
        secret = (
            self.env["ir.config_parameter"].sudo().get_param("database.secret")
        )
        max_ts = int(time.time() + CSRF_TOKEN_SALT)
        msg = f"{self.session.sid[:STORED_SESSION_BYTES]}{max_ts}".encode()
        digest = hmac.new(secret.encode("ascii"), msg, hashlib.sha1).hexdigest()
        return f"{digest}o{max_ts}"

    def test_my_assets_lists_own_plant(self):
        resp = self.url_open("/my/assets")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("TA-A", resp.text)
        self.assertNotIn("TA-B", resp.text)

    def test_open_own_plant_detail(self):
        resp = self.url_open("/my/assets/%s" % self.plant_a.id)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("TA-A", resp.text)

    def test_cannot_open_other_plant_detail(self):
        resp = self.url_open("/my/assets/%s" % self.plant_b.id)
        self.assertEqual(resp.status_code, 404)

    def test_coverage_report(self):
        resp = self.url_open("/my/assets/coverage")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("50.0", resp.text)

    def test_service_request_form(self):
        resp = self.url_open("/my/assets/%s/request" % self.plant_a.id)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("TK-A1", resp.text)

    def test_submit_service_request_creates_ticket(self):
        resp = self.url_open(
            "/my/assets/%s/request" % self.plant_a.id,
            data={
                "csrf_token": self._csrf_token(),
                "name": "Portal service request",
                "od19_ta_job_type": "pm",
                "od19_ta_tank_id": self.tank_a.id,
                "description": "Please service the ATG",
            },
            allow_redirects=False,
        )
        self.assertIn(resp.status_code, (302, 303))
        self.assertIn("/my/ticket/", resp.headers.get("Location", ""))
        ticket = (
            self.env["helpdesk.ticket"]
            .sudo()
            .search([("name", "=", "Portal service request")], limit=1)
        )
        self.assertTrue(ticket)
        self.assertEqual(ticket.od19_ta_plant_id, self.plant_a)
        self.assertEqual(ticket.od19_ta_tank_id, self.tank_a)
        self.assertEqual(ticket.partner_id, self.partner_a)
        self.assertEqual(ticket.od19_ta_job_type, "pm")

    def test_submit_rejects_foreign_tank(self):
        # ถังของบริษัทอื่นถูกส่งมา -> ต้องถูกตัดทิ้ง ไม่ผูกเข้าตั๋ว
        resp = self.url_open(
            "/my/assets/%s/request" % self.plant_a.id,
            data={
                "csrf_token": self._csrf_token(),
                "name": "Portal request with foreign tank",
                "od19_ta_tank_id": self.tank_b.id,
                "description": "should ignore foreign tank",
            },
            allow_redirects=False,
        )
        self.assertIn(resp.status_code, (302, 303))
        ticket = (
            self.env["helpdesk.ticket"]
            .sudo()
            .search([("name", "=", "Portal request with foreign tank")], limit=1)
        )
        self.assertTrue(ticket)
        self.assertFalse(ticket.od19_ta_tank_id)

    def test_export_equipment_csv(self):
        resp = self.url_open("/my/assets/export?what=equipment")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
        self.assertIn("ATG A1", resp.text)
        self.assertNotIn("ATG B1", resp.text)

    def test_export_history_csv(self):
        resp = self.url_open("/my/assets/export?what=history")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
