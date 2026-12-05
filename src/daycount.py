"""Day-count conventions. All functions are pure and deterministic."""
from __future__ import annotations

import calendar
from datetime import date

CONVENTIONS = ("30/360US", "30E/360", "ACT/360", "ACT/365F", "ACT/ACT")


def _last_day_of_feb(d: date) -> bool:
    return d.month == 2 and d.day == calendar.monthrange(d.year, 2)[1]


def _days_in_year(year: int) -> int:
    return 366 if calendar.isleap(year) else 365


def _d360(y1: int, m1: int, d1: int, y2: int, m2: int, d2: int) -> int:
    return 360 * (y2 - y1) + 30 * (m2 - m1) + (d2 - d1)


def day_count(d1: date, d2: date, convention: str) -> int:
    """Number of days between d1 and d2 under the convention (30/360 styles
    return the 30/360 day count)."""
    if d2 < d1:
        raise ValueError("d2 must not be before d1")
    if convention == "30/360US":
        a, b = d1.day, d2.day
        if _last_day_of_feb(d1) and _last_day_of_feb(d2):
            b = 30
        if _last_day_of_feb(d1):
            a = 30
        if b == 31 and a >= 30:
            b = 30
        if a == 31:
            a = 30
        return _d360(d1.year, d1.month, a, d2.year, d2.month, b)
    if convention == "30E/360":
        return _d360(d1.year, d1.month, min(d1.day, 30), d2.year, d2.month, min(d2.day, 30))
    if convention in ("ACT/360", "ACT/365F", "ACT/ACT"):
        return (d2 - d1).days
    raise ValueError(f"unknown day-count convention: {convention}")


def year_fraction(d1: date, d2: date, convention: str) -> float:
    """Year fraction between two dates. Additive: yf(a,c) == yf(a,b)+yf(b,c)
    for every convention except the 30/360 variants at month-end edges."""
    n = day_count(d1, d2, convention)
    if convention in ("30/360US", "30E/360", "ACT/360"):
        return n / 360.0
    if convention == "ACT/365F":
        return n / 365.0
    # ACT/ACT ISDA: split the interval at calendar-year boundaries
    if d1.year == d2.year:
        return n / _days_in_year(d1.year)
    first = (date(d1.year + 1, 1, 1) - d1).days / _days_in_year(d1.year)
    middle = d2.year - d1.year - 1
    last = (d2 - date(d2.year, 1, 1)).days / _days_in_year(d2.year)
    return first + middle + last
