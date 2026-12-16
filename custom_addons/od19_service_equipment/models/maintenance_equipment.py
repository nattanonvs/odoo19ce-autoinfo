# -*- coding: utf-8 -*-
"""Equipment master extensions (§C–§I).

โหลดของเดิมให้ครบก่อน — ฟิลด์ฐานอยู่ใน ``maintenance.equipment`` (core) และส่วนขยาย
ที่มีอยู่แล้วในโมดูลอื่น:

* ``od19_asset_class`` — จาก ``od19_asset_registry`` (ชั้นความเป็นเจ้าของ)
* ``asset_id`` — จาก ``od19_asset_loan`` (ผูกสินทรัพย์ทางบัญชี)
* ``od19_ta_*`` — จาก ``od19_ta_asset`` (โดเมน ATG)

โมดูลนี้เพิ่มเฉพาะฟิลด์ที่ยังไม่มี (additive) **ไม่สร้างซ้ำ ไม่เปลี่ยนชื่อของเดิม**
และไม่แก้ Odoo core

หมายเหตุการออกแบบ:
* ใช้ ``warranty_date`` (core — "Warranty Expiration Date") เป็นวันหมดอายุประกัน
  โดยไม่สร้าง ``warranty_expiry_date`` ซ้ำ
* ไม่ใช้ ``_parent_store`` (เลี่ยงความเสี่ยง ``parent_path`` ตอน init/migrate)
  ตรวจ cycle / self-parent / ต่าง Site ที่ระดับ Python
* ความสอดคล้อง Customer↔Site↔Project บังคับที่ระดับ Python ไม่พึ่ง UI
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MaintenanceEquipment(models.Model):
    _inherit = "maintenance.equipment"

    # ------------------------------------------------------------------
    # §C การระบุตัวตนอุปกรณ์
    # ------------------------------------------------------------------
    # Note: การจำแนกอุปกรณ์ใช้ ``od19_asset_class`` ที่มีอยู่แล้วจาก
    # ``od19_asset_registry`` (company/customer/third_party) — ไม่สร้าง
    # ``equipment_type`` ซ้ำ (กันฟิลด์ความหมายทับซ้อนกัน)
    equipment_code = fields.Char(
        string="Equipment Code",
        copy=False,
        index=True,
        tracking=True,
        help="รหัสอ้างอิงอุปกรณ์ (สร้างอัตโนมัติจากลำดับเลขถ้าเว้นว่าง)",
    )
    equipment_status = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("active", "Active"),
            ("under_repair", "Under Repair"),
            ("inactive", "Inactive"),
            ("lost", "Lost"),
            ("disposed", "Disposed"),
            ("returned", "Returned"),
        ],
        string="Equipment Status",
        default="draft",
        tracking=True,
        help="สถานะของ *ตัวอุปกรณ์* — ไม่ใช่ stage ของใบงานซ่อม "
        "(maintenance.request stage)",
    )
    barcode = fields.Char(string="Barcode", index=True, copy=False)
    manufacturer_id = fields.Many2one(
        "res.partner",
        string="Manufacturer",
        domain="[('is_company', '=', True)]",
        help="ผู้ผลิต (core เก็บ ``model`` เป็นรุ่น และ ``partner_id`` เป็นผู้ขาย)",
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        help="สินค้า/อะไหล่มาตรฐานที่ใช้อ้างอิงรุ่นอุปกรณ์นี้",
    )

    # ------------------------------------------------------------------
    # §D กรรมสิทธิ์ (แยกจาก Equipment Type)
    # ------------------------------------------------------------------
    ownership_type = fields.Selection(
        selection=[
            ("company_owned", "Company Owned"),
            ("customer_owned", "Customer Owned"),
            ("vendor_owned", "Vendor Owned"),
            ("leased", "Leased"),
            ("consignment", "Consignment"),
            ("unknown", "Unknown"),
        ],
        string="Ownership",
        default="unknown",
        tracking=True,
        help="กรรมสิทธิ์ของอุปกรณ์ — อุปกรณ์ที่ติดตั้งให้ลูกค้า (asset class = "
        "customer/third_party) อาจเป็นทรัพย์สินของบริษัทก็ได้ จึงไม่ผูกกับ "
        "Asset Class โดยตรง",
    )
    owner_partner_id = fields.Many2one(
        "res.partner",
        string="Legal Owner",
        help="เจ้าของกรรมสิทธิ์ตามสัญญา (ถ้าไม่ใช่บริษัทเราเอง)",
    )
    acquisition_type = fields.Selection(
        selection=[
            ("purchase", "Purchase"),
            ("lease", "Lease"),
            ("transfer", "Transfer"),
            ("donation", "Donation"),
            ("other", "Other"),
        ],
        string="Acquisition Type",
    )
    lease_reference = fields.Char(string="Lease Reference")
    ownership_start_date = fields.Date(string="Ownership Start")
    ownership_end_date = fields.Date(string="Ownership End")

    # ------------------------------------------------------------------
    # Note: company_id มีอยู่แล้วใน core (required) — ใช้ของเดิม ไม่สร้างซ้ำ
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # §E อุปกรณ์ของลูกค้า (Customer Equipment)
    # ------------------------------------------------------------------
    customer_id = fields.Many2one(
        "res.partner",
        string="Customer",
        index=True,
        tracking=True,
        help="ลูกค้าเจ้าของสถานที่ติดตั้ง — ดึงมาจาก Site อีกที",
    )
    customer_contact_id = fields.Many2one(
        "res.partner",
        string="Customer Contact",
        domain="['|', ('parent_id', '=', customer_id), ('id', '=', customer_id)]",
        help="ผู้ติดต่อฝั่งลูกค้า (ต้องเป็นผู้ติดต่อของ Customer ที่เลือก)",
    )
    site_id = fields.Many2one(
        "service.site",
        string="Site",
        index=True,
        tracking=True,
        check_company=True,
        help="สถานที่ติดตั้ง (service.site) — Customer/Project จะสอดคล้องตาม Site",
    )
    project_id = fields.Many2one(
        "project.project",
        string="Project",
        check_company=True,
        tracking=True,
        help="โปรเจกต์ที่อุปกรณ์นี้สังกัด — ต้องเป็นโปรเจกต์ของ Site เดียวกัน",
    )
    analytic_account_id = fields.Many2one(
        "account.analytic.account",
        string="Analytic Account",
        help="มิติต้นทุนสำหรับงานบริการของอุปกรณ์นี้",
    )
    customer_equipment_code = fields.Char(string="Customer Equipment Code")
    installation_date = fields.Date(string="Installation Date")
    commissioning_date = fields.Date(string="Commissioning Date")
    installed_by_id = fields.Many2one(
        "res.partner", string="Installed By", help="ผู้ติดตั้ง (บริษัท/ช่าง)"
    )
    end_user_id = fields.Many2one(
        "res.partner",
        string="End User",
        help="ผู้ใช้งานจริงที่หน้างาน (อาจไม่ใช่เจ้าของ/ผู้ซื้อ)",
    )

    # ------------------------------------------------------------------
    # §F อุปกรณ์ภายในบริษัท (Internal Equipment)
    # ------------------------------------------------------------------
    department_id = fields.Many2one("hr.department", string="Department")
    employee_id = fields.Many2one("hr.employee", string="Assigned Employee")
    internal_location_id = fields.Many2one(
        "service.site",
        string="Internal Location",
        check_company=True,
        help="ตำแหน่งติดตั้งภายใน (ใช้ service.site เดียวกันกับฝั่งลูกค้า)",
    )
    custodian_id = fields.Many2one(
        "hr.employee", string="Custodian", help="ผู้รับผิดชอบดูแลอุปกรณ์"
    )
    # Note: asset_id มีอยู่แล้วใน od19_asset_loan — ใช้ของเดิม ไม่สร้างซ้ำ
    #       (การผูก account.asset อนุญาตเฉพาะ od19_asset_class = 'company')

    # ------------------------------------------------------------------
    # §G ลำดับชั้นอุปกรณ์ (Hierarchy)
    # ------------------------------------------------------------------
    parent_equipment_id = fields.Many2one(
        "maintenance.equipment",
        string="Parent Equipment",
        index=True,
        ondelete="set null",
        domain="[('id', '!=', id)]",
        help="อุปกรณ์แม่ในโครงสร้างอุปกรณ์ (ห้ามเป็นตัวเอง/ห้ามวนซ้ำ/ต้องอยู่ Site เดียวกัน)",
    )
    child_equipment_ids = fields.One2many(
        "maintenance.equipment",
        "parent_equipment_id",
        string="Child Equipment",
    )

    # ------------------------------------------------------------------
    # §H ข้อมูลเทคนิค (Technical Information)
    # ------------------------------------------------------------------
    technical_specification = fields.Text(string="Technical Specification")
    ip_address = fields.Char(string="IP Address")
    mac_address = fields.Char(string="MAC Address")
    firmware_version = fields.Char(string="Firmware Version")
    software_version = fields.Char(string="Software Version")
    controller_address = fields.Char(string="Controller Address")
    protocol = fields.Selection(
        selection=[
            ("bacnet", "BACnet"),
            ("modbus_tcp", "Modbus TCP"),
            ("modbus_rtu", "Modbus RTU"),
            ("knx", "KNX"),
            ("opc_ua", "OPC UA"),
            ("mqtt", "MQTT"),
            ("snmp", "SNMP"),
            ("profinet", "Profinet"),
            ("ethernet_ip", "EtherNet/IP"),
            ("other", "Other"),
        ],
        string="Protocol",
        help="เลือกจากรายการมาตรฐาน — เปลี่ยนเป็นมาสเตอร์โมเดลได้ในเฟสถัดไปโดยไม่กระทบข้อมูลเดิม",
    )
    panel_reference = fields.Char(string="Panel Reference")
    criticality = fields.Selection(
        selection=[
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        string="Service Criticality",
        default="medium",
        tracking=True,
        help="ระดับความสำคัญเชิงบริการของอุปกรณ์ — label แยกจาก "
        "``x_ta_criticality`` (ฟิลด์เฉพาะแผนก TA จากเทมเพลต od19_sc_ta)",
    )
    operational_status = fields.Selection(
        selection=[
            ("operational", "Operational"),
            ("degraded", "Degraded"),
            ("down", "Down"),
            ("unknown", "Unknown"),
        ],
        string="Operational Status",
        default="unknown",
        help="สภาพการทำงานจริง — ต่างจาก equipment_status ที่เป็นวงจรชีวิตของอุปกรณ์",
    )

    # ------------------------------------------------------------------
    # §I ประกันและสัญญาบริการ
    # ------------------------------------------------------------------
    warranty_start_date = fields.Date(string="Warranty Start", tracking=True)
    # Note: ใช้วันหมดอายุจาก core ``warranty_date`` (ไม่สร้าง warranty_expiry_date ซ้ำ)
    warranty_provider_id = fields.Many2one(
        "res.partner", string="Warranty Provider"
    )
    warranty_status = fields.Selection(
        selection=[
            ("not_set", "Not Set"),
            ("active", "Active"),
            ("expired", "Expired"),
        ],
        string="Warranty Status",
        compute="_compute_warranty_status",
        help="คำนวณจากวันเริ่ม/วันหมดอายุประกัน (core warranty_date)",
    )
    service_contract_id = fields.Many2one(
        "contract.contract",
        string="Service Contract",
        domain="[('is_service_contract', '=', True)]",
        tracking=True,
        help="สัญญาบริการที่ครอบคลุมอุปกรณ์นี้ (เฉพาะสัญญาที่ตั้ง Service Contract)",
    )
    contract_start_date = fields.Date(
        string="Contract Start",
        related="service_contract_id.date_start",
        store=False,
    )
    contract_expiry_date = fields.Date(
        string="Contract End",
        related="service_contract_id.date_end",
        store=False,
    )
    service_level_id = fields.Many2one("service.level", string="Service Level")
    contract_covered = fields.Boolean(string="Covered by Contract")
    response_time_hours = fields.Float(string="Response Time (hours)")
    resolution_time_hours = fields.Float(string="Resolution Time (hours)")

    # ==================================================================
    # Compute
    # ==================================================================
    @api.depends("warranty_start_date", "warranty_date")
    def _compute_warranty_status(self):
        today = fields.Date.context_today(self)
        for rec in self:
            start = rec.warranty_start_date
            end = rec.warranty_date
            if not start and not end:
                rec.warranty_status = "not_set"
            elif end and end < today:
                rec.warranty_status = "expired"
            elif start and start > today:
                rec.warranty_status = "not_set"
            else:
                rec.warranty_status = "active"

    # ==================================================================
    # Onchange (UX เท่านั้น — ไม่ใช่การบังคับข้อมูล)
    # ==================================================================
    @api.onchange("site_id")
    def _onchange_site_id_service(self):
        """ดึง Customer/Project มาจาก Site (Customer/Project should derive from Site)."""
        for rec in self:
            if rec.site_id:
                if rec.site_id.customer_id:
                    rec.customer_id = rec.site_id.customer_id
                rec.project_id = rec.site_id.project_id

    @api.onchange("service_level_id")
    def _onchange_service_level_id(self):
        for rec in self:
            if rec.service_level_id:
                rec.response_time_hours = rec.service_level_id.response_time_hours
                rec.resolution_time_hours = rec.service_level_id.resolution_time_hours

    # ==================================================================
    # Constraints (บังคับที่ระดับ Python — ไม่พึ่ง UI)
    # ==================================================================
    @api.constrains("site_id", "customer_id", "project_id")
    def _check_site_customer_project(self):
        """Customer/Project ต้องสอดคล้องกับ Site ที่เลือก."""
        for rec in self:
            site = rec.site_id
            if not site:
                continue
            if (
                rec.customer_id
                and site.customer_id
                and rec.customer_id != site.customer_id
            ):
                raise ValidationError(
                    _(
                        "Equipment customer '%(cust)s' does not match the customer "
                        "'%(site_cust)s' of Site '%(site)s'.",
                        cust=rec.customer_id.display_name,
                        site_cust=site.customer_id.display_name,
                        site=site.display_name,
                    )
                )
            if rec.project_id and site.project_id and rec.project_id != site.project_id:
                raise ValidationError(
                    _(
                        "Project '%(proj)s' does not belong to Site '%(site)s' "
                        "(Site project is '%(site_proj)s').",
                        proj=rec.project_id.display_name,
                        site=site.display_name,
                        site_proj=site.project_id.display_name,
                    )
                )

    @api.constrains("parent_equipment_id", "site_id")
    def _check_hierarchy(self):
        """ห้าม self-parent · ห้ามวนซ้ำ · พ่อ-ลูกต้องอยู่ Site เดียวกัน."""
        for rec in self:
            parent = rec.parent_equipment_id
            if not parent:
                continue
            if parent == rec:
                raise ValidationError(
                    _("Equipment '%(name)s' cannot be its own parent.", name=rec.display_name)
                )
            if rec.site_id and parent.site_id and rec.site_id != parent.site_id:
                raise ValidationError(
                    _(
                        "Parent and child equipment must belong to the same Site "
                        "('%(parent)s' vs '%(child)s').",
                        parent=parent.site_id.display_name,
                        child=rec.site_id.display_name,
                    )
                )
            # ตรวจ cycle: เดินขึ้นไปตามสาย parent
            visited = set()
            node = parent
            while node:
                if node.id in visited:
                    break  # มี cycle อยู่ก่อนแล้ว — หยุดเพื่อไม่ให้วนไม่จบ
                visited.add(node.id)
                if node == rec:
                    raise ValidationError(
                        _(
                            "Recursive equipment hierarchy detected: '%(name)s' "
                            "would become its own ancestor.",
                            name=rec.display_name,
                        )
                    )
                node = node.parent_equipment_id

    @api.constrains("site_id", "parent_equipment_id")
    def _check_children_site(self):
        """เปลี่ยน Site ของ 'แม่' ต้องไม่ทำให้ลูกหลุดความสอดคล้องโดยเงียบ ๆ."""
        for rec in self:
            for child in rec.child_equipment_ids:
                if rec.site_id and child.site_id and rec.site_id != child.site_id:
                    raise ValidationError(
                        _(
                            "Cannot leave child equipment '%(child)s' on a different "
                            "Site than its parent '%(parent)s'.",
                            child=child.display_name,
                            parent=rec.display_name,
                        )
                    )

    # ==================================================================
    # ORM
    # ==================================================================
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("equipment_code"):
                vals["equipment_code"] = (
                    self.env["ir.sequence"].next_by_code("service.equipment")
                    or _("New")
                )
        return super().create(vals_list)
