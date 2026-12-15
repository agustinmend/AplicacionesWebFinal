from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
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


class ProductCategory(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'content"."product_categories'
        verbose_name = "Categoría de producto"
        verbose_name_plural = "Categorías de productos"

    def __str__(self):
        return self.name


class Product(models.Model):
    id = models.BigAutoField(primary_key=True)
    category = models.ForeignKey(ProductCategory, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    brand = models.CharField(max_length=100, null=True, blank=True)
    material = models.CharField(max_length=100, null=True, blank=True)
    color = models.CharField(max_length=50, null=True, blank=True)
    size = models.CharField(max_length=50, null=True, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    image_url = models.CharField(max_length=500, null=True, blank=True)
    tracks_stock = models.BooleanField()
    requires_prescription = models.BooleanField(default=False)
    requires_manufacturing = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."products'
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        constraints = [
            models.CheckConstraint(condition=models.Q(cost__gte=0), name="product_cost_nonnegative"),
            models.CheckConstraint(condition=models.Q(sale_price__gte=0), name="product_price_nonnegative"),
        ]
        indexes = [
            models.Index(fields=["name", "id"], name="products_name_order"),
            models.Index(fields=["sale_price", "id"], name="products_price_order"),
            models.Index(fields=["updated_at", "id"], name="products_date_order"),
            models.Index(fields=["is_active", "name", "id"], name="products_active_name"),
            GinIndex(fields=["name", "brand", "material"], opclasses=["gin_trgm_ops", "gin_trgm_ops", "gin_trgm_ops"], name="products_text_search"),
        ]

    def __str__(self):
        return self.name


class CommercialPolicy(models.Model):
    id = models.BigAutoField(primary_key=True)
    default_markup_percentage = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    receptionist_sale_limit = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    receptionist_max_discount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    minimum_deposit_percentage = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))])
    updated_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name="policy_updates")
    updated_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."commercial_policies'
        verbose_name = "Política comercial"
        verbose_name_plural = "Políticas comerciales"
        constraints = [
            models.CheckConstraint(condition=models.Q(id=1), name="commercial_policy_singleton"),
            models.CheckConstraint(condition=models.Q(default_markup_percentage__gte=0), name="policy_markup_nonnegative"),
            models.CheckConstraint(condition=models.Q(receptionist_sale_limit__gt=0), name="policy_sale_limit_positive"),
            models.CheckConstraint(condition=models.Q(receptionist_max_discount__gte=0), name="policy_discount_nonnegative"),
            models.CheckConstraint(condition=models.Q(minimum_deposit_percentage__gt=0, minimum_deposit_percentage__lte=100), name="policy_deposit_percentage_range"),
        ]

    def __str__(self):
        return "Políticas comerciales"


class Promotion(models.Model):
    class DiscountType(models.TextChoices):
        PERCENTAGE = "PERCENTAGE", "Porcentaje"
        FIXED = "FIXED", "Importe fijo"

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=150)
    discount_type = models.CharField(max_length=20, choices=DiscountType.choices)
    discount_value = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="promotions")

    class Meta:
        db_table = 'content"."promotions'
        verbose_name = "Promoción"
        verbose_name_plural = "Promociones"
        constraints = [
            models.CheckConstraint(condition=models.Q(discount_type__in=["PERCENTAGE", "FIXED"]), name="promotion_discount_type_valid"),
            models.CheckConstraint(condition=models.Q(discount_value__gt=0), name="promotion_discount_positive"),
            models.CheckConstraint(condition=~models.Q(discount_type="PERCENTAGE") | models.Q(discount_value__lte=100), name="promotion_percentage_maximum"),
            models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="promotion_dates_ordered"),
        ]
        indexes = [
            models.Index(fields=["name", "id"], name="promotions_name_order"),
            models.Index(fields=["starts_at", "id"], name="promotions_start_order"),
            models.Index(fields=["ends_at", "id"], name="promotions_end_order"),
            models.Index(fields=["is_active", "starts_at", "ends_at"], name="promotions_validity"),
            GinIndex(fields=["name"], opclasses=["gin_trgm_ops"], name="promotions_name_search"),
        ]

    def __str__(self):
        return self.name
