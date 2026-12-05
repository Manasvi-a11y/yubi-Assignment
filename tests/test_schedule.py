from datetime import date

import pytest

from src.pricer import Bond, cashflow_table
from src.schedule import Calendar, add_months, build_schedule, payment_dates

CAL = Calendar()


def _sch(maturity, freq, start, issue=None, coupon=0.06, dc="30/360US"):
    return build_schedule(coupon, maturity, freq, dc, "following", start, issue, CAL)


def test_semiannual_dates_and_count():
    s = _sch(date(2030, 6, 15), 2, date(2025, 6, 15))
    assert s.dates[0] == date(2025, 6, 15) and s.dates[-1] == date(2030, 6, 15)
    assert len(s.coupons) == 10 and all(c == 3.0 for c in s.coupons)


def test_end_of_month_rule():
    s = _sch(date(2025, 2, 28), 2, date(2024, 1, 1))
    assert date(2024, 8, 31) in s.dates and date(2024, 2, 29) in s.dates


def test_day_31_clamped_without_drift():
    d = add_months(date(2024, 5, 31), -3, False, 31)
    assert d == date(2024, 2, 29)
    assert add_months(date(2024, 5, 31), -6, False, 31) == date(2023, 11, 30)


def test_business_day_rules():
    sat = date(2024, 6, 29)                       # Saturday
    assert CAL.adjust(sat, "following") == date(2024, 7, 1)
    assert CAL.adjust(sat, "preceding") == date(2024, 6, 28)
    assert CAL.adjust(sat, "modified_following") == date(2024, 6, 28)  # July is next month
    assert CAL.adjust(sat, "unadjusted") == sat
    assert CAL.adjust(date(2024, 6, 3), "following") == date(2024, 6, 3)


def test_holiday_calendar():
    cal = Calendar(frozenset({date(2024, 7, 1)}))
    assert cal.adjust(date(2024, 6, 29), "following") == date(2024, 7, 2)


def test_payment_dates_are_business_days():
    s = _sch(date(2030, 6, 29), 2, date(2025, 1, 1))
    assert all(CAL.is_business_day(d) for d in payment_dates(s, "following", CAL))


def test_short_first_stub_prorated():
    s = _sch(date(2030, 6, 15), 2, date(2025, 1, 1), issue=date(2025, 3, 15))
    assert s.dates[0] == date(2025, 3, 15) and s.dates[1] == date(2025, 6, 15)
    assert s.coupons[0] == pytest.approx(3.0 * 90 / 180)   # 3 of 6 months


def test_cashflow_conservation_invariant():
    b = Bond(0.05, date(2031, 3, 31), 4)
    flows = cashflow_table(b, date(2026, 3, 31))
    assert sum(a for _, a in flows) == pytest.approx(100 + 20 * 100 * 0.05 / 4)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        _sch(date(2030, 1, 1), 3, date(2025, 1, 1))
    with pytest.raises(ValueError):
        CAL.adjust(date(2024, 1, 1), "nope")
