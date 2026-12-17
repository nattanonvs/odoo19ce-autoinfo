# Copyright 2026 TRAE
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockRequestOrder(models.Model):
    _inherit = ["stock.request.order", "od19.validation.mixin"]

    od19_issue_type_id = fields.Many2one(
        comodel_name="od19.goods.issue.type",
        string="Issue Type",
        tracking=True,
    )
    department_id = fields.Many2one(
        comodel_name="hr.department",
        string="Requesting Department",
        compute="_compute_department_id",
        store=True,
        readonly=False,
        index=True,
        tracking=True,
    )
    od19_employee_id = fields.Many2one(
        comodel_name="hr.employee",
        string="Requested By (Employee)",
        compute="_compute_od19_employee_id",
        store=True,
        readonly=False,
        tracking=True,
    )
    od19_job_id = fields.Many2one(
        comodel_name="project.project",
        string="Job",
        tracking=True,
    )
    od19_reason = fields.Text(
        string="Issue Reason",
        tracking=True,
    )

    @api.model
    def _od19_employee_for_user(self, user):
        """Return ``user``'s employee with the HR-restricted fields readable.

        ``hr.employee.department_id`` is inherited from ``hr.version`` through
        ``version_id``, and ``version_id`` is restricted to
        ``hr.group_hr_user``. A Goods Issue requester is typically not an HR
        officer, so reading the department on a plain record would raise an
        AccessError. The lookup is therefore performed with ``sudo()``.
        """
        if not user:
            return self.env["hr.employee"]
        return user.sudo().employee_id

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        employee = self._od19_employee_for_user(self.env.user)
        if employee:
            if not res.get("department_id") and employee.department_id:
                res["department_id"] = employee.department_id.id
            if not res.get("od19_employee_id"):
                res["od19_employee_id"] = employee.id
        return res

    @api.depends("requested_by")
    def _compute_department_id(self):
        for rec in self:
            employee = self._od19_employee_for_user(rec.requested_by)
            rec.department_id = employee.department_id if employee else False

    @api.depends("requested_by")
    def _compute_od19_employee_id(self):
        for rec in self:
            rec.od19_employee_id = self._od19_employee_for_user(rec.requested_by)

    @api.model
    def _od19_get_goods_issue_sequence(self, department=False):
        """Return (creating it on demand) the Goods Issue sequence to use.

        A separate sequence is kept per department so that each department has
        its own running number (e.g. GI/IA/00001 and GI/BA/00001). When no
        department is available the shared fallback sequence is used.
        """
        sequence_model = self.env["ir.sequence"].sudo()
        if department:
            dept_code = (department.code or department.name or "")[:3].upper()
            code = "od19.goods.issue.%s" % department.id
        else:
            dept_code = False
            code = "od19.goods.issue"
        dept_code = dept_code or "GEN"
        sequence = sequence_model.search([("code", "=", code)], limit=1)
        if not sequence:
            sequence = sequence_model.create(
                {
                    "name": "Goods Issue %s" % dept_code,
                    "code": code,
                    "prefix": "GI/%s/" % dept_code,
                    "padding": 5,
                    "company_id": False,
                }
            )
        return sequence

    @api.model
    def _od19_resolve_department(self, vals):
        """Resolve the hr.department used for Goods Issue numbering."""
        department_id = vals.get("department_id")
        if department_id:
            return self.env["hr.department"].browse(department_id)
        requested_by_id = vals.get("requested_by")
        user = (
            self.env["res.users"].browse(requested_by_id)
            if requested_by_id
            else self.env.user
        )
        employee = self._od19_employee_for_user(user)
        if employee and employee.department_id:
            return employee.department_id
        return self.env["hr.department"]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Only replace an empty name; OCA's own create() would otherwise fill
            # it from the shared "stock.request.order" sequence.
            if not vals.get("name") or vals.get("name") == "/":
                department = self._od19_resolve_department(vals)
                sequence = self._od19_get_goods_issue_sequence(department)
                vals["name"] = sequence.next_by_id()
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # OD19 validation gates (server-side; cannot be bypassed via RPC/import)
    # ------------------------------------------------------------------
    def _od19_gate_specs(self):
        """Document checks enforced before a goods issue is confirmed.

        A goods issue (ใบเบิกสินค้า) moves stock out of the warehouse, so the
        record must state *what kind* of issue it is and *why* before it is
        confirmed. The messages answer What / Where / What-to-do.
        """
        return {
            "confirm": (
                ["od19_issue_type_id", "od19_reason"],
                {
                    "od19_issue_type_id": _("Goods Issue Info"),
                    "od19_reason": _("Goods Issue Info"),
                },
                {
                    "od19_issue_type_id": _("select the issue type"),
                    "od19_reason": _("describe the reason for the issue"),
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

    # ------------------------------------------------------------------
    # State actions (guarded on the server)
    # ------------------------------------------------------------------
    def action_confirm(self):
        for order in self:
            if order.state != "draft":
                raise UserError(
                    _(
                        "Cannot confirm this goods issue because it is in "
                        "'%(state)s' status. Only a goods issue that is in "
                        "'Draft' can be confirmed."
                    )
                    % {"state": order.state}
                )
            if not order.stock_request_ids:
                raise UserError(
                    _(
                        "Cannot confirm this goods issue because it has no "
                        "request items. Go to the 'Items' tab, add at least "
                        "one product, then confirm again."
                    )
                )
            order._od19_gate("confirm", _("confirm this goods issue"))
        return super().action_confirm()

    def action_cancel(self):
        for order in self:
            if order.state in ("done", "cancel"):
                raise UserError(
                    _(
                        "Cannot cancel this goods issue because it is in "
                        "'%(state)s' status. A goods issue that is 'Done' or "
                        "'Cancelled' cannot be cancelled."
                    )
                    % {"state": order.state}
                )
        return super().action_cancel()
