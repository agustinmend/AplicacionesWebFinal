from django.db import migrations


def initialize_branch(apps, schema_editor):
    branch = apps.get_model("core", "Branch")
    branch.objects.using(schema_editor.connection.alias).get_or_create(
        name="Sucursal de demostración",
        defaults={"address": "Dato de demostración: dirección no confirmada", "phone": None},
    )


class Migration(migrations.Migration):
    dependencies = [("core", "0007_create_inventory")]
    operations = [migrations.RunPython(initialize_branch, migrations.RunPython.noop)]
