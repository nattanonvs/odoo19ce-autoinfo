# -*- coding: utf-8 -*-
"""พอร์ทัลลูกค้าสำหรับทะเบียน ATG (``od19_ta_portal``).

คอนโทรลเลอร์รันด้วย environment ของผู้ใช้พอร์ทัล และใช้ ``.sudo()`` เฉพาะระดับ
ORM เท่านั้น ทุก query ถูกจำกัดเพิ่มด้วย *owner domain*
(ผูกกับ ``res.partner`` ของลูกค้าผ่าน ``commercial_partner_id``) เพื่อให้ลูกค้า
เห็นได้เฉพาะข้อมูลของบริษัทตนเอง — ตรงกับ record rules ใน ``security``

ฟีเจอร์ (4):
* ``/my/assets`` — ลูกค้า read-only เห็นไซต์/ถัง/อุปกรณ์ของตน
* ``/my/assets/coverage`` — รายงาน ATG coverage ต่อไซต์
* ``/my/assets/<plant>/request`` — สร้างคำขอ service (``helpdesk.ticket``)
* ``/my/assets/export`` — export ทะเบียนอุปกรณ์/ประวัติงาน (CSV)
"""

import csv
import io
import logging

from odoo import _, fields, http
from odoo.exceptions import MissingError, UserError, ValidationError
from odoo.http import NotFound, request
from odoo.tools import plaintext2html

from odoo.addons.portal.controllers.portal import (
    CustomerPortal,
    pager as portal_pager,
)

_logger = logging.getLogger(__name__)


