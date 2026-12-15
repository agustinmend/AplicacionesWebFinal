from datetime import timezone

from core.services.cash import TOTAL_FIELDS, calculate_balance


def timestamp_to_string(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def balance_to_dict(balance):
    return {field: format(value, ".2f") if value is not None else None for field, value in balance.items()}


def expense_to_dict(expense):
    return {"id": expense.id, "branch_id": expense.branch_id, "branch_name": expense.branch.name,
            "amount": format(expense.amount, ".2f"), "description": expense.description,
            "created_by_id": expense.created_by_id, "created_by_name": expense.created_by.full_name,
            "created_at": timestamp_to_string(expense.created_at)}


def closing_to_dict(closing):
    balance = calculate_balance({field: getattr(closing, field) for field in TOTAL_FIELDS}, closing.opening_amount, closing.counted_amount)
    return {"id": closing.id, "branch_id": closing.branch_id, "branch_name": closing.branch.name,
            "closing_date": closing.closing_date.isoformat(), "closed_by_id": closing.closed_by_id,
            "closed_by_name": closing.closed_by.full_name, "observations": closing.observations,
            "created_at": timestamp_to_string(closing.created_at), **balance_to_dict(balance)}


def summary_to_dict(branch, day, balance, closing, changed):
    return {"branch_id": branch.id, "branch_name": branch.name, "date": day.isoformat(),
            **balance_to_dict(balance), "closing": closing_to_dict(closing) if closing else None, "movements_changed": changed}


def closing_detail_to_dict(closing, current, changed):
    return {**closing_to_dict(closing), "current_summary": balance_to_dict(current), "movements_changed": changed}


def movement_to_dict(movement):
    return {**movement, "amount": format(movement["amount"], ".2f"), "created_at": timestamp_to_string(movement["created_at"])}


def page_to_dict(items, total, page, limit):
    return {"items": items, "pagination": {"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit}}


def branches_to_list(branches):
    return [{"id": branch.id, "name": branch.name} for branch in branches]
