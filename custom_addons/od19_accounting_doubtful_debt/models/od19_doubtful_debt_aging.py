from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class Od19DoubtfulDebtAgingLine(models.Model):
    _name = "od19.doubtful.debt.aging.line"
    _description = "Doubtful Debt Aging Bucket"
    _order = "company_id, sequence, from_days"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    from_days = fields.Integer(
        default=0,
        required=True,
        help="Minimum aging for this bucket (days)",
    )
    to_days = fields.Integer(
        default=0,
        help="Maximum aging for this bucket (days) - 0 = unlimited (last bucket)",
    )
    provision_rate = fields.Float(
        string="Provision Rate (%)",
        digits=(5, 2),
        help="Doubtful debt allowance rate for this aging bucket",
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="cascade",
    )

    @api.constrains("from_days", "to_days", "provision_rate")
    def _check_bucket(self):
        for line in self:
            if line.from_days < 0:
                raise ValidationError(_("Minimum outstanding days cannot be negative"))
            if line.to_days and line.to_days < line.from_days:
                raise ValidationError(
                    _("Maximum outstanding days (%s) cannot be less than the minimum (%s)")
                    % (line.to_days, line.from_days)
                )
            if line.provision_rate < 0 or line.provision_rate > 100:
                raise ValidationError(
                    _("Provision rate must be between 0 and 100 percent")
                )

    def _od19_match(self, days):
        """Return True when ``days`` (age of the debt) falls in this bucket."""
        self.ensure_one()
        return days >= self.from_days and (not self.to_days or days <= self.to_days)
