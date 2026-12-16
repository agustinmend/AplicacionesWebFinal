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
    description = models.TextField(null=True, blank=True)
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


class Branch(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'content"."branches'
        verbose_name = "Sucursal"
        verbose_name_plural = "Sucursales"

    def __str__(self):
        return self.name


class Inventory(models.Model):
    id = models.BigAutoField(primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="inventories")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="inventories")
    available_quantity = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    reserved_quantity = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    defective_quantity = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    minimum_stock = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        db_table = 'content"."inventory'
        verbose_name = "Existencia"
        verbose_name_plural = "Existencias"
        constraints = [
            models.UniqueConstraint(fields=["product", "branch"], name="inventory_product_branch_unique"),
            models.CheckConstraint(condition=models.Q(available_quantity__gte=0), name="inventory_available_nonnegative"),
            models.CheckConstraint(condition=models.Q(reserved_quantity__gte=0), name="inventory_reserved_nonnegative"),
            models.CheckConstraint(condition=models.Q(defective_quantity__gte=0), name="inventory_defective_nonnegative"),
            models.CheckConstraint(condition=models.Q(minimum_stock__gte=0), name="inventory_minimum_nonnegative"),
        ]
        indexes = [models.Index(fields=["branch", "product"], name="inventory_branch_product")]

    def __str__(self):
        return f"{self.product} - {self.branch}"


class InventoryMovement(models.Model):
    class MovementType(models.TextChoices):
        ENTRY = "ENTRY", "Entrada"
        DEFECT = "DEFECT", "Defecto"
        LOSS = "LOSS", "Pérdida"
        RESERVE = "RESERVE", "Reserva"
        RELEASE = "RELEASE", "Liberación"
        EXIT = "EXIT", "Salida"

    id = models.BigAutoField(primary_key=True)
    inventory = models.ForeignKey(Inventory, on_delete=models.PROTECT, related_name="movements")
    order_item = models.ForeignKey("OrderItem", on_delete=models.PROTECT, related_name="inventory_movements", null=True, blank=True)
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    from_reserved = models.BooleanField(default=False)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    reason = models.TextField(null=True, blank=True)
    performed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="inventory_movements")
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."inventory_movements'
        verbose_name = "Movimiento de inventario"
        verbose_name_plural = "Movimientos de inventario"
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="inventory_movement_positive"),
            models.CheckConstraint(condition=models.Q(unit_cost__gte=0), name="inventory_movement_cost_valid"),
            models.CheckConstraint(condition=models.Q(movement_type__in=["ENTRY", "DEFECT", "LOSS", "RESERVE", "RELEASE", "EXIT"]), name="inventory_movement_type_valid"),
        ]
        indexes = [
            models.Index(fields=["created_at", "id"], name="movements_date_order"),
            models.Index(fields=["inventory", "created_at", "id"], name="movements_inventory_date"),
            models.Index(fields=["movement_type", "created_at", "id"], name="movements_type_date"),
        ]

    def __str__(self):
        return f"{self.movement_type} - {self.quantity}"


