from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services import pricing
from app.services.errors import BusinessRuleError
from app.services.price_strategies import PRICE_STRATEGIES


@pytest.fixture(autouse=True)
def demo_policy(monkeypatch):
    monkeypatch.setattr(pricing.policy_service, "get_policy", lambda: SimpleNamespace(default_markup_percentage=Decimal("30.00")))


@pytest.mark.parametrize("mode,value,expected", [
    ("percentage", "30", "260"), ("percentage", "0", "200"),
    ("fixed_profit", "50", "250"), ("manual", "300", "300"), ("manual", "150", "150"),
])
def test_strategies_independent_of_http_and_orm(mode, value, expected):
    assert PRICE_STRATEGIES[mode](Decimal("200"), Decimal(value)) == Decimal(expected)


@pytest.mark.parametrize("mode,value,expected", [
    ("percentage", "30", "260.00"), ("percentage", "0", "200.00"),
    ("fixed_profit", "50", "250.00"), ("manual", "300", "300.00"), ("manual", "150", "150.00"),
    ("percentage", "-25", "150.00"), ("fixed_profit", "-50", "150.00"),
])
def test_rn01_strategy_selection_profit_and_loss(mode, value, expected):
    result = pricing.calculate_price({"cost": "200", "mode": mode, "value": value})
    assert result["sale_price"] == Decimal(expected)
    assert result["suggested_price"] == Decimal("260.00")
    assert result["estimated_profit"] == Decimal(expected) - Decimal("200")
    assert result["below_cost"] == (Decimal(expected) < Decimal("200"))
    assert isinstance(result["cost"], Decimal)


def test_percentage_uses_central_default():
    assert pricing.calculate_price({"cost": "200", "mode": "percentage"})["sale_price"] == Decimal("260.00")


@pytest.mark.parametrize("cost,value,expected", [("0.05", "10", "0.06"), ("200.005", "30", "260.01"), (0.1, "10", "0.11")])
def test_consistent_decimal_half_up_rounding(cost, value, expected):
    assert pricing.calculate_price({"cost": cost, "mode": "percentage", "value": value})["sale_price"] == Decimal(expected)


@pytest.mark.parametrize("changes", [
    {"mode": "unknown"}, {"cost": "-1"}, {"cost": "NaN"}, {"cost": "Infinity"}, {"cost": True},
    {"value": "NaN"}, {"value": "Infinity"}, {"value": "abc"}, {"value": "1e999999"},
    {"mode": "manual", "value": "-0.001"}, {"mode": "manual", "value": "10000000000"},
    {"mode": "percentage", "value": "-101"}, {"mode": "fixed_profit", "value": "-201"},
])
def test_invalid_pricing_values(changes):
    with pytest.raises(BusinessRuleError):
        pricing.calculate_price({"cost": "200", "mode": "manual", "value": "300", **changes})
