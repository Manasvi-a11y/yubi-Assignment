from datetime import date, timedelta

import pytest

from src.daycount import CONVENTIONS, day_count, year_fraction


def test_30_360_us_month_end_rules():
    assert day_count(date(2024, 1, 31), date(2024, 3, 31), "30/360US") == 60
    # last day of Feb on both ends -> D2 becomes 30
    assert day_count(date(2023, 2, 28), date(2023, 3, 31), "30/360US") == 30
    assert day_count(date(2024, 2, 29), date(2024, 8, 31), "30/360US") == 180


def test_30e_360_caps_day_31_on_both_ends():
    assert day_count(date(2024, 1, 30), date(2024, 3, 31), "30E/360") == 60
    assert day_count(date(2024, 1, 31), date(2024, 2, 29), "30E/360") == 29


def test_act_conventions():
    assert year_fraction(date(2024, 1, 1), date(2024, 7, 1), "ACT/360") == 182 / 360
    assert year_fraction(date(2024, 1, 1), date(2024, 7, 1), "ACT/365F") == 182 / 365


def test_act_act_isda_leap_and_full_year():
    assert year_fraction(date(2024, 1, 1), date(2025, 1, 1), "ACT/ACT") == pytest.approx(1.0, abs=1e-15)
    assert year_fraction(date(2023, 1, 1), date(2025, 1, 1), "ACT/ACT") == pytest.approx(2.0, abs=1e-15)
    # spans a year boundary: 184/365 + 182/366
    assert year_fraction(date(2023, 7, 1), date(2024, 7, 1), "ACT/ACT") == pytest.approx(184 / 365 + 182 / 366)


@pytest.mark.parametrize("conv", ["ACT/360", "ACT/365F", "ACT/ACT"])
def test_additivity(conv):
    a, b, c = date(2023, 11, 20), date(2024, 2, 29), date(2025, 3, 3)
    assert year_fraction(a, c, conv) == pytest.approx(year_fraction(a, b, conv) + year_fraction(b, c, conv), abs=1e-12)


def test_zero_and_negative_intervals():
    d = date(2024, 5, 5)
    for c in CONVENTIONS:
        assert year_fraction(d, d, c) == 0.0
    with pytest.raises(ValueError):
        day_count(date(2024, 5, 6), d, "ACT/360")
    with pytest.raises(ValueError):
        day_count(d, d, "BOGUS")


def test_monotonic_in_end_date():
    d0 = date(2024, 1, 1)
    for c in CONVENTIONS:
        prev = -1.0
        for k in range(0, 800, 7):
            v = year_fraction(d0, d0 + timedelta(days=k), c)
            assert v >= prev - 1e-12
            prev = v
