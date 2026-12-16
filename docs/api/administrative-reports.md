# Reportes administrativos — SPEC-011

API Django, puerto 8000. Mismo Access Token de Auth0 que Flask; permisos del claim
permissions validado mediante requires_auth. Los permisos operativos no conceden
acceso a estos reportes y no se utiliza una asignación local de roles.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/reports/profits | read:profits |
| GET | /api/reports/profits/details | read:profits |
| GET | /api/reports/inventory | read:inventory-report |
| GET | /api/reports/inventory/details | read:inventory-report |
| GET | /api/reports/inventory/movements | read:inventory-report |
| GET | /api/reports/financial | read:financial-report |
| GET | /api/reports/financial/details | read:financial-report |
| GET | /api/reports/financial/closings/{id} | read:financial-report |

Las dos rutas auxiliares cubren el historial completo de inventario de HU-69 y el
detalle original de cierres de HU-70, sin exigir permisos de módulos operativos.
No se ofrecen escrituras, HTTP entre backends ni exportaciones adicionales.

## Filtros y formato común

branch_id opcional; omitido consolida sucursales. date_from/date_to son fechas
AAAA-MM-DD inclusivas en America/La_Paz, convertidas a [inicio, siguiente día) UTC.
Se valida existencia de referencias, fechas y orden del período, sin límites de
duración arbitrarios. date_to=9999-12-31 se rechaza porque su límite exclusivo no
es representable. No se aplican fechas a las existencias actuales.

Los detalles devuelven `{items, pagination}`; pagination tiene page, limit, total,
total_pages. page=1, limit=20 por defecto, máximo 100. search, filtros, orden y
paginación se resuelven en PostgreSQL. Los indicadores no se calculan sobre items.
Importes: cadenas de dos decimales; cantidades: enteros; margen no aplicable: null.

Cada resumen incorpora branches (id/name). Inventario añade categories (id/name).
No se cargan catálogos completos de productos ni se crean rutas de selección extra.

## Utilidades

GET /profits devuelve:

- delivered: count, subtotal, discount_amount, commercial_total, paid_amount,
  refunded_amount, net_revenue, recognized_cost, manufacturing_cost, result,
  profit_margin_percentage.
- cancelled: los anteriores, maximum_refundable y potential_refund_count.
- active: count, commercial_total, paid_amount, refunded_amount, net_revenue.
- inventory_losses: defect_cost, loss_cost, included_in_delivered_cost,
  not_in_delivered_cost.
- cash_expenses: egresos monetarios del período, separados del resultado comercial.

Entregados se filtran por delivered_at, usando todos sus pagos/reembolsos, aunque
se registraran fuera del período. Los entregados sin delivered_at no se ubican
arbitrariamente en otra fecha y quedan fuera de este conjunto.

Cancelados se filtran por **created_at del pedido**, no por fecha de cancelación.
No existe cancelled_at/historial de estados; no se infiere desde movimientos o pagos.
El resultado puede variar con devoluciones posteriores y se presenta separado.
Activos se filtran por registro y comprenden PENDING_REVIEW/REGISTERED/CONFIRMED/
IN_MANUFACTURING/READY. Sus importes netos son anticipos de esa cohorte, no utilidad.

Fórmulas centrales RN-16:

```text
net_revenue = PAYMENT completos del pedido − REFUND completos del pedido
commercial_total = Σ(detalles activos.quantity × unit_price) − discount_amount
resultado entregado = net_revenue − Σ(detalles activos.quantity × unit_cost) − manufacturing_cost
resultado cancelado = net_revenue − Σ(EXIT propios desde reservas.quantity × unit_cost) − manufacturing_cost
margen = resultado / net_revenue × 100, solo si net_revenue > 0
máximo reembolsable cancelado = max(0, net_revenue − costo material EXIT)
```

Descuentos informativos: no se deducen de nuevo del dinero recibido. No se suman
EXIT a los costos ya incluidos en detalles entregados. No se reconoce como pérdida
el material recuperado mediante RELEASE. No se usan costos actuales del catálogo.
El máximo se limita por pedido antes de sumarlo, sin compensar pedidos sin máximo
con otros que aún permiten devolución; no descuenta manufacturing_cost, según RN-06.

DEFECT/LOSS se muestran por fecha de movimiento, con costos históricos. Se identifica
el costo ligado a detalles activos de pedidos entregados como ya incluido; el resto
se muestra separado. No se resta indiscriminadamente junto con egresos para fabricar
una utilidad contable exacta. La clasificación contable de CashExpense no existe.

search en utilidades busca pedido/sucursal en operaciones, pedido asociado/sucursal
en movimientos y concepto/sucursal en egresos. Cada componente aplica esa búsqueda
a sus referencias existentes; un movimiento sin pedido no recibe una referencia inventada.