class Prescription(models.Model):
    class Origin(models.TextChoices):
        INTERNAL = "INTERNAL", "Interna"
        EXTERNAL = "EXTERNAL", "Externa"

    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="prescriptions")
    registered_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="prescriptions")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="prescriptions")
    origin = models.CharField(max_length=20, choices=Origin.choices)
    external_professional = models.CharField(max_length=150, null=True, blank=True)
    prescribed_at = models.DateField()
    right_sphere = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    right_cylinder = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    right_axis = models.SmallIntegerField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(180)])
    right_addition = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    right_pupillary_distance = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])
    left_sphere = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    left_cylinder = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    left_axis = models.SmallIntegerField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(180)])
    left_addition = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    left_pupillary_distance = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.01"))])

    class Meta:
        db_table = 'content"."prescriptions'
        verbose_name = "Prescripción"
        verbose_name_plural = "Prescripciones"
        constraints = [
            models.CheckConstraint(condition=models.Q(origin__in=["INTERNAL", "EXTERNAL"]), name="prescription_origin_valid"),
            models.CheckConstraint(condition=models.Q(origin="EXTERNAL") | models.Q(external_professional__isnull=True), name="prescription_internal_issuer"),
            models.CheckConstraint(condition=models.Q(right_axis__isnull=True) | models.Q(right_axis__gte=0, right_axis__lte=180), name="prescription_right_axis_valid"),
            models.CheckConstraint(condition=models.Q(left_axis__isnull=True) | models.Q(left_axis__gte=0, left_axis__lte=180), name="prescription_left_axis_valid"),
            models.CheckConstraint(condition=models.Q(right_pupillary_distance__isnull=True) | models.Q(right_pupillary_distance__gt=0), name="prescription_right_pd_positive"),
            models.CheckConstraint(condition=models.Q(left_pupillary_distance__isnull=True) | models.Q(left_pupillary_distance__gt=0), name="prescription_left_pd_positive"),
            models.CheckConstraint(condition=(
                models.Q(right_sphere__isnull=False) | models.Q(right_cylinder__isnull=False) | models.Q(right_axis__isnull=False)
                | models.Q(right_addition__isnull=False) | models.Q(right_pupillary_distance__isnull=False)
                | models.Q(left_sphere__isnull=False) | models.Q(left_cylinder__isnull=False) | models.Q(left_axis__isnull=False)
                | models.Q(left_addition__isnull=False) | models.Q(left_pupillary_distance__isnull=False)
            ), name="prescription_has_measurement"),
        ]
        indexes = [
            models.Index(fields=["customer", "prescribed_at", "id"], name="prescriptions_customer_date"),
            models.Index(fields=["prescribed_at", "id"], name="prescriptions_date_order"),
            models.Index(fields=["branch", "prescribed_at", "id"], name="prescriptions_branch_date"),
            models.Index(fields=["origin", "prescribed_at", "id"], name="prescriptions_origin_date"),
        ]

    def __str__(self):
        return f"{self.origin} - {self.prescribed_at}"


class Order(models.Model):
    class OrderType(models.TextChoices):
        DIRECT = "DIRECT", "Venta directa"
        CUSTOM = "CUSTOM", "Pedido personalizado"

    class Origin(models.TextChoices):
        IN_STORE = "IN_STORE", "Presencial"
        ONLINE = "ONLINE", "En línea"

    class Status(models.TextChoices):
        PENDING_REVIEW = "PENDING_REVIEW", "Pendiente de revisión"
        REGISTERED = "REGISTERED", "Registrado"
        CONFIRMED = "CONFIRMED", "Confirmado"
        IN_MANUFACTURING = "IN_MANUFACTURING", "En fabricación"
        READY = "READY", "Listo"
        DELIVERED = "DELIVERED", "Entregado"
        CANCELLED = "CANCELLED", "Cancelado"
        REJECTED = "REJECTED", "Rechazado"

    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="orders")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="orders")
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_orders")
    promotion = models.ForeignKey(Promotion, on_delete=models.PROTECT, related_name="orders", null=True, blank=True)
    order_type = models.CharField(max_length=20, choices=OrderType.choices)
    origin = models.CharField(max_length=20, choices=Origin.choices)
    status = models.CharField(max_length=30, choices=Status.choices)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    discount_reason = models.TextField(null=True, blank=True)
    discount_applied_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="discounted_orders", null=True, blank=True)
    minimum_deposit_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    manufacturing_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    estimated_delivery_date = models.DateField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."orders'
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        constraints = [
            models.CheckConstraint(condition=models.Q(order_type__in=["DIRECT", "CUSTOM"]), name="order_type_valid"),
            models.CheckConstraint(condition=models.Q(origin__in=["IN_STORE", "ONLINE"]), name="order_origin_valid"),
            models.CheckConstraint(condition=models.Q(status__in=["PENDING_REVIEW", "REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY", "DELIVERED", "CANCELLED", "REJECTED"]), name="order_status_valid"),
            models.CheckConstraint(condition=models.Q(discount_amount__gte=0), name="order_discount_nonnegative"),
            models.CheckConstraint(condition=models.Q(manufacturing_cost__gte=0), name="order_manufacturing_nonnegative"),
            models.CheckConstraint(condition=models.Q(minimum_deposit_percentage__gt=0, minimum_deposit_percentage__lte=100), name="order_deposit_percentage_valid"),
        ]
        indexes = [
            models.Index(fields=["created_at", "id"], name="orders_date_order"),
            models.Index(fields=["customer", "created_at", "id"], name="orders_customer_date"),
            models.Index(fields=["branch", "status", "created_at", "id"], name="orders_branch_status_date"),
            models.Index(fields=["estimated_delivery_date", "id"], name="orders_delivery_order"),
        ]

    def __str__(self):
        return f"Pedido {self.id} - {self.status}"


