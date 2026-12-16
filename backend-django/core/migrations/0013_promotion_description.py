from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0012_create_cash_expenses_and_closings")]

    operations = [
        migrations.AddField(
            model_name="promotion",
            name="description",
            field=models.TextField(null=True, blank=True),
        ),
    ]
