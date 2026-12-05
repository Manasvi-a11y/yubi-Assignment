"""Yield-to-maturity solver: safeguarded Newton-Raphson on ln(PV) with bisection fallback.

PV(r) is convex and strictly decreasing in r. Newton on PV itself converges
linearly (~1/N per step) for long, low-coupon bonds, so we solve
g(r) = ln PV(r) - ln P*, which is almost linear in ln(1+r). Every iterate is
kept inside a shrinking bracket [lo, hi]; if Newton leaves it we bisect.
Non-convergence raises -- the solver never returns an unverified root.
"""
from __future__ import annotations

import math

from .pricer import PricingContext, dirty_from_rate

R_LO, R_HI = -0.99, 10.0   # outer periodic-rate bracket
_LOG_LIMIT = 600.0         # keep (1+r)^-N below e^600 (~1e260) so floats never overflow


def _bracket(ctx: PricingContext):
    """Lower bound is tightened for long bonds: with N periods, (1+r) >= exp(-600/N)."""
    n = ctx.w + len(ctx.cfs)
    return max(R_LO, math.exp(-_LOG_LIMIT / n) - 1.0), R_HI


def _pv_and_slope(ctx: PricingContext, r: float):
    u = 1.0 / (1.0 + r)
    t = ctx.w
    disc = u ** t
    pv = slope = 0.0
    for cf in ctx.cfs:
        term = cf * disc
        pv += term
        slope -= t * term * u
        disc *= u
        t += 1.0
    return pv, slope


def yield_from_dirty(ctx: PricingContext, dirty: float, tol: float = 1e-14,
                     max_iter: int = 100) -> float:
    """Annual yield (periodic compounding m) such that PV(yield) == dirty."""
    if dirty <= 0:
        raise ValueError("price must be positive")
    lo, hi = _bracket(ctx)
    if not (dirty_from_rate(ctx, hi) <= dirty <= dirty_from_rate(ctx, lo)):
        raise ValueError("price outside solvable yield range")
    n = ctx.w + len(ctx.cfs)
    r = (sum(ctx.cfs) / dirty) ** (1.0 / n) - 1.0      # exact for zero-coupon
    if not (lo < r < hi):
        r = 0.5 * (lo + hi)
    target = math.log(dirty)
    for _ in range(max_iter):
        pv, slope = _pv_and_slope(ctx, r)
        g = math.log(pv) - target
        if g > 0:       # PV too high -> rate too low
            lo = r
        elif g < 0:
            hi = r
        else:
            return r * ctx.m
        nr = r - g * pv / slope if slope != 0.0 else 0.5 * (lo + hi)
        if not (lo < nr < hi):          # Newton left the bracket: bisect
            nr = 0.5 * (lo + hi)
        if abs(nr - r) <= tol * (1.0 + abs(r)):
            return nr * ctx.m
        r = nr
    raise RuntimeError("yield solver failed to converge")


def yield_from_clean(ctx: PricingContext, clean: float) -> float:
    return yield_from_dirty(ctx, clean + ctx.accrued)
