from ..repositories import customers as customer_repository
from .errors import NotFoundError, ValidationError

MAX_CUSTOMER_ID = 2**63 - 1


def list_customers(search="", page="1", limit="20", sort_by="full_name", sort_order="asc"):
    page = _parse_positive_number(page, "page")
    limit = _parse_positive_number(limit, "limit")
    if limit > 100:
        raise ValidationError("El tamaño máximo de página es 100.", {"limit": "El tamaño máximo de página es 100."})
    if sort_by not in ("id", "full_name", "created_at"):
        raise ValidationError("Campo de ordenamiento inválido.", {"sort_by": "Ordena por id, full_name o created_at."})
    if sort_order not in ("asc", "desc"):
        raise ValidationError("Dirección de ordenamiento inválida.", {"sort_order": "Usa asc o desc."})

    search = search.strip()
    if search:
        search = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        search = f"%{search}%"
    offset = (page - 1) * limit
    customers, total = customer_repository.list_customers(search, offset, limit, sort_by, sort_order)
    return customers, total, page, limit


def get_customer(customer_id):
    if customer_id < 1 or customer_id > MAX_CUSTOMER_ID:
        raise NotFoundError("Cliente no encontrado.", code="CUSTOMER_NOT_FOUND")
    customer = customer_repository.get_customer(customer_id)
    if customer is None:
        raise NotFoundError("Cliente no encontrado.", code="CUSTOMER_NOT_FOUND")
    return customer


def create_customer(data):
    data = _validate_customer(data)
    return customer_repository.create_customer(
        full_name=data["full_name"],
        phone=data["phone"],
        email=data["email"],
    )


def update_customer(customer_id, data):
    data = _validate_customer(data)
    customer = get_customer(customer_id)
    customer.full_name = data["full_name"]
    customer.phone = data["phone"]
    customer.email = data["email"]
    return customer_repository.save_customer(customer)


def _validate_customer(data):
    if not isinstance(data, dict):
        raise ValidationError("Envía un objeto JSON.", {"body": "Envía un objeto JSON con los datos del cliente."})

    fields = {}
    for field in data:
        if field not in ("full_name", "phone", "email"):
            fields[field] = "Este campo no se puede establecer ni modificar."

    full_name = data.get("full_name")
    phone = data.get("phone")
    email = data.get("email")
    if isinstance(full_name, str):
        full_name = full_name.strip()
    if isinstance(phone, str):
        phone = phone.strip()
    if isinstance(email, str):
        email = email.strip() or None

    if not isinstance(full_name, str) or not full_name:
        fields["full_name"] = "El nombre completo es obligatorio."
    elif len(full_name) > 150:
        fields["full_name"] = "El nombre no puede superar 150 caracteres."
    if not isinstance(phone, str) or not phone:
        fields["phone"] = "El teléfono es obligatorio."
    elif len(phone) > 20:
        fields["phone"] = "El teléfono no puede superar 20 caracteres."
    elif not _valid_phone(phone):
        fields["phone"] = "Usa números y caracteres de formato telefónico: +, -, espacios o paréntesis."
    if email is not None:
        if not isinstance(email, str) or len(email) > 255 or not _valid_email(email):
            fields["email"] = "Introduce un correo válido de hasta 255 caracteres."

    if fields:
        raise ValidationError("Revisa los datos enviados.", fields)
    return {"full_name": full_name, "phone": phone, "email": email}


def _valid_phone(phone):
    has_digit = False
    for character in phone:
        if character in "0123456789":
            has_digit = True
        elif character not in "+().-" and not character.isspace():
            return False
    return has_digit


def _valid_email(email):
    if email.count("@") != 1:
        return False
    if any(character.isspace() for character in email):
        return False
    name, domain = email.split("@")
    if not name or "." not in domain:
        return False
    hostname, suffix = domain.rsplit(".", 1)
    return bool(hostname and suffix)


def _parse_positive_number(value, field):
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValidationError("Introduce un número entero positivo.", {field: "Introduce un número entero positivo."}) from error
    if number < 1 or number > 999999999:
        raise ValidationError("Introduce un número entero positivo de hasta nueve dígitos.", {field: "Introduce un número entero positivo de hasta nueve dígitos."})
    return number
