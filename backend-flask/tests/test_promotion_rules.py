from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services import promotion_rules
from app.services.discount_strategies import DISCOUNT_STRATEGIES
from app.services.errors import BusinessRuleError

START = datetime(2026, 12, 15, 4, tzinfo=timezone.utc)
END = START + timedelta(days=10)


@pytest.mark.parametrize("current_at,active,expected", [
    (START - timedelta(microseconds=1), True, False), (START, True, True),
    (END - timedelta(microseconds=1), True, True), (END, True, False),
    (END + timedelta(days=1), True, False), (START, False, False),
])
def test_validity_boundaries_and_inactive(current_at, active, expected):
    promotion = SimpleNamespace(starts_at=START, ends_at=END, is_active=active)
    assert promotion_rules.is_current(promotion, current_at) is expected


def test_validity_uses_utc_clock_when_reference_is_omitted(monkeypatch):
    monkeypatch.setattr(promotion_rules, "current_time", lambda: START)
    promotion = SimpleNamespace(starts_at=START, ends_at=END, is_active=True)
    assert promotion_rules.is_current(promotion)
    assert promotion.is_active is True


@pytest.mark.parametrize("subtotal,kind,value,expected", [
    ("500", "PERCENTAGE", "10", "50.00"), ("500", "PERCENTAGE", "100", "500.00"),
    ("500", "FIXED", "75", "75.00"), ("100", "FIXED", "150", "100.00"),
    ("0", "FIXED", "150", "0.00"), ("0", "PERCENTAGE", "10", "0.00"),
    ("0.05", "PERCENTAGE", "10", "0.01"), ("500", "FIXED", "75.005", "75.01"),
    ("10000000000", "PERCENTAGE", "10", "1000000000.00"),
])
def test_discount_calculation_decimal_rounding_and_cap(subtotal, kind, value, expected):
    discount = promotion_rules.calculate_discount(subtotal, kind, value)
    assert discount == Decimal(expected)
    assert isinstance(discount, Decimal)
    assert Decimal(subtotal) - discount >= 0


@pytest.mark.parametrize("subtotal,kind,value", [
    ("-1", "FIXED", "10"), ("NaN", "FIXED", "10"), (True, "FIXED", "10"),
    ("Infinity", "FIXED", "10"), ("500", "UNKNOWN", "10"), ("500", [], "10"),
    ("500", "FIXED", "0"), ("500", "FIXED", "-1"), ("500", "PERCENTAGE", "100.01"),
    ("500", "FIXED", "NaN"), ("500", "FIXED", "Infinity"), ("500", "FIXED", True),
])
def test_invalid_discount_values(subtotal, kind, value):
    with pytest.raises(BusinessRuleError):
        promotion_rules.calculate_discount(subtotal, kind, value)


@pytest.mark.parametrize("current_at,active", [(START - timedelta(seconds=1), True), (END, True), (START, False)])
def test_reusable_application_service_rejects_unavailable_promotions(current_at, active):
    promotion = SimpleNamespace(starts_at=START, ends_at=END, is_active=active, discount_type="FIXED", discount_value=Decimal("75"))
    with pytest.raises(BusinessRuleError, match="no está vigente"):
        promotion_rules.calculate_promotion_discount(promotion, Decimal("500"), current_at)


def test_reusable_application_service_does_not_mutate_promotion():
    promotion = SimpleNamespace(starts_at=START, ends_at=END, is_active=True, discount_type="FIXED", discount_value=Decimal("150"))
    before = vars(promotion).copy()
    assert promotion_rules.calculate_promotion_discount(promotion, Decimal("100"), START) == Decimal("100.00")
    assert vars(promotion) == before


def test_strategy_functions_do_not_depend_on_http_or_orm():
    assert DISCOUNT_STRATEGIES["PERCENTAGE"](Decimal("500"), Decimal("10")) == Decimal("50")
    assert DISCOUNT_STRATEGIES["FIXED"](Decimal("100"), Decimal("150")) == Decimal("150")
