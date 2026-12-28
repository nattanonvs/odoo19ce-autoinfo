# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""Apply the reference registry to ``res.partner`` (Phase 1)."""

from odoo import _, api, models


class ResPartner(models.Model):
    _inherit = ["res.partner", "od19.reference.mixin"]

    @api.constrains("company_registry", "ref")
    def _od19_check_reference_rules(self):
        """Enforce the registry rules on the partner's reference fields."""
        # Address/child contacts mirror the parent's commercial fields
        # (company_registry is a synced commercial field), so only top-level
        # partners carry a meaningful value to check.
        self.filtered(
            lambda partner: not partner.parent_id
        )._od19_validate_reference_rules(_("save this partner"))

    def _od19_reference_scope_domain(self, rule):
        """Scope partner references to top-level partners only."""
        domain = super()._od19_reference_scope_domain(rule)
        domain.append(("parent_id", "=", False))
        if self.child_ids:
            domain.append(("id", "not in", self.child_ids.ids))
        return domain
