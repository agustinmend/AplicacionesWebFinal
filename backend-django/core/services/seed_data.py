import json
import random
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from core.models import Branch, CashClosing, CashExpense, Customer, Inventory, InventoryMovement, Order, OrderItem, Payment, Prescription, Product, Promotion
from core.repositories import seed_data as repository
from .cash import BUSINESS_ZONE, calculate_balance, day_bounds, day_start
from .errors import ValidationError
from .seed_validation import money, validate_data

STATES = ("PENDING_REVIEW", "REGISTERED", "CONFIRMED", "DELIVERED", "REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY", "DELIVERED", "CANCELLED", "CANCELLED", "REJECTED", "PENDING_REVIEW", "CANCELLED", "CANCELLED", "CONFIRMED")


def read_identities(path):
    try:
        with open(path, encoding="utf-8-sig") as file:
            values = json.load(file)
    except (OSError, ValueError) as error:
        raise ValidationError("No se pudo leer el archivo local de identidades confirmadas.") from error
    if not isinstance(values, dict) or set(values) != {"admin", "receptionist", "optometrist", "customers"}:
        raise ValidationError("Indica admin, receptionist, optometrist y customers; no roles ni permisos.")
    if not isinstance(values["customers"], list) or len(values["customers"]) != 3:
        raise ValidationError("Se requieren las tres identidades de clientes confirmadas.")
    identities = [values[key] for key in ("admin", "receptionist", "optometrist")] + values["customers"]
    for identity in identities:
        if not isinstance(identity, dict) or set(identity) - {"auth0_sub", "full_name", "email"}:
            raise ValidationError("Cada identidad admite únicamente auth0_sub, full_name y email.")
        for key, maximum in (("auth0_sub", 255), ("full_name", 150)):
            value = identity.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > maximum or value.startswith("REEMPLAZAR"):
                raise ValidationError(f"Completa {key} con una identidad confirmada.")
        email = identity.get("email")
        if email is not None and (not isinstance(email, str) or len(email) > 255):
            raise ValidationError("Email de identidad inválido; usa null si se desconoce.")
    if len({row["auth0_sub"] for row in identities}) != len(identities):
        raise ValidationError("Las seis identidades deben ser diferentes.")
    return identities


