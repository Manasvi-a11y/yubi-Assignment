"""Clean / dirty price and accrued interest from yield (street convention).

All amounts are per 100 face value. Discounting uses unadjusted accrual dates
(market standard); business-day adjusted dates are reported for cash settlement.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import NamedTuple

from .daycount import year_fraction
from .schedule import Calendar, build_schedule, payment_dates

DEFAULT_CAL = Calendar()


@dataclass(frozen=True)
class Bond:
    coupon: float                 # annual rate, 0.06 = 6%; 0 => zero-coupon
    maturity: date
    frequency: int = 2
    daycount: str = "30/360US"
    bdc: str = "following"
    issue: date | None = None


@dataclass(frozen=True)
class PricingContext:
    cfs: tuple       # future cash flows (redemption included in the last one)
    w: float         # fraction of a period until the first cash flow, in (0, 1]
    accrued: float
    m: int           # coupons per year


class Price(NamedTuple):
    clean: float
    dirty: float
    accrued: float


@lru_cache(maxsize=8192)
def build_context(bond: Bond, settlement: date, cal: Calendar = DEFAULT_CAL) -> PricingContext:
    if settlement >= bond.maturity:
        raise ValueError("settlement must be before maturity")
    if bond.issue is not None and settlement < bond.issue:
        raise ValueError("settlement before issue date")
    bound = bond.issue if bond.issue is not None else settlement
    bound = min(bound, settlement)
    sch = build_schedule(bond.coupon, bond.maturity, bond.frequency, bond.daycount,
                         bond.bdc, bound, bond.issue, cal)
    j = max(i for i, d in enumerate(sch.dates) if d <= settlement)
    prev, nxt = sch.dates[j], sch.dates[j + 1]
    f = year_fraction(prev, settlement, bond.daycount) / year_fraction(prev, nxt, bond.daycount)
    cfs = list(sch.coupons[j:])
    cfs[-1] += 100.0
    return PricingContext(tuple(cfs), 1.0 - f, sch.coupons[j] * f, bond.frequency)


def cashflow_table(bond: Bond, settlement: date, cal: Calendar = DEFAULT_CAL):
    """[(adjusted payment date, amount per 100)] for all future cash flows."""
    ctx = build_context(bond, settlement, cal)
    bound = min(bond.issue or settlement, settlement)
    sch = build_schedule(bond.coupon, bond.maturity, bond.frequency, bond.daycount,
                         bond.bdc, bound, bond.issue, cal)
    j = len(sch.dates) - 1 - len(ctx.cfs)
    return list(zip(payment_dates(sch, bond.bdc, cal)[j:], ctx.cfs))


def dirty_from_rate(ctx: PricingContext, r: float) -> float:
    """PV at periodic rate r (= annual yield / m). Horner evaluation."""
    u = 1.0 / (1.0 + r)
    acc = 0.0
    for cf in reversed(ctx.cfs):
        acc = acc * u + cf
    return acc * u ** ctx.w


def price_from_yield(ctx: PricingContext, y: float) -> Price:
    dirty = dirty_from_rate(ctx, y / ctx.m)
    return Price(dirty - ctx.accrued, dirty, ctx.accrued)
