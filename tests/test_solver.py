import random
from datetime import date, timedelta

import pytest

from src.daycount import CONVENTIONS
from src.pricer import Bond, build_context, price_from_yield
from src.solver import yield_from_clean, yield_from_dirty


def random_case(rng):
    settle = date(2026, 1, 1) + timedelta(days=rng.randint(0, 1000))
    bond = Bond(coupon=rng.choice([0.0, rng.uniform(0, 0.12)]),
                maturity=settle + timedelta(days=rng.randint(30, 365 * 40)),
                frequency=rng.choice([1, 2, 4, 12]),
                daycount=rng.choice(CONVENTIONS),
                bdc=rng.choice(["following", "modified_following", "preceding", "unadjusted"]))
    return bond, settle, rng.uniform(-0.01, 0.30)


def test_roundtrip_price_yield_price_random():
    rng = random.Random(123)
    for _ in range(1500):
        bond, settle, y = random_case(rng)
        ctx = build_context(bond, settle)
        px = price_from_yield(ctx, y)
        y2 = yield_from_clean(ctx, px.clean)
        assert abs(price_from_yield(ctx, y2).clean - px.clean) < 1e-10
        assert abs(y2 - y) < 1e-8


def test_price_strictly_decreasing_in_yield():
    rng = random.Random(5)
    for _ in range(100):
        bond, settle, _ = random_case(rng)
        ctx = build_context(bond, settle)
        ys = [-0.01 + 0.005 * k for k in range(60)]
        ps = [price_from_yield(ctx, y).dirty for y in ys]
        assert all(a > b for a, b in zip(ps, ps[1:]))


def test_long_monthly_zero_coupon_regression():
    """Regression: plain Newton on PV stalled for 230-period zeros and overflowed."""
    bond = Bond(0.0, date(2046, 9, 26), 12)
    ctx = build_context(bond, date(2027, 8, 2))
    px = price_from_yield(ctx, 0.09275)
    assert yield_from_dirty(ctx, px.dirty) == pytest.approx(0.09275, abs=1e-10)


def test_negative_and_deeply_discounted():
    ctx = build_context(Bond(0.02, date(2036, 1, 15)), date(2026, 1, 15))
    for y in (-0.02, 0.0, 0.5):
        px = price_from_yield(ctx, y)
        assert yield_from_clean(ctx, px.clean) == pytest.approx(y, abs=1e-9)


def test_unsolvable_prices_raise():
    ctx = build_context(Bond(0.05, date(2031, 1, 15)), date(2026, 1, 15))
    for bad in (0.0, -5.0):
        with pytest.raises(ValueError):
            yield_from_dirty(ctx, bad)
    with pytest.raises(ValueError):
        yield_from_dirty(ctx, 1e30)
