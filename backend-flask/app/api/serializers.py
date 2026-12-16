from datetime import timezone

from ..services.promotion_rules import is_current
from ..services.inventory_rules import is_low_stock
from ..services.prescriptions import MEASUREMENT_FIELDS


def customer_to_dict(customer):
    return {
        "id": customer.id,
        "full_name": customer.full_name,
        "phone": customer.phone,
        "email": customer.email,
        "created_at": customer.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def customers_to_list(customers):
    return [customer_to_dict(customer) for customer in customers]


def customer_page_to_dict(customers, total, page, limit):
    return {
        "items": customers_to_list(customers),
        "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit},
    }


def category_to_dict(category):
    return {"id": category.id, "name": category.name, "description": category.description}


def categories_to_list(categories):
    return [category_to_dict(category) for category in categories]


def product_to_dict(product, include_costs=False, availability=None):
    result = {
        "id": product.id,
        "category_id": product.category_id,
        "category_name": product.category.name,
        "name": product.name,
        "description": product.description,
        "brand": product.brand,
        "material": product.material,
        "color": product.color,
        "size": product.size,
        "sale_price": format(product.sale_price, ".2f"),
        "image_url": product.image_url,
        "tracks_stock": product.tracks_stock,
        "requires_prescription": product.requires_prescription,
        "requires_manufacturing": product.requires_manufacturing,
        "is_active": product.is_active,
        "updated_at": product.updated_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if include_costs:
        result["cost"] = format(product.cost, ".2f")
    if availability is not None:
        result["availability"] = availability
    return result


def product_page_to_dict(products, total, page, limit, include_costs=False, availability=None):
    return {
        "items": [product_to_dict(product, include_costs, availability.get(product.id) if availability is not None else None) for product in products],
        "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit},
    }


def price_to_dict(price):
    return {
        "cost": format(price["cost"], ".2f"),
        "suggested_price": format(price["suggested_price"], ".2f"),
        "sale_price": format(price["sale_price"], ".2f"),
        "estimated_profit": format(price["estimated_profit"], ".2f"),
        "below_cost": price["below_cost"],
    }


def policy_to_dict(policy):
    return {
        "id": policy.id,
        "default_markup_percentage": format(policy.default_markup_percentage, ".2f"),
        "receptionist_sale_limit": format(policy.receptionist_sale_limit, ".2f"),
        "receptionist_max_discount": format(policy.receptionist_max_discount, ".2f"),
        "minimum_deposit_percentage": format(policy.minimum_deposit_percentage, ".2f"),
        "updated_by_id": policy.updated_by_id,
        "updated_at": policy.updated_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def promotion_to_dict(promotion, current_at):
    return {
        "id": promotion.id,
        "name": promotion.name,
        "description": promotion.description,
        "discount_type": promotion.discount_type,
        "discount_value": format(promotion.discount_value, ".2f"),
        "starts_at": promotion.starts_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "ends_at": promotion.ends_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "is_active": promotion.is_active,
        "created_by_id": promotion.created_by_id,
        "is_current": is_current(promotion, current_at),
    }


def promotion_page_to_dict(promotions, total, page, limit, current_at):
    return {
        "items": [promotion_to_dict(promotion, current_at) for promotion in promotions],
        "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit},
    }


def branch_to_dict(branch):
    return {"id": branch.id, "name": branch.name, "address": branch.address, "phone": branch.phone}


def inventory_to_dict(inventory):
    return {
        "id": inventory.id, "product_id": inventory.product_id, "product_name": inventory.product.name,
        "category_id": inventory.product.category_id, "category_name": inventory.product.category.name,
        "branch_id": inventory.branch_id, "branch_name": inventory.branch.name,
        "available_quantity": inventory.available_quantity, "reserved_quantity": inventory.reserved_quantity,
        "defective_quantity": inventory.defective_quantity, "minimum_stock": inventory.minimum_stock,
        "is_low_stock": is_low_stock(inventory),
    }


def inventory_page_to_dict(items, total, page, limit):
    return {"items": [inventory_to_dict(item) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def movement_to_dict(movement, include_costs=False):
    result = {
        "id": movement.id, "inventory_id": movement.inventory_id, "order_item_id": movement.order_item_id,
        "product_id": movement.inventory.product_id, "product_name": movement.inventory.product.name,
        "branch_id": movement.inventory.branch_id, "branch_name": movement.inventory.branch.name,
        "movement_type": movement.movement_type, "from_reserved": movement.from_reserved,
        "quantity": movement.quantity, "reason": movement.reason, "performed_by_id": movement.performed_by_id,
        "created_at": movement.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if include_costs:
        result["unit_cost"] = format(movement.unit_cost, ".2f")
        result["total_cost"] = format(movement.unit_cost * movement.quantity, ".2f")
    return result


def inventory_operation_to_dict(inventory, movements, include_costs=False):
    return {"inventory": inventory_to_dict(inventory), "movements": [movement_to_dict(movement, include_costs) for movement in movements]}


def movement_page_to_dict(items, total, page, limit, include_costs=False):
    return {"items": [movement_to_dict(item, include_costs) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def prescription_to_dict(prescription):
    result = {
        "id": prescription.id, "customer_id": prescription.customer_id,
        "customer_name": prescription.customer.full_name, "customer_phone": prescription.customer.phone,
        "registered_by_id": prescription.registered_by_id, "registered_by_name": prescription.registered_by.full_name,
        "branch_id": prescription.branch_id, "branch_name": prescription.branch.name,
        "origin": prescription.origin, "external_professional": prescription.external_professional,
        "prescribed_at": prescription.prescribed_at.isoformat(),
    }
    for field in MEASUREMENT_FIELDS:
        value = getattr(prescription, field)
        result[field] = value if value is None or field.endswith("_axis") else format(value, ".2f")
    return result


def prescription_page_to_dict(items, total, page, limit):
    return {"items": [prescription_to_dict(item) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def order_summary_to_dict(order, include_costs=False):
    from ..services.orders import amounts

    subtotal, total, minimum_deposit = amounts(order)
    result = {
        "id": order.id, "customer_id": order.customer_id, "customer_name": order.customer.full_name,
        "customer_phone": order.customer.phone, "branch_id": order.branch_id, "branch_name": order.branch.name,
        "created_by_id": order.created_by_id, "promotion_id": order.promotion_id, "order_type": order.order_type,
        "origin": order.origin, "status": order.status, "discount_amount": format(order.discount_amount, ".2f"),
        "discount_reason": order.discount_reason, "discount_applied_by_id": order.discount_applied_by_id,
        "minimum_deposit_percentage": format(order.minimum_deposit_percentage, ".2f"),
        "estimated_delivery_date": order.estimated_delivery_date.isoformat() if order.estimated_delivery_date else None,
        "created_at": order.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "delivered_at": order.delivered_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if order.delivered_at else None,
        "subtotal": format(subtotal, ".2f"), "total": format(total, ".2f"),
        "minimum_deposit": format(minimum_deposit, ".2f"),
    }
    for field in ("paid_amount", "refunded_amount", "net_paid_amount", "pending_amount", "paid_percentage"):
        result[field] = format(order.finances[field], ".2f")
    if include_costs:
        result["manufacturing_cost"] = format(order.manufacturing_cost, ".2f")
    return result


def order_to_dict(order, include_costs=False):
    result = order_summary_to_dict(order, include_costs)
    result["created_by_name"] = order.created_by.full_name
    result["items"] = []
    for item in order.items:
        row = {"id": item.id, "product_id": item.product_id, "product_name": item.product.name, "quantity": item.quantity,
               "prescription_id": item.prescription_id, "unit_price": format(item.unit_price, ".2f"),
               "requires_prescription": item.product.requires_prescription, "tracks_stock": item.product.tracks_stock,
               "line_total": format(item.quantity * item.unit_price, ".2f")}
        if include_costs:
            row["unit_cost"] = format(item.unit_cost, ".2f")
        if hasattr(order, "stock_balances"):
            row.update(order.stock_balances[item.id])
        result["items"].append(row)
    return result


def order_page_to_dict(items, total, page, limit, include_costs=False):
    return {"items": [order_summary_to_dict(item, include_costs) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def customer_prescription_page_to_dict(items, total, page, limit):
    return {"items": [{"id": item.id, "prescribed_at": item.prescribed_at.isoformat(), "origin": item.origin} for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def payment_to_dict(payment):
    return {"id": payment.id, "order_id": payment.order_id, "transaction_type": payment.transaction_type,
            "payment_method": payment.payment_method, "amount": format(payment.amount, ".2f"),
            "created_at": payment.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")}


def payment_page_to_dict(order, items, total, page, limit, include_costs=False):
    return {"order": order_summary_to_dict(order, include_costs), "items": [payment_to_dict(item) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def refund_summary_to_dict(order, summary, include_costs=False):
    result = {"order_id": order.id, "status": order.status, "total": format(order.finances["total"], ".2f")}
    for field in ("paid_amount", "refunded_amount", "maximum_refundable"):
        result[field] = format(summary[field], ".2f")
    if include_costs:
        result["consumed_material_cost"] = format(summary["consumed_material_cost"], ".2f")
    return result


def cancellation_preview_to_dict(order, summary, states, include_costs=False):
    result = refund_summary_to_dict(order, summary, include_costs)
    result["manufacturing_started"] = order.status in ("IN_MANUFACTURING", "READY")
    result["releasable_items"] = [
        {"order_item_id": item_id, "product_name": state["item"].product.name, "quantity": state["reserved"]}
        for item_id, state in states.items() if state["reserved"] > 0
    ]
    return result
