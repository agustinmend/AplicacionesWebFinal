# Modelo de datos vigente

Extraído de los metadatos de los modelos Django el 16/12/2026, sin consultar filas privadas. El esquema de dominio es `content`; Django administra las migraciones y Flask mapea las mismas tablas con SQLAlchemy. Las tablas propias de Django Admin no forman parte del dominio.

Existen **15 tablas de dominio**. Esta documentación no agrega campos ni tablas. Restricciones, índices y valores permitidos: [modelos Django](../../backend-django/core/models.py) y [migraciones](../../backend-django/core/migrations). Los contratos detallan los campos que cada API puede exponer; el modelo no es una respuesta pública.

## Diagrama entidad-relación

```mermaid
erDiagram
    users {
        BigAutoField id PK
        CharField auth0_sub UK
        CharField full_name
        CharField email
    }
    customers {
        BigAutoField id PK
        OneToOneField user_id FK
        CharField full_name
        CharField phone
        CharField email
        DateTimeField created_at
    }
    product_categories {
        BigAutoField id PK
        CharField name UK
        TextField description
    }
    products {
        BigAutoField id PK
        ForeignKey category_id FK
        CharField name
        TextField description
        CharField brand
        CharField material
        CharField color
        CharField size
        DecimalField cost
        DecimalField sale_price
        CharField image_url
        BooleanField tracks_stock
        BooleanField requires_prescription
        BooleanField requires_manufacturing
        BooleanField is_active
        DateTimeField updated_at
    }
    commercial_policies {
        BigAutoField id PK
        DecimalField default_markup_percentage
        DecimalField receptionist_sale_limit
        DecimalField receptionist_max_discount
        DecimalField minimum_deposit_percentage
        ForeignKey updated_by_id FK
        DateTimeField updated_at
    }
    promotions {
        BigAutoField id PK
        CharField name
        TextField description
        CharField discount_type
        DecimalField discount_value
        DateTimeField starts_at
        DateTimeField ends_at
        BooleanField is_active
        ForeignKey created_by_id FK
    }
    branches {
        BigAutoField id PK
        CharField name
        CharField address
        CharField phone
    }
    inventory {
        BigAutoField id PK
        ForeignKey product_id FK
        ForeignKey branch_id FK
        IntegerField available_quantity
        IntegerField reserved_quantity
        IntegerField defective_quantity
        IntegerField minimum_stock
    }
    inventory_movements {
        BigAutoField id PK
        ForeignKey inventory_id FK
        ForeignKey order_item_id FK
        CharField movement_type
        BooleanField from_reserved
        IntegerField quantity
        DecimalField unit_cost
        TextField reason
        ForeignKey performed_by_id FK
        DateTimeField created_at
    }
    prescriptions {
        BigAutoField id PK
        ForeignKey customer_id FK
        ForeignKey registered_by_id FK
        ForeignKey branch_id FK
        CharField origin
        CharField external_professional
        DateField prescribed_at
        DecimalField right_sphere
        DecimalField right_cylinder
        SmallIntegerField right_axis
        DecimalField right_addition
        DecimalField right_pupillary_distance
        DecimalField left_sphere
        DecimalField left_cylinder
        SmallIntegerField left_axis
        DecimalField left_addition
        DecimalField left_pupillary_distance
    }
    orders {
        BigAutoField id PK
        ForeignKey customer_id FK
        ForeignKey branch_id FK
        ForeignKey created_by_id FK
        ForeignKey promotion_id FK
        CharField order_type
        CharField origin
        CharField status
        DecimalField discount_amount
        TextField discount_reason
        ForeignKey discount_applied_by_id FK
        DecimalField minimum_deposit_percentage
        DecimalField manufacturing_cost
        DateField estimated_delivery_date
        DateTimeField delivered_at
        DateTimeField created_at
    }
    order_items {
        BigAutoField id PK
        ForeignKey order_id FK
        ForeignKey product_id FK
        ForeignKey prescription_id FK
        IntegerField quantity
        DecimalField unit_price
        DecimalField unit_cost
    }
    payments {
        BigAutoField id PK
        ForeignKey order_id FK
        CharField transaction_type
        CharField payment_method
        DecimalField amount
        DateTimeField created_at
    }
    cash_expenses {
        BigAutoField id PK
        ForeignKey branch_id FK
        DecimalField amount
        TextField description
        ForeignKey created_by_id FK
        DateTimeField created_at
    }
    cash_closings {
        BigAutoField id PK
        ForeignKey branch_id FK
        DateField closing_date
        DecimalField opening_amount
        DecimalField cash_income
        DecimalField cash_expenses
        DecimalField cash_refunds
        DecimalField qr_income
        DecimalField qr_refunds
        DecimalField counted_amount
        TextField observations
        ForeignKey closed_by_id FK
        DateTimeField created_at
    }
    users |o--o| customers : user_id
    product_categories ||--o{ products : category_id
    users |o--o{ commercial_policies : updated_by_id
    users ||--o{ promotions : created_by_id
    products ||--o{ inventory : product_id
    branches ||--o{ inventory : branch_id
    inventory ||--o{ inventory_movements : inventory_id
    order_items |o--o{ inventory_movements : order_item_id
    users ||--o{ inventory_movements : performed_by_id
    customers ||--o{ prescriptions : customer_id
    users ||--o{ prescriptions : registered_by_id
    branches ||--o{ prescriptions : branch_id
    customers ||--o{ orders : customer_id
    branches ||--o{ orders : branch_id
    users ||--o{ orders : created_by_id
    promotions |o--o{ orders : promotion_id
    users |o--o{ orders : discount_applied_by_id
    orders ||--o{ order_items : order_id
    products ||--o{ order_items : product_id
    prescriptions |o--o{ order_items : prescription_id
    orders ||--o{ payments : order_id
    branches ||--o{ cash_expenses : branch_id
    users ||--o{ cash_expenses : created_by_id
    branches ||--o{ cash_closings : branch_id
    users ||--o{ cash_closings : closed_by_id
```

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