def seed_data(count, seed, batch_size, starts_on, ends_on, branch_count, identities, progress, validate_only=False):
    if count < 1 or not 1 <= batch_size <= 5000 or not 1 <= branch_count <= 1000:
        raise ValidationError("Cantidad positiva, lote entre 1 y 5000 y sucursales entre 1 y 1000.")
    today = timezone.localdate(timezone=BUSINESS_ZONE)
    if starts_on > ends_on or ends_on > today:
        raise ValidationError("Período inválido o con fechas futuras.")
    count = ((count + 15) // 16) * 16
    closing_days = (count + branch_count - 1) // branch_count
    if closing_days > (ends_on - starts_on).days + 1:
        raise ValidationError("El período no permite los cierres únicos solicitados; amplía las fechas o las sucursales.")
    prefix = f"[DEMO-013 {seed}]"
    end_at = min(timezone.now(), day_start(ends_on + timedelta(days=1)) - timedelta(microseconds=1))
    with transaction.atomic():
        if not repository.lock_generation():
            raise ValidationError("Ya hay otra generación en ejecución.")
        existing = repository.has_generated_data()
        if validate_only and not existing:
            raise ValidationError("No se encontraron datos generados para verificar.")
        policy, categories = repository.policy_and_categories()
        category_map = {category.name: category for category in categories}
        if policy is None or not {"Monturas", "Lentes", "Servicios"} <= set(category_map):
            raise ValidationError("Aplica primero las migraciones: faltan categorías o políticas iniciales.")
        users = [repository.user_for_identity(identity, not existing) for identity in identities]
        if any(user is None for user in users):
            raise ValidationError("La carga existente no coincide con las identidades indicadas.")
        if existing:
            progress("Carga previa detectada: solo se verifica, sin insertar ni sobrescribir.")
        else:
            context = {"prefix": prefix, "count": count, "batch": batch_size, "rng": random.Random(seed),
                       "start": day_start(starts_on), "end": end_at, "end_date": ends_on, "reference": day_start(today),
                       "policy": policy, "categories": category_map, "users": users, "progress": progress}
            _base_data(context, branch_count)
            _commercial_data(context)
            _inventory_balances(context)
            _cash_data(context, closing_days)
        result = validate_data(prefix, count, branch_count, end_at, progress)
    return result


def _save(context, model, rows):
    return repository.insert(model, rows, context["batch"])


def _batches(context):
    for offset in range(0, context["count"], context["batch"]):
        yield offset, min(offset + context["batch"], context["count"])


def _day(context, index):
    return context["end_date"] - timedelta(days=index // len(context["branches"]))


def _custom(index):
    return (index // 2) % 8 in (2, 3, 4, 5, 6)


def _base_data(context, branch_count):
    prefix, users = context["prefix"], context["users"]
    context["branches"] = _save(context, Branch, [Branch(name=f"{prefix} Sucursal sintética {i + 1:03d}",
        address=f"Dirección de demostración {i + 1}, sin local real", phone=f"700{i:05d}") for i in range(branch_count)])
    previous = [repository.customer_for_user(user.id) for user in users[3:]]
    for customer in previous:
        if customer is not None and customer.created_at > context["end"]:
            raise ValidationError("Un cliente asociado se creó después del período; amplía --end-date sin alterar su asociación.")
    names = ("Lucía", "Mateo", "Valeria", "Camila", "Diego", "Sofía", "Andrés", "Elena")
    surnames = ("Demo Rojas", "Demo Flores", "Demo Vargas", "Demo Molina")
    for offset, stop in _batches(context):
        rows = []
        for i in range(offset, stop):
            user_id = users[i + 3].id if i < 3 and previous[i] is None else None
            rows.append(Customer(full_name=f"{prefix} Cliente {i + 1:06d} {context['rng'].choice(names)} {context['rng'].choice(surnames)}",
                phone=f"7{i % 10000000:07d}", email=f"demo-{i + 1}@example.invalid", user_id=user_id,
                created_at=context["start"] - timedelta(days=2)))
        _save(context, Customer, rows)
        context["progress"](f"Clientes {stop}/{context['count']}")
    context["demo_customers"] = [repository.customer_for_user(user.id) for user in users[3:]]
    for offset, stop in _batches(context):
        products, promotions = [], []
        for i in range(offset, stop):
            lens = _custom(i) and i % 2 == 0
            cost = Decimal(context["rng"].randint(40, 250))
            price = money(cost * (1 + context["policy"].default_markup_percentage / 100))
            products.append(Product(name=f"{prefix} Producto {i + 1:06d} - {'Lente monofocal' if lens else 'Montura óptica'}",
                category=context["categories"]["Lentes" if lens else "Monturas"], description="Producto sintético para demostración académica.",
                brand=context["rng"].choice(("Río Demo", "Visión Demo", "Óptica Demo")), material="Orgánico" if lens else "Acetato",
                color="Transparente" if lens else context["rng"].choice(("Negro", "Azul", "Marrón")), size=f"{50 + i % 6} mm",
                cost=cost, sale_price=price, tracks_stock=True, requires_prescription=lens, requires_manufacturing=lens,
                is_active=i % 19 != 0, updated_at=context["end"] if i % 19 == 0 else context["start"]))
            start = datetime.combine(_day(context, i), time.min, BUSINESS_ZONE)
            finish = start + timedelta(hours=1)
            if i < 3:
                start, finish = context["reference"] - timedelta(days=7), context["reference"] + timedelta(days=30)
            elif i < 6:
                start, finish = context["reference"] + timedelta(days=31), context["reference"] + timedelta(days=38)
            promotions.append(Promotion(name=f"{prefix} Promoción {i + 1:06d}", description="Beneficio informativo de demostración.",
                discount_type="PERCENTAGE" if i % 2 == 0 else "FIXED", discount_value=Decimal("10") if i % 2 == 0 else Decimal("5"),
                starts_at=start, ends_at=finish, is_active=i % 7 != 0, created_by=users[0]))
        _save(context, Product, products)
        _save(context, Promotion, promotions)
        rows, movements = [], []
        for i, product in enumerate(products, offset):
            rows.append(Inventory(product=product, branch=context["branches"][(i // 2) % len(context["branches"])], minimum_stock=5))
        _save(context, Inventory, rows)
        for i, stock in enumerate(rows, offset):
            movements.append(_movement(stock.id, "ENTRY", 100, products[i - offset].cost, users[1].id, context["start"]))
            for kind, divisor in (("DEFECT", 17), ("LOSS", 19)):
                if i % divisor == 0:
                    movements.append(_movement(stock.id, kind, 1, products[i - offset].cost, users[1].id, context["start"] + timedelta(seconds=1)))
        _save(context, InventoryMovement, movements)
        context["progress"](f"Productos, promociones e inventario {stop}/{context['count']}")
    services = max(1, context["count"] // 10)
    for offset in range(0, services, context["batch"]):
        _save(context, Product, [Product(name=f"{prefix} Servicio {i + 1:06d} - Ajuste de montura", category=context["categories"]["Servicios"],
            description="Servicio sintético sin unidades físicas.", cost=Decimal("5"), sale_price=money(Decimal("5") * (1 + context["policy"].default_markup_percentage / 100)),
            tracks_stock=False, requires_prescription=False, requires_manufacturing=False, is_active=True, updated_at=context["start"])
            for i in range(offset, min(offset + context["batch"], services))])


def _movement(stock_id, kind, quantity, cost, user_id, at, item_id=None):
    return InventoryMovement(inventory_id=stock_id, movement_type=kind, quantity=quantity, unit_cost=cost,
        performed_by_id=user_id, created_at=at, order_item_id=item_id, from_reserved=kind in ("RELEASE", "EXIT"),
        reason="Datos sintéticos SPEC-013")


def _commercial_data(context):
    for offset, stop in _batches(context):
        first, last = max(0, offset - 1), min(context["count"], stop + 1)
        products = dict(enumerate(repository.products(context["prefix"], first, last - first), first))
        customers = dict(enumerate(repository.customers(context["prefix"], first, last - first), first))
        stocks = repository.inventories([product.id for product in products.values()])
        promotions = repository.promotions(context["prefix"], offset, stop - offset)
        prescriptions, orders, plans = [], [], []
        for i in range(offset, stop):
            scenario = i % 16
            state = STATES[scenario]
            online = state in ("PENDING_REVIEW", "REJECTED") or i % 3 == 0
            customer = context["demo_customers"][i % 3] if online else customers[i - i % 2]
            at = min(datetime.combine(_day(context, i), time(0, 10), BUSINESS_ZONE), context["end"])
            at = max(at, customer.created_at)
            branch = context["branches"][(i // 2) % len(context["branches"])]
            quantities = (1 + i % 3, 1 + (i + 1) % 2)
            pair = (products[i], products[i + 1 if i % 2 == 0 else i - 1])
            subtotal = sum((product.sale_price * quantity for product, quantity in zip(pair, quantities)), Decimal("0"))
            discount, promotion = Decimal("0.00"), None
            if state not in ("PENDING_REVIEW", "REJECTED"):
                candidate = promotions[i - offset]
                if not online and i >= 6 and candidate.is_active and candidate.starts_at <= at < candidate.ends_at:
                    promotion = candidate
                    discount = money(subtotal * candidate.discount_value / 100) if candidate.discount_type == "PERCENTAGE" else min(subtotal, candidate.discount_value)
                elif i % 4 == 1:
                    discount = min(Decimal("5"), context["policy"].receptionist_max_discount, subtotal)
            prescriptions.append(Prescription(customer=customer, branch=branch, registered_by=context["users"][2],
                origin="INTERNAL" if i % 2 == 0 else "EXTERNAL", external_professional=None if i % 2 == 0 else "Profesional sintético externo",
                prescribed_at=max(customer.created_at.astimezone(BUSINESS_ZONE).date(), at.astimezone(BUSINESS_ZONE).date() - timedelta(days=1)),
                right_sphere=Decimal(context["rng"].randint(-24, 12)) / 4, left_sphere=Decimal(context["rng"].randint(-24, 12)) / 4,
                right_cylinder=Decimal("-0.50"), left_cylinder=Decimal("-0.25"), right_axis=i % 181, left_axis=(i + 45) % 181,
                right_pupillary_distance=Decimal("31.00"), left_pupillary_distance=Decimal("32.00")))
            paid = Decimal("0.00")
            total = subtotal - discount
            deposit = money(total * context["policy"].minimum_deposit_percentage / 100)
            if state in ("CONFIRMED", "IN_MANUFACTURING", "READY") or scenario in (9, 13, 14):
                paid = deposit
            elif state == "DELIVERED" or scenario == 10:
                paid = total
            elif state == "REGISTERED":
                paid = money(deposit / 3)
                if paid >= deposit:
                    paid = Decimal("0.00")
            consumed = state in ("IN_MANUFACTURING", "READY", "DELIVERED") and _custom(i) or scenario == 10
            order = Order(customer=customer, branch=branch, created_by_id=customer.user_id if online else context["users"][1].id,
                promotion=promotion, order_type="CUSTOM" if _custom(i) else "DIRECT", origin="ONLINE" if online else "IN_STORE", status=state,
                discount_amount=discount, discount_reason="Descuento de demostración" if discount and promotion is None else None,
                discount_applied_by=context["users"][0] if discount else None, minimum_deposit_percentage=context["policy"].minimum_deposit_percentage,
                manufacturing_cost=Decimal("15.00") if consumed else Decimal("0.00"),
                estimated_delivery_date=at.astimezone(BUSINESS_ZONE).date() + timedelta(days=7) if _custom(i) else None,
                delivered_at=min(at + timedelta(minutes=30), context["end"]) if state == "DELIVERED" else None, created_at=at)
            orders.append(order)
            plans.append((i, pair, quantities, paid, consumed))
        _save(context, Prescription, prescriptions)
        _save(context, Order, orders)
        items = []
        for order, prescription, (_, pair, quantities, _, _) in zip(orders, prescriptions, plans):
            items.extend(OrderItem(order=order, product=product, quantity=quantity, unit_price=product.sale_price, unit_cost=product.cost,
                prescription=prescription if product.requires_prescription else None) for product, quantity in zip(pair, quantities))
        _save(context, OrderItem, items)
        movements, payments = [], []
        for index, (order, plan) in enumerate(zip(orders, plans)):
            i, pair, quantities, paid, consumed = plan
            consumed_cost = Decimal("0.00")
            if order.status not in ("PENDING_REVIEW", "REJECTED"):
                for item in items[index * 2:index * 2 + 2]:
                    stock = stocks[item.product_id]
                    movements.append(_movement(stock.id, "RESERVE", item.quantity, item.unit_cost, context["users"][1].id, order.created_at, item.id))
                    if (consumed and item.product.requires_manufacturing) or order.status == "DELIVERED":
                        consumed_cost += item.quantity * item.unit_cost
                        movements.append(_movement(stock.id, "EXIT", item.quantity, item.unit_cost, context["users"][1].id,
                            min(order.created_at + timedelta(minutes=20), context["end"]), item.id))
                    elif order.status == "CANCELLED":
                        movements.append(_movement(stock.id, "RELEASE", item.quantity, item.unit_cost, context["users"][1].id,
                            min(order.created_at + timedelta(minutes=20), context["end"]), item.id))
            for method, amount in (("CASH", money(paid / 2)), ("QR", paid - money(paid / 2))):
                if amount > 0:
                    payments.append(Payment(order=order, transaction_type="PAYMENT", payment_method=method, amount=amount,
                        created_at=min(order.created_at + timedelta(minutes=5), context["end"])))
            if order.status == "CANCELLED":
                refundable = max(Decimal("0.00"), paid - consumed_cost)
                if refundable:
                    payments.append(Payment(order=order, transaction_type="REFUND", payment_method="CASH", amount=refundable,
                        created_at=min(order.created_at + timedelta(minutes=25), context["end"])))
        _save(context, InventoryMovement, movements)
        _save(context, Payment, payments)
        context["progress"](f"Prescripciones, pedidos, movimientos y pagos {stop}/{context['count']}")


def _inventory_balances(context):
    stocks, movements = [], []
    for index, (pk, cost, available, reserved, defective) in enumerate(repository.inventory_totals(context["prefix"])):
        loss = available if index % 15 == 0 else max(0, available - 2) if index % 15 == 1 else 0
        if loss:
            movements.append(_movement(pk, "LOSS", loss, cost, context["users"][1].id, context["end"]))
            available -= loss
        stocks.append(Inventory(id=pk, available_quantity=available, reserved_quantity=reserved, defective_quantity=defective))
        if len(stocks) >= context["batch"]:
            repository.update_inventories(stocks, context["batch"])
            _save(context, InventoryMovement, movements)
            stocks, movements = [], []
    if stocks:
        repository.update_inventories(stocks, context["batch"])
        _save(context, InventoryMovement, movements)
    context["progress"]("Existencias reconciliadas con su historial; incluye stock cero y bajo.")


def _cash_data(context, closing_days):
    for offset, stop in _batches(context):
        _save(context, CashExpense, [CashExpense(branch=context["branches"][i % len(context["branches"])] , amount=Decimal(5 + i % 20),
            description=f"{context['prefix']} Egreso sintético {i + 1:06d}", created_by=context["users"][1],
            created_at=min(datetime.combine(_day(context, i), time(0, 40), BUSINESS_ZONE), context["end"])) for i in range(offset, stop)])
    fields = ("cash_income", "cash_expenses", "cash_refunds", "qr_income", "qr_refunds")
    branch_ids = [branch.id for branch in context["branches"]]
    closings = []
    for index in range(closing_days):
        day = context["end_date"] - timedelta(days=index)
        totals = {pk: dict.fromkeys(fields, Decimal("0.00")) for pk in branch_ids}
        payments, expenses = repository.financial_day_rows(branch_ids, *day_bounds(day))
        for row in payments:
            field = ("cash" if row["payment_method"] == "CASH" else "qr") + ("_income" if row["transaction_type"] == "PAYMENT" else "_refunds")
            totals[row["order__branch_id"]][field] = row["total"]
        for row in expenses:
            totals[row["branch_id"]]["cash_expenses"] = row["total"]
        for branch_index, branch in enumerate(context["branches"]):
            values = totals[branch.id]
            net = calculate_balance(values, Decimal("0"))["net_cash"]
            opening = max(Decimal("200"), Decimal("100") - net)
            expected = calculate_balance(values, opening)["expected_cash"]
            difference = (Decimal("0"), Decimal("-5"), Decimal("5"))[(index + branch_index) % 3]
            closings.append(CashClosing(branch=branch, closing_date=day, opening_amount=opening, counted_amount=expected + difference,
                closed_by=context["users"][0], observations="Conciliación sintética" if not difference else "Diferencia sintética comunicada al administrador",
                created_at=min(day_bounds(day)[1] - timedelta(microseconds=1), context["end"]), **values))
        if len(closings) >= context["batch"]:
            _save(context, CashClosing, closings)
            closings = []
        if index % 20 == 0:
            context["progress"](f"Caja: jornada {index + 1}/{closing_days}")
    _save(context, CashClosing, closings)
