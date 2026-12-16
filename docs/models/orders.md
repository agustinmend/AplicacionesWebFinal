# Modelo comercial — SPEC-007

Migración Django `0010_create_orders_and_items`, dependiente de 0009. Crea dos
tablas y agrega una FK nullable a inventory_movements, dentro del esquema content.
SQLAlchemy mapea las mismas tablas. No crea tablas ni ejecuta migraciones.

| orders: 16 campos | Tipo / condición |
|---|---|
| id | BIGINT PK |
| customer_id | BIGINT FK customers |
| branch_id | BIGINT FK branches |
| created_by_id | BIGINT FK users |
| promotion_id | BIGINT FK promotions, NULL |
| order_type | VARCHAR(20), DIRECT/CUSTOM |
| origin | VARCHAR(20), IN_STORE/ONLINE |
| status | VARCHAR(30), ocho estados aprobados |
| discount_amount | NUMERIC(12,2), >=0, default 0 |
| discount_reason | TEXT, NULL |
| discount_applied_by_id | BIGINT FK users, NULL |
| minimum_deposit_percentage | NUMERIC(5,2), >0 y <=100 |
| manufacturing_cost | NUMERIC(12,2), >=0, default 0 |
| estimated_delivery_date | DATE, NULL |
| delivered_at | TIMESTAMPTZ, NULL |
| created_at | TIMESTAMPTZ obligatorio |

| order_items: 7 campos | Tipo / condición |
|---|---|
| id | BIGINT PK |
| order_id | BIGINT FK orders |
| product_id | BIGINT FK products |
| prescription_id | BIGINT FK prescriptions, NULL |
| quantity | INTEGER >=0 |
| unit_price | NUMERIC(12,2) >=0 |
| unit_cost | NUMERIC(12,2) >=0 |

inventory_movements agrega **order_item_id**, BIGINT FK order_items, NULL para
los movimientos previos y movimientos independientes. RESERVE/RELEASE comerciales
registran esta referencia y el costo histórico del detalle. RELEASE usa
from_reserved=true. La API de movimientos también expone order_item_id.

Todas las FK nuevas usan PROTECT en Django. No se eliminan detalles históricos.
Los retirados quedan en cero y no participan en importes ni reservas activas.
No hay restricción de producto único por pedido: pueden existir varios detalles
del mismo producto con diferentes prescripciones. El servicio valida la demanda
combinada contra la existencia bloqueada.

Índices: (created_at,id), (customer_id,created_at,id),
(branch_id,status,created_at,id), (estimated_delivery_date,id), más los índices
de FK generados por Django, incluido order_item_id en los movimientos. Son una
preparación para consultas paginadas; no se presenta un benchmark de 100.000 filas.

No se agregaron subtotal, total, saldo, ganancia, anticipo calculado ni
manufacturing_started_at. Los importes se calculan con Decimal; el porcentaje,
precios, costos y descuento aplicado son históricos. No se crearon payments,
quotations, tablas de estados o snapshots adicionales.

SPEC-008 añadió payments mediante 0011. SPEC-009 no modifica este modelo: reutiliza
CANCELLED, REFUND, las referencias order_item_id y los tipos de movimientos existentes.
No crea migraciones, tablas ni campos. maximum_refundable y los saldos se calculan;
un CANCELLED conserva el total histórico, pero su saldo exigible es cero.

SPEC-012 reutiliza sin cambios de estructura origin=ONLINE y PENDING_REVIEW/REJECTED.
La solicitud fija cliente/creador autenticados, precio/costo preliminar del catálogo,
descuento cero y referencias de descuento NULL. No crea reservas ni pagos.
Al aceptar se revalidan precios/costos y porcentaje de anticipo vigentes; desde esa
aceptación quedan históricos como en el flujo presencial. REJECTED conserva sus
detalles/importes de referencia y tiene saldo exigible cero. No se añaden fechas de
revisión, motivos de rechazo, tablas de solicitudes, carritos o snapshots de texto.
Las características descriptivas mostradas al cliente provienen del producto actual;
los precios/costos sí se conservan en order_items, conforme al modelo aprobado.
