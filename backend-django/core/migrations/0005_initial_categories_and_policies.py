from decimal import Decimal

from django.db import migrations


def initialize_catalogs(apps, schema_editor):
    Category = apps.get_model("core", "ProductCategory")
    Policy = apps.get_model("core", "CommercialPolicy")
    database = schema_editor.connection.alias
    for name in ("Monturas", "Lentes", "Accesorios", "Materiales", "Tratamientos", "Servicios"):
        Category.objects.using(database).get_or_create(name=name)
    Policy.objects.using(database).get_or_create(id=1, defaults={
        "default_markup_percentage": Decimal("30.00"),
        "receptionist_sale_limit": Decimal("1000.00"),
        "receptionist_max_discount": Decimal("20.00"),
        "minimum_deposit_percentage": Decimal("50.00"),
        "updated_by_id": None,
    })


class Migration(migrations.Migration):
    dependencies = [("core", "0004_products_and_commercial_policies")]
    operations = [migrations.RunPython(initialize_catalogs, migrations.RunPython.noop)]
