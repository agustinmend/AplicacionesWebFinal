import pytest
from sqlalchemy import delete, event, insert, select, text
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.models.customer import Customer
from app.models.user import User
from app.models.prescription import Prescription
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM


@pytest.fixture
def customers(app, auth_jwks):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(Prescription))
    connection.execute(delete(Customer))
    original_session = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        yield app.test_client(), connection
    finally:
        db.session.remove()
        db.session = original_session
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=["read:customers", "create:customers", "update:customers"])}


def save(client, headers, **values):
    response = client.post("/api/customers", headers=headers, json={"full_name": "Ana Pérez", "phone": "70012345", **values})
    assert response.status_code == 201
    return response.json


@pytest.mark.parametrize("email,expected", [("ana@example.test", "ana@example.test"), (None, None), ("  ", None)])
def test_create_customer_with_optional_email(customers, headers, email, expected):
    client, connection = customers
    customer = save(client, headers, full_name="  Ana Pérez  ", phone=" +591 (2) 123-4567 ", email=email)
    assert set(customer) == {"id", "full_name", "phone", "email", "created_at"}
    assert customer["full_name"] == "Ana Pérez"
    assert customer["phone"] == "+591 (2) 123-4567"
    assert customer["email"] == expected
    assert customer["created_at"].endswith("Z")
    row = connection.execute(select(Customer.__table__).where(Customer.id == customer["id"])).one()
    assert row.user_id is None


def test_create_without_email_and_allow_shared_contact_data(customers, headers):
    client, _ = customers
    first = save(client, headers)
    second = save(client, headers)
    assert first["id"] != second["id"]
    assert first["email"] is None
    assert client.get("/api/customers", headers=headers).json["pagination"]["total"] == 2


@pytest.mark.parametrize("field,value", [
    ("full_name", " "), ("full_name", None), ("full_name", 12), ("full_name", "a" * 151),
    ("phone", ""), ("phone", None), ("phone", 70012345), ("phone", "1" * 21),
    ("phone", "abc"), ("phone", "+++"), ("email", "invalid"), ("email", []),
    ("email", "a" * 245 + "@example.test"), ("email", "a b@example.test"),
    ("id", 1), ("user_id", None), ("created_at", "2026-01-01T00:00:00Z"), ("unknown", "value"),
])
def test_invalid_creation_is_rejected_by_field(customers, headers, field, value):
    client, connection = customers
    response = client.post("/api/customers", headers=headers, json={"full_name": "Ana", "phone": "70012345", field: value})
    assert response.status_code == 400
    assert field in response.json["error"]["fields"]
    assert connection.execute(select(Customer.id)).all() == []


@pytest.mark.parametrize("body", [[], "invalid", 5])
def test_invalid_json_body(customers, headers, body):
    client, _ = customers
    response = client.post("/api/customers", headers=headers, json=body)
    assert response.status_code == 400


def test_get_individual_and_empty_list(customers, headers):
    client, _ = customers
    empty = client.get("/api/customers", headers=headers).json
    assert empty == {"items": [], "pagination": {"page": 1, "limit": 20, "total": 0, "total_pages": 0}}
    customer = save(client, headers)
    assert client.get(f"/api/customers/{customer['id']}", headers=headers).json == customer


@pytest.mark.parametrize("search", ["Ana", "Pérez", "pÉrEz", "00123"])
def test_partial_case_insensitive_name_surname_and_phone_search(customers, headers, search):
    client, _ = customers
    expected = save(client, headers)
    save(client, headers, full_name="Otra persona", phone="99999999")
    response = client.get("/api/customers", headers=headers, query_string={"search": search})
    assert response.status_code == 200
    assert response.json["items"] == [expected]


def test_no_results_and_literal_wildcards(customers, headers):
    client, _ = customers
    save(client, headers)
    literal = save(client, headers, full_name="Cliente 100%_real")
    for search, expected in [("inexistente", []), ("%_", [literal])]:
        assert client.get("/api/customers", headers=headers, query_string={"search": search}).json["items"] == expected


