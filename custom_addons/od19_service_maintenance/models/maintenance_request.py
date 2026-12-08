# -*- coding: utf-8 -*-
"""Maintenance Request extensions (§L workflow, §Y/§Z/§AA states, §AB testing).

Maintenance Request = "Service History transaction" หลักของระบบ (§L/N) — ห้าม
สร้างโมเดล Service History ซ้ำที่มีข้อมูลบริการซ้ำอีกชุด

การเปลี่ยนสถานะบังคับที่ระดับ Python (ไม่พึ่ง XML visibility) และบันทึกเหตุผล
ของการ Reopen/Cancel ที่อ่อนไหว (§AA/AI/AJ)
"""
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

# §Y ลำดับสถานะบริการ (ไม่สร้างสถานะย่อยของ Inventory เช่น Waiting PO)
SERVICE_STATES = [
    ("new", "New"),
    ("assigned", "Assigned"),
    ("diagnosis", "Diagnosis"),
    ("waiting_parts", "Waiting Parts"),
    ("ready", "Ready"),
    ("in_progress", "In Progress"),
    ("testing", "Testing"),
    ("completed", "Completed"),
    ("verified", "Verified"),
    ("cancelled", "Cancelled"),
]

SERVICE_TYPES = [
    ("corrective", "Corrective"),
    ("preventive", "Preventive"),
    ("inspection", "Inspection"),
    ("installation", "Installation"),
    ("commissioning", "Commissioning"),
    ("upgrade", "Upgrade"),
    ("replacement", "Replacement"),
    ("calibration", "Calibration"),
    ("other", "Other"),
]

# สถานะที่ยังทำงานอยู่ (ไม่ terminal)
OPEN_SERVICE_STATES = (
    "new",
    "assigned",
    "diagnosis",
    "waiting_parts",
    "ready",
    "in_progress",
    "testing",
)


