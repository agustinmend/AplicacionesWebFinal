from django.db import transaction

from core.repositories import customer_associations as repository
from .errors import ConflictError, NotFoundError, ValidationError
from .validation import parse_id


def associate_demo_customer(customer_id, auth0_sub):
    customer_id = parse_id(customer_id, "customer_id")
    if not isinstance(auth0_sub, str) or not auth0_sub.strip() or len(auth0_sub) > 255:
        raise ValidationError("Indica el sub exacto y confirmado de Auth0.")
    with transaction.atomic():
        user = repository.lock_user(auth0_sub)
        if user is None:
            raise NotFoundError("La identidad no existe localmente. Inicia sesión primero con la cuenta confirmada.")
        customer = repository.lock_customer(customer_id)
        if customer is None:
            raise NotFoundError("Cliente comercial no encontrado.")
        existing = repository.customer_for_user(user.id)
        if customer.user_id not in (None, user.id) or (existing is not None and existing.id != customer.id):
            raise ConflictError("Una de las cuentas ya tiene otra asociación. No se reemplazará.")
        customer.user_id = user.id
        return repository.save_customer(customer)
