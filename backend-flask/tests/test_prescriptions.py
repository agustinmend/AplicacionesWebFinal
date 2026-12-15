from decimal import Decimal

import pytest
from sqlalchemy import delete, event, insert, select
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.models.branch import Branch
from app.models.customer import Customer
from app.models.prescription import Prescription
from app.models.user import User
from app.services import prescriptions as prescription_service
from app.services.errors import BusinessRuleError, NotFoundError, ValidationError
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

PERMISSIONS = ["read:prescriptions", "create:prescriptions"]


@pytest.fixture
def prescriptions(app, auth_jwks):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(Prescription))
    customer_id = connection.execute(insert(Customer).values(full_name="Ana Pérez de graduaciones", phone="70012345").returning(Customer.id)).scalar_one()
    branch_id = connection.execute(select(Branch.id).order_by(Branch.id)).scalars().first()
    original_session = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        yield app.test_client(), connection, {"customer_id": customer_id, "branch_id": branch_id}
    finally:
        db.session.remove()
        db.session = original_session
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS)}


def data(ids, **values):
    return {**ids, "origin": "INTERNAL", "prescribed_at": "2026-12-15", "right_sphere": "-1.50", "right_cylinder": "-0.75", "right_axis": 90, "left_sphere": "0", "left_axis": 0, **values}


def save(prescriptions, headers, **values):
    response = prescriptions[0].post("/api/prescriptions", headers=headers, json=data(prescriptions[2], **values))
    assert response.status_code == 201, response.json
    return response.json


@pytest.mark.parametrize("origin,professional", [("INTERNAL", None), ("EXTERNAL", " Profesional externo "), ("EXTERNAL", None)])
def test_register_origins_customer_branch_and_authenticated_user(prescriptions, headers, claims, origin, professional):
    client, connection, ids = prescriptions
    created = save(prescriptions, headers, origin=origin, external_professional=professional)
    assert created["customer_id"] == ids["customer_id"] and created["branch_id"] == ids["branch_id"]
    assert created["registered_by_id"] == connection.execute(select(User.id).where(User.auth0_sub == claims["sub"])).scalar_one()
    assert created["registered_by_name"] == claims["name"]
    assert created["external_professional"] == (professional.strip() if professional else None)
    assert created["origin"] == origin and created["prescribed_at"] == "2026-12-15"
    assert created["right_sphere"] == "-1.50" and created["right_cylinder"] == "-0.75"
    assert created["left_sphere"] == "0.00" and created["left_axis"] == 0
    assert created["right_addition"] is None and created["left_pupillary_distance"] is None
    assert "auth0_sub" not in created and "email" not in created and "permissions" not in created
    assert client.get(f"/api/prescriptions/{created['id']}", headers=headers).json == created


@pytest.mark.parametrize("field,value", [
    ("customer_id", 9223372036854775807), ("branch_id", 9223372036854775807), ("origin", "UNKNOWN"), ("origin", []),
    ("prescribed_at", "2026-02-30"), ("prescribed_at", None), ("prescribed_at", "2026-12-15T00:00:00Z"),
    ("external_professional", "No corresponde en INTERNAL"), ("external_professional", 5),
    ("right_sphere", "NaN"), ("right_cylinder", "Infinity"), ("left_sphere", True), ("left_cylinder", "abc"),
    ("right_sphere", "1000"), ("left_sphere", "-1000"), ("right_sphere", "1.005"),
    ("right_axis", -1), ("right_axis", 181), ("left_axis", 1.5), ("left_axis", True),
    ("right_pupillary_distance", "0"), ("left_pupillary_distance", "-1"),
    ("registered_by_id", 1), ("id", 1), ("diagnosis", "No permitido"), ("expires_at", "2027-01-01"),
])
def test_invalid_fields_do_not_persist(prescriptions, headers, field, value):
    client, connection, ids = prescriptions
    response = client.post("/api/prescriptions", headers=headers, json=data(ids, **{field: value}))
    assert response.status_code == (404 if field in ("customer_id", "branch_id") else 400), response.json
    if field not in ("customer_id", "branch_id"):
        assert field in response.json["error"]["fields"]
    assert connection.execute(select(Prescription.id)).all() == []


def test_measurements_required_but_zero_is_a_measurement_and_no_clinical_limits_are_invented(prescriptions, headers):
    client, _, ids = prescriptions
    minimal = {**ids, "origin": "INTERNAL", "prescribed_at": "2026-12-15"}
    assert client.post("/api/prescriptions", headers=headers, json=minimal).status_code == 400
    for measurements in [{"right_sphere": "0"}, {"left_axis": 0}, {"right_addition": "-2.50"}, {"left_sphere": "999.99"}]:
        response = client.post("/api/prescriptions", headers=headers, json={**minimal, **measurements})
        assert response.status_code == 201
    assert client.post("/api/prescriptions", headers=headers, json={**minimal, "right_sphere": " ", "left_axis": None}).status_code == 400
    assert save(prescriptions, headers, prescribed_at="2099-01-01")["prescribed_at"] == "2099-01-01"


def test_external_name_length_and_precision_preserved(prescriptions, headers):
    client, _, ids = prescriptions
    assert client.post("/api/prescriptions", headers=headers, json=data(ids, origin="EXTERNAL", external_professional="x" * 151)).status_code == 400
    created = save(prescriptions, headers, origin="EXTERNAL", external_professional="  ", right_pupillary_distance="31.50", left_pupillary_distance="32.00", left_cylinder="+1.25", right_addition="0.00", right_axis=180)
    assert created["external_professional"] is None and created["right_pupillary_distance"] == "31.50"
    assert created["left_cylinder"] == "1.25" and created["right_addition"] == "0.00"


