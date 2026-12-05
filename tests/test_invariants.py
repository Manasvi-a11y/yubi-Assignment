"""System invariants: determinism, risk-measure consistency, conservation laws."""
import random
from datetime import date

import pytest

from src.main import process_row
from src.pricer import Bond, build_context, price_from_yield
from src.risk import risk_measures

B = Bond(0.055, date(2034, 8, 15), 2, "ACT/ACT")
SETTLE = date(2026, 11, 3)
Y = 0.047


def test_determinism_bit_exact():
    row = {"id": "x", "coupon": "0.055", "issue": "", "maturity": "2034-08-15", "frequency": "2",
           "daycount": "ACT/ACT", "bdc": "following", "settlement": "2026-11-03", "yield": "0.047"}
    build_context.cache_clear()
    a = process_row(row)
    build_context.cache_clear()
    b = process_row(row)
    assert a == b          # exact float equality, not approx


def test_modified_duration_matches_finite_difference():
    ctx = build_context(B, SETTLE)
    h = 1e-6
    p_up, p_dn = price_from_yield(ctx, Y + h).dirty, price_from_yield(ctx, Y - h).dirty
    p0 = price_from_yield(ctx, Y).dirty
    assert risk_measures(ctx, Y).modified == pytest.approx(-(p_up - p_dn) / (2 * h) / p0, rel=1e-6)


def test_convexity_matches_second_difference():
    ctx = build_context(B, SETTLE)
    h = 1e-4
    p = [price_from_yield(ctx, Y + k * h).dirty for k in (-1, 0, 1)]
    assert risk_measures(ctx, Y).convexity == pytest.approx((p[2] - 2 * p[1] + p[0]) / h ** 2 / p[1], rel=1e-5)


def test_dv01_matches_one_basis_point_move():
    ctx = build_context(B, SETTLE)
    bump = price_from_yield(ctx, Y - 0.00005).dirty - price_from_yield(ctx, Y + 0.00005).dirty
    assert risk_measures(ctx, Y).dv01 == pytest.approx(bump, rel=1e-5)


def test_macaulay_bounds_and_zero_coupon_equals_maturity():
    ctx = build_context(B, SETTLE)
    rk = risk_measures(ctx, Y)
    assert 0 < rk.macaulay < (B.maturity - SETTLE).days / 365.25 + 0.5
    z = Bond(0.0, date(2036, 11, 3), 2)
    ctxz = build_context(z, SETTLE)
    assert risk_measures(ctxz, 0.05).macaulay == pytest.approx(10.0, abs=1e-9)


def test_price_increases_with_coupon_and_clean_le_dirty():
    ctx_lo = build_context(Bond(0.03, B.maturity, 2, "ACT/ACT"), SETTLE)
    ctx_hi = build_context(Bond(0.07, B.maturity, 2, "ACT/ACT"), SETTLE)
    assert price_from_yield(ctx_hi, Y).clean > price_from_yield(ctx_lo, Y).clean
    for ctx in (ctx_lo, ctx_hi):
        px = price_from_yield(ctx, Y)
        assert px.clean <= px.dirty and 0 <= px.accrued


def test_pull_to_par_at_final_settlement_day_before_maturity():
    b = Bond(0.05, date(2030, 6, 30), 2)
    px = price_from_yield(build_context(b, date(2030, 6, 29)), 0.05)
    assert px.clean == pytest.approx(100.0, abs=0.02)


def test_no_cross_contamination_between_cached_contexts():
    rng = random.Random(1)
    base = price_from_yield(build_context(B, SETTLE), Y)
    for _ in range(50):
        other = Bond(rng.uniform(0, .1), date(2040, 1, 1), 4)
        price_from_yield(build_context(other, date(2027, 1, 1)), 0.05)
    assert price_from_yield(build_context(B, SETTLE), Y) == base
