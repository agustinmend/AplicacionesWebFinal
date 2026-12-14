from django.core.management.base import BaseCommand

from core.repositories.schema import ensure_content_schema


class Command(BaseCommand):
    help = "Crea el esquema content antes de ejecutar las migraciones."

    def handle(self, *args, **options):
        ensure_content_schema()
        self.stdout.write(self.style.SUCCESS("Esquema content disponible."))
