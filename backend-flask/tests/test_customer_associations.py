from sqlalchemy import insert, select

from app.models.customer import Customer
from app.models.user import User
from test_orders import orders


def test_explicit_association_is_idempotent_and_does_not_match_email(app, orders):
    _, connection, ids = orders
    users = [connection.execute(insert(User).values(auth0_sub=subject, full_name="Cuenta de prueba", email="same@example.test").returning(User.id)).scalar_one()
             for subject in ("auth0|association-first", "google-oauth2|association-second")]
    runner = app.test_cli_runner()
    for customer_id, user_id, subject in zip((ids["customer_id"], ids["other_customer"]), users,
                                           ("auth0|association-first", "google-oauth2|association-second")):
        for _ in range(2):
            result = runner.invoke(args=["associate-demo-customer", "--customer-id", str(customer_id), "--auth0-sub", subject])
            assert result.exit_code == 0, result.output
        assert connection.execute(select(Customer.user_id).where(Customer.id == customer_id)).scalar_one() == user_id
    assert len(connection.execute(select(User.id).where(User.email == "same@example.test")).all()) == 2


def test_association_rejects_replacement_missing_customer_and_unsynchronized_subject(app, orders):
    _, connection, ids = orders
    runner = app.test_cli_runner()
    first = connection.execute(select(User.auth0_sub).where(User.id == ids["user"])).scalar_one()
    second = "auth0|association-other"
    connection.execute(insert(User).values(auth0_sub=second, full_name="Otra cuenta"))
    result = runner.invoke(args=["associate-demo-customer", "--customer-id", str(ids["customer_id"]), "--auth0-sub", first])
    assert result.exit_code == 0, result.output
    for customer_id, subject in ((ids["customer_id"], second), (ids["other_customer"], first),
                                 (ids["customer_id"], "auth0|not-synchronized"), (9223372036854775807, first)):
        result = runner.invoke(args=["associate-demo-customer", "--customer-id", str(customer_id), "--auth0-sub", subject])
        assert result.exit_code != 0 and "Error:" in result.output
    assert connection.execute(select(Customer.user_id).where(Customer.id == ids["customer_id"])).scalar_one() == ids["user"]
    assert connection.execute(select(Customer.user_id).where(Customer.id == ids["other_customer"])).scalar_one() is None