@pytest.mark.parametrize("sort_order", ["asc", "desc"])
def test_server_pagination_stable_order_and_sql_limit(customers, headers, sort_order):
    client, connection = customers
    identifiers = [save(client, headers, full_name="Mismo nombre")["id"] for _ in range(5)]
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get(f"/api/customers?page=2&limit=2&sort_order={sort_order}", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    ordered = identifiers if sort_order == "asc" else list(reversed(identifiers))
    assert [item["id"] for item in response.json["items"]] == ordered[2:4]
    assert response.json["pagination"] == {"page": 2, "limit": 2, "total": 5, "total_pages": 3}
    selects = [statement for statement in statements if statement.lstrip().startswith("SELECT")]
    assert len(selects) == 2
    assert "LIMIT" in selects[1] and "OFFSET" in selects[1]
    assert client.get("/api/customers?page=9&limit=2", headers=headers).json["items"] == []


@pytest.mark.parametrize("sort_by,sort_order", [("id", "asc"), ("id", "desc"), ("full_name", "asc"), ("full_name", "desc"), ("created_at", "asc"), ("created_at", "desc")])
def test_server_sorting(customers, headers, sort_by, sort_order):
    client, _ = customers
    saved = [save(client, headers, full_name=name) for name in ["Zoe", "Ana", "Luis"]]
    expected = sorted(saved, key=lambda customer: customer[sort_by], reverse=sort_order == "desc")
    response = client.get("/api/customers", headers=headers, query_string={"sort_by": sort_by, "sort_order": sort_order})
    assert response.json["items"] == expected


@pytest.mark.parametrize("field,value", [("page", "0"), ("page", "-1"), ("page", "abc"), ("page", "1.5"), ("page", "99999999999999999999999"), ("limit", "0"), ("limit", "101"), ("limit", "abc"), ("sort_by", "email"), ("sort_by", "full_name;DROP TABLE customers"), ("sort_order", "wrong")])
def test_invalid_query_parameters(customers, headers, field, value):
    client, _ = customers
    response = client.get("/api/customers", headers=headers, query_string={field: value})
    assert response.status_code == 400
    assert field in response.json["error"]["fields"]


def test_update_preserves_id_created_at_and_identity(customers, headers, claims):
    client, connection = customers
    user_id = connection.execute(insert(User).values(auth0_sub=claims["sub"], full_name="Identidad").returning(User.id)).scalar_one()
    customer_id = connection.execute(insert(Customer).values(full_name="Antes", phone="70012345", user_id=user_id).returning(Customer.id)).scalar_one()
    before = client.get(f"/api/customers/{customer_id}", headers=headers).json
    response = client.put(f"/api/customers/{customer_id}", headers=headers, json={"full_name": " Después ", "phone": "123-456", "email": "new@example.test"})
    assert response.status_code == 200
    assert response.json["full_name"] == "Después"
    assert response.json["id"] == before["id"]
    assert response.json["created_at"] == before["created_at"]
    assert connection.execute(select(Customer.user_id).where(Customer.id == customer_id)).scalar_one() == user_id


@pytest.mark.parametrize("changes", [{"full_name": ""}, {"phone": "bad"}, {"email": "bad"}, {"user_id": None}, {"id": 9}, {"created_at": "2025-01-01"}])
def test_invalid_update_leaves_original_data_unchanged(customers, headers, changes):
    client, _ = customers
    customer = save(client, headers)
    response = client.put(f"/api/customers/{customer['id']}", headers=headers, json={"full_name": "Cambio", "phone": "70054321", **changes})
    assert response.status_code == 400
    assert client.get(f"/api/customers/{customer['id']}", headers=headers).json == customer


@pytest.mark.parametrize("identifier", [0, 9223372036854775807, 9223372036854775808])
def test_missing_customer(customers, headers, identifier):
    client, _ = customers
    assert client.get(f"/api/customers/{identifier}", headers=headers).status_code == 404
    assert client.put(f"/api/customers/{identifier}", headers=headers, json={"full_name": "Ana", "phone": "123"}).status_code == 404


@pytest.mark.parametrize("method,path,permission", [("GET", "/api/customers", "read:customers"), ("GET", "/api/customers/1", "read:customers"), ("POST", "/api/customers", "create:customers"), ("PUT", "/api/customers/1", "update:customers")])
def test_required_customer_permissions(customers, token_factory, method, path, permission):
    client, _ = customers
    body = {"full_name": "Ana", "phone": "70012345"}
    assert client.open(path, method=method, json=body).status_code == 401
    for permissions in [[], ["read:own-orders"], ["create:orders"]]:
        token = token_factory(permissions=permissions, **{ROLES_CLAIM: ["CUSTOMER"]})
        response = client.open(path, method=method, json={**body, "permissions": [permission]}, headers={"Authorization": "Bearer " + token})
        assert response.status_code == 403
    token = token_factory(permissions=[permission])
    response = client.open(path, method=method, json=body if method in ("POST", "PUT") else None, headers={"Authorization": "Bearer " + token})
    assert response.status_code == (201 if method == "POST" else 404 if path.endswith("/1") else 200)


def test_no_customer_deletion_endpoint(customers, headers):
    client, _ = customers
    customer = save(client, headers)
    assert client.delete(f"/api/customers/{customer['id']}", headers=headers).status_code == 405


def test_postgresql_can_use_partial_search_indexes(customers):
    _, connection = customers
    connection.execute(text("SET LOCAL enable_seqscan = off"))
    plan = connection.execute(text("EXPLAIN SELECT id FROM content.customers WHERE full_name ILIKE '%Pérez%' OR phone ILIKE '%123%' LIMIT 20")).scalars().all()
    assert any("customers_name_search" in line for line in plan)
    assert any("customers_phone_search" in line for line in plan)
