# -*- coding: utf-8 -*-
"""Site master.

``service.site`` คือ "สถานที่" ของลูกค้า — จุดเชื่อม Customer / Project / Equipment
ตามสถาปัตยกรรมข้อมูล Customer -> Site -> Project -> Equipment

* Customer 1 : N Site
* Site     1 : 1 Project
* Site     1 : N Equipment

ไม่แตะ Odoo core · ใช้ ``res.partner`` (Customer/Contact) และ ``project.project``
มาตรฐานเป็นแหล่งความจริง (source of truth) — ไม่คัดลอกที่อยู่ลูกค้ามาเก็บซ้ำ
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ServiceSite(models.Model):
    _name = "service.site"
    _description = "Service Site"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    # -- identification -----------------------------------------------------
    name = fields.Char(
        string="Site Name",
        required=True,
        tracking=True,
        help="ชื่อเรียกสถานที่ เช่น Bangna Factory / Server Room 3F",
    )
    site_code = fields.Char(
        string="Site Code",
        required=True,
        copy=False,
        tracking=True,
        index=True,
        help="รหัสอ้างอิงสถานที่ (สร้างอัตโนมัติจากลำดับเลขถ้าเว้นว่าง) — ซ้ำกันไม่ได้ภายในบริษัทเดียวกัน",
    )
    site_type = fields.Selection(
        selection=[
            ("customer_site", "Customer Site"),
            ("internal_office", "Internal Office"),
            ("warehouse", "Warehouse"),
            ("factory", "Factory"),
            ("server_room", "Server Room"),
            ("project_site", "Project Site"),
            ("other", "Other"),
        ],
        string="Site Type",
        default="customer_site",
        required=True,
        tracking=True,
    )
    active = fields.Boolean(default=True)

    # -- relationships ------------------------------------------------------
    customer_id = fields.Many2one(
        "res.partner",
        string="Customer",
        required=True,
        index=True,
        tracking=True,
        help="เจ้าของสถานที่ — ต้องมีเสมอ (Customer 1 : N Site)",
    )
    project_id = fields.Many2one(
        "project.project",
        string="Project",
        check_company=True,
        tracking=True,
        domain="[('partner_id', '=', customer_id)]",
        help="หนึ่ง Site มีหนึ่ง Project — Project ต้องเป็นของ Customer เดียวกัน",
    )
    contact_id = fields.Many2one(
        "res.partner",
        string="Contact",
        domain="['|', ('parent_id', '=', customer_id), ('id', '=', customer_id)]",
        help="ผู้ติดต่อประจำสถานที่ (ต้องเป็นผู้ติดต่อของ Customer ที่เลือก)",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )

    # -- address (standard Odoo address fields for better integration) ------
    street = fields.Char(string="Street")
    street2 = fields.Char(string="Street 2")
    city = fields.Char(string="City")
    zip = fields.Char(string="ZIP")
    state_id = fields.Many2one("res.country.state", string="State", ondelete="restrict")
    country_id = fields.Many2one("res.country", string="Country", ondelete="restrict")
    phone = fields.Char(string="Phone")

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    _site_code_company_uniq = models.Constraint(
        "unique(site_code, company_id)",
        "Site code must be unique per company!",
    )

    @api.constrains("customer_id", "project_id")
    def _check_project_customer_consistency(self):
        """Project ต้องสังกัด Customer คนเดียวกับ Site (กัน Project ข้ามลูกค้า)."""
        for site in self:
            if (
                site.project_id
                and site.project_id.partner_id
                and site.project_id.partner_id != site.customer_id
            ):
                raise ValidationError(
                    _(
                        "The selected Project belongs to customer '%(proj_customer)s', "
                        "not to the Site customer '%(site_customer)s'.",
                        proj_customer=site.project_id.partner_id.display_name,
                        site_customer=site.customer_id.display_name,
                    )
                )

    # ------------------------------------------------------------------
    # ORM
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("site_code"):
                vals["site_code"] = (
                    self.env["ir.sequence"].next_by_code("service.site") or _("New")
                )
        return super().create(vals_list)

    @api.depends("name", "site_code")
    def _compute_display_name(self):
        for site in self:
            if site.site_code and site.name:
                site.display_name = "[%s] %s" % (site.site_code, site.name)
            else:
                site.display_name = site.name or site.site_code or ""
