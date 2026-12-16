from decimal import Decimal

from .serializers import timestamp_to_string


def report_values_to_dict(values):
    result = {}
    for key, value in values.items():
        result[key] = report_values_to_dict(value) if isinstance(value, dict) else format(value, ".2f") if isinstance(value, Decimal) else value
    return result


def report_order_to_dict(order):
    active = order.report_group == "ACTIVE"
    return {"id": order.id, "branch_id": order.branch_id, "branch_name": order.branch.name,
        "order_type": order.order_type, "status": order.status, "group": order.report_group,
        "reference_date": timestamp_to_string(order.reference_date),
        "reference_basis": "delivered_at" if order.report_group == "DELIVERED" else "created_at",
        **report_values_to_dict({"subtotal": order.subtotal, "discount_amount": order.discount_amount,
            "commercial_total": order.commercial_total, "paid_amount": order.paid_amount, "refunded_amount": order.refunded_amount,
            "net_revenue": order.net_revenue, "recognized_cost": None if active else order.recognized_cost,
            "manufacturing_cost": None if active else order.manufacturing_cost, "result": order.report_result,
            "profit_margin_percentage": order.report_margin,
            "maximum_refundable": order.maximum_refundable if order.report_group == "CANCELLED" else None})}


def inventory_stock_to_dict(product):
    return {"product_id": product.id, "product_name": product.name, "is_active": product.is_active,
        "branch_id": product.report_branch_id, "branch_name": product.report_branch_name,
        "category_id": product.category_id, "category_name": product.category.name,
        "available_quantity": product.available_quantity, "reserved_quantity": product.reserved_quantity,
        "defective_quantity": product.defective_quantity, "minimum_stock": product.minimum_stock,
        "is_low_stock": product.is_low_stock, "missing_branch_count": product.missing_branch_count,
        "low_branch_count": product.low_branch_count,
        **report_values_to_dict({"available_value": product.available_value, "reserved_value": product.reserved_value, "defective_value": product.defective_value})}


def report_movement_to_dict(movement):
    stock = movement.inventory
    return {"id": movement.id, "product_id": stock.product_id, "product_name": stock.product.name,
        "category_id": stock.product.category_id, "category_name": stock.product.category.name,
        "branch_id": stock.branch_id, "branch_name": stock.branch.name, "movement_type": movement.movement_type,
        "quantity": movement.quantity, "unit_cost": format(movement.unit_cost, ".2f"), "total_cost": format(movement.total_cost, ".2f"),
        "from_reserved": movement.from_reserved, "order_item_id": movement.order_item_id,
        "order_id": movement.order_item.order_id if movement.order_item_id else None, "reason": movement.reason,
        "created_at": timestamp_to_string(movement.created_at)}