class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    # ------------------------------------------------------------------
    # §L ความเชื่อมโยงบริการ
    # ------------------------------------------------------------------
    helpdesk_ticket_id = fields.Many2one(
        "helpdesk.ticket",
        string="Source Ticket",
        tracking=True,
        ondelete="set null",
        index=True,
        copy=False,
        help="Helpdesk Ticket ต้นทาง (1 Ticket -> N Maintenance Request)",
    )
    customer_id = fields.Many2one(
        "res.partner",
        string="Customer",
        tracking=True,
        index=True,
    )
    site_id = fields.Many2one(
        "service.site",
        string="Site",
        tracking=True,
        index=True,
        check_company=True,
        domain="[('customer_id', '=', customer_id)]",
    )
    project_id = fields.Many2one(
        "project.project",
        string="Project",
        tracking=True,
        check_company=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="company_id.currency_id",
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        index=True,
        tracking=True,
        help="แผนกที่รับผิดชอบงานนี้ — ค่าเริ่มต้นดึงจากอุปกรณ์ → ผู้แจ้ง → ช่าง (แก้ไขได้)",
    )

    # ------------------------------------------------------------------
    # §L ข้อมูลงานบริการ
    # ------------------------------------------------------------------
    service_type = fields.Selection(
        SERVICE_TYPES,
        string="Service Type",
        default="corrective",
        tracking=True,
    )
    criticality = fields.Selection(
        related="equipment_id.criticality",
        string="Criticality",
        readonly=True,
        help="อ้างอิงระดับความสำคัญเชิงบริการจากอุปกรณ์ (ไม่เก็บซ้ำ)",
    )
    reported_problem = fields.Text(string="Reported Problem", tracking=True)
    symptom = fields.Text(string="Symptom")
    diagnosis = fields.Text(string="Diagnosis")
    root_cause_id = fields.Many2one(
        "service.root.cause",
        string="Root Cause",
        tracking=True,
    )
    corrective_action = fields.Text(string="Corrective Action")
    work_performed = fields.Text(string="Work Performed")
    resolution = fields.Text(string="Resolution")

    # ------------------------------------------------------------------
    # §AB Testing
    # ------------------------------------------------------------------
    test_result = fields.Selection(
        selection=[
            ("pending", "Pending"),
            ("pass", "Pass"),
            ("fail", "Fail"),
        ],
        string="Test Result",
        default="pending",
        tracking=True,
    )
    test_date = fields.Datetime(string="Test Date")
    tested_by_id = fields.Many2one("res.users", string="Tested By")
    test_procedure = fields.Text(string="Test Procedure")
    test_result_detail = fields.Text(string="Result Detail")

    # ------------------------------------------------------------------
    # §X/§L timestamps (เก็บเวลาดิบไว้ก่อน — ไม่คำนวณ KPI ในเฟสนี้)
    # ------------------------------------------------------------------
    diagnosis_start_datetime = fields.Datetime(string="Diagnosis Start", readonly=True, copy=False)
    service_start_datetime = fields.Datetime(string="Service Start", readonly=True, copy=False)
    service_end_datetime = fields.Datetime(string="Service End", readonly=True, copy=False)
    completion_date = fields.Date(
        string="Completion Date",
        tracking=True,
        copy=False,
        help="วันที่ปิดงานบริการ — ซิงค์กับ close_date ของ core เสมอ",
    )

    # ------------------------------------------------------------------
    # §Y สถานะบริการ
    # ------------------------------------------------------------------
    service_state = fields.Selection(
        SERVICE_STATES,
        string="Service Status",
        default="new",
        tracking=True,
        index=True,
        copy=False,
    )
    cancel_reason = fields.Text(string="Cancel Reason", copy=False)
    reopen_reason = fields.Text(string="Reopen Reason", copy=False)

    # ------------------------------------------------------------------
    # §O Parts
    # ------------------------------------------------------------------
    part_ids = fields.One2many(
        "maintenance.request.part",
        "maintenance_request_id",
        string="Parts",
        copy=True,
    )
    parts_ready = fields.Boolean(
        string="Parts Ready",
        compute="_compute_parts_status",
        help="ทุกบรรทัดอะไหล่ถูกเบิกครบตามจำนวนที่ขอแล้ว",
    )
    parts_reconciled = fields.Boolean(
        string="Parts Reconciled",
        compute="_compute_parts_status",
        help="ทุกบรรทัดอะไหล่ถูกใช้/คืนครบตามจำนวนที่เบิก (ไม่มีของค้าง)",
    )
    part_count = fields.Integer(
        string="Parts Count",
        compute="_compute_part_count",
    )

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends("part_ids.is_ready", "part_ids.is_reconciled")
    def _compute_parts_status(self):
        for request in self:
            request.parts_ready = all(request.part_ids.mapped("is_ready"))
            request.parts_reconciled = all(request.part_ids.mapped("is_reconciled"))

    @api.depends("part_ids")
    def _compute_part_count(self):
        for request in self:
            request.part_count = len(request.part_ids)

    # ------------------------------------------------------------------
    # Sync completion_date <-> core close_date (§L user decision)
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "completion_date" in vals and "close_date" not in vals:
                vals["close_date"] = vals["completion_date"]
            elif "close_date" in vals and "completion_date" not in vals:
                vals["completion_date"] = vals["close_date"]
            if not vals.get("department_id"):
                department_id = self._od19_department_from_vals(vals)
                if department_id:
                    vals["department_id"] = department_id
        return super().create(vals_list)

    def write(self, vals):
        if "completion_date" in vals and "close_date" not in vals:
            vals["close_date"] = vals["completion_date"]
        elif "close_date" in vals and "completion_date" not in vals:
            vals["completion_date"] = vals["close_date"]
        return super().write(vals)

    @api.onchange("site_id")
    def _onchange_site_id_service(self):
        for request in self:
            if request.site_id:
                if request.site_id.customer_id and request.customer_id != request.site_id.customer_id:
                    request.customer_id = request.site_id.customer_id
                if request.site_id.project_id and request.project_id != request.site_id.project_id:
                    request.project_id = request.site_id.project_id
                if request.equipment_id and request.equipment_id.site_id != request.site_id:
                    request.equipment_id = False

    @api.onchange("equipment_id")
    def _onchange_equipment_id_service(self):
        for request in self:
            if request.equipment_id:
                if request.equipment_id.site_id and request.site_id != request.equipment_id.site_id:
                    request.site_id = request.equipment_id.site_id
                if (
                    request.equipment_id.customer_id
                    and request.customer_id != request.equipment_id.customer_id
                ):
                    request.customer_id = request.equipment_id.customer_id
                if (
                    request.equipment_id.project_id
                    and request.project_id != request.equipment_id.project_id
                ):
                    request.project_id = request.equipment_id.project_id

    # ------------------------------------------------------------------
    # §L แผนกเริ่มต้นของงานบริการ (อุปกรณ์ → ผู้แจ้ง → ช่าง)
    # ------------------------------------------------------------------
    @api.model
    def _od19_department_from_vals(self, vals):
        """หาแผนกเริ่มต้นจากค่าใน vals ตามลำดับ อุปกรณ์ → ผู้แจ้ง → ช่าง."""
        equipment_id = vals.get("equipment_id")
        if equipment_id:
            department = self.env["maintenance.equipment"].browse(equipment_id).department_id
            if department:
                return department.id
        for key in ("owner_user_id", "user_id"):
            user_id = vals.get(key)
            if user_id:
                department = self.env["res.users"].browse(user_id).od19_department_id
                if department:
                    return department.id
        return False

    def _od19_default_department_id(self):
        self.ensure_one()
        if self.equipment_id.department_id:
            return self.equipment_id.department_id
        if self.owner_user_id.od19_department_id:
            return self.owner_user_id.od19_department_id
        if self.user_id.od19_department_id:
            return self.user_id.od19_department_id
        return self.env["hr.department"]

    @api.onchange("equipment_id", "owner_user_id", "user_id")
    def _onchange_department_id_service(self):
        for request in self:
            if not request.department_id:
                request.department_id = request._od19_default_department_id()

    # ------------------------------------------------------------------
    # Constraints (§AJ)
    # ------------------------------------------------------------------
    @api.constrains("customer_id", "site_id", "project_id", "equipment_id", "helpdesk_ticket_id")
    def _check_service_consistency(self):
        for request in self:
            if request.site_id and request.customer_id and request.site_id.customer_id != request.customer_id:
                raise ValidationError(
                    _("The Site must belong to the selected Customer.")
                )
            if (
                request.site_id
                and request.site_id.project_id
                and request.project_id
                and request.site_id.project_id != request.project_id
            ):
                raise ValidationError(
                    _("The Project must correspond to the selected Site.")
                )
            if request.equipment_id and request.site_id and request.equipment_id.site_id != request.site_id:
                raise ValidationError(
                    _("The Equipment must belong to the selected Site.")
                )
            # §AJ #10 ความเข้ากันได้กับอุปกรณ์ต้นทางของ Helpdesk
            ticket = request.helpdesk_ticket_id
            if ticket and ticket.equipment_id and request.equipment_id and request.equipment_id != ticket.equipment_id:
                raise ValidationError(
                    _("The Equipment must match the equipment recorded on the source Helpdesk Ticket.")
                )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _require_service_state(self, *states):
        self.ensure_one()
        if self.service_state not in states:
            label = dict(SERVICE_STATES).get(self.service_state, self.service_state)
            raise UserError(
                _("This action is not allowed from the '%(state)s' status.", state=label)
            )

    def _require_service_manager(self):
        if not self.env.user.has_group("od19_service_site.group_service_manager"):
            raise UserError(_("Only a Service Manager is allowed to perform this action."))

    # ------------------------------------------------------------------
    # §Z/§AA Workflow actions
    # ------------------------------------------------------------------
    def action_assign_technician(self):
        for request in self:
            request._require_service_state("new")
            if not request.user_id and not request.maintenance_team_id:
                raise UserError(_("Set a Maintenance Team or Technician before assigning."))
            request.service_state = "assigned"

    def action_start_diagnosis(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state("assigned")
            request.write({
                "service_state": "diagnosis",
                "diagnosis_start_datetime": request.diagnosis_start_datetime or now,
            })

    def action_no_parts_required(self):
        for request in self:
            request._require_service_state("diagnosis", "waiting_parts")
            request.service_state = "ready"

    def action_request_parts(self):
        for request in self:
            request._require_service_state("diagnosis")
            if not request.part_ids:
                raise UserError(_("Add at least one part line before requesting parts."))
            request.service_state = "waiting_parts"

    def action_parts_ready(self):
        for request in self:
            request._require_service_state("waiting_parts")
            if not request.parts_ready:
                raise UserError(_("Not all requested parts have been issued yet."))
            request.service_state = "ready"

    def action_start_service(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state("ready")
            request.write({
                "service_state": "in_progress",
                "service_start_datetime": request.service_start_datetime or now,
            })

    def action_send_to_testing(self):
        for request in self:
            request._require_service_state("in_progress")
            missing = []
            if not request.equipment_id:
                missing.append(_("Equipment"))
            if not request.user_id:
                missing.append(_("Technician"))
            if not request.diagnosis:
                missing.append(_("Diagnosis"))
            if not request.root_cause_id:
                missing.append(_("Root Cause"))
            if not request.corrective_action:
                missing.append(_("Corrective Action"))
            if missing:
                raise UserError(
                    _("Complete the required information before testing: %s", ", ".join(missing))
                )
            request.service_state = "testing"

    def action_pass_test(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state("testing")
            request.write({
                "test_result": "pass",
                "test_date": now,
                "tested_by_id": self.env.user.id,
            })

    def action_fail_test(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state("testing")
            request.write({
                "test_result": "fail",
                "test_date": now,
                "tested_by_id": self.env.user.id,
                "service_state": "in_progress",
            })

    def action_complete_service(self):
        """§AA Complete Service — ต้องผ่าน Test และกระทบยอดอะไหล่ครบ (§AJ #11/#12)."""
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state("testing")
            if request.test_result != "pass":
                raise UserError(_("Cannot complete: the service test has not passed."))
            if not request.parts_reconciled:
                raise UserError(
                    _("Cannot complete: there are parts that are issued but not accounted for (used or returned).")
                )
            request.write({
                "service_state": "completed",
                "service_end_datetime": now,
                "completion_date": fields.Date.context_today(request),
            })

    def action_verify_service(self):
        for request in self:
            request._require_service_state("completed")
            request.service_state = "verified"

    def action_reopen_service(self):
        self._require_service_manager()
        for request in self:
            request._require_service_state("completed", "verified", "cancelled")
            if not request.reopen_reason:
                raise UserError(_("Record a Reopen Reason before reopening the request."))
            request.write({
                "service_state": "assigned",
                "completion_date": False,
                "service_end_datetime": False,
            })

    def action_cancel_service(self):
        for request in self:
            request._require_service_state(*OPEN_SERVICE_STATES)
            request._require_service_manager()
            if not request.cancel_reason:
                raise UserError(_("Record a Cancel Reason before cancelling the request."))
            request.service_state = "cancelled"

    # ------------------------------------------------------------------
    # §AE Smart button actions
    # ------------------------------------------------------------------
    def action_view_source_ticket(self):
        self.ensure_one()
        if not self.helpdesk_ticket_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Source Ticket"),
            "res_model": "helpdesk.ticket",
            "view_mode": "form",
            "res_id": self.helpdesk_ticket_id.id,
        }

    def action_view_equipment(self):
        self.ensure_one()
        if not self.equipment_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Equipment"),
            "res_model": "maintenance.equipment",
            "view_mode": "form",
            "res_id": self.equipment_id.id,
        }

    def action_view_parts(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Parts"),
            "res_model": "maintenance.request.part",
            "view_mode": "list,form",
            "domain": [("maintenance_request_id", "=", self.id)],
            "context": {"default_maintenance_request_id": self.id},
        }
