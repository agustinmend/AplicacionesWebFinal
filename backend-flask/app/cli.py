import click
from flask.cli import with_appcontext

from .services.customer_associations import associate_demo_customer as associate_customer
from .services.errors import BusinessRuleError


@click.command("associate-demo-customer")
@click.option("--customer-id", required=True)
@click.option("--auth0-sub", required=True)
@with_appcontext
def associate_demo_customer(customer_id, auth0_sub):
    """Asocia un cliente existente con una identidad confirmada y sincronizada."""
    try:
        customer = associate_customer(customer_id, auth0_sub)
    except BusinessRuleError as error:
        raise click.ClickException(str(error)) from error
    click.echo(f"Cliente {customer.id} asociado a usuario local {customer.user_id}.")
