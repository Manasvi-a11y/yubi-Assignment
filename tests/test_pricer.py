from datetime import date

import pytest

from src.pricer import Bond, build_context, price_from_yield


def annuity_price(c, y, m, n):
    """Independent closed-form price on a coupon date (per 100)."""
    r = y / m
    return (100 * c / m) * (1 - (1 + r) ** -n) / r + 100 * (1 + r) ** -n


def test_textbook_closed_form():
    b = Bond(0.06, date(2031, 1, 15))
    px = price_from_yield(build_context(b, date(2026, 1, 15)), 0.05)
    assert px.clean == pytest.approx(annuity_price(0.06, 0.05, 2, 10), abs=1e-10)
    assert px.clean == pytest.approx(104.3760, abs=1e-3)
    assert px.accrued == 0.0 and px.clean == px.dirty


@pytest.mark.parametrize("freq", [1, 2, 4, 12])
def test_par_bond_when_coupon_equals_yield(freq):
    b = Bond(0.07, date(2036, 6, 30), freq)
    px = price_from_yield(build_context(b, date(2026, 6, 30)), 0.07)
    assert px.clean == pytest.approx(100.0, abs=1e-9)


def test_zero_coupon_closed_form():
    b = Bond(0.0, date(2031, 1, 15), 2)
    px = price_from_yield(build_context(b, date(2026, 1, 15)), 0.04)
    assert px.clean == pytest.approx(100 / 1.02 ** 10, abs=1e-10)


def test_accrued_midperiod_30_360():
    b = Bond(0.06, date(2031, 1, 15))
    ctx = build_context(b, date(2026, 4, 15))        # 3 of 6 months after coupon date
    assert ctx.accrued == pytest.approx(1.5)
    px = price_from_yield(ctx, 0.06)
    assert px.dirty - px.accrued == px.clean
    assert 0 <= px.accrued < 3.0


def test_settlement_on_coupon_date_has_zero_accrual():
    b = Bond(0.05, date(2030, 3, 31), 2)
    assert build_context(b, date(2027, 3, 31)).accrued == 0.0


def test_negative_yield_prices_above_par_plus_coupons():
    b = Bond(0.01, date(2031, 1, 15))
    px = price_from_yield(build_context(b, date(2026, 1, 15)), -0.01)
    assert px.clean > 100


def test_leap_day_settlement_runs():
    b = Bond(0.05, date(2030, 2, 28), 2, "ACT/ACT")
    px = price_from_yield(build_context(b, date(2028, 2, 29)), 0.05)
    assert 90 < px.dirty < 110


def test_last_period_bond():
    b = Bond(0.06, date(2026, 7, 15))
    ctx = build_context(b, date(2026, 6, 1))
    assert len(ctx.cfs) == 1 and ctx.cfs[0] == 103.0
    assert price_from_yield(ctx, 0.06).dirty == pytest.approx(103.0 * 1.03 ** -ctx.w)


@pytest.mark.parametrize("s", [date(2031, 1, 15), date(2032, 1, 1)])
def test_settlement_at_or_after_maturity_rejected(s):
    with pytest.raises(ValueError):
        build_context(Bond(0.05, date(2031, 1, 15)), s)


def test_settlement_before_issue_rejected():
    with pytest.raises(ValueError):
        build_context(Bond(0.05, date(2031, 1, 15), issue=date(2026, 1, 1)), date(2025, 6, 1))