class OrderItem(models.Model):
    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    prescription = models.ForeignKey(Prescription, on_delete=models.PROTECT, related_name="order_items", null=True, blank=True)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'content"."order_items'
        verbose_name = "Detalle de pedido"
        verbose_name_plural = "Detalles de pedidos"
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=0), name="order_item_quantity_nonnegative"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="order_item_price_nonnegative"),
            models.CheckConstraint(condition=models.Q(unit_cost__gte=0), name="order_item_cost_nonnegative"),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product}"


class Payment(models.Model):
    class TransactionType(models.TextChoices):
        PAYMENT = "PAYMENT", "Pago"
        REFUND = "REFUND", "Reembolso"

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Efectivo"
        QR = "QR", "QR"

    id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."payments'
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        constraints = [
            models.CheckConstraint(condition=models.Q(transaction_type__in=["PAYMENT", "REFUND"]), name="payment_transaction_type_valid"),
            models.CheckConstraint(condition=models.Q(payment_method__in=["CASH", "QR"]), name="payment_method_valid"),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_positive"),
        ]
        indexes = [
            models.Index(fields=["order", "created_at", "id"], name="payments_order_date"),
            models.Index(fields=["created_at", "id"], name="payments_date_order"),
        ]

    def __str__(self):
        return f"{self.transaction_type} {self.amount} - Pedido {self.order_id}"


class CashExpense(models.Model):
    id = models.BigAutoField(primary_key=True)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="cash_expenses")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    description = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="cash_expenses")
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."cash_expenses'
        verbose_name = "Egreso de caja"
        verbose_name_plural = "Egresos de caja"
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="cash_expense_amount_positive")]
        indexes = [
            models.Index(fields=["branch", "created_at", "id"], name="cash_expenses_branch_date"),
            models.Index(fields=["created_at", "id"], name="cash_expenses_date_order"),
        ]

    def __str__(self):
        return self.description


class CashClosing(models.Model):
    id = models.BigAutoField(primary_key=True)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="cash_closings")
    closing_date = models.DateField()
    opening_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    cash_income = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    cash_expenses = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    cash_refunds = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    qr_income = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    qr_refunds = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    counted_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    observations = models.TextField(null=True, blank=True)
    closed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="cash_closings")
    created_at = models.DateTimeField(db_default=Now(), editable=False)

    class Meta:
        db_table = 'content"."cash_closings'
        verbose_name = "Cierre de caja"
        verbose_name_plural = "Cierres de caja"
        constraints = [
            models.UniqueConstraint(fields=["branch", "closing_date"], name="cash_closing_branch_date"),
            models.CheckConstraint(condition=models.Q(opening_amount__gte=0, cash_income__gte=0, cash_expenses__gte=0,
                cash_refunds__gte=0, qr_income__gte=0, qr_refunds__gte=0, counted_amount__gte=0), name="cash_closing_amounts_nonnegative"),
        ]
        indexes = [models.Index(fields=["closing_date", "id"], name="cash_closings_date_order")]

    def __str__(self):
        return f"Cierre {self.branch_id} - {self.closing_date}"
