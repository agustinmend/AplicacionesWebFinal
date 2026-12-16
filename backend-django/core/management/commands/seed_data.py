from datetime import date, timedelta
from time import perf_counter

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.services.cash import BUSINESS_ZONE
from core.services.errors import BusinessRuleError
from core.services.seed_data import read_identities, seed_data


class Command(BaseCommand):
    help = "Genera datos sintéticos coherentes sin borrar ni reemplazar datos existentes."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=100000)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--batch-size", type=int, default=1000)
        parser.add_argument("--branches", type=int, default=100)
        parser.add_argument("--start-date", type=date.fromisoformat)
        parser.add_argument("--end-date", type=date.fromisoformat)
        parser.add_argument("--identities", default="/tmp/seed-identities.json")
        parser.add_argument("--validate-only", action="store_true")

    def handle(self, *args, **options):
        start = perf_counter()
        end_date = options["end_date"] or timezone.localdate(timezone=BUSINESS_ZONE)
        start_date = options["start_date"] or end_date - timedelta(days=1460)
        try:
            identities = read_identities(options["identities"])
            result = seed_data(options["count"], options["seed"], options["batch_size"], start_date, end_date,
                options["branches"], identities, self.stdout.write, options["validate_only"])
        except BusinessRuleError as error:
            raise CommandError(str(error)) from error
        for table, count in result.items():
            self.stdout.write(f"{table}: {count}")
        self.stdout.write(self.style.SUCCESS(f"Generación/verificación terminada en {perf_counter() - start:.2f} s."))
        try:
            import resource
            self.stdout.write(f"RSS máximo del proceso: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.1f} MiB.")
        except ImportError:
            self.stdout.write("Medición RSS no disponible en esta plataforma.")
