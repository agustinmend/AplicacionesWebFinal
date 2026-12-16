from datetime import datetime, timezone
from decimal import Decimal

from ..extensions import db
from ..models.order import Order, OrderItem, ORDER_ORIGINS, ORDER_STATUSES, ORDER_TYPES
from ..repositories import branches as branch_repository
from ..repositories import orders as order_repository
from ..repositories import inventory_movements as movement_repository
from ..repositories import payments as payment_repository
from ..repositories import prescriptions as prescription_repository
from ..repositories import products as product_repository
from ..repositories import users as user_repository
from . import commercial_policies, customers, inventory, inventory_rules, order_discounts, prescriptions
from .order_rules import amounts, financial_amounts, transition, update_confirmation, validate_order_total
from .errors import BusinessRuleError, ConflictError, NotFoundError, ValidationError
from .validation import pagination, parse_id, search_pattern

EDITABLE_FIELDS = ("customer_id", "branch_id", "order_type", "promotion_id", "discount_amount", "discount_reason", "discount_applied_by_id", "estimated_delivery_date")


def list_orders(search="", customer_id=None, branch_id=None, status=None, order_type=None, origin=None, starts_at=None, ends_at=None, page="1", limit="20", sort_by="created_at", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("id", "created_at", "estimated_delivery_date"))
    customer_id = None if customer_id in (None, "") else parse_id(customer_id, "customer_id")
    branch_id = None if branch_id in (None, "") else parse_id(branch_id, "branch_id")
    for field, value, allowed in [("status", status, ORDER_STATUSES), ("order_type", order_type, ORDER_TYPES), ("origin", origin, ORDER_ORIGINS)]:
        if value not in (None, "") and value not in allowed:
            raise ValidationError("Filtro de pedido inválido.", {field: "Selecciona un valor permitido."})
    starts_at = inventory._optional_date(starts_at, "starts_at")
    ends_at = inventory._optional_date(ends_at, "ends_at")
    if starts_at is not None and ends_at is not None and ends_at <= starts_at:
        raise ValidationError("Período inválido.", {"ends_at": "El fin debe ser posterior al inicio."})
    items, total = order_repository.list_orders(search_pattern(search), customer_id, branch_id, status or None, order_type or None, origin or None, starts_at, ends_at, (page - 1) * limit, limit, sort_by, sort_order)
    totals = payment_repository.get_totals([order.id for order in items])
    for order in items:
        order.finances = financial_amounts(order, *totals.get(order.id, (Decimal("0.00"), Decimal("0.00"))))
    return items, total, page, limit


def get_order(order_id, lock=False):
    if order_id < 1 or order_id > 2**63 - 1:
        raise NotFoundError("Pedido no encontrado.")
    order = order_repository.get_order(order_id, lock=lock)
    if order is None:
        raise NotFoundError("Pedido no encontrado.")
    if not lock:
        load_order_stock_balances(order)
    return load_order_finances(order)


def ensure_editable(order):
    if order.status not in ("REGISTERED", "CONFIRMED"):
        raise ConflictError("El estado del pedido no permite modificaciones ordinarias.")


def load_order_finances(order):
    totals = payment_repository.get_totals([order.id]).get(order.id, (Decimal("0.00"), Decimal("0.00")))
    order.finances = financial_amounts(order, *totals)
    return order


def load_order_stock_balances(order):
    order.stock_balances = {item.id: {"reserved_quantity": 0, "consumed_quantity": 0} for item in order.items}
    for item_id, _, _, reserved, consumed in movement_repository.get_order_stock_balances(order.id):
        order.stock_balances[item_id]["reserved_quantity"] += reserved
        order.stock_balances[item_id]["consumed_quantity"] += consumed
    return order


def quote_order(data, user_id, authority, review=False):
    with db.session.begin():
        order_id = data.get("order_id") if isinstance(data, dict) else None
        existing = get_order(parse_id(order_id, "order_id")) if order_id is not None else None
        if review:
            ensure_pending_request(existing)
            if data.get("customer_id") != existing.customer_id:
                raise ValidationError("La revisión no puede cambiar el cliente de la solicitud.")
        draft, products = _prepare(data, user_id, authority, existing, quote=True, review=review)
        inventory.check_order_availability(draft, products)
    return draft


