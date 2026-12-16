from datetime import date
from decimal import Decimal

from ..repositories import branches as branch_repository
from ..repositories import customers as customer_repository
from ..repositories import prescriptions as prescription_repository
from ..repositories import users as user_repository
from .errors import BusinessRuleError, NotFoundError, ValidationError
from .validation import pagination, parse_decimal, parse_id, search_pattern

EYE_FIELDS = ("sphere", "cylinder", "axis", "addition", "pupillary_distance")
MEASUREMENT_FIELDS = tuple(f"{eye}_{field}" for eye in ("right", "left") for field in EYE_FIELDS)
MAX_MEASUREMENT = Decimal("999.99")


def list_prescriptions(customer_id=None, branch_id=None, origin=None, date_from=None, date_to=None, search="", page="1", limit="20", sort_by="prescribed_at", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("prescribed_at", "customer_name", "origin", "id"))
    customer_id = None if customer_id in (None, "") else parse_id(customer_id, "customer_id")
    branch_id = None if branch_id in (None, "") else parse_id(branch_id, "branch_id")
    if origin not in (None, "", "INTERNAL", "EXTERNAL"):
        raise ValidationError("Origen inválido.", {"origin": "Usa INTERNAL o EXTERNAL."})
    date_from = None if date_from in (None, "") else _parse_date(date_from, "date_from")
    date_to = None if date_to in (None, "") else _parse_date(date_to, "date_to")
    if date_from is not None and date_to is not None and date_to < date_from:
        raise ValidationError("Período inválido.", {"date_to": "El fin no puede ser anterior al inicio."})
    items, total = prescription_repository.list_prescriptions(customer_id, branch_id, origin, date_from, date_to, search_pattern(search), (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def get_prescription(prescription_id):
    if prescription_id < 1 or prescription_id > 2**63 - 1:
        raise NotFoundError("Prescripción no encontrada.")
    prescription = prescription_repository.get_prescription(prescription_id)
    if prescription is None:
        raise NotFoundError("Prescripción no encontrada.")
    return prescription


def get_prescription_for_customer(prescription_id, customer_id):
    prescription = get_prescription(parse_id(prescription_id, "prescription_id"))
    if prescription.customer_id != parse_id(customer_id, "customer_id"):
        raise BusinessRuleError("La prescripción no corresponde al cliente indicado.")
    return prescription


def create_prescription(data, user_id):
    if not isinstance(data, dict):
        raise ValidationError("Envía un objeto con los datos de la prescripción.")
    allowed = {"customer_id", "branch_id", "origin", "external_professional", "prescribed_at", *MEASUREMENT_FIELDS}
    unknown = set(data) - allowed
    if unknown:
        raise ValidationError("Campos no editables.", {field: "Este campo no se puede establecer." for field in unknown})
    values = {"customer_id": parse_id(data.get("customer_id"), "customer_id"), "branch_id": parse_id(data.get("branch_id"), "branch_id")}
    origin = data.get("origin")
    if origin not in ("INTERNAL", "EXTERNAL"):
        raise ValidationError("Origen inválido.", {"origin": "Usa INTERNAL o EXTERNAL."})
    professional = data.get("external_professional")
    if professional is not None:
        if not isinstance(professional, str) or len(professional.strip()) > 150:
            raise ValidationError("Profesional externo inválido.", {"external_professional": "Usa un nombre de hasta 150 caracteres."})
        professional = professional.strip() or None
    if origin == "INTERNAL" and professional is not None:
        raise ValidationError("Una prescripción interna no tiene profesional externo.", {"external_professional": "Debe ser nulo para INTERNAL."})
    values.update(origin=origin, external_professional=professional, prescribed_at=_parse_date(data.get("prescribed_at"), "prescribed_at"))
    for field in MEASUREMENT_FIELDS:
        values[field] = _parse_measurement(data.get(field), field)
    if all(values[field] is None for field in MEASUREMENT_FIELDS):
        raise ValidationError("Introduce al menos una medición.", {"measurements": "Las mediciones no pueden estar completamente vacías."})
    if customer_repository.get_customer(values["customer_id"]) is None:
        raise NotFoundError("Cliente no encontrado.", code="CUSTOMER_NOT_FOUND")
    if branch_repository.get_branch(values["branch_id"]) is None:
        raise NotFoundError("Sucursal no encontrada.")
    if user_id is None or user_repository.get_user(user_id) is None:
        raise ValidationError("No existe la identidad responsable del registro.")
    return prescription_repository.create_prescription(values, user_id)


def _parse_date(value, field):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError()
        return parsed
    except (ValueError, TypeError) as error:
        raise ValidationError("Fecha inválida.", {field: "Usa una fecha válida con formato YYYY-MM-DD."}) from error


def _parse_measurement(value, field):
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if field.endswith("_axis"):
        try:
            if isinstance(value, bool) or str(value).strip() != str(int(value)):
                raise ValueError()
            value = int(value)
            if value < 0 or value > 180:
                raise ValueError()
            return value
        except (ValueError, TypeError, OverflowError) as error:
            raise ValidationError("Eje inválido.", {field: "Introduce un entero entre 0 y 180."}) from error
    minimum = Decimal("0.01") if field.endswith("_pupillary_distance") else -MAX_MEASUREMENT
    number = parse_decimal(value, field, minimum=minimum, maximum=MAX_MEASUREMENT, round_value=False)
    normalized = number.quantize(Decimal("0.01"))
    if number != normalized:
        raise ValidationError("Precisión inválida.", {field: "Usa como máximo dos decimales significativos."})
    return normalized
