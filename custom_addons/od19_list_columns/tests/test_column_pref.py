# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from psycopg2 import IntegrityError

from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger

from ..models.od19_list_column_pref import MAX_COLUMNS


class TestListColumnPref(TransactionCase):
    """ทดสอบโมเดลบันทึกค่าคอลัมน์ + API ที่ web client เรียกใช้"""

    def setUp(self):
        super().setUp()
        self.Pref = self.env["od19.list.column.pref"]
        self.user = self.env.user
        self.res_model = "res.partner"

    # ------------------------------------------------------------------
    # _od19_normalize
    # ------------------------------------------------------------------
    def test_normalize_strips_dedupes_and_drops_empty(self):
        result = self.Pref._od19_normalize(["name", " name ", "", "  ", "email", "name"])
        self.assertEqual(result, ["name", "email"])

    def test_normalize_handles_none_and_falsy(self):
        self.assertEqual(self.Pref._od19_normalize(None), [])
        self.assertEqual(self.Pref._od19_normalize([]), [])

    def test_normalize_caps_at_max_columns(self):
        names = [f"field_{i}" for i in range(MAX_COLUMNS + 15)]
        result = self.Pref._od19_normalize(names)
        self.assertEqual(len(result), MAX_COLUMNS)
        self.assertEqual(result[0], "field_0")
        self.assertEqual(result[-1], f"field_{MAX_COLUMNS - 1}")

    # ------------------------------------------------------------------
    # set_columns
    # ------------------------------------------------------------------
    def test_set_columns_creates_record(self):
        saved = self.Pref.set_columns(self.res_model, 0, ["name", "email"])
        self.assertEqual(saved, ["name", "email"])
        pref = self.Pref.search(
            [
                ("user_id", "=", self.user.id),
                ("res_model", "=", self.res_model),
                ("view_id", "=", 0),
            ]
        )
        self.assertEqual(len(pref), 1)
        self.assertEqual(pref._od19_columns(), ["name", "email"])

    def test_set_columns_updates_existing_record(self):
        self.Pref.set_columns(self.res_model, 0, ["name"])
        self.Pref.set_columns(self.res_model, 0, ["email", "phone"])
        pref = self.Pref.search(
            [
                ("user_id", "=", self.user.id),
                ("res_model", "=", self.res_model),
                ("view_id", "=", 0),
            ]
        )
        self.assertEqual(len(pref), 1)
        self.assertEqual(pref._od19_columns(), ["email", "phone"])

    def test_set_columns_is_scoped_by_view_id(self):
        self.Pref.set_columns(self.res_model, 0, ["name"])
        self.Pref.set_columns(self.res_model, 111, ["email"])
        records = self.Pref.search(
            [("user_id", "=", self.user.id), ("res_model", "=", self.res_model)]
        )
        self.assertEqual(len(records), 2)
        by_view = {rec.view_id: rec._od19_columns() for rec in records}
        self.assertEqual(by_view[0], ["name"])
        self.assertEqual(by_view[111], ["email"])

    def test_set_columns_unlinks_when_empty(self):
        self.Pref.set_columns(self.res_model, 0, ["name"])
        saved = self.Pref.set_columns(self.res_model, 0, [])
        self.assertEqual(saved, [])
        pref = self.Pref.search(
            [
                ("user_id", "=", self.user.id),
                ("res_model", "=", self.res_model),
                ("view_id", "=", 0),
            ]
        )
        self.assertFalse(pref)

    def test_set_columns_normalizes_input(self):
        saved = self.Pref.set_columns(self.res_model, 0, [" name ", "", "name", "email"])
        self.assertEqual(saved, ["name", "email"])

    # ------------------------------------------------------------------
    # _get_client_config
    # ------------------------------------------------------------------
    def test_get_client_config_key_format(self):
        self.Pref.set_columns(self.res_model, 0, ["name"])
        self.Pref.set_columns(self.res_model, 111, ["email"])
        config = self.Pref._get_client_config()
        self.assertEqual(config["max_columns"], MAX_COLUMNS)
        self.assertEqual(config["prefs"][f"{self.res_model}|0"], ["name"])
        self.assertEqual(config["prefs"][f"{self.res_model}|111"], ["email"])

    # ------------------------------------------------------------------
    # uniqueness
    # ------------------------------------------------------------------
    @mute_logger("odoo.sql_db")
    def test_unique_user_model_view_constraint(self):
        self.Pref.create(
            {
                "user_id": self.user.id,
                "res_model": self.res_model,
                "view_id": 0,
                "column_names": "name",
            }
        )
        with self.assertRaises(IntegrityError):
            self.Pref.create(
                {
                    "user_id": self.user.id,
                    "res_model": self.res_model,
                    "view_id": 0,
                    "column_names": "email",
                }
            )
