from decimal import Decimal, ROUND_HALF_UP

from core.repositories import seed_checks, seed_data as repository
from .cash import BUSINESS_ZONE
from .errors import ValidationError


def money(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def require(condition, message):
    if not condition:
        raise ValidationError("Integridad de la carga: " + message)


def validate_data(prefix, minimum, branches, cutoff, progress):
    counts = repository.counts(prefix)
    for table in ("customers", "products", "promotions", "inventory", "inventory_movements", "prescriptions", "orders", "order_items", "payments", "cash_expenses", "cash_closings"):
        require(counts[table] >= minimum, f"{table} no alcanza {minimum} filas de esta carga.")
    require(counts["branches"] >= branches, "Faltan sucursales sintéticas.")
    require(counts["commercial_policies"] == 1, "Debe existir una sola política comercial.")
    for row in seed_checks.customers(prefix):
        require(row["created_at"] <= cutoff, "Cliente con fecha futura al período generado.")
    for row in seed_checks.orders(prefix):
        total = row["subtotal"] - row["discount_amount"] if row["subtotal"] is not None else Decimal("-1")
        require(total >= 0 and row["paid"] <= total and 0 <= row["refunded"] <= row["paid"], f"Importes del pedido {row['id']}.")
        require(row["customer_created"] <= row["created_at"] <= cutoff, "Fecha del pedido o cliente incoherente.")
        require(row["order_type"] == ("CUSTOM" if row["custom"] else "DIRECT"), "Tipo de pedido incompatible con sus productos.")
        if row["origin"] == "ONLINE":
            require(row["created_by_id"] == row["customer_user"], "Solicitud sin pertenencia de su creador.")
        deposit = money(total * row["minimum_deposit_percentage"] / 100)
        net = row["paid"] - row["refunded"]
        if row["status"] in ("CONFIRMED", "IN_MANUFACTURING", "READY", "DELIVERED"):
            require(net >= deposit, "Anticipo insuficiente.")
        if row["status"] == "REGISTERED":
            require(net < deposit, "Un pedido registrado ya cumple el anticipo y debería estar confirmado.")
        if row["status"] in ("IN_MANUFACTURING", "READY"):
            require(row["order_type"] == "CUSTOM", "Fabricación de una venta directa.")
        if row["status"] == "DELIVERED":
            require(net == total and row["delivered_at"] is not None, "Entrega sin pago completo o fecha.")
            require(row["created_at"] <= row["delivered_at"] <= cutoff, "Fecha de entrega inválida.")
            require(row["last_payment"] is None or row["last_payment"] <= row["delivered_at"], "Pago posterior a entrega.")
        else:
            require(row["delivered_at"] is None, "Fecha de entrega en pedido no entregado.")
        if row["status"] in ("PENDING_REVIEW", "REJECTED"):
            require(row["paid"] == row["refunded"] == row["discount_amount"] == row["consumed_cost"] == 0 and row["promotion_id"] is None, "Solicitud con cobros, consumos o descuentos.")
        if row["refunded"]:
            require(row["status"] == "CANCELLED" and row["refunded"] <= max(Decimal("0"), row["paid"] - row["consumed_cost"]), "Reembolso fuera de RN-06.")
        if row["first_payment"] is not None:
            require(row["first_payment"] >= row["created_at"] and row["last_payment"] <= cutoff and row["smallest_payment"] > 0, "Cronología o importe de pagos inválidos.")
        if row["promotion_id"] is not None:
            require(row["promotion_active"] and row["promotion_start"] <= row["created_at"] < row["promotion_end"], "Promoción inválida al aplicarse.")
            discount = money(row["subtotal"] * row["discount_value"] / 100) if row["discount_type"] == "PERCENTAGE" else min(row["subtotal"], row["discount_value"])
            require(row["discount_amount"] == discount and row["discount_reason"] is None, "Descuento promocional inconsistente o acumulado.")
        if row["discount_amount"]:
            require(row["discount_applied_by_id"] is not None, "Descuento sin responsable.")
            require(row["promotion_id"] is not None or bool(row["discount_reason"]), "Descuento negociado sin motivo.")
    progress("Pedidos: totales, anticipos, entregas, promociones, reembolsos y pertenencia OK.")
    for row in seed_checks.items(prefix):
        require(row["quantity"] > 0 and row["unit_cost"] >= 0 and row["unit_price"] >= 0, "Detalle con importe o cantidad inválidos.")
        if row["requires_prescription"]:
            require(row["prescription_id"] is not None, "Graduado sin prescripción.")
        if row["prescription_id"] is not None:
            require(row["prescription_customer"] == row["customer_id"] and row["prescribed_at"] <= row["order_created"].astimezone(BUSINESS_ZONE).date(), "Prescripción ajena o posterior al pedido.")
        if row["status"] in ("PENDING_REVIEW", "REJECTED"):
            require(row["reserved"] == row["released"] == row["consumed"] == 0, "Solicitud con reservas.")
        elif row["tracks_stock"]:
            require(row["reserved"] == row["quantity"] and row["released"] + row["consumed"] <= row["quantity"], "Reserva duplicada o saldo propio incorrecto.")
            if row["status"] in ("CANCELLED", "DELIVERED"):
                require(row["released"] + row["consumed"] == row["quantity"], "Pedido finalizado conserva reservas.")
            if row["status"] == "DELIVERED":
                require(row["consumed"] == row["quantity"], "Entrega sin salida de todas las unidades.")
        if row["first_movement"] is not None:
            require(row["first_movement"] >= row["order_created"] and row["last_movement"] <= cutoff, "Movimiento del detalle fuera de fecha.")
            require(row["smallest_cost"] == row["largest_cost"] == row["unit_cost"], "Costo histórico no conservado.")
            require(row["smallest_product"] == row["largest_product"] == row["product_id"] and row["smallest_branch"] == row["largest_branch"] == row["branch_id"], "Movimiento asociado a otro producto o sucursal.")
    progress("Detalles: prescripciones, costos históricos y reservas propias OK.")
    previous, balance, last = None, [0, 0, 0], None
    for row in seed_checks.inventory_history(prefix):
        if previous != row["id"]:
            if last is not None:
                _balance(last, balance)
            previous, balance = row["id"], [0, 0, 0]
        require(row["tracks_stock"] and row["quantity"] is not None and row["quantity"] > 0 and row["unit_cost"] >= 0 and row["created_at"] <= cutoff, "Movimiento inválido.")
        kind, quantity, reserved = row["movement_type"], row["quantity"], row["from_reserved"]
        if kind == "ENTRY":
            require(not reserved and row["order_item_id"] is None, "Entrada atribuida a una reserva.")
            balance[0] += quantity
        elif kind == "RESERVE":
            require(not reserved and row["order_item_id"] is not None, "Reserva sin detalle.")
            balance[0] -= quantity
            balance[1] += quantity
        elif kind == "RELEASE":
            require(reserved and row["order_item_id"] is not None, "Liberación sin reserva propia.")
            balance[0] += quantity
            balance[1] -= quantity
        elif kind in ("EXIT", "DEFECT", "LOSS"):
            balance[1 if reserved else 0] -= quantity
            if kind == "DEFECT":
                balance[2] += quantity
        else:
            require(False, "Tipo de movimiento desconocido.")
        require(min(balance) >= 0, "Existencias negativas en un punto del historial.")
        last = row
    if last is not None:
        _balance(last, balance)
    progress("Inventario: historial cronológico y saldos disponibles/reservados/defectuosos OK.")
    for row in seed_checks.prescriptions(prefix):
        require(row["customer_created"].astimezone(BUSINESS_ZONE).date() <= row["prescribed_at"] <= cutoff.astimezone(BUSINESS_ZONE).date(), "Fecha clínica inválida.")
        require(row["origin"] in ("INTERNAL", "EXTERNAL"), "Origen clínico inválido.")
        require((row["origin"] == "INTERNAL" and row["external_professional"] is None) or (row["origin"] == "EXTERNAL" and bool(row["external_professional"])), "Responsable externo incoherente.")
        for eye in ("right", "left"):
            require(row[eye + "_axis"] is None or 0 <= row[eye + "_axis"] <= 180, "Eje fuera de rango.")
            require(row[eye + "_pupillary_distance"] is None or row[eye + "_pupillary_distance"] > 0, "Distancia pupilar inválida.")
    for row in seed_checks.expenses(prefix):
        require(row["amount"] > 0 and row["created_at"] <= cutoff, "Egreso futuro o de importe inválido.")
    for row in seed_checks.closings(prefix):
        values = {field: row[field] for field in ("cash_income", "cash_expenses", "cash_refunds", "qr_income", "qr_refunds")}
        require(all(value == row["actual_" + field] for field, value in values.items()), "Cierre no coincide con sus transacciones.")
        require(row["closing_date"] <= cutoff.astimezone(BUSINESS_ZONE).date() and row["created_at"] <= cutoff, "Cierre futuro.")
        for field in ("last_payment", "last_expense"):
            require(row[field] is None or row[field] <= row["created_at"], "Transacción posterior al cierre generado.")
        require(row["opening_amount"] >= 0 and row["counted_amount"] >= 0, "Importes de conciliación inválidos.")
    require(seed_checks.duplicate_closings(prefix) == 0, "Cierres duplicados.")
    progress("Prescripciones y cierres: coherencia clínica, temporal y financiera OK.")
    return counts


def _balance(row, balance):
    require(balance == [row["available_quantity"], row["reserved_quantity"], row["defective_quantity"]], f"Inventario {row['id']} no concuerda con sus movimientos.")
