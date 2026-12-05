"""Cash-flow schedule generation: coupon dates, stubs, business-day rules."""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, timedelta

from .daycount import year_fraction

VALID_FREQ = (1, 2, 4, 12)
BDC_RULES = ("unadjusted", "following", "modified_following", "preceding")


@dataclass(frozen=True)
class Calendar:
    """Weekends are non-business days; extra holidays can be supplied."""
    holidays: frozenset = field(default_factory=frozenset)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.holidays

    def adjust(self, d: date, rule: str) -> date:
        if rule == "unadjusted":
            return d
        if rule not in BDC_RULES:
            raise ValueError(f"unknown business-day rule: {rule}")
        step = -1 if rule == "preceding" else 1
        out = d
        while not self.is_business_day(out):
            out += timedelta(days=step)
        if rule == "modified_following" and out.month != d.month:
            out = d
            while not self.is_business_day(out):
                out -= timedelta(days=1)
        return out


def add_months(d: date, n: int, eom: bool, anchor_day: int) -> date:
    y, m0 = divmod(d.year * 12 + d.month - 1 + n, 12)
    m = m0 + 1
    last = calendar.monthrange(y, m)[1]
    return date(y, m, last if eom else min(anchor_day, last))


@dataclass(frozen=True)
class Schedule:
    dates: tuple        # unadjusted accrual dates, including the start date
    coupons: tuple      # coupon per 100 face for each period (len = len(dates)-1)


def build_schedule(coupon: float, maturity: date, frequency: int, daycount: str,
                   bdc: str, start_bound: date, issue: date | None,
                   cal: Calendar) -> Schedule:
    """Generate dates backward from maturity until reaching `start_bound`.
    If `issue` falls inside a regular period, the first period is a short stub
    and its coupon is pro-rated by the day-count ratio."""
    if frequency not in VALID_FREQ:
        raise ValueError(f"frequency must be one of {VALID_FREQ}")
    step = 12 // frequency
    eom = maturity.day == calendar.monthrange(maturity.year, maturity.month)[1]
    dates = [maturity]
    k = 1
    while True:
        d = add_months(maturity, -k * step, eom, maturity.day)
        dates.append(d)
        if d <= start_bound:
            break
        k += 1
    dates.reverse()
    regular_first = dates[0]
    stub = False
    if issue is not None and dates[0] < issue:
        dates[0] = issue
        stub = True
    reg = 100.0 * coupon / frequency
    coupons = [reg] * (len(dates) - 1)
    if stub:
        ratio = (year_fraction(dates[0], dates[1], daycount) /
                 year_fraction(regular_first, dates[1], daycount))
        coupons[0] = reg * ratio
    return Schedule(tuple(dates), tuple(coupons))


def payment_dates(sch: Schedule, bdc: str, cal: Calendar) -> tuple:
    """Business-day-adjusted payment dates (computed on demand, off the pricing hot path)."""
    return tuple(cal.adjust(d, bdc) for d in sch.dates[1:])
