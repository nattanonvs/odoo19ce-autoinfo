# -*- coding: utf-8 -*-
"""Root Cause master.

``service.root.cause`` เก็บสาเหตุที่แท้จริง (root cause) แบบมีลำดับชั้น
เพื่อให้รายงานวิเคราะห์ได้ทั้ง Failure by Equipment / Site / Customer / Root Cause
และ Recurring Failure — ไม่เก็บเป็น free text

ตัวอย่างลำดับชั้น:
    Electrical
      Power Failure
      Power Supply Failure
    Network
      Cable Failure
      IP Conflict
"""
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ServiceRootCause(models.Model):
    _name = "service.root.cause"
    _description = "Service Root Cause"
    _parent_name = "parent_id"
    _parent_store = True
    _rec_name = "complete_name"
    _order = "complete_name"

    name = fields.Char(string="Root Cause", required=True, translate=True)
    code = fields.Char(string="Code")
    complete_name = fields.Char(
        string="Complete Name",
        compute="_compute_complete_name",
        recursive=True,
        store=True,
    )
    parent_id = fields.Many2one(
        "service.root.cause",
        string="Parent Root Cause",
        index=True,
        ondelete="restrict",
    )
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many(
        "service.root.cause", "parent_id", string="Child Root Causes"
    )
    active = fields.Boolean(default=True)

    @api.depends("name", "parent_id.complete_name")
    def _compute_complete_name(self):
        for cause in self:
            if cause.parent_id:
                cause.complete_name = "%s / %s" % (cause.parent_id.complete_name, cause.name)
            else:
                cause.complete_name = cause.name

    @api.constrains("parent_id")
    def _check_root_cause_recursion(self):
        if self._has_cycle():
            raise ValidationError(_("You cannot create recursive root causes."))

    @api.model
    def name_create(self, name):
        cause = self.create({"name": name})
        return cause.id, cause.display_name
