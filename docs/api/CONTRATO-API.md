# Inventario de rutas y contratos API

Rutas extraídas de los decoradores Flask el 16/12/2026. Son rutas internas: en desarrollo el navegador accede mediante `http://localhost/flask` + ruta. Django se accede por `http://localhost/django` + ruta. No hay puertos directos publicados para las API.

## Convenciones

JSON; autenticación Bearer con Access Token, nunca ID Token. `requires_auth` valida firma RS256, emisor, audiencia, expiración y todos los permisos requeridos. 200 consulta/operación; 201 creación; 400 entrada inválida; 401 token ausente/inválido; 403 permiso/propiedad; 404 recurso/ruta; 405 método; 409 stock/estado/concurrencia; 422 regla de negocio; 503 PostgreSQL/Auth0 no disponible. No convertir un 503 de Auth0 en un permiso concedido.

Listado: `items` y `pagination` (`page`, `limit`, `total`, `total_pages`); cada contrato indica sus filtros admitidos. Importes serializados como decimales, sin aceptar costos/totales del navegador. Los serializadores controlan la exposición de costos y datos clínicos. El formato específico de error se conserva en los handlers de cada backend; consultar el contrato del módulo para `code`, mensaje y campos.

## Flask

| Método | Ruta interna | Permisos del decorador |
|---|---|---|
| GET | `/api/auth/me` | Autenticación; ver permisos condicionales |
| GET | `/api/catalog/products` | Público |
| GET | `/api/catalog/products/<int:product_id>` | Público |
| GET | `/api/catalog/categories` | Público |
| GET | `/api/catalog/branches` | Público |
| GET | `/api/catalog/promotions` | Público |
| GET | `/api/commercial-policies` | read:policies |
| PUT | `/api/commercial-policies` | update:policies |
| GET | `/api/customers` | read:customers |
| GET | `/api/customers/<int:customer_id>` | read:customers |
| POST | `/api/customers` | create:customers |
| PUT | `/api/customers/<int:customer_id>` | update:customers |
| GET | `/api/health` | Público |
| GET | `/api/branches` | read:inventory |
| GET | `/api/inventory` | read:inventory |
| GET | `/api/inventory/<int:inventory_id>` | read:inventory |
| GET | `/api/inventory/movements` | create:inventory-movements |
| POST | `/api/inventory/entries` | create:inventory-movements |
| POST | `/api/inventory/adjustments` | create:inventory-movements |
| PUT | `/api/inventory/minimum-stock` | update:inventory |
| GET | `/api/orders` | read:orders |
| GET | `/api/orders/<int:order_id>` | read:orders |
| POST | `/api/orders` | create:orders |
| PUT | `/api/orders/<int:order_id>` | update:orders |
| POST | `/api/orders/quote` | Autenticación; ver permisos condicionales |
| GET | `/api/orders/customer-prescriptions` | Autenticación; ver permisos condicionales |
| POST | `/api/orders/<int:order_id>/accept` | review:orders |
| POST | `/api/orders/<int:order_id>/reject` | review:orders |
| POST | `/api/orders/<int:order_id>/review-quote` | review:orders |
| POST | `/api/orders/<int:order_id>/manufacturing/start` | manufacture:orders |
| POST | `/api/orders/<int:order_id>/manufacturing/complete` | manufacture:orders |
| POST | `/api/orders/<int:order_id>/deliver` | deliver:orders |
| GET | `/api/orders/<int:order_id>/cancellation-preview` | cancel:orders |
| POST | `/api/orders/<int:order_id>/cancel` | cancel:orders |
| GET | `/api/orders/<int:order_id>/payments` | read:payments |
| POST | `/api/orders/<int:order_id>/payments` | create:payments |
| GET | `/api/orders/<int:order_id>/refund-summary` | create:refunds |
| POST | `/api/orders/<int:order_id>/refunds` | create:refunds |
| GET | `/api/me/prescriptions` | read:own-prescriptions |
| GET | `/api/me/prescriptions/<int:prescription_id>` | read:own-prescriptions |
| GET | `/api/me/orders` | read:own-orders |
| GET | `/api/me/orders/<int:order_id>` | read:own-orders |
| POST | `/api/me/orders` | create:own-orders |
| GET | `/api/prescriptions` | read:prescriptions |
| GET | `/api/prescriptions/<int:prescription_id>` | read:prescriptions |
| POST | `/api/prescriptions` | create:prescriptions |
| GET | `/api/product-categories` | read:products |
| GET | `/api/products` | read:products |
| GET | `/api/products/<int:product_id>` | read:products |
| POST | `/api/products` | create:products, update:prices |
| PUT | `/api/products/<int:product_id>` | update:products |
| PATCH | `/api/products/<int:product_id>/status` | update:products |
| POST | `/api/products/calculate-price` | update:prices, read:costs |
| GET | `/api/promotions` | read:promotions |
| GET | `/api/promotions/<int:promotion_id>` | read:promotions |
| POST | `/api/promotions` | create:promotions |
| PUT | `/api/promotions/<int:promotion_id>` | update:promotions |
| PATCH | `/api/promotions/<int:promotion_id>/status` | update:promotions |

Los cálculos y referencias comerciales que combinan permisos invocan funciones también decoradas; consultar `backend-flask/app/api/orders.py`. El permiso de revisión no autoriza descuentos por sí solo.

## Django

Fuente de rutas exactas: [config/urls.py](../../backend-django/config/urls.py). La API de caja utiliza `read:cash`, `create:cash-expenses` y `create:cash-closings`; los tres reportes requieren `read:profits`, `read:inventory-report` y `read:financial-report`, respectivamente. `/api/auth/me` requiere autenticación y `/api/health` es público.

## Entradas, salidas y ejemplos por módulo

| Contrato | Contenido |
|---|---|
| [Reportes administrativos — SPEC-011](administrative-reports.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Cancelaciones y reembolsos — SPEC-009](cancellations-refunds.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Caja — SPEC-010, Django REST Framework](cash-management.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Catálogo y portal — SPEC-012](customer-portal.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [API de clientes — HU-01](customers.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [API de inventario — SPEC-005](inventory.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Pedidos y descuentos — SPEC-007](orders.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Pagos, fabricación y entrega — SPEC-008](payments-manufacturing-delivery.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [Prescripciones — SPEC-006](prescriptions.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [API de productos, precios y políticas comerciales](products-pricing-policies.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |
| [API de promociones — HU-11](promotions.md) | Endpoints, campos aceptados/devueltos, errores y restricciones del módulo |

## Diagnóstico de identidad

`GET /api/auth/me`: sin entrada JSON; Bearer obligatorio. Devuelve la misma identidad local (`id`, `full_name`, `email`) y claims de roles/permisos del token; solo identidad se persiste. Responde 401/503 según validación/proveedor. El frontend compara la identidad de ambos backends. `GET /api/health` comprueba el backend y PostgreSQL; no contiene credenciales.

Graduaciones utiliza el catálogo público `/api/catalog/branches` para las opciones del formulario, sin exigir `read:inventory`. El POST clínico sigue protegido por `create:prescriptions`.
