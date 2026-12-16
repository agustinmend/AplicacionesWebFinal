from datetime import timezone

from ..services.promotion_rules import is_current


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


def product_to_dict(product, include_costs=False):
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
    return result


def product_page_to_dict(products, total, page, limit, include_costs=False):
    return {
        "items": [product_to_dict(product, include_costs) for product in products],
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
