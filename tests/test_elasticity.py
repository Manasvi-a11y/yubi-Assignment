import pytest

from src.elasticity import arc_elasticity, elasticity_from_yield_demand, fit_constant_elasticity


def test_fit_recovers_constant_elasticity():
    prices = [80, 90, 100, 110, 125]
    qty = [500 * (p / 100) ** -1.8 for p in prices]
    assert fit_constant_elasticity(prices, qty) == pytest.approx(-1.8, abs=1e-12)


def test_arc_elasticity_sign_and_value():
    assert arc_elasticity(100, 1000, 102, 980) < 0
    assert arc_elasticity(100, 1000, 110, 1000) == 0.0


def test_yield_demand_link():
    assert elasticity_from_yield_demand(12.0, 6.0) == -2.0
    with pytest.raises(ValueError):
        elasticity_from_yield_demand(1.0, 0.0)


def test_bad_inputs():
    with pytest.raises(ValueError):
        fit_constant_elasticity([100], [10])
    with pytest.raises(ValueError):
        fit_constant_elasticity([100, 100], [10, 11])
    with pytest.raises(ValueError):
        arc_elasticity(100, 10, 100, 11)
