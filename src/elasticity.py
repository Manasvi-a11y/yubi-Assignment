"""Price elasticity of demand for a bond.

Two views:
1. Empirical: fit constant elasticity  ln Q = a + e*ln P  by least squares.
2. Model: demand is log-linear in yield, Q = Q0*exp(beta*(y-y0)). Then
   dQ/dy = beta*Q and dP/dy = -D_mod*P, so  e = (dQ/dP)(P/Q) = -beta / D_mod.
"""
from __future__ import annotations

import math


def arc_elasticity(p1: float, q1: float, p2: float, q2: float) -> float:
    """Midpoint (arc) elasticity between two observations."""
    if p1 <= 0 or p2 <= 0 or q1 <= 0 or q2 <= 0 or p1 == p2:
        raise ValueError("need positive, distinct prices and positive quantities")
    return ((q2 - q1) / (q1 + q2)) / ((p2 - p1) / (p1 + p2))


def fit_constant_elasticity(prices, quantities) -> float:
    if len(prices) != len(quantities) or len(prices) < 2:
        raise ValueError("need >= 2 matching observations")
    xs = [math.log(p) for p in prices]
    ys = [math.log(q) for q in quantities]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("prices must vary")
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def elasticity_from_yield_demand(beta: float, modified_duration: float) -> float:
    if modified_duration <= 0:
        raise ValueError("modified duration must be positive")
    return -beta / modified_duration
