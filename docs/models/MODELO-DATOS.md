# Modelo de datos vigente

Extraído de los metadatos de los modelos Django el 16/12/2026, sin consultar filas privadas. El esquema de dominio es `content`; Django administra las migraciones y Flask mapea las mismas tablas con SQLAlchemy. Las tablas propias de Django Admin no forman parte del dominio.

Existen **15 tablas de dominio**. Esta documentación no agrega campos ni tablas. Restricciones, índices y valores permitidos: [modelos Django](../../backend-django/core/models.py) y [migraciones](../../backend-django/core/migrations). Los contratos detallan los campos que cada API puede exponer; el modelo no es una respuesta pública.

## Diagrama entidad-relación

![Modelo de datos completo](../diagrams/modelo-datos.svg)

[Fuente Mermaid](../diagrams/modelo-datos.mmd) · [Imagen PNG](../diagrams/modelo-datos.png) · [Leyenda y explicación](../diagrams/README.md#8-modelo-de-datos).

## Diccionario de campos

### content.users (4 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| auth0_sub | CharField | No | Única |
| full_name | CharField | No | — |
| email | CharField | Sí | — |

### content.customers (6 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| user_id | OneToOneField | Sí | content.users |
| full_name | CharField | No | — |
| phone | CharField | No | — |
| email | CharField | Sí | — |
| created_at | DateTimeField | No | — |

### content.product_categories (3 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| name | CharField | No | Única |
| description | TextField | Sí | — |

### content.products (16 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| category_id | ForeignKey | No | content.product_categories |
| name | CharField | No | — |
| description | TextField | Sí | — |
| brand | CharField | Sí | — |
| material | CharField | Sí | — |
| color | CharField | Sí | — |
| size | CharField | Sí | — |
| cost | DecimalField | No | — |
| sale_price | DecimalField | No | — |
| image_url | CharField | Sí | — |
| tracks_stock | BooleanField | No | — |
| requires_prescription | BooleanField | No | — |
| requires_manufacturing | BooleanField | No | — |
| is_active | BooleanField | No | — |
| updated_at | DateTimeField | No | — |

### content.commercial_policies (7 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| default_markup_percentage | DecimalField | No | — |
| receptionist_sale_limit | DecimalField | No | — |
| receptionist_max_discount | DecimalField | No | — |
| minimum_deposit_percentage | DecimalField | No | — |
| updated_by_id | ForeignKey | Sí | content.users |
| updated_at | DateTimeField | No | — |

### content.promotions (9 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| name | CharField | No | — |
| description | TextField | Sí | — |
| discount_type | CharField | No | — |
| discount_value | DecimalField | No | — |
| starts_at | DateTimeField | No | — |
| ends_at | DateTimeField | No | — |
| is_active | BooleanField | No | — |
| created_by_id | ForeignKey | No | content.users |

### content.branches (4 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| name | CharField | No | — |
| address | CharField | No | — |
| phone | CharField | Sí | — |

### content.inventory (7 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| product_id | ForeignKey | No | content.products |
| branch_id | ForeignKey | No | content.branches |
| available_quantity | IntegerField | No | — |
| reserved_quantity | IntegerField | No | — |
| defective_quantity | IntegerField | No | — |
| minimum_stock | IntegerField | No | — |

### content.inventory_movements (10 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| inventory_id | ForeignKey | No | content.inventory |
| order_item_id | ForeignKey | Sí | content.order_items |
| movement_type | CharField | No | — |
| from_reserved | BooleanField | No | — |
| quantity | IntegerField | No | — |
| unit_cost | DecimalField | No | — |
| reason | TextField | Sí | — |
| performed_by_id | ForeignKey | No | content.users |
| created_at | DateTimeField | No | — |

### content.prescriptions (17 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| customer_id | ForeignKey | No | content.customers |
| registered_by_id | ForeignKey | No | content.users |
| branch_id | ForeignKey | No | content.branches |
| origin | CharField | No | — |
| external_professional | CharField | Sí | — |
| prescribed_at | DateField | No | — |
| right_sphere | DecimalField | Sí | — |
| right_cylinder | DecimalField | Sí | — |
| right_axis | SmallIntegerField | Sí | — |
| right_addition | DecimalField | Sí | — |
| right_pupillary_distance | DecimalField | Sí | — |
| left_sphere | DecimalField | Sí | — |
| left_cylinder | DecimalField | Sí | — |
| left_axis | SmallIntegerField | Sí | — |
| left_addition | DecimalField | Sí | — |
| left_pupillary_distance | DecimalField | Sí | — |

### content.orders (16 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| customer_id | ForeignKey | No | content.customers |
| branch_id | ForeignKey | No | content.branches |
| created_by_id | ForeignKey | No | content.users |
| promotion_id | ForeignKey | Sí | content.promotions |
| order_type | CharField | No | — |
| origin | CharField | No | — |
| status | CharField | No | — |
| discount_amount | DecimalField | No | — |
| discount_reason | TextField | Sí | — |
| discount_applied_by_id | ForeignKey | Sí | content.users |
| minimum_deposit_percentage | DecimalField | No | — |
| manufacturing_cost | DecimalField | No | — |
| estimated_delivery_date | DateField | Sí | — |
| delivered_at | DateTimeField | Sí | — |
| created_at | DateTimeField | No | — |

### content.order_items (7 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| order_id | ForeignKey | No | content.orders |
| product_id | ForeignKey | No | content.products |
| prescription_id | ForeignKey | Sí | content.prescriptions |
| quantity | IntegerField | No | — |
| unit_price | DecimalField | No | — |
| unit_cost | DecimalField | No | — |

### content.payments (6 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| order_id | ForeignKey | No | content.orders |
| transaction_type | CharField | No | — |
| payment_method | CharField | No | — |
| amount | DecimalField | No | — |
| created_at | DateTimeField | No | — |

### content.cash_expenses (6 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| branch_id | ForeignKey | No | content.branches |
| amount | DecimalField | No | — |
| description | TextField | No | — |
| created_by_id | ForeignKey | No | content.users |
| created_at | DateTimeField | No | — |

### content.cash_closings (13 campos)

| Columna | Tipo Django | Nulo | Clave / relación |
|---|---|---|---|
| id | BigAutoField | No | PK |
| branch_id | ForeignKey | No | content.branches |
| closing_date | DateField | No | — |
| opening_amount | DecimalField | No | — |
| cash_income | DecimalField | No | — |
| cash_expenses | DecimalField | No | — |
| cash_refunds | DecimalField | No | — |
| qr_income | DecimalField | No | — |
| qr_refunds | DecimalField | No | — |
| counted_amount | DecimalField | No | — |
| observations | TextField | Sí | — |
| closed_by_id | ForeignKey | No | content.users |
| created_at | DateTimeField | No | — |
