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
    _inherit = ["maintenance.request", "od19.validation.mixin"]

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
    part_transfer_count = fields.Integer(
        string="Part Transfers",
        compute="_compute_part_transfer_count",
        help="จำนวนใบโอนสต๊อกอะไหล่ (เบิก/คืน) ของใบงานนี้",
    )
    purchase_order_count = fields.Integer(
        string="Purchase Orders",
        compute="_compute_purchase_order_count",
        help="จำนวนใบขอซื้อ (RFQ/PO) ที่เกิดจากอะไหล่ของใบงานนี้",
    )

    # ------------------------------------------------------------------
    # §V/§W PHASE 4 — Cost & Labor
    # ------------------------------------------------------------------
    labor_ids = fields.One2many(
        "maintenance.request.labor",
        "maintenance_request_id",
        string="Labor",
        copy=True,
    )
    labor_count = fields.Integer(
        string="Labor Lines",
        compute="_compute_cost_rollup",
        store=True,
    )
    labor_hours = fields.Float(
        string="Labor Hours",
        digits="Product Unit of Measure",
        compute="_compute_cost_rollup",
        store=True,
    )
    parts_cost = fields.Monetary(
        string="Parts Cost",
        currency_field="currency_id",
        compute="_compute_cost_rollup",
        store=True,
        help="รวมจากบรรทัดอะไหล่ (จำนวนใช้จริง × ต้นทุน)",
    )
    labor_cost = fields.Monetary(
        string="Labor Cost",
        currency_field="currency_id",
        compute="_compute_cost_rollup",
        store=True,
        help="รวมจากบรรทัดแรงงาน (ชั่วโมง × อัตรา)",
    )
    travel_cost = fields.Monetary(
        string="Travel Cost",
        currency_field="currency_id",
        help="ค่าเดินทาง (กรอกเอง)",
    )
    external_cost = fields.Monetary(
        string="External Cost",
        currency_field="currency_id",
        help="ค่าบริการภายนอก/ผู้รับเหมา (กรอกเอง)",
    )
    total_service_cost = fields.Monetary(
        string="Total Service Cost",
        currency_field="currency_id",
        compute="_compute_total_service_cost",
        store=True,
        help="= อะไหล่ + แรงงาน + เดินทาง + ภายนอก",
    )
    # §AK มิติวิเคราะห์ — ดึงสัญญาบริการจากอุปกรณ์มาไว้บนใบงานเพื่อ group-by ได้
    service_contract_id = fields.Many2one(
        "contract.contract",
        string="Service Contract",
        related="equipment_id.service_contract_id",
        store=True,
        index=True,
        help="สัญญาบริการของอุปกรณ์ (ใช้วิเคราะห์ต้นทุน/กำไรตามสัญญา)",
    )
    is_recurring_failure = fields.Boolean(
        string="Recurring Failure",
        compute="_compute_is_recurring_failure",
        help="รากเหตุเดียวกันเกิดซ้ำกับใบงานอื่นของอุปกรณ์เดียวกัน",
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

    @api.depends("part_ids.transfer_count")
    def _compute_part_transfer_count(self):
        for request in self:
            request.part_transfer_count = sum(
                request.part_ids.mapped("transfer_count")
            )

    @api.depends("part_ids.purchase_line_ids.order_id")
    def _compute_purchase_order_count(self):
        for request in self:
            request.purchase_order_count = len(
                request.part_ids.purchase_line_ids.order_id
            )

    # ------------------------------------------------------------------
    # §V/§W PHASE 4 — Cost rollup
    # ------------------------------------------------------------------
    @api.depends("part_ids.actual_cost", "labor_ids.cost", "labor_ids.hours")
    def _compute_cost_rollup(self):
        for request in self:
            request.labor_count = len(request.labor_ids)
            request.labor_hours = sum(request.labor_ids.mapped("hours"))
            request.parts_cost = sum(request.part_ids.mapped("actual_cost"))
            request.labor_cost = sum(request.labor_ids.mapped("cost"))

    @api.depends("parts_cost", "labor_cost", "travel_cost", "external_cost")
    def _compute_total_service_cost(self):
        for request in self:
            request.total_service_cost = (
                request.parts_cost
                + request.labor_cost
                + request.travel_cost
                + request.external_cost
            )

    # ------------------------------------------------------------------
    # §AK PHASE 4 — Reliability indicator (recurring failure)
    # ------------------------------------------------------------------
    @api.depends("equipment_id", "root_cause_id")
    def _compute_is_recurring_failure(self):
        for request in self:
            recurring = False
            if request.equipment_id and request.root_cause_id:
                recurring = bool(
                    self.search_count(
                        [
                            ("id", "!=", request.id),
                            ("equipment_id", "=", request.equipment_id.id),
                            ("root_cause_id", "=", request.root_cause_id.id),
                            ("service_state", "!=", "cancelled"),
                        ]
                    )
                )
            request.is_recurring_failure = recurring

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
    def _od19_gate_specs(self):
        """Service checks enforced before a request crosses a stage gate.

        Each entry answers What / Where / What-to-do so the user can fix every
        blocking field in one pass (OD19 Validation & Feedback Standard).
        """
        section = _("Maintenance Request")
        testing_fields = [
            "equipment_id",
            "user_id",
            "diagnosis",
            "root_cause_id",
            "corrective_action",
        ]
        return {
            "send_to_testing": (
                testing_fields,
                {field_name: section for field_name in testing_fields},
                {
                    "equipment_id": _("select the equipment being serviced"),
                    "user_id": _("assign a technician to the request"),
                    "diagnosis": _("record the diagnosis"),
                    "root_cause_id": _("select the root cause"),
                    "corrective_action": _("describe the corrective action taken"),
                },
            ),
            "request_parts": (
                ["part_ids"],
                {"part_ids": section},
                {
                    "part_ids": _(
                        "add at least one part line before requesting parts"
                    ),
                },
            ),
        }

    def _od19_gate(self, stage, action_label):
        self.ensure_one()
        fields_required, section_map, fix_map = self._od19_gate_specs()[stage]
        self._od19_require(
            fields_required,
            action_label,
            section_map=section_map,
            fix_map=fix_map,
        )

    def _require_service_state(self, *states, action=None):
        self.ensure_one()
        if self.service_state in states:
            return
        label = dict(SERVICE_STATES).get(self.service_state, self.service_state)
        allowed = ", ".join(
            dict(SERVICE_STATES).get(state, state) for state in states
        )
        raise UserError(
            _(
                "Cannot %(action)s because this request is in '%(state)s' status. "
                "This action is only allowed from: %(allowed)s."
            )
            % {
                "action": action or _("perform this action"),
                "state": label,
                "allowed": allowed,
            }
        )

    def _require_service_manager(self):
        if not self.env.user.has_group("od19_service_site.group_service_manager"):
            raise UserError(
                _(
                    "Only a Service Manager is allowed to perform this action. "
                    "Ask a user with the Service Manager role to do it."
                )
            )

    # ------------------------------------------------------------------
    # §Z/§AA Workflow actions
    # ------------------------------------------------------------------
    def action_assign_technician(self):
        for request in self:
            request._require_service_state(
                "new", action=_("assign a technician")
            )
            if not request.user_id and not request.maintenance_team_id:
                raise UserError(_(
                    "Cannot assign this request because neither a Maintenance "
                    "Team nor a Technician is set. Go to Maintenance Request › "
                    "Assigned To, then select a maintenance team or a technician "
                    "and try again."
                ))
            request.service_state = "assigned"

    def action_start_diagnosis(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state(
                "assigned", action=_("start the diagnosis")
            )
            request.write({
                "service_state": "diagnosis",
                "diagnosis_start_datetime": request.diagnosis_start_datetime or now,
            })

    def action_no_parts_required(self):
        for request in self:
            request._require_service_state(
                "diagnosis",
                "waiting_parts",
                action=_("mark that no parts are required"),
            )
            request.service_state = "ready"

    def action_request_parts(self):
        for request in self:
            request._require_service_state(
                "diagnosis", action=_("request parts")
            )
            request._od19_gate("request_parts", _("request parts"))
            request.service_state = "waiting_parts"

    def action_parts_ready(self):
        for request in self:
            request._require_service_state(
                "waiting_parts", action=_("mark the parts as ready")
            )
            if not request.parts_ready:
                raise UserError(_(
                    "Cannot mark the parts as ready because not all requested "
                    "parts have been issued yet. Go to Maintenance Request › "
                    "Parts, then issue every part line up to the requested "
                    "quantity and try again."
                ))
            request.service_state = "ready"

    def action_issue_parts(self):
        """§Q เบิกอะไหล่ทุกบรรทัดที่ยังขาดให้ครบตามจำนวนที่ขอ (ผ่าน stock move)."""
        for request in self:
            request._require_service_state(
                "diagnosis",
                "waiting_parts",
                "ready",
                action=_("issue parts"),
            )
            for part in request.part_ids.filtered(lambda p: p.qty_to_issue > 0):
                part.action_issue()

    def action_start_service(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state(
                "ready", action=_("start the service")
            )
            request.write({
                "service_state": "in_progress",
                "service_start_datetime": request.service_start_datetime or now,
            })

    def action_send_to_testing(self):
        for request in self:
            request._require_service_state(
                "in_progress", action=_("send the request to testing")
            )
            request._od19_gate(
                "send_to_testing", _("send this request to testing")
            )
            request.service_state = "testing"

    def action_pass_test(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state(
                "testing", action=_("record the test as passed")
            )
            request.write({
                "test_result": "pass",
                "test_date": now,
                "tested_by_id": self.env.user.id,
            })

    def action_fail_test(self):
        now = fields.Datetime.now()
        for request in self:
            request._require_service_state(
                "testing", action=_("record the test as failed")
            )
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
            request._require_service_state(
                "testing", action=_("complete the service")
            )
            if request.test_result != "pass":
                raise UserError(_(
                    "Cannot complete the service because the test has not "
                    "passed. Go to Maintenance Request › Testing, then run the "
                    "test and record the result as Pass before completing."
                ))
            if not request.parts_reconciled:
                raise UserError(_(
                    "Cannot complete the service because some issued parts are "
                    "not yet accounted for. Go to Maintenance Request › Parts, "
                    "then mark the issued quantity as used or returned on every "
                    "part line and try again."
                ))
            request.write({
                "service_state": "completed",
                "service_end_datetime": now,
                "completion_date": fields.Date.context_today(request),
            })

    def action_verify_service(self):
        for request in self:
            request._require_service_state(
                "completed", action=_("verify the service")
            )
            request.service_state = "verified"

    def action_reopen_service(self):
        self._require_service_manager()
        for request in self:
            request._require_service_state(
                "completed",
                "verified",
                "cancelled",
                action=_("reopen the request"),
            )
            if not request.reopen_reason:
                raise UserError(_(
                    "Cannot reopen this request because no Reopen Reason is "
                    "recorded. Go to Maintenance Request › Reopen Reason, then "
                    "enter why the request is being reopened and try again."
                ))
            request.write({
                "service_state": "assigned",
                "completion_date": False,
                "service_end_datetime": False,
            })

    def action_cancel_service(self):
        for request in self:
            request._require_service_state(
                *OPEN_SERVICE_STATES, action=_("cancel the request")
            )
            request._require_service_manager()
            if not request.cancel_reason:
                raise UserError(_(
                    "Cannot cancel this request because no Cancel Reason is "
                    "recorded. Go to Maintenance Request › Cancel Reason, then "
                    "enter why the request is being cancelled and try again."
                ))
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

    def action_view_part_transfers(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Part Transfers"),
            "res_model": "stock.picking",
            "view_mode": "list,form",
            "domain": [("od19_sc_request_id", "=", self.id)],
            "context": {"default_od19_sc_request_id": self.id},
        }

    def action_view_purchase_orders(self):
        """§AD เปิดรายการใบขอซื้อ (RFQ/PO) ที่เกิดจากอะไหล่ของใบงานนี้."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Orders"),
            "res_model": "purchase.order",
            "view_mode": "list,form",
            "domain": [("od19_sc_request_id", "=", self.id)],
            "context": {"default_od19_sc_request_id": self.id},
        }