def create_order(data, user_id, authority):
    with db.session.begin():
        order, products = _prepare(data, user_id, authority)
        order_repository.add_order(order)
        db.session.flush()
        inventory.adjust_order_reservations(order, products, user_id)
        db.session.flush()
        load_order_stock_balances(order)
    return order


def update_order(order_id, data, user_id, authority):
    with db.session.begin():
        order = get_order(order_id, lock=True)
        draft, products = _prepare(data, user_id, authority, order)
        _apply_draft(order, draft)
        db.session.flush()
        inventory.adjust_order_reservations(order, products, user_id)
        db.session.flush()
        order.finances = draft.finances
        update_confirmation(order, order.finances)
        load_order_stock_balances(order)
    return order


def _apply_draft(order, draft):
    for field in EDITABLE_FIELDS:
        setattr(order, field, getattr(draft, field))
    existing = {item.id: item for item in order.items}
    for item in order.items:
        item.quantity = 0
    for item in draft.items:
        if item.id is None:
            order_repository.add_item(order, item)
        else:
            for field in ("quantity", "prescription_id", "unit_price", "unit_cost"):
                setattr(existing[item.id], field, getattr(item, field))


def ensure_pending_request(order):
    if order.origin != "ONLINE" or order.status != "PENDING_REVIEW":
        raise ConflictError("Solo se revisan solicitudes en línea pendientes.")


def accept_request(order_id, data, user_id, authority):
    with db.session.begin():
        order = get_order(order_id, lock=True)
        ensure_pending_request(order)
        if not isinstance(data, dict):
            raise ValidationError("Envía los datos de la revisión comercial.")
        if data.get("customer_id", order.customer_id) != order.customer_id:
            raise ValidationError("La revisión no puede cambiar el cliente de la solicitud.")
        values = {"customer_id": order.customer_id, "branch_id": order.branch_id,
                  "items": [{"id": item.id, "product_id": item.product_id, "quantity": item.quantity,
                             "prescription_id": item.prescription_id} for item in order.items if item.quantity > 0],
                  **data}
        draft, products = _prepare(values, user_id, authority, order, review=True)
        _apply_draft(order, draft)
        order.minimum_deposit_percentage = draft.minimum_deposit_percentage
        transition(order, "REGISTERED")
        db.session.flush()
        inventory.adjust_order_reservations(order, products, user_id)
        db.session.flush()
        load_order_stock_balances(order)
        load_order_finances(order)
    return order


def reject_request(order_id, data):
    if not isinstance(data, dict) or data:
        raise ValidationError("El rechazo no acepta campos adicionales.")
    with db.session.begin():
        order = get_order(order_id, lock=True)
        ensure_pending_request(order)
        transition(order, "REJECTED")
        load_order_finances(order)
    return order


def list_customer_prescriptions(customer_id, page="1", limit="20"):
    customer_id = parse_id(customer_id, "customer_id")
    customers.get_customer(customer_id)
    page, limit = pagination(page, limit, "prescribed_at", "desc", ("prescribed_at",))
    items, total = prescription_repository.list_customer_references(customer_id, (page - 1) * limit, limit)
    return items, total, page, limit


