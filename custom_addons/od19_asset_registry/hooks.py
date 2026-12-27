# -*- coding: utf-8 -*-
"""Post-install: backfill ``od19_asset_class`` ให้ข้อมูลเดิม.

เมื่อติดตั้งโมดูลนี้ ฟิลด์ ``od19_asset_class`` (required, default='customer')
จะถูกเติมค่าเริ่มต้นให้ทุกรายการเดิม. รายการที่มีการเชื่อม ``asset_id``
(→ ``account.asset``) อยู่แล้ว ถือเป็นทรัพย์สินของบริษัทอย่างชัดเจน จึงต้อง
ปรับเป็น ``company`` เพื่อให้สอดคล้องกับ constraint ของ ``od19_asset_loan``.

ส่วนที่เหลือคงค่า ``customer`` ไว้ (ปลอดภัยกว่า — ไม่ตีความเป็นสินทรัพย์บริษัท).

.. note:: ทำงานที่ระดับ SQL ไม่ผ่าน ORM เพราะ ``asset_id`` เป็นฟิลด์ที่
    ``od19_asset_loan`` (ซึ่งถูกโหลด *หลัง* โมดูลนี้ในกราฟโมดูล) เป็นเจ้าของ
    จึงยังไม่ปรากฏใน ``maintenance.equipment._fields`` ในจังหวะที่ hook ทำงาน
"""
import logging

_logger = logging.getLogger(__name__)


def backfill_company_assets(cr):
    """กลับรายการที่มี ``asset_id`` ให้เป็น ``company`` (ทำงานที่ระดับ SQL).

    ใช้ร่วมกันทั้ง ``post_init_hook`` (fresh install) และ migration ตอน ``-u``.
    """
    # ตรวจว่าคอลัมน์ ``asset_id`` มีอยู่จริง — มีเฉพาะเมื่อติดตั้ง od19_asset_loan
    cr.execute(
        """
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'maintenance_equipment' AND column_name = 'asset_id'
        """
    )
    if not cr.fetchone():
        return
    cr.execute(
        """
        UPDATE maintenance_equipment
        SET od19_asset_class = 'company'
        WHERE asset_id IS NOT NULL
          AND od19_asset_class IS DISTINCT FROM 'company'
        """
    )
    if cr.rowcount:
        _logger.info(
            "od19_asset_registry: backfilled %s equipment record(s) as company asset.",
            cr.rowcount,
        )


def post_init_hook(env):
    backfill_company_assets(env.cr)
