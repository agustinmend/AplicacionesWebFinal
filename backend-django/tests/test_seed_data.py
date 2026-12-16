import io
import json
from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import transaction
from django.utils import timezone

from core.models import Branch, CashClosing, CommercialPolicy, Customer, Inventory, InventoryMovement, Order, Payment, Product, ProductCategory, Promotion, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def identities(tmp_path):
    for name in ("Monturas", "Lentes", "Servicios"):
        ProductCategory.objects.get_or_create(name=name)
    CommercialPolicy.objects.get_or_create(id=1, defaults={"default_markup_percentage": 30,
        "receptionist_sale_limit": 1000, "receptionist_max_discount": 20, "minimum_deposit_percentage": 50})
    values = {key: {"auth0_sub": "test-seed|" + key, "full_name": key, "email": None}
              for key in ("admin", "receptionist", "optometrist")}
    values["customers"] = [{"auth0_sub": f"test-seed|customer-{i}", "full_name": f"Cliente {i}", "email": None} for i in range(3)]
    path = tmp_path / "identities.json"
    path.write_text(json.dumps(values), encoding="utf-8")
    return path


def generate(identities, **options):
    output = io.StringIO()
    call_command("seed_data", count=32, seed=42, batch_size=7, branches=4, start_date=date(2023, 1, 1),
        end_date=date(2026, 12, 1), identities=str(identities), stdout=output, **options)
    return output.getvalue()


def test_reduced_generation_preserves_users_links_and_real_branches(identities):
    user = User.objects.create(auth0_sub="test-seed|customer-0", full_name="Nombre que debe conservarse", email="kept@example.invalid")
    customer = Customer.objects.create(user=user, full_name="Cliente preexistente", phone="70000001", created_at="2020-01-01T12:00:00Z")
    Branch.objects.create(name="Sucursal real", address="Dirección existente")
    output = generate(identities)
    user.refresh_from_db()
    customer.refresh_from_db()
    assert user.full_name == "Nombre que debe conservarse" and user.email == "kept@example.invalid"
    assert customer.user_id == user.id and customer.full_name == "Cliente preexistente"
    assert Branch.objects.filter(name="Sucursal real").exists()
    assert Customer.objects.filter(full_name__startswith="[DEMO-013 42]").count() == 32
    assert Product.objects.filter(name__startswith="[DEMO-013 42]").count() == 35
    assert Order.objects.count() == 32 and Payment.objects.count() >= 32
    assert set(Order.objects.values_list("status", flat=True)) == set(Order.Status.values)
    assert set(InventoryMovement.objects.values_list("movement_type", flat=True)) == set(InventoryMovement.MovementType.values)
    assert {row for row in Payment.objects.values_list("transaction_type", flat=True)} == {"PAYMENT", "REFUND"}
    assert "cash_closings: 32" in output
    now = timezone.now()
    assert Promotion.objects.filter(is_active=True, starts_at__lte=now, ends_at__gt=now).count() == 2
    assert Promotion.objects.filter(is_active=True, starts_at__gt=now).count() == 3
    assert Promotion.objects.filter(ends_at__lte=now).exists()
    assert Promotion.objects.filter(is_active=False).exists()
    counts = (User.objects.count(), Customer.objects.count(), Product.objects.count(), Order.objects.count(), InventoryMovement.objects.count())
    assert "Carga previa detectada" in generate(identities)
    assert counts == (User.objects.count(), Customer.objects.count(), Product.objects.count(), Order.objects.count(), InventoryMovement.objects.count())


def test_same_seed_and_initial_conditions_reproduce_values(identities):
    def snapshot():
        return (
            list(Customer.objects.order_by("id").values_list("full_name", "phone", "email", "created_at")),
            list(Product.objects.order_by("id").values_list("name", "cost", "sale_price", "material", "color")),
            list(Order.objects.order_by("id").values_list("status", "origin", "discount_amount", "created_at")),
            list(Promotion.objects.order_by("id").values_list("name", "starts_at", "ends_at", "discount_value", "is_active")),
            list(CashClosing.objects.order_by("id").values_list("closing_date", "cash_income", "cash_expenses", "counted_amount")),
        )
    with transaction.atomic():
        generate(identities)
        first = snapshot()
        transaction.set_rollback(True)
    with transaction.atomic():
        generate(identities)
        assert snapshot() == first


