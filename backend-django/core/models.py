from django.db import models
from django.db.models.functions import Now
from django.contrib.postgres.indexes import GinIndex


class User(models.Model):
    id = models.BigAutoField(primary_key=True)
    auth0_sub = models.CharField(max_length=255, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'content"."users'
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return self.full_name


class Customer(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="customer")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    email = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."customers'
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        indexes = [
            models.Index(fields=["full_name", "id"], name="customers_name_order"),
            models.Index(fields=["created_at", "id"], name="customers_date_order"),
            GinIndex(fields=["full_name"], opclasses=["gin_trgm_ops"], name="customers_name_search"),
            GinIndex(fields=["phone"], opclasses=["gin_trgm_ops"], name="customers_phone_search"),
        ]

    def __str__(self):
        return self.full_name
