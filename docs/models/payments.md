# Payments — SPEC-008

Única tabla nueva: `content.payments`. Migración Django 0011_create_payments,
dependiente de 0010_create_orders_and_items. SQLAlchemy mapea la tabla compartida.

| Campo | Tipo PostgreSQL | Restricción |
|---|---|---|
| id | BIGINT | PK autogenerada |
| order_id | BIGINT | FK orders, PROTECT en Django |
| transaction_type | VARCHAR(20) | PAYMENT o REFUND |
| payment_method | VARCHAR(20) | CASH o QR |
| amount | NUMERIC(12,2) | >0 |
| created_at | TIMESTAMPTZ | Fecha del servidor |

Son exactamente seis columnas. CHECK valida tipo, método e importe positivo;
el servicio valida además que el importe sea finito y no haya sobrepago. El índice
(order_id,created_at,id), junto al índice de FK, soporta historial paginado y
agregaciones por pedido. No se generaron 100.000 transacciones definitivas.

SPEC-009 reutiliza REFUND para devoluciones autorizadas de pedidos cancelados,
sin cambios de esquema ni migraciones nuevas. Los pagos son inmutables desde
esta API. No hay agrupadores de pagos mixtos: cada componente es una fila y el
conjunto se registra en una sola transacción.

No se añaden actor, comprobante, verificador, estado de pago o datos bancarios.
orders conserva sus 16 campos: se usan manufacturing_cost y delivered_at ya
aprobados, sin manufacturing_started_at. Inventario no recibe nuevas columnas.
Los importes y las cantidades pendientes se calculan; no se guardan snapshots
o tablas adicionales. No se incorporaron dependencias ni variables de entorno.

La salida histórica por detalle queda en inventory_movements, con EXIT,
from_reserved=true, order_item_id, cantidad, costo histórico y actor local. El costo
externo de fabricación no se agrega a unit_cost: permanece como total separado
en orders para el futuro cálculo RN-16.

La cancelación reutiliza CANCELLED y genera RELEASE por reservas utilizables;
REFUND conserva importe positivo, CASH/QR y fecha del servidor. Los máximos,
costos de materiales e importes netos se calculan desde PAYMENT/REFUND y EXIT
históricos, sin snapshots ni columnas adicionales. No se añaden motivos, fechas
de fabricación/cancelación, responsables de reembolso o historial de estados.