GET /profits/details admite group=DELIVERED (predeterminado), CANCELLED o ACTIVE.
El grupo elige el desglose, sin ocultar indicadores de los otros grupos. Orden:
id, reference_date (desc por defecto), net_revenue, recognized_cost,
manufacturing_cost o result. ACTIVE no se ordena por costos/resultados realizados.

Las filas muestran pedido, sucursal, tipo, estado, reference_date/reference_basis,
importes comerciales/netos, costos reconocidos, resultado/margen y posible devolución.
ACTIVE devuelve costos reconocidos/resultados/margen como null. No incluye clientes,
mediciones clínicas, prescripciones ni datos privados de identidad.

## Inventario

Filtros: branch_id, category_id, product_id, search (nombre/marca), stock_condition
(LOW_STOCK/NO_STOCK/AVAILABLE) y fechas/tipo de movimiento histórico.

GET /inventory devuelve current e historical. current agrega productos con control
de stock: productos, disponibles, reservados, defectuosos, productos bajos/sin
disponibilidad y available_value/reserved_value/defective_value. Se incluyen activos
e inactivos con control de stock. historical agrega cantidades/costos DEFECT y LOSS.

Los valores económicos actuales son **referenciales**, cantidad × costo vigente.
No representan FIFO, promedio ponderado, lotes ni una valoración histórica exacta.
La cantidad defectuosa actual no se sustituye por la suma histórica de defectos.

GET /inventory/details devuelve una fila por producto: id/nombre/estado/categoría,
sucursal seleccionada, cantidades, mínimo, is_low_stock, missing_branch_count,
low_branch_count y valores referenciales. Productos sin fila de inventario aparecen
en cero, con mínimo cero, sin persistir registros. Con todas las sucursales, la fila
es consolidada y branch_id=null/branch_name="Todas las sucursales".

La alerta se calcula en SQL por sucursal: disponible <= mínimo. En consolidado se
detecta si alguna sucursal está baja o no tiene registro, aunque otras tengan stock.
El mínimo mostrado es acumulado; no se utiliza para ocultar un faltante local.
NO_STOCK significa disponible total cero en el ámbito elegido; para una sucursal
concreta, seleccionarla permite consultar sus ceros sin compensarlos con otra.

Orden de existencias: name (asc), available_quantity, reserved_quantity,
defective_quantity o minimum_stock. El período/movement_type no filtra estas filas;
stock_condition no modifica los movimientos históricos. La interfaz lo distingue.

GET /inventory/movements devuelve el historial completo ENTRY/DEFECT/LOSS/RESERVE/
RELEASE/EXIT. Filtros anteriores aplicables y movement_type. Orden: created_at desc,
quantity, movement_type o total_cost. Incluye producto/categoría/sucursal, cantidad,
costo unitario/total histórico, detalle/pedido si existen, from_reserved, motivo y
fecha; no expone mediciones clínicas. Los datos provienen del movimiento original.

## Finanzas y cierres

GET /financial aplica sucursal y período. Devuelve movements y closings.
Reutiliza consultas y fórmulas RN-17, con efectivo inicial cero para el flujo:

```text
net_cash = cash_income − cash_expenses − cash_refunds
net_qr = qr_income − qr_refunds
net_income = cash_income + qr_income − cash_refunds − qr_refunds
total_net_flow = net_cash + net_qr
```

Movements conserva los cinco componentes por método y esos netos. Utiliza la fecha
de cada Payment/CashExpense, incluyendo pedidos cancelados. El efectivo inicial de
cierres no es ingreso; los costos de productos/fabricación no son egresos automáticos.

Closings usa closing_date y valores **históricos**: count, shortages, surpluses,
balanced, shortage_amount negativo y surplus_amount positivo. No se oculta un faltante
compensándolo con un sobrante. No se recalculan las filas con movimientos actuales.

GET /financial/details tiene view=movements (predeterminado) o closings. Reutiliza
las consultas paginadas de caja. Search y movement_type/has_difference acotan el
detalle; los indicadores generales conservan el período/sucursales. Orden admitido
según el contrato de caja: movimientos created_at/amount/movement_type, cierres
closing_date/created_at/difference. El valor por defecto se adapta al tipo de detalle.

GET /financial/closings/{id} reutiliza el detalle de caja con read:financial-report:
importes originales, responsable, observaciones, diferencia y advertencia de cambios
posteriores. No requiere read:cash ni permite editar/reabrir.

## Errores y consistencia

Formato central existente. 400 por filtros/orden/fechas inválidos, 401 token, 403
permiso de reporte ausente, 404 sucursal/producto/categoría/cierre inexistente.
Las sumas se realizan con ORM, subconsultas independientes y agregaciones sin joins
entre varios hechos económicos. No hay modelos, migraciones o reportes persistidos
nuevos. Consultas de resumen y detalle son lecturas; pueden reflejar cambios entre
solicitudes si otro usuario opera, sin prometer un snapshot persistido del reporte.