@pytest.mark.parametrize("target", ["inventory", "refund", "closing", "prescription"])
def test_validation_rejects_inconsistent_generated_data(identities, target):
    generate(identities)
    if target == "inventory":
        stock = Inventory.objects.first()
        Inventory.objects.filter(pk=stock.pk).update(available_quantity=9999)
    elif target == "refund":
        Payment.objects.filter(transaction_type="REFUND").update(amount=Decimal("99999"))
    elif target == "closing":
        closing = CashClosing.objects.first()
        CashClosing.objects.filter(pk=closing.pk).update(cash_income=Decimal("99999"))
    else:
        from core.models import Prescription
        prescription = Prescription.objects.first()
        Prescription.objects.filter(pk=prescription.pk).update(prescribed_at=date(2099, 1, 1))
    with pytest.raises(CommandError, match="Integridad"):
        generate(identities, validate_only=True)


def test_failure_rolls_back_the_whole_generation(identities):
    before = User.objects.count(), Branch.objects.count(), Customer.objects.count()
    with patch("core.services.seed_data._cash_data", side_effect=RuntimeError("fallo controlado")):
        with pytest.raises(RuntimeError, match="controlado"):
            generate(identities)
    assert before == (User.objects.count(), Branch.objects.count(), Customer.objects.count())
    assert not Order.objects.exists()


@pytest.mark.parametrize("options", [{"count": 0}, {"batch_size": 0}, {"branches": 0}, {"start_date": date(2026, 12, 1), "end_date": date(2026, 12, 1)}])
def test_invalid_parameters_do_not_write(identities, options):
    parameters = dict(count=32, seed=42, batch_size=7, branches=4, start_date=date(2023, 1, 1), end_date=date(2026, 12, 1), identities=str(identities))
    parameters.update(options)
    with pytest.raises(CommandError):
        call_command("seed_data", stdout=io.StringIO(), **parameters)
    assert not Customer.objects.exists() and not Order.objects.exists()


def test_new_seed_cannot_duplicate_an_existing_load(identities):
    generate(identities)
    with pytest.raises(CommandError, match="Integridad"):
        call_command("seed_data", count=32, seed=43, branches=4, identities=str(identities), stdout=io.StringIO())
    assert Order.objects.count() == 32


def test_generation_uses_current_policy_without_overwriting_it(identities):
    policy = CommercialPolicy.objects.get(pk=1)
    policy.default_markup_percentage = Decimal("45")
    policy.minimum_deposit_percentage = Decimal("70")
    policy.save()
    generate(identities)
    for product in Product.objects.all():
        assert product.sale_price == (product.cost * Decimal("1.45")).quantize(Decimal("0.01"))
    assert set(Order.objects.values_list("minimum_deposit_percentage", flat=True)) == {Decimal("70")}
    policy.refresh_from_db()
    assert policy.default_markup_percentage == Decimal("45") and policy.minimum_deposit_percentage == Decimal("70")


def test_recent_existing_customer_is_not_backdated_to_fit_the_period(identities):
    user = User.objects.create(auth0_sub="test-seed|customer-0", full_name="Cliente conservado")
    customer = Customer.objects.create(user=user, full_name="Registro reciente", phone="70000001", created_at="2026-12-10T12:00:00Z")
    before = User.objects.count(), Customer.objects.count(), Branch.objects.count()
    with pytest.raises(CommandError, match="después del período"):
        generate(identities)
    customer.refresh_from_db()
    assert customer.created_at.date() == date(2026, 12, 10) and customer.user_id == user.id
    assert before == (User.objects.count(), Customer.objects.count(), Branch.objects.count())
