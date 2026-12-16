# API de inventario — SPEC-005

Flask, PostgreSQL/content. Se reutiliza Authorization: Bearer y requires_auth.
Los permisos proceden del Access Token validado; no hay roles locales ni permisos
enviados en el cuerpo. No hay CRUD genérico de cantidades o sucursales.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/branches | read:inventory |
| GET | /api/inventory | read:inventory |
| GET | /api/inventory/{id} | read:inventory |
| GET | /api/inventory/movements | create:inventory-movements |
| POST | /api/inventory/entries | create:inventory-movements |
| POST | /api/inventory/adjustments | create:inventory-movements |
| PUT | /api/inventory/minimum-stock | update:inventory |

Costos unitarios y totales de movimientos solo se serializan con read:costs,
también en las respuestas de escritura. Inventario no expone costos comerciales.
El catálogo de productos y categorías usado por los formularios requiere el
read:products existente. No se añadieron permisos nuevos ni se modificó Auth0.

## Entradas y ajustes

```json
{"product_id":15,"branch_id":1,"quantity":20,"defective_quantity":3,"unit_cost":"45.00"}
```

POST entries crea o bloquea la fila producto/sucursal y devuelve 201:
`{"inventory": {...}, "movements": [...]}`. Recibir 20 con 3 defectuosas incrementa
disponible en 17 y defectuoso en 3, con ENTRY de 20 y DEFECT de 3 en una transacción.
Ambos movimientos guardan el costo recibido. defective_quantity omitido es cero.
El producto conserva su costo y precio comercial.

```json
{"product_id":15,"branch_id":1,"movement_type":"LOSS","quantity":2,"reason":"Unidades perdidas"}
```

POST adjustments admite solo DEFECT o LOSS y devuelve el mismo contrato con 201.
Ambos descuentan disponible; solo DEFECT incrementa defectuoso. El motivo no vacío
es obligatorio y el costo se toma del producto dentro de la transacción.
Unidades reservadas no se modifican. No se acepta unit_cost en este cuerpo.

El responsable se obtiene de la identidad autenticada. performed_by_id,
created_at, from_reserved y cantidades directas no son campos editables.
from_reserved es siempre false en estas operaciones. No se pueden registrar
RESERVE, RELEASE o EXIT desde estos endpoints.

## Mínimo

```json
{"product_id":15,"branch_id":1,"minimum_stock":10}
```

PUT crea o bloquea el inventario y devuelve el objeto con 200. No cambia cantidades
reales ni genera movimientos. Solo admite un entero no negativo. Una fila requiere
reposición si available_quantity <= minimum_stock, incluido el caso 0 <= 0.
is_low_stock se calcula al consultar; no es una columna persistida.

## Respuestas y consultas

Inventario entrega id, product_id/product_name, category_id/category_name,
branch_id/branch_name, available_quantity, reserved_quantity, defective_quantity,
minimum_stock e is_low_stock. Son contadores separados: disponible ya excluye
reservado y defectuoso; no deben restarse por segunda vez. Las pérdidas se
conservan en movimientos, sin contador adicional.

Movimientos entrega id, inventory_id, product_id/product_name,
branch_id/branch_name, movement_type, from_reserved, quantity, reason,
performed_by_id y created_at UTC. Con read:costs añade unit_cost y total_cost,
calculado como quantity × unit_cost con Decimal; no se guarda una columna total.

Ambas listas usan items y pagination (page, limit, total, total_pages).

| Consulta de inventario | Contrato |
|---|---|
| search | Nombre parcial de producto, ILIKE con % y _ literales |
| branch_id/category_id | Identificador opcional |
| low_stock | true/false, condición dinámica comparada en SQL |
| sort_by | product_name, branch_name, available_quantity, reserved_quantity, defective_quantity, minimum_stock |
| sort_order | asc/desc; predeterminado asc |
| page/limit | Predeterminados 1/20; limit máximo 100; page entero positivo de hasta nueve dígitos |

Lectores sin create:inventory-movements/update:inventory solo consultan productos
activos; el detalle de un inventario asociado a un producto inactivo devuelve 404.
Los gestores con read:inventory pueden consultar también inactivos.

Movimientos admite product_id, branch_id, movement_type, starts_at, ends_at y
paginación. starts_at está incluido y ends_at excluido, ambos ISO 8601 con zona.
sort_by admite created_at, quantity o movement_type, nunca costos; sort_order
predeterminado desc. Se usa id como desempate estable. Los tipos futuros pueden
filtrarse, pero aún no hay operaciones que los creen.

## Existencias desde productos — HU-05

GET /api/products y /api/products/{id} admiten branch_id opcional. Con ese parámetro
añaden `"availability":{"branch_id":1,"available_quantity":0}`. Cero significa
producto con control de stock sin existencias en esa sucursal; null significa
que no controla stock. Sin branch_id se conserva la respuesta anterior.
La disponibilidad se obtiene agrupada para la página, sin una consulta por fila.
GET products admite también tracks_stock=true/false para el selector paginado.
No se duplicó el listado comercial y no se exponen costos a recepción.

## Integridad y errores

Los servicios controlan BEGIN/COMMIT/ROLLBACK. Los repositorios de inventario no
hacen commits parciales. Se bloquea el producto en lectura compartida para mantener
coherentes costo/tracks_stock, y la fila de inventario con SELECT FOR UPDATE.
INSERT ON CONFLICT DO NOTHING más la unicidad producto/sucursal resuelven primeras
entradas simultáneas; después se relee y bloquea la misma fila.

| HTTP | Situación |
|---|---|
| 400 | Campos, identificadores, costos o filtros inválidos; tipo de movimiento no permitido |
| 401/403 | Token inválido/ausente o permiso ausente |
| 404 | Producto, sucursal o inventario inexistente/fuera del alcance de consulta |
| 409 | Cantidad superior al disponible |
| 422 | Cantidad/mínimo inválido o producto sin control de stock |
| 500/503 | Fallo inesperado/base; la transacción se revierte |

Los errores conservan error.code/message y fields cuando corresponde. Las
cantidades están limitadas al INTEGER de PostgreSQL (0 a 2147483647, o desde 1
para movimientos). Los importes usan Decimal y el redondeo monetario existente.

**Límite de idempotencia:** no hay clave de solicitud aprobada. Una operación no
duplica sus propios efectos, pero reenviar el mismo POST es una nueva operación;
no se inventó una deduplicación que pudiera rechazar entregas legítimas iguales.
La interfaz evita doble envío mientras hay una solicitud pendiente. Idempotencia
durable de reintentos queda pendiente de contrato/modelo aprobado.
