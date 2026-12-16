from django.core.management.base import BaseCommand, CommandError

from core.services.customer_associations import associate_demo_customer
from core.services.errors import BusinessRuleError


class Command(BaseCommand):
    help = "Asocia explícitamente un cliente existente con una identidad confirmada y sincronizada."

    def add_arguments(self, parser):
        parser.add_argument("--customer-id", required=True)
        parser.add_argument("--auth0-sub", required=True)

    def handle(self, *args, **options):
        try:
            customer = associate_demo_customer(options["customer_id"], options["auth0_sub"])
        except BusinessRuleError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(f"Cliente {customer.id} asociado a usuario local {customer.user_id}."))
