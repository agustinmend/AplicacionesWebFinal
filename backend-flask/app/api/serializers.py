from datetime import timezone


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
