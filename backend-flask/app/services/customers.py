import re

from app.errors import CustomerNotFoundError, ValidationError
from app.extensions import db
from app.repositories import customers as repository


def validate_customer(values):
    if not isinstance(values, dict):
        raise ValidationError({"body": "Envía un objeto JSON con los datos del cliente."})
    fields = {}
    for name in values.keys() - {"full_name", "phone", "email"}:
        fields[name] = "Este campo no se puede establecer ni modificar."

    name = values.get("full_name")
    phone = values.get("phone")
    email = values.get("email")
    name = name.strip() if isinstance(name, str) else name
    phone = phone.strip() if isinstance(phone, str) else phone
    if isinstance(email, str):
        email = email.strip() or None

    if not isinstance(name, str) or not name:
        fields["full_name"] = "El nombre completo es obligatorio."
    elif len(name) > 150:
        fields["full_name"] = "El nombre no puede superar 150 caracteres."
    if not isinstance(phone, str) or not phone:
        fields["phone"] = "El teléfono es obligatorio."
    elif len(phone) > 20:
        fields["phone"] = "El teléfono no puede superar 20 caracteres."
    elif not re.fullmatch(r"(?=.*[0-9])[0-9+().\s-]+", phone):
        fields["phone"] = "Usa números y caracteres de formato telefónico: +, -, espacios o paréntesis."
    if email is not None:
        if not isinstance(email, str) or len(email) > 255 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            fields["email"] = "Introduce un correo válido de hasta 255 caracteres."
    if fields:
        raise ValidationError(fields)
    return {"full_name": name, "phone": phone, "email": email}


def create_customer(values):
    values = validate_customer(values)
    with db.session.begin():
        customer = repository.create_customer(values)
    return customer


def get_customer(customer_id):
    customer = repository.get_customer(customer_id) if 0 < customer_id <= 9223372036854775807 else None
    if customer is None:
        raise CustomerNotFoundError()
    return customer


def update_customer(customer_id, values):
    values = validate_customer(values)
    with db.session.begin():
        customer = repository.update_customer(customer_id, values) if 0 < customer_id <= 9223372036854775807 else None
        if customer is None:
            raise CustomerNotFoundError()
    return customer


def list_customers(parameters):
    fields = {}
    numbers = {}
    for field, default in [("page", 1), ("limit", 20)]:
        value = parameters.get(field, str(default))
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,9}", value) or int(value) < 1:
            fields[field] = "Introduce un número entero positivo."
        else:
            numbers[field] = int(value)
    if numbers.get("limit", 0) > 100:
        fields["limit"] = "El tamaño máximo de página es 100."
    sort_by = parameters.get("sort_by", "full_name")
    sort_order = parameters.get("sort_order", "asc")
    if sort_by not in ("id", "full_name", "created_at"):
        fields["sort_by"] = "Ordena por id, full_name o created_at."
    if sort_order not in ("asc", "desc"):
        fields["sort_order"] = "Usa asc o desc."
    if fields:
        raise ValidationError(fields)
    page, limit = numbers["page"], numbers["limit"]
    items, total = repository.list_customers(parameters.get("search", "").strip(), page, limit, sort_by, sort_order)
    return items, total, page, limit
