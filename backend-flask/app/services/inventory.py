from datetime import datetime, timezone
from decimal import Decimal

from ..extensions import db
from ..models.inventory_movement import MOVEMENT_TYPES
from ..repositories import branches as branch_repository
from ..repositories import inventory as inventory_repository
from ..repositories import inventory_movements as movement_repository
from ..repositories import products as product_repository
from ..repositories import users as user_repository
from . import inventory_rules
from .errors import BusinessRuleError, ConflictError, NotFoundError, ValidationError
from .validation import MONEY_MAX, pagination, parse_decimal, parse_id, search_pattern


def list_branches():
    return branch_repository.list_branches()


def list_inventory(search="", page="1", limit="20", sort_by="product_name", sort_order="asc", branch_id=None, category_id=None, low_stock=None, only_active=True):
    fields = ("product_name", "branch_name", "available_quantity", "reserved_quantity", "defective_quantity", "minimum_stock")
    page, limit = pagination(page, limit, sort_by, sort_order, fields)
    branch_id = _optional_id(branch_id, "branch_id")
    category_id = _optional_id(category_id, "category_id")
    if low_stock not in (None, "", "true", "false"):
        raise ValidationError("Filtro de stock inválido.", {"low_stock": "Usa true o false."})
    low_stock = None if low_stock in (None, "") else low_stock == "true"
    items, total = inventory_repository.list_inventory(search_pattern(search), branch_id, category_id, low_stock, only_active, (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def get_inventory(inventory_id, only_active=True):
    if inventory_id < 1 or inventory_id > 2**63 - 1:
        raise NotFoundError("Inventario no encontrado.")
    inventory = inventory_repository.get_inventory(inventory_id)
    if inventory is None or (only_active and not inventory.product.is_active):
        raise NotFoundError("Inventario no encontrado.")
    return inventory


def list_movements(product_id=None, branch_id=None, movement_type=None, starts_at=None, ends_at=None, page="1", limit="20", sort_by="created_at", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("created_at", "quantity", "movement_type"))
    product_id = _optional_id(product_id, "product_id")
    branch_id = _optional_id(branch_id, "branch_id")
    if movement_type not in (None, "") and movement_type not in MOVEMENT_TYPES:
        raise ValidationError("Tipo de movimiento inválido.", {"movement_type": "Selecciona un tipo válido."})
    starts_at = _optional_date(starts_at, "starts_at")
    ends_at = _optional_date(ends_at, "ends_at")
    if starts_at is not None and ends_at is not None and ends_at <= starts_at:
        raise ValidationError("Período inválido.", {"ends_at": "El fin debe ser posterior al inicio."})
    items, total = movement_repository.list_movements(product_id, branch_id, movement_type, starts_at, ends_at, (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def register_entry(data, user_id):
    if user_id is None:
        raise ValidationError("No existe la identidad responsable del movimiento.")
    _editable_fields(data, {"product_id", "branch_id", "quantity", "defective_quantity", "unit_cost"})
    product_id, branch_id = _ids(data)
    received = inventory_rules.quantity(data.get("quantity"), "quantity", minimum=1)
    defective = inventory_rules.quantity(data.get("defective_quantity", 0), "defective_quantity")
    if defective > received:
        raise BusinessRuleError("La cantidad defectuosa no puede superar la recibida.", {"defective_quantity": "Debe ser menor o igual a quantity."})
    cost = parse_decimal(data.get("unit_cost"), "unit_cost", minimum=Decimal("0"), maximum=MONEY_MAX)
    with db.session.begin():
        _validate_references(product_id, branch_id, user_id)
        inventory = inventory_repository.lock_inventory(product_id, branch_id, create=True)
        inventory_rules.quantity(inventory.available_quantity + received - defective, "quantity")
        inventory_rules.quantity(inventory.defective_quantity + defective, "defective_quantity")
        inventory.available_quantity += received - defective
        inventory.defective_quantity += defective
        created_at = datetime.now(timezone.utc)
        movements = [movement_repository.add_movement(inventory, "ENTRY", received, cost, None, user_id, created_at)]
        if defective:
            movements.append(movement_repository.add_movement(inventory, "DEFECT", defective, cost, "Unidades defectuosas recibidas", user_id, created_at))
        db.session.flush()
    return inventory, movements


def register_adjustment(data, user_id):
    if user_id is None:
        raise ValidationError("No existe la identidad responsable del movimiento.")
    _editable_fields(data, {"product_id", "branch_id", "movement_type", "quantity", "reason"})
    product_id, branch_id = _ids(data)
    kind = data.get("movement_type")
    if kind not in ("DEFECT", "LOSS"):
        raise ValidationError("Solo se admiten DEFECT y LOSS.", {"movement_type": "Selecciona DEFECT o LOSS."})
    affected = inventory_rules.quantity(data.get("quantity"), "quantity", minimum=1)
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError("El motivo es obligatorio.", {"reason": "Describe el motivo del defecto o pérdida."})
    with db.session.begin():
        product = _validate_references(product_id, branch_id, user_id)
        inventory = inventory_repository.lock_inventory(product_id, branch_id)
        inventory_rules.ensure_available(inventory, affected)
        inventory.available_quantity -= affected
        if kind == "DEFECT":
            inventory.defective_quantity = inventory_rules.quantity(inventory.defective_quantity + affected, "quantity")
        movement = movement_repository.add_movement(inventory, kind, affected, product.cost, reason.strip(), user_id, datetime.now(timezone.utc))
        db.session.flush()
    return inventory, [movement]


def configure_minimum_stock(data):
    _editable_fields(data, {"product_id", "branch_id", "minimum_stock"})
    product_id, branch_id = _ids(data)
    minimum = inventory_rules.quantity(data.get("minimum_stock"), "minimum_stock")
    with db.session.begin():
        _validate_references(product_id, branch_id)
        inventory = inventory_repository.lock_inventory(product_id, branch_id, create=True)
        inventory.minimum_stock = minimum
        db.session.flush()
    return inventory


def get_product_availability(products, branch_id):
    branch_id = parse_id(branch_id, "branch_id")
    if branch_repository.get_branch(branch_id) is None:
        raise NotFoundError("Sucursal no encontrada.")
    inventories = inventory_repository.get_product_inventories([product.id for product in products], branch_id) if products else []
    by_product = {inventory.product_id: inventory for inventory in inventories}
    return {product.id: {"branch_id": branch_id, "available_quantity": inventory_rules.available_for_product(product, by_product.get(product.id))} for product in products}


def adjust_order_reservations(order, products, user_id):
    previous = {(item_id, product_id, branch_id): amount for item_id, product_id, branch_id, amount in movement_repository.get_order_reservations(order.id)}
    desired = {(item.id, item.product_id, order.branch_id): item.quantity for item in order.items if item.quantity > 0 and products[item.product_id].tracks_stock}
    keys = set(previous) | set(desired)
    stocks = {(product_id, branch_id): inventory_repository.lock_inventory(product_id, branch_id) for product_id, branch_id in sorted({(key[1], key[2]) for key in keys})}
    items = {item.id: item for item in order.items}
    deltas = [(key, desired.get(key, 0) - previous.get(key, 0)) for key in sorted(keys)]
    for key, delta in sorted(deltas, key=lambda entry: entry[1] > 0):
        item_id, product_id, branch_id = key
        if previous.get(key, 0) < 0:
            raise ConflictError("El historial de reservas es inconsistente.")
        if not delta:
            continue
        stock = stocks[(product_id, branch_id)]
        item = items[item_id]
        if item.product_id != product_id:
            raise ConflictError("La reserva no corresponde al producto del detalle.")
        if delta > 0:
            inventory_rules.ensure_available(stock, delta)
            stock.available_quantity -= delta
            stock.reserved_quantity = inventory_rules.quantity(stock.reserved_quantity + delta, "reserved_quantity")
        else:
            if stock is None or stock.reserved_quantity < -delta:
                raise ConflictError("No existen suficientes unidades reservadas para liberar.")
            stock.reserved_quantity += delta
            stock.available_quantity = inventory_rules.quantity(stock.available_quantity - delta, "available_quantity")
        movement_repository.add_movement(stock, "RESERVE" if delta > 0 else "RELEASE", abs(delta), item.unit_cost, None, user_id, datetime.now(timezone.utc), order_item_id=item_id, from_reserved=delta < 0)


def check_order_availability(order, products):
    required = {}
    for item in order.items:
        if item.quantity > 0 and products[item.product_id].tracks_stock:
            required[item.product_id] = inventory_rules.quantity(required.get(item.product_id, 0) + item.quantity, "quantity")
    previous = movement_repository.get_order_reservations(order.id) if order.id is not None else []
    own = {}
    for _, product_id, branch_id, amount in previous:
        if branch_id == order.branch_id:
            own[product_id] = own.get(product_id, 0) + amount
    stocks = {stock.product_id: stock for stock in inventory_repository.get_product_inventories(list(required), order.branch_id)}
    for product_id, amount in required.items():
        available = inventory_rules.available_for_product(products[product_id], stocks.get(product_id))
        if amount > available + own.get(product_id, 0):
            raise ConflictError(
                f"{products[product_id].name}: se solicitan {amount} unidades y hay "
                f"{available + own.get(product_id, 0)} disponibles en esta sucursal. "
                "Se suman todas las líneas del mismo producto."
            )


def lock_order_stock(order):
    states = lock_order_stock_balances(order)
    if any(state["unusable"] for state in states.values()):
        raise ConflictError("El pedido conserva pérdidas o defectos reservados que impiden continuar su cumplimiento.")
    return states


def lock_order_stock_balances(order):
    products = {product_id: product_repository.get_product_for_inventory(product_id) for product_id in sorted({item.product_id for item in order.items})}
    balances = movement_repository.get_order_stock_balances(order.id)
    unusable = movement_repository.get_order_unusable_reservations(order.id)
    active = {item.id: item for item in order.items if item.quantity > 0}
    keys = {(item.product_id, order.branch_id) for item in active.values() if products[item.product_id].tracks_stock}
    keys.update((product_id, branch_id) for _, product_id, branch_id, reserved, consumed in balances if reserved or consumed)
    keys.update((product_id, branch_id) for _, product_id, branch_id, quantity in unusable if quantity)
    stocks = {key: inventory_repository.lock_inventory(*key) for key in sorted(keys)}
    result = {item.id: {"item": item, "stock": stocks.get((item.product_id, order.branch_id)), "reserved": 0, "consumed": 0, "unusable": 0} for item in active.values()}
    for item_id, product_id, branch_id, reserved, consumed in balances:
        if not reserved and not consumed:
            continue
        if item_id not in active or active[item_id].product_id != product_id or branch_id != order.branch_id or reserved < 0 or consumed < 0:
            raise ConflictError("Los movimientos no corresponden a las reservas del pedido.")
        result[item_id]["reserved"] += reserved
        result[item_id]["consumed"] += consumed
    for item_id, product_id, branch_id, quantity in unusable:
        if item_id not in active or active[item_id].product_id != product_id or branch_id != order.branch_id:
            raise ConflictError("Los ajustes de reservas no corresponden al detalle del pedido.")
        result[item_id]["unusable"] += quantity
    required = {}
    for item_id, state in result.items():
        item = state["item"]
        if products[item.product_id].tracks_stock:
            if state["reserved"] + state["consumed"] + state["unusable"] != item.quantity or state["stock"] is None:
                raise ConflictError("Las reservas propias del detalle no coinciden con su cantidad.")
            key = (item.product_id, order.branch_id)
            required[key] = required.get(key, 0) + state["reserved"]
        elif state["reserved"] or state["consumed"] or state["unusable"]:
            raise ConflictError("El control de stock cambió y no coincide con los movimientos históricos.")
    for key, reserved in required.items():
        if stocks[key].reserved_quantity < reserved:
            raise ConflictError("El inventario no conserva todas las reservas del pedido.")
    return result


def consume_order_stock(consumptions, states, user_id):
    if not isinstance(consumptions, list):
        raise ValidationError("Indica explícitamente los materiales consumidos.", {"consumptions": "Envía una lista de detalles y cantidades; puede estar vacía."})
    selected = {}
    for row in consumptions:
        if not isinstance(row, dict) or set(row) != {"order_item_id", "quantity"}:
            raise ValidationError("Cada consumo requiere únicamente order_item_id y quantity.")
        item_id = parse_id(row["order_item_id"], "order_item_id")
        if item_id in selected or item_id not in states:
            raise BusinessRuleError("El detalle está repetido o no pertenece al pedido activo.")
        quantity = inventory_rules.quantity(row["quantity"], "quantity", minimum=1)
        if states[item_id]["stock"] is None or quantity > states[item_id]["reserved"]:
            raise ConflictError("El consumo supera las unidades reservadas para ese detalle.")
        selected[item_id] = quantity
    for item_id, quantity in selected.items():
        state = states[item_id]
        state["stock"].reserved_quantity -= quantity
        state["reserved"] -= quantity
        state["consumed"] += quantity
        movement_repository.add_movement(state["stock"], "EXIT", quantity, state["item"].unit_cost, None, user_id, datetime.now(timezone.utc), order_item_id=item_id, from_reserved=True)


def release_order_stock(states, user_id):
    for item_id, state in states.items():
        quantity = state["reserved"]
        if not quantity:
            continue
        stock = state["stock"]
        inventory_rules.quantity(stock.available_quantity + quantity, "available_quantity")
        stock.available_quantity += quantity
        stock.reserved_quantity -= quantity
        state["reserved"] = 0
        movement_repository.add_movement(stock, "RELEASE", quantity, state["item"].unit_cost, None, user_id,
                                         datetime.now(timezone.utc), order_item_id=item_id, from_reserved=True)


def _validate_references(product_id, branch_id, user_id=None):
    product = product_repository.get_product_for_inventory(product_id)
    if product is None:
        raise NotFoundError("Producto no encontrado.")
    if not product.tracks_stock:
        raise BusinessRuleError("El producto no requiere control de stock.", {"product_id": "Selecciona un producto que controle stock."})
    if branch_repository.get_branch(branch_id) is None:
        raise NotFoundError("Sucursal no encontrada.")
    if user_id is not None and user_repository.get_user(user_id) is None:
        raise ValidationError("No existe la identidad responsable del movimiento.")
    return product


def _editable_fields(data, allowed):
    if not isinstance(data, dict):
        raise ValidationError("Envía un objeto con los datos de la operación.")
    unknown = set(data) - allowed
    if unknown:
        raise ValidationError("Campos no editables.", {field: "Este campo no se puede modificar." for field in unknown})


def _ids(data):
    return parse_id(data.get("product_id"), "product_id"), parse_id(data.get("branch_id"), "branch_id")


def _optional_id(value, field):
    return None if value in (None, "") else parse_id(value, field)


def _optional_date(value, field):
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError) as error:
        raise ValidationError("Fecha inválida.", {field: "Usa ISO 8601 con zona horaria."}) from error
