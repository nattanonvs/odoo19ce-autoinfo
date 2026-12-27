from odoo import api, models

# The language every internal user runs on. Its date format drives the date
# layout of the whole backend (Accounting included), so it doubles as the
# project-wide date default.
SHARED_LANGUAGE_CODE = "en_US"

# Show dates as day/month/year everywhere, matching the Odoo 15 production
# database. Odoo 19 ships en_US with the month-first "%m/%d/%Y" layout.
OD19_DATE_FORMAT = "%d/%m/%Y"


class ResLang(models.Model):
    _inherit = "res.lang"

    @api.model
    def _od19_apply_date_format(self):
        """Force the day/month/year date format on the shared language.

        The ``res.lang`` records are created at database initialisation and
        carry no xmlid, so this cannot be a plain data record: the format is
        applied from ``data/ui_defaults.xml`` through a ``<function>`` call.
        The method is idempotent and re-applied on every install/upgrade.
        """
        lang = self.search([("code", "=", SHARED_LANGUAGE_CODE)], limit=1)
        if lang and lang.date_format != OD19_DATE_FORMAT:
            lang.date_format = OD19_DATE_FORMAT
