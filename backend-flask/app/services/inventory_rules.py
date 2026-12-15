from .errors import BusinessRuleError, ConflictError

MAX_QUANTITY = 2147483647


def quantity(value, field, minimum=0):
    try:
        if isinstance(value, bool) or str(value).strip() != str(int(value)):
            raise ValueError()
        value = int(value)
        if value < minimum or value > MAX_QUANTITY:
            raise ValueError()
        return value
    except (ValueError, TypeError, OverflowError) as error:
        raise BusinessRuleError("Cantidad inválida.", {field: f"Introduce un entero entre {minimum} y {MAX_QUANTITY}."}) from error


def is_low_stock(inventory):
    return inventory.available_quantity <= inventory.minimum_stock


def available_for_product(product, inventory=None):
    if not product.tracks_stock:
        return None
    return inventory.available_quantity if inventory is not None else 0


def ensure_available(inventory, affected):
    if inventory is None or affected > inventory.available_quantity:
        raise ConflictError("La cantidad supera las existencias disponibles.")
