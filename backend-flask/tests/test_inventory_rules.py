from types import SimpleNamespace

import pytest

from app.services import inventory_rules
from app.services.errors import BusinessRuleError, ConflictError


@pytest.mark.parametrize("available,minimum,expected", [(4, 5, True), (5, 5, True), (6, 5, False), (0, 0, True)])
def test_rn10_threshold(available, minimum, expected):
    assert inventory_rules.is_low_stock(SimpleNamespace(available_quantity=available, minimum_stock=minimum)) is expected


def test_available_excludes_other_counters_and_nontracked_products():
    stock = SimpleNamespace(available_quantity=5, reserved_quantity=2, defective_quantity=3)
    assert inventory_rules.available_for_product(SimpleNamespace(tracks_stock=True), stock) == 5
    assert inventory_rules.available_for_product(SimpleNamespace(tracks_stock=True)) == 0
    assert inventory_rules.available_for_product(SimpleNamespace(tracks_stock=False), stock) is None


@pytest.mark.parametrize("value", [-1, True, None, 1.5, "1.5", "NaN", 2147483648])
def test_quantities_are_integers_within_database_range(value):
    with pytest.raises(BusinessRuleError):
        inventory_rules.quantity(value, "quantity")


def test_positive_quantity_and_insufficient_stock():
    with pytest.raises(BusinessRuleError):
        inventory_rules.quantity(0, "quantity", minimum=1)
    with pytest.raises(ConflictError):
        inventory_rules.ensure_available(SimpleNamespace(available_quantity=1), 2)
    with pytest.raises(ConflictError):
        inventory_rules.ensure_available(None, 1)