def test_history_is_append_only_and_list_can_be_empty(prescriptions, headers):
    client, connection, ids = prescriptions
    assert client.get(f"/api/prescriptions?customer_id={ids['customer_id']}", headers=headers).json["items"] == []
    first = save(prescriptions, headers)
    second = save(prescriptions, headers, right_sphere="-2.00", prescribed_at="2026-12-16")
    assert first["id"] != second["id"]
    assert client.get(f"/api/prescriptions/{first['id']}", headers=headers).json == first
    assert [row["id"] for row in client.get(f"/api/prescriptions?customer_id={ids['customer_id']}", headers=headers).json["items"]] == [second["id"], first["id"]]
    for method in [client.put, client.patch, client.delete]:
        assert method(f"/api/prescriptions/{first['id']}", headers=headers, json={"right_sphere": "10"}).status_code == 405
    assert client.get("/api/prescriptions/9223372036854775808", headers=headers).status_code == 404


def test_search_filters_pagination_and_no_n_plus_one(prescriptions, headers):
    client, connection, ids = prescriptions
    created = [save(prescriptions, headers, origin="EXTERNAL", prescribed_at="2026-12-15") for _ in range(5)]
    other = connection.execute(insert(Customer).values(full_name="Otro cliente", phone="99999999").returning(Customer.id)).scalar_one()
    save(prescriptions, headers, customer_id=other)
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get(f"/api/prescriptions?search=pÉrEz&customer_id={ids['customer_id']}&branch_id={ids['branch_id']}&origin=EXTERNAL&date_from=2026-12-15&date_to=2026-12-15&page=2&limit=2", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert [row["id"] for row in response.json["items"]] == [row["id"] for row in list(reversed(created))[2:4]]
    assert response.json["pagination"] == {"page": 2, "limit": 2, "total": 5, "total_pages": 3}
    selects = [sql for sql in statements if sql.lstrip().startswith("SELECT")]
    assert len(selects) == 2 and "LIMIT" in selects[1] and "OFFSET" in selects[1]
    assert client.get("/api/prescriptions?search=00123", headers=headers).json["pagination"]["total"] == 5
    assert client.get("/api/prescriptions?search=inexistente", headers=headers).json["items"] == []
    assert client.get("/api/prescriptions?page=99", headers=headers).json["items"] == []


@pytest.mark.parametrize("sort_by", ["prescribed_at", "customer_name", "origin", "id"])
@pytest.mark.parametrize("sort_order", ["asc", "desc"])
def test_server_sorting(prescriptions, headers, sort_by, sort_order):
    created = [save(prescriptions, headers, prescribed_at=day, origin=origin) for day, origin in [("2026-12-16", "INTERNAL"), ("2026-12-15", "EXTERNAL")]]
    ordered = sorted(created, key=lambda row: (row[sort_by], row["id"]), reverse=sort_order == "desc")
    response = prescriptions[0].get(f"/api/prescriptions?sort_by={sort_by}&sort_order={sort_order}", headers=headers)
    assert response.json["items"] == ordered


@pytest.mark.parametrize("query", ["page=0", "limit=101", "origin=other", "customer_id=-1", "branch_id=x", "date_from=2026-02-30", "date_from=2026-12-16&date_to=2026-12-15", "sort_by=right_sphere", "sort_order=other"])
def test_invalid_query_parameters(prescriptions, headers, query):
    assert prescriptions[0].get("/api/prescriptions?" + query, headers=headers).status_code == 400


def test_rn12_customer_membership_no_expiry_and_missing_prescription(prescriptions, headers):
    created = save(prescriptions, headers, prescribed_at="2000-01-01")
    with prescriptions[0].application.app_context():
        assert prescription_service.get_prescription_for_customer(created["id"], created["customer_id"]).id == created["id"]
        with pytest.raises(BusinessRuleError, match="no corresponde"):
            prescription_service.get_prescription_for_customer(created["id"], created["customer_id"] + 1)
        with pytest.raises(NotFoundError):
            prescription_service.get_prescription_for_customer(9223372036854775807, created["customer_id"])


@pytest.mark.parametrize("method,path,permission", [("get", "/api/prescriptions", "read:prescriptions"), ("get", "/api/prescriptions/1", "read:prescriptions"), ("post", "/api/prescriptions", "create:prescriptions")])
def test_requires_auth_and_roles_do_not_grant_clinical_access(prescriptions, token_factory, method, path, permission):
    request = getattr(prescriptions[0], method)
    assert request(path).status_code == 401
    for roles, permissions in [(["ADMIN"], ["read:inventory", "read:costs", "read:policies"]), (["RECEPTIONIST"], ["read:customers", "read:products"]), (["CUSTOMER"], [])]:
        headers = {"Authorization": "Bearer " + token_factory(permissions=permissions, **{ROLES_CLAIM: roles})}
        assert request(path, headers=headers, json={"permissions": PERMISSIONS}).status_code == 403


def test_multiple_roles_with_explicit_permissions_and_create_only_scope(prescriptions, token_factory):
    client, _, ids = prescriptions
    headers = {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS, **{ROLES_CLAIM: ["ADMIN", "OPTOMETRIST"]})}
    created = save(prescriptions, headers)
    assert client.get(f"/api/prescriptions/{created['id']}", headers=headers).status_code == 200
    creator = {"Authorization": "Bearer " + token_factory(permissions=["create:prescriptions"])}
    assert client.post("/api/prescriptions", headers=creator, json=data(ids)).status_code == 201
    assert client.get("/api/prescriptions", headers=creator).status_code == 403
