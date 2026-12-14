from datetime import datetime, timezone
from decimal import Decimal

from ..repositories import product_categories as category_repository
from ..repositories import products as product_repository
from .errors import NotFoundError, PermissionDeniedError, ValidationError
from .validation import MONEY_MAX, pagination, parse_decimal, parse_id, search_pattern, valid_image_url

PRODUCT_FIELDS = ("category_id", "name", "description", "brand", "material", "color", "size", "cost", "sale_price", "image_url", "tracks_stock", "requires_prescription", "requires_manufacturing", "is_active")


def list_products(search="", page="1", limit="20", sort_by="name", sort_order="asc", category_id=None, is_active=None, can_manage=False):
    page, limit = pagination(page, limit, sort_by, sort_order, ("name", "sale_price", "updated_at"))
    if category_id not in (None, ""):
        category_id = parse_id(category_id, "category_id")
    else:
        category_id = None
    if is_active not in (None, "", "true", "false"):
        raise ValidationError("Estado inválido.", {"is_active": "Usa true o false."})
    active = None if is_active in (None, "") else is_active == "true"
    if not can_manage:
        active = True
    products, total = product_repository.list_products(search_pattern(search), category_id, active, (page - 1) * limit, limit, sort_by, sort_order)
    return products, total, page, limit


def get_product(product_id, can_manage=False):
    if product_id < 1 or product_id > 2**63 - 1:
        raise NotFoundError("Producto no encontrado.")
    product = product_repository.get_product(product_id)
    if product is None or (not product.is_active and not can_manage):
        raise NotFoundError("Producto no encontrado.")
    return product


def create_product(data):
    values = _validate_product(data)
    return product_repository.create_product(values)


def update_product(product_id, data, can_update_prices=False):
    if isinstance(data, dict) and not can_update_prices and ("cost" in data or "sale_price" in data):
        raise PermissionDeniedError("Se requiere update:prices para establecer costos o precios.")
    product = get_product(product_id, can_manage=True)
    values = _validate_product(data, product)
    product.category_id = values["category_id"]
    product.name = values["name"]
    product.description = values["description"]
    product.brand = values["brand"]
    product.material = values["material"]
    product.color = values["color"]
    product.size = values["size"]
    product.image_url = values["image_url"]
    product.tracks_stock = values["tracks_stock"]
    product.requires_prescription = values["requires_prescription"]
    product.requires_manufacturing = values["requires_manufacturing"]
    product.is_active = values["is_active"]
    if can_update_prices:
        product.cost = values["cost"]
        product.sale_price = values["sale_price"]
    product.updated_at = datetime.now(timezone.utc)
    return product_repository.save_product(product)


def update_status(product_id, data):
    if not isinstance(data, dict) or set(data) != {"is_active"} or not isinstance(data["is_active"], bool):
        raise ValidationError("Envía únicamente el nuevo estado.", {"is_active": "Envía true o false como booleano."})
    product = get_product(product_id, can_manage=True)
    product.is_active = data["is_active"]
    product.updated_at = datetime.now(timezone.utc)
    return product_repository.save_product(product)


def _validate_product(data, product=None):
    if not isinstance(data, dict):
        raise ValidationError("Envía un objeto con los datos del producto.")
    unknown = set(data) - set(PRODUCT_FIELDS)
    if unknown:
        raise ValidationError("Campos no editables.", {field: "Este campo no se puede modificar." for field in unknown})
    values = {}
    for field in PRODUCT_FIELDS:
        values[field] = data.get(field, getattr(product, field) if product is not None else None)

    name = values["name"]
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 150:
        raise ValidationError("Nombre inválido.", {"name": "Introduce un nombre de hasta 150 caracteres."})
    values["name"] = name.strip()
    values["category_id"] = parse_id(values["category_id"], "category_id")
    if category_repository.get_category(values["category_id"]) is None:
        raise ValidationError("La categoría no existe.", {"category_id": "Selecciona una categoría existente."})
    for field, maximum in [("description", None), ("brand", 100), ("material", 100), ("color", 50), ("size", 50), ("image_url", 500)]:
        value = values[field]
        if value is not None:
            if not isinstance(value, str) or (maximum is not None and len(value.strip()) > maximum):
                raise ValidationError("Característica inválida.", {field: "Revisa el tipo y la longitud del campo."})
            value = value.strip() or None
        values[field] = value
    if values["image_url"] and not valid_image_url(values["image_url"]):
        raise ValidationError("URL de imagen inválida.", {"image_url": "Usa una URL http o https sin credenciales."})

    for field, default in [("tracks_stock", None), ("requires_prescription", False), ("requires_manufacturing", False), ("is_active", True)]:
        if product is None and field not in data:
            values[field] = default
        if not isinstance(values[field], bool):
            raise ValidationError("Indicador inválido.", {field: "Envía true o false como booleano."})
    values["cost"] = parse_decimal(values["cost"], "cost", minimum=Decimal("0"), maximum=MONEY_MAX)
    values["sale_price"] = parse_decimal(values["sale_price"], "sale_price", minimum=Decimal("0"), maximum=MONEY_MAX)
    return values
