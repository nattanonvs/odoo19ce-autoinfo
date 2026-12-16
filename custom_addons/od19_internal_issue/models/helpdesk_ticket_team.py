from odoo import fields, models

from .internal_issue_common import ISSUE_STREAM_SELECTION


class HelpdeskTicketTeam(models.Model):
    _inherit = "helpdesk.ticket.team"

    issue_stream = fields.Selection(
        ISSUE_STREAM_SELECTION,
        string="Accepted Issue Type",
        help="Auto-route the issue when the reporter selects this issue_stream",
    )
    is_triage_team = fields.Boolean(
        string="Triage",
        default=False,
        help="Accept issues where the reporter chose 'Not sure' so the agent can route them",
    )
    weekly_priority_quota = fields.Integer(
        string="Urgent Job Quota/Week",
        default=5,
        help="Weekly cap on high-priority jobs; exceeding the quota requires queue jump approval",
    )