class Od19TaPortal(CustomerPortal):

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------
    def _ta_partner(self):
        """Commercial partner ของผู้ใช้ปัจจุบัน (เจ้าของข้อมูล)."""
        return request.env.user.commercial_partner_id

    def _plant_domain(self):
        """ไซต์ที่เป็นของบริษัทของผู้ใช้ (รวมบริษัทย่อยของ commercial partner)."""
        return [("partner_id", "child_of", self._ta_partner().id)]

    def _plant_check_access(self, plant_id):
        """คืนไซต์ถ้าเป็นของผู้ใช้ มิฉะนั้น raise ``MissingError``."""
        plant = (
            request.env["od19.ta.plant"]
            .sudo()
            .search(self._plant_domain() + [("id", "=", plant_id)], limit=1)
        )
        if not plant:
            raise MissingError(
                _("The plant does not exist or you do not have access to it.")
            )
        return plant

    def _plant_ids(self):
        return request.env["od19.ta.plant"].sudo().search(self._plant_domain()).ids

    # ------------------------------------------------------------
    # /my/assets — list of the customer's plants
    # ------------------------------------------------------------
    @http.route(
        ["/my/assets", "/my/assets/page/<int:page>"],
        type="http", auth="user", website=True,
    )
    def portal_my_assets(self, page=1, **kw):
        values = self._prepare_portal_layout_values()
        Plant = request.env["od19.ta.plant"].sudo()
        domain = self._plant_domain()

        pager = portal_pager(
            url="/my/assets",
            url_args=kw,
            total=Plant.search_count(domain),
            page=page,
            step=self._items_per_page,
        )
        plants = Plant.search(
            domain, order="name, id",
            limit=self._items_per_page, offset=pager["offset"],
        )
        values.update({
            "plants": plants,
            "page_name": "ta_asset",
            "pager": pager,
            "default_url": "/my/assets",
        })
        return request.render("od19_ta_portal.portal_my_assets", values)

    # ------------------------------------------------------------
    # /my/assets/coverage — ATG coverage report
    # ------------------------------------------------------------
    @http.route("/my/assets/coverage", type="http", auth="user", website=True)
    def portal_my_assets_coverage(self, **kw):
        values = self._prepare_portal_layout_values()
        plants = (
            request.env["od19.ta.plant"]
            .sudo()
            .search(self._plant_domain(), order="name, id")
        )
        total_tanks = sum(plants.mapped("tank_count"))
        total_atg = sum(plants.mapped("atg_tank_count"))
        values.update({
            "plants": plants,
            "page_name": "ta_asset",
            "total_tanks": total_tanks,
            "total_atg": total_atg,
            "total_coverage_pct": (
                round(100.0 * total_atg / total_tanks, 1) if total_tanks else 0.0
            ),
        })
        return request.render("od19_ta_portal.portal_my_assets_coverage", values)

    # ------------------------------------------------------------
    # /my/assets/export — CSV export of assets / service history
    # ------------------------------------------------------------
    @http.route("/my/assets/export", type="http", auth="user", website=True)
    def portal_my_assets_export(self, what="equipment", **kw):
        what = "history" if what == "history" else "equipment"
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        plant_ids = self._plant_ids()

        if what == "history":
            writer.writerow([
                "Ticket", "Title", "Plant", "Job Type", "Work Date",
                "Stage", "Partner",
            ])
            tickets = (
                request.env["helpdesk.ticket"]
                .sudo()
                .search([("od19_ta_plant_id", "in", plant_ids)],
                        order="od19_ta_work_date desc, id desc")
            )
            for ticket in tickets:
                writer.writerow([
                    ticket.number or "",
                    ticket.name or "",
                    ticket.od19_ta_plant_id.code or "",
                    dict(
                        ticket._fields["od19_ta_job_type"].selection
                    ).get(ticket.od19_ta_job_type, ""),
                    ticket.od19_ta_work_date or "",
                    ticket.stage_id.name or "",
                    ticket.partner_id.name or "",
                ])
            filename = "ta-service-history.csv"
        else:
            writer.writerow([
                "Equipment", "Plant", "Tank", "Model", "State",
                "Install Date", "Serial",
            ])
            equipment = (
                request.env["maintenance.equipment"]
                .sudo()
                .search([("od19_ta_plant_id", "in", plant_ids)],
                        order="od19_ta_plant_id, name")
            )
            for item in equipment:
                writer.writerow([
                    item.name or "",
                    item.od19_ta_plant_id.code or "",
                    item.od19_ta_tank_id.tag or "",
                    item.od19_ta_model_code or "",
                    item.od19_ta_state or "",
                    item.od19_ta_install_date or "",
                    item.serial_no or "",
                ])
            filename = "ta-assets.csv"

        content = "\ufeff" + buffer.getvalue()  # BOM เพื่อให้ Excel อ่าน UTF-8 ถูก
        return request.make_response(
            content.encode("utf-8"),
            headers=[
                ("Content-Type", "text/csv; charset=utf-8"),
                ("Content-Disposition", 'attachment; filename="%s"' % filename),
            ],
        )

    # ------------------------------------------------------------
    # /my/assets/<plant> — plant detail + service history
    # ------------------------------------------------------------
    @http.route(
        "/my/assets/<int:plant_id>", type="http", auth="user", website=True,
    )
    def portal_my_asset_detail(self, plant_id, **kw):
        try:
            plant = self._plant_check_access(plant_id)
        except MissingError:
            raise NotFound() from None
        tickets = (
            request.env["helpdesk.ticket"]
            .sudo()
            .search([("od19_ta_plant_id", "=", plant.id)],
                    order="od19_ta_work_date desc, id desc", limit=50)
        )
        values = self._prepare_portal_layout_values()
        values.update({
            "plant": plant,
            "page_name": "ta_asset",
            "tanks": plant.tank_ids.sorted("tag"),
            "equipment": plant.equipment_ids.sorted("name"),
            "tickets": tickets,
        })
        return request.render("od19_ta_portal.portal_my_asset_detail", values)

    # ------------------------------------------------------------
    # /my/assets/<plant>/request — create a service request
    # ------------------------------------------------------------
    def _request_form_values(self, plant):
        equipment = request.env["maintenance.equipment"].sudo().search(
            [("od19_ta_plant_id", "=", plant.id)], order="name")
        values = self._prepare_portal_layout_values()
        values.update({
            "plant": plant,
            "page_name": "ta_asset",
            "tanks": plant.tank_ids.sorted("tag"),
            "equipment": equipment,
            "job_types": request.env["helpdesk.ticket"]._fields[
                "od19_ta_job_type"
            ].selection,
            "today": fields.Date.context_today(request.env.user),
            "form": {},
        })
        return values

    @http.route(
        "/my/assets/<int:plant_id>/request",
        type="http", auth="user", website=True, methods=["GET"],
    )
    def portal_my_asset_request(self, plant_id, **kw):
        try:
            plant = self._plant_check_access(plant_id)
        except MissingError:
            raise NotFound() from None
        return request.render(
            "od19_ta_portal.portal_my_asset_request",
            self._request_form_values(plant),
        )

    @http.route(
        "/my/assets/<int:plant_id>/request",
        type="http", auth="user", website=True, methods=["POST"],
    )
    def portal_my_asset_request_post(self, plant_id, **post):
        try:
            plant = self._plant_check_access(plant_id)
        except MissingError:
            raise NotFound() from None

        def _int(value):
            try:
                return int(value)
            except (TypeError, ValueError):
                return False

        # ตรวจว่าถัง/อุปกรณ์ที่ส่งมาเป็นของไซต์นี้จริง (กันการปลอมค่า id)
        tank_id = _int(post.get("od19_ta_tank_id"))
        if tank_id and tank_id not in plant.tank_ids.ids:
            tank_id = False
        equipment_id = _int(post.get("od19_ta_equipment_id"))
        if equipment_id and equipment_id not in plant.equipment_ids.ids:
            equipment_id = False

        team = request.env["helpdesk.ticket.team"].sudo().search(
            [("show_in_portal", "=", True)], limit=1)
        channel = request.env.ref(
            "helpdesk_mgmt.helpdesk_ticket_channel_web", raise_if_not_found=False)
        vals = {
            "name": (post.get("name") or "").strip() or _("Service request"),
            "description": plaintext2html(post.get("description") or ""),
            "partner_id": plant.partner_id.id,
            "company_id": request.env.company.id,
            "od19_ta_plant_id": plant.id,
            "od19_ta_tank_id": tank_id,
            "od19_ta_equipment_id": equipment_id,
            "od19_ta_job_type": post.get("od19_ta_job_type") or False,
            "channel_id": channel.id if channel else False,
            "team_id": team.id if team else False,
        }
        if team:
            vals["stage_id"] = team._get_applicable_stages()[:1].id
        error = None
        ticket = None
        try:
            ticket = request.env["helpdesk.ticket"].sudo().create(vals)
            ticket.message_subscribe(partner_ids=request.env.user.partner_id.ids)
        except (UserError, ValidationError) as exc:
            _logger.info("Portal TA service request rejected: %s", exc)
            error = exc.args[0] if exc.args else _(
                "Unable to create the service request.")
        if error:
            values = self._request_form_values(plant)
            values.update({"error": error, "form": post})
            return request.render(
                "od19_ta_portal.portal_my_asset_request", values)
        return request.redirect("/my/ticket/%s" % ticket.id)
