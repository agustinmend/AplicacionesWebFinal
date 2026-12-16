from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from core.models import Customer, Promotion, User

pytestmark = pytest.mark.django_db


def test_explicit_association_is_idempotent_and_does_not_match_email():
    first = User.objects.create(auth0_sub="auth0|association-first", full_name="Cuenta A", email="same@example.test")
    second = User.objects.create(auth0_sub="google-oauth2|association-second", full_name="Cuenta B", email="same@example.test")
    customers = [Customer.objects.create(full_name=name, phone="70000000", email="same@example.test") for name in ("Demo A", "Demo B")]
    for user, customer in zip((first, second), customers):
        for _ in range(2):
            call_command("associate_demo_customer", customer_id=str(customer.pk), auth0_sub=user.auth0_sub, stdout=StringIO())
        customer.refresh_from_db()
        assert customer.user_id == user.pk
    assert User.objects.filter(email="same@example.test").count() == 2


def test_association_rejects_replacement_missing_customer_and_unsynchronized_subject():
    first = User.objects.create(auth0_sub="auth0|associated", full_name="Cuenta A")
    second = User.objects.create(auth0_sub="auth0|different", full_name="Cuenta B")
    customer = Customer.objects.create(user=first, full_name="Demo A", phone="70000000")
    other = Customer.objects.create(full_name="Demo B", phone="70000001")
    for customer_id, subject in ((customer.pk, second.auth0_sub), (other.pk, first.auth0_sub),
                                 (customer.pk, "auth0|not-synchronized"), (9223372036854775807, first.auth0_sub)):
        with pytest.raises(CommandError):
            call_command("associate_demo_customer", customer_id=str(customer_id), auth0_sub=subject, stdout=StringIO())
    customer.refresh_from_db()
    other.refresh_from_db()
    assert customer.user_id == first.pk and other.user_id is None


def test_promotion_description_is_nullable_text():
    field = Promotion._meta.get_field("description")
    assert field.null and field.get_internal_type() == "TextField"
