"""Interest-rate risk measures (per 100 face, yield with m-periodic compounding)."""
from __future__ import annotations

from typing import NamedTuple

from .pricer import PricingContext


class Risk(NamedTuple):
    macaulay: float     # years
    modified: float     # years
    convexity: float    # years^2
    dv01: float         # price change per 1bp, per 100 face


def risk_measures(ctx: PricingContext, y: float) -> Risk:
    m = ctx.m
    r = y / m
    u = 1.0 / (1.0 + r)
    pv = wt = cx = 0.0
    t = ctx.w
    disc = u ** t
    for cf in ctx.cfs:
        term = cf * disc
        pv += term
        wt += t * term
        cx += t * (t + 1.0) * term * u * u
        disc *= u
        t += 1.0
    mac = wt / pv / m
    mod = mac * u
    return Risk(mac, mod, cx / pv / (m * m), mod * pv * 1e-4)
