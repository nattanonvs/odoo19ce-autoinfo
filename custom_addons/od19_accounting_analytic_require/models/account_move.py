# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import _, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        """Validate that required analytic accounts are set before posting."""
        for move in self:
            if move.state != "draft":
                continue
            move._od19_check_analytic_required()
        return super().action_post()

    def _od19_analytic_missing_lines(self):
        """Journal items that require an analytic distribution but hold none.

        A line requires an analytic account if:
        - Its account is in the company's analytic-required account list, OR
        - The move's journal is in the company's analytic-required journal list.

        Analytic distribution (``analytic_distribution``) is the Odoo 17+ way of
        storing analytic allocations on a move line; the legacy
        ``analytic_account_id`` is accepted as an alternative.
        """
        self.ensure_one()
        company = self.company_id
        required_account_ids = company.od19_analytic_required_account_ids.ids
        required_journal_ids = company.od19_analytic_require_journal_ids.ids

        if not required_account_ids and not required_journal_ids:
            return self.env["account.move.line"].browse()

        journal_requires_analytic = self.journal_id.id in required_journal_ids
        missing = self.env["account.move.line"].browse()
        for line in self.line_ids:
            # Sections and notes never carry an accounting entry.
            if line.display_type in ("line_section", "line_note"):
                continue
            account_requires = line.account_id.id in required_account_ids
            if not account_requires and not journal_requires_analytic:
                continue
            has_analytic = bool(line.analytic_distribution) or bool(
                getattr(line, "analytic_account_id", False)
            )
            if not has_analytic:
                missing |= line
        return missing

    def _od19_analytic_line_label(self, line):
        """Return an identifiable label for a journal item (account + label)."""
        self.ensure_one()
        account = line.account_id.display_name
        label = line.name or account
        return _("account '%(account)s' (line: %(line)s)") % {
            "account": account,
            "line": label,
        }

    def _od19_check_analytic_required(self):
        """Block posting while any required journal item lacks an analytic.

        Server-side guard: it runs from :meth:`action_post`, so it cannot be
        bypassed through RPC/import. The message answers What / Where /
        What-to-do and lists *every* offending item so the user fixes them in a
        single pass.
        """
        self.ensure_one()
        missing = self._od19_analytic_missing_lines()
        if not missing:
            return

        action = _("post this document")
        section = _("the Journal Items tab")
        fix = _("set an Analytic Distribution on that item")

        if len(missing) == 1:
            raise UserError(_(
                "Cannot %(action)s because the analytic distribution on "
                "%(item)s is missing. Go to %(section)s, %(fix)s, then try "
                "again."
            ) % {
                "action": action,
                "item": self._od19_analytic_line_label(missing),
                "section": section,
                "fix": fix,
            })

        bullets = "\n".join(
            _("\u2022 the analytic distribution on %(item)s is missing \u2014 "
              "go to %(section)s and %(fix)s.") % {
                "item": self._od19_analytic_line_label(line),
                "section": section,
                "fix": fix,
            }
            for line in missing
        )
        raise UserError(
            _("Cannot %(action)s because %(count)s journal items have no "
              "analytic distribution:") % {
                "action": action,
                "count": len(missing),
            }
            + "\n" + bullets
        )