def _prepare(data, user_id, authority, existing=None, quote=False, review=False):
    allowed = {"customer_id", "branch_id", "estimated_delivery_date", "items", "discount"}
    if quote:
        allowed.add("order_id")
    if not isinstance(data, dict) or set(data) - allowed:
        raise ValidationError("Envía únicamente los campos comerciales editables.")
    if existing is not None and not review:
        ensure_editable(existing)
        if "discount" not in data:
            raise ValidationError("Indica explícitamente la modalidad de descuento al modificar.", {"discount": "Envía NONE, PROMOTION o NEGOTIATED."})
    customer = customers.get_customer(parse_id(data.get("customer_id"), "customer_id"))
    branch = branch_repository.get_branch(parse_id(data.get("branch_id"), "branch_id"))
    if branch is None:
        raise NotFoundError("Sucursal no encontrada.")
    user = user_repository.get_user(user_id) if user_id is not None else None
    if user is None:
        raise ValidationError("No existe la identidad responsable del pedido.")
    rows = data.get("items")
    if not isinstance(rows, list) or not rows:
        raise ValidationError("Selecciona al menos un detalle activo.", {"items": "El pedido debe tener productos."})
    old_items = {item.id: item for item in existing.items} if existing is not None else {}
    parsed = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"id", "product_id", "quantity", "prescription_id"}:
            raise ValidationError("Detalle inválido: no se aceptan precios ni costos del navegador.")
        item_id = parse_id(row["id"], "id") if row.get("id") is not None else None
        if item_id is not None and (item_id not in old_items or item_id in seen):
            raise ValidationError("El detalle no pertenece al pedido o está repetido.")
        if item_id is not None:
            seen.add(item_id)
        product_id = parse_id(row.get("product_id"), "product_id")
        if item_id is not None and old_items[item_id].product_id != product_id:
            raise ValidationError("Para cambiar de producto retira el detalle y agrega uno nuevo.")
        quantity = inventory_rules.quantity(row.get("quantity"), "quantity", minimum=0 if item_id is not None else 1)
        prescription_id = None if row.get("prescription_id") in (None, "") else parse_id(row["prescription_id"], "prescription_id")
        parsed.append((item_id, product_id, quantity, prescription_id))
    if not any(row[2] > 0 for row in parsed):
        raise BusinessRuleError("El pedido no puede quedar sin detalles activos.")
    products = {}
    for product_id in sorted({row[1] for row in parsed} | {item.product_id for item in old_items.values()}):
        product = product_repository.get_product_for_inventory(product_id)
        if product is None:
            raise NotFoundError("Producto no encontrado.")
        products[product_id] = product
    policy = commercial_policies.get_policy()
    draft = Order(id=existing.id if existing is not None else None, customer_id=customer.id, branch_id=branch.id,
                  created_by_id=existing.created_by_id if existing is not None else user.id, origin="IN_STORE" if existing is None else existing.origin,
                  status=existing.status if existing is not None else "REGISTERED", manufacturing_cost=existing.manufacturing_cost if existing is not None else Decimal("0"),
                  minimum_deposit_percentage=existing.minimum_deposit_percentage if existing is not None and not review else policy.minimum_deposit_percentage,
                  created_at=existing.created_at if existing is not None else datetime.now(timezone.utc), delivered_at=None)
    draft.customer = customer
    draft.branch = branch
    draft.created_by = existing.created_by if existing is not None else user
    delivery_date = data.get("estimated_delivery_date")
    draft.estimated_delivery_date = None if delivery_date in (None, "") else prescriptions._parse_date(delivery_date, "estimated_delivery_date")
    for item_id, product_id, quantity, prescription_id in parsed:
        product = products[product_id]
        if quantity > 0:
            if not product.is_active:
                raise BusinessRuleError("El producto seleccionado está inactivo.")
            if product.requires_prescription and prescription_id is None:
                raise BusinessRuleError("El producto requiere una prescripción del cliente.")
            if prescription_id is not None:
                prescriptions.get_prescription_for_customer(prescription_id, customer.id)
        old = old_items.get(item_id)
        item = OrderItem(id=item_id, product_id=product_id, quantity=quantity, prescription_id=prescription_id,
                         unit_price=old.unit_price if old is not None and not review else product.sale_price,
                         unit_cost=old.unit_cost if old is not None and not review else product.cost)
        item.product = product
        draft.items.append(item)
    draft.order_type = "CUSTOM" if any(item.quantity > 0 and products[item.product_id].requires_manufacturing for item in draft.items) else "DIRECT"
    subtotal = sum((item.quantity * item.unit_price for item in draft.items if item.quantity > 0), Decimal("0.00"))
    draft.promotion_id, draft.discount_amount, draft.discount_reason = order_discounts.calculate_discount(data.get("discount", {"mode": "NONE"}), subtotal, policy, authority)
    mode = data.get("discount", {}).get("mode", "NONE")
    draft.discount_applied_by_id = None if mode == "NONE" else user.id
    paid = existing.finances["paid_amount"] if existing is not None else Decimal("0.00")
    refunded = existing.finances["refunded_amount"] if existing is not None else Decimal("0.00")
    draft.finances = financial_amounts(draft, paid, refunded)
    validate_order_total(draft.finances)
    update_confirmation(draft, draft.finances)
    return draft, products
