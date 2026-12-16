from datetime import timezone

from .serializers import product_to_dict
from ..services.prescriptions import MEASUREMENT_FIELDS


def page_to_dict(items, total, page, limit, serializer):
    return {"items": [serializer(item) for item in items],
            "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def catalog_product_to_dict(product):
    values = product_to_dict(product)
    allowed = ("id", "name", "category_id", "category_name", "description", "brand", "material", "color", "size", "sale_price", "image_url", "requires_prescription")
    result = {field: values[field] for field in allowed}
    result["availability"] = [{"branch_id": branch.id, "branch_name": branch.name, "available": available} for branch, available in product.public_availability]
    return result


def public_promotion_to_dict(promotion):
    return {"id": promotion.id, "name": promotion.name, "description": promotion.description,
            "starts_at": promotion.starts_at.isoformat(), "ends_at": promotion.ends_at.isoformat()}


def own_prescription_to_dict(prescription):
    result = {"id": prescription.id, "origin": prescription.origin, "prescribed_at": prescription.prescribed_at.isoformat(),
              "external_professional": prescription.external_professional, "order_ids": prescription.own_order_ids}
    for field in MEASUREMENT_FIELDS:
        value = getattr(prescription, field)
        result[field] = value if value is None or field.endswith("_axis") else format(value, ".2f")
    return result


def own_order_to_dict(order):
    result = {"id": order.id, "branch_id": order.branch_id, "branch_name": order.branch.name,
              "status": order.status, "origin": order.origin, "order_type": order.order_type,
              "created_at": order.created_at.astimezone(timezone.utc).isoformat(),
              "estimated_delivery_date": order.estimated_delivery_date.isoformat() if order.estimated_delivery_date else None,
              "delivered_at": order.delivered_at.astimezone(timezone.utc).isoformat() if order.delivered_at else None,
              "discount_amount": format(order.discount_amount, ".2f")}
    for field in ("subtotal", "total", "paid_amount", "refunded_amount", "net_paid_amount", "pending_amount", "paid_percentage"):
        result[field] = format(order.finances[field], ".2f")
    if hasattr(order, "own_prescriptions"):
        result["items"] = []
        for item in order.items:
            if item.quantity <= 0:
                continue
            result["items"].append({"product_id": item.product_id, "product_name": item.product.name,
                **{field: getattr(item.product, field) for field in ("brand", "material", "color", "size", "requires_prescription")},
                "quantity": item.quantity, "unit_price": format(item.unit_price, ".2f"),
                "line_total": format(item.quantity * item.unit_price, ".2f"), "prescription_id": item.prescription_id,
                "prescription": own_prescription_to_dict(order.own_prescriptions[item.prescription_id]) if item.prescription_id in order.own_prescriptions else None})
    return result
