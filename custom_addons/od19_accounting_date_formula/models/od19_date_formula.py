# Copyright 2026 OD19
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

"""Sandboxed parser for the free-form date formulas.

Several accounting documents (payment terms, cheques, doubtful-debt
provisions) accept a small formula such as ``invoice_date + 30d`` instead of a
plain "N days after ..." delay. The grammar is deliberately tiny and is fully
validated before any date arithmetic happens, so nothing typed in that field
can ever be executed:

    <base>[<offset>...]

* ``<base>``   : ``today`` | ``document_date`` | ``invoice_date`` |
                 ``end_of_month`` | ``end_of_next_month`` |
                 ``next_month_day(n)`` (``invoice_date`` and
                 ``document_date`` are synonyms for the caller-supplied base)
* ``<offset>`` : ``+n`` or ``-n`` followed by ``d`` (days), ``m`` (months)
                 or ``y`` (years). It may be repeated, e.g. ``+1m -5d``.
"""

import calendar
import re
from datetime import date, timedelta

# The complete list of accepted formulas. Anything that does not match this
# regular expression is rejected (never ``eval``-ed). ``document_date`` and
# ``invoice_date`` are interchangeable: both stand for the base date supplied
# by the caller (the invoice date, the cheque date, the provision date, ...).
OD19_DATE_FORMULA_RE = re.compile(
    r"^(today|document_date|invoice_date|end_of_month|end_of_next_month|"
    r"next_month_day\(\d{1,2}\))"
    r"(?:[+-]\d+[dmy])*$"
)

OD19_DATE_FORMULA_HELP = (
    "Base: today | document_date (this document's own date) | end_of_month | "
    "end_of_next_month | next_month_day(n) — followed by any number of offsets "
    "such as +30d, -1m, +1y. Example: document_date + 30d"
)


def od19_normalize_formula(formula):
    """Lower-case the formula and drop every whitespace character."""
    return re.sub(r"\s+", "", (formula or "")).lower()


def od19_is_valid_formula(formula):
    """Whether ``formula`` is a non-empty member of the accepted grammar."""
    normalized = od19_normalize_formula(formula)
    return bool(normalized) and bool(OD19_DATE_FORMULA_RE.fullmatch(normalized))


def _end_of_month(value):
    return value.replace(day=calendar.monthrange(value.year, value.month)[1])


def _add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def od19_compute_due_date(formula, base_date, today=None):
    """Return the date described by ``formula``.

    ``base_date`` is the reference date of the underlying document (for
    instance the invoice date or the cheque date). ``today`` is used by the
    ``today`` base token and defaults to the system date. ``None`` is returned
    when the formula is not accepted.
    """
    normalized = od19_normalize_formula(formula)
    if not OD19_DATE_FORMULA_RE.fullmatch(normalized):
        return None
    today = today or date.today()

    if normalized.startswith("next_month_day"):
        day_number = int(re.match(r"next_month_day\((\d+)\)", normalized).group(1))
        shifted = _add_months(base_date, 1)
        result = shifted.replace(
            day=max(
                1,
                min(day_number, calendar.monthrange(shifted.year, shifted.month)[1]),
            )
        )
    elif normalized.startswith("end_of_next_month"):
        result = _end_of_month(_add_months(base_date, 1))
    elif normalized.startswith("end_of_month"):
        result = _end_of_month(base_date)
    elif normalized.startswith("today"):
        result = today
    else:  # invoice_date
        result = base_date

    for offset in re.findall(r"[+-]\d+[dmy]", normalized):
        amount = int(offset[:-1])
        unit = offset[-1]
        if unit == "d":
            result = result + timedelta(days=amount)
        elif unit == "m":
            result = _add_months(result, amount)
        else:  # y
            result = _add_months(result, amount * 12)
    return result
