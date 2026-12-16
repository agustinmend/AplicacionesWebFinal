# Caja — SPEC-010, Django REST Framework

Las rutas siguientes pertenecen a Django (puerto 8000). Requieren el mismo Access
Token de Auth0 aceptado por Flask. requires_auth valida el claim permissions.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /api/cash/movements | read:cash | 200 |
| GET | /api/cash/expenses | read:cash | 200 |
| POST | /api/cash/expenses | create:cash-expenses | 201 |
| GET | /api/cash/summary | read:cash | 200 |
| GET | /api/cash/closings | read:cash | 200 |
| GET | /api/cash/closings/{id} | read:cash | 200 |
| POST | /api/cash/closings | create:cash-closings | 201 |

No hay rutas de caja en Flask, HTTP entre backends ni copias de pagos/reembolsos.
No se ofrecen PUT, PATCH o DELETE para egresos/cierres, ni reapertura.

## Registrar egreso

```json
{"branch_id": 1, "amount": "100.00", "description": "Material de limpieza"}
```

Admite exactamente sucursal existente, importe positivo/finito dentro de NUMERIC(12,2)
y descripción no vacía. Fecha y responsable se obtienen del backend y contexto
autenticado. No admite created_at, created_by_id, tipo, método ni campos adicionales.
cash_expenses siempre representa efectivo; un reembolso no se duplica como egreso.

Respuesta: id, branch_id/name, amount, description, created_by_id/name y created_at.
El usuario con permiso de escritura obtiene su operación; el historial exige read:cash.

## Resumen diario y consulta previa

GET /summary requiere branch_id y date (AAAA-MM-DD). opening_amount predetermina
"0"; counted_amount es opcional. Se rechazan fechas futuras, sucursal inexistente,
fechas inválidas e importes iniciales/contados negativos o no finitos.

```text
{
  branch_id, branch_name, date, opening_amount,
  cash_income, cash_expenses, cash_refunds, qr_income, qr_refunds,
  expected_cash, counted_amount, difference, net_cash, net_qr,
  closing: cierre histórico existente o null,
  movements_changed: boolean
}
```

Todos los importes son cadenas de dos decimales. counted_amount y difference son
null cuando no se indica contado. No se escribe nada durante esta consulta.

- net_cash = cash_income − cash_expenses − cash_refunds.
- expected_cash = opening_amount + net_cash.
- difference = counted_amount − expected_cash.
- net_qr = qr_income − qr_refunds.

Se conservan esperado/diferencia negativos. QR no forma parte del efectivo físico.
El período es el día de America/La_Paz, con inicio inclusivo y siguiente día exclusivo,
convertido a UTC. Se usa created_at de cada transacción, no la fecha ni estado del pedido.
Los pagos de pedidos cancelados siguen siendo ingresos de su fecha; los REFUND se
restan en su propia fecha. Costos de inventario/fabricación no crean egresos automáticos.

Si existe cierre, closing conserva sus importes históricos. movements_changed compara
sus cinco totales con los actuales; permite advertir movimientos posteriores sin
reescribir el cierre ni bloquear nuevas operaciones comerciales.

## Registrar cierre

```json
{
  "branch_id": 1,
  "closing_date": "2026-12-15",
  "opening_amount": "200.00",
  "counted_amount": "1430.00",
  "observations": "Faltante revisado."
}
```

Solo se aceptan esos campos; observations puede omitirse, ser null o texto.
No acepta totales agregados, esperado, diferencias, responsables ni fecha de registro.
El servicio vuelve a consultar PostgreSQL; no confía en una vista previa del navegador.
Guarda los cinco agregados, inicial, contado, fecha y responsable. Permite diferencia
negativa, positiva o cero. No genera ajustes, sanciones, egresos o pagos automáticamente.

Respuesta 201: los 13 campos del modelo, nombres de sucursal/responsable y esperado,
diferencia, net_cash/net_qr calculados desde los valores guardados. UNIQUE(branch_id,
closing_date) y manejo del conflicto concurrente garantizan una sola fila; duplicado 409.

GET /closings/{id} conserva esos valores y agrega current_summary y movements_changed.
current_summary usa los movimientos actuales con el inicial/contado históricos, de
modo que la comparación sea explícita. No actualiza el registro guardado.

## Listados, filtros y orden

Los tres listados devuelven `{items, pagination}`; pagination contiene page, limit,
total y total_pages. Predeterminados page=1, limit=20; máximo 100. Consulta y orden
se ejecutan en PostgreSQL, con id como desempate. Movimientos agrega movement_type
al desempate porque sus identificadores proceden de dos tablas distintas.

Filtros comunes: branch_id opcional, starts_on/ends_on como fechas comerciales
inclusivas y search. Sin sucursal se consultan todas las autorizadas por read:cash;
no se introduce una restricción local de roles/sucursales que no exista en la HU.

| Listado | Filtros adicionales | sort_by admitido | Predeterminado |
|---|---|---|---|
| movements | movement_type | created_at, amount, movement_type | created_at desc |
| expenses | — | created_at, amount | created_at desc |
| closings | has_difference=true/false | closing_date, created_at, difference | closing_date desc |

sort_order admite asc/desc. Search busca referencia de pedido o descripción de
egreso en movimientos; descripción en egresos; observaciones, sucursal o responsable
en cierres. El fin del período no puede ser anterior al inicio.

Movimientos devuelve id, movement_type, created_at, amount, branch_id/name,
order_id nullable y description nullable. Tipos de consulta:
CASH_PAYMENT, QR_PAYMENT, CASH_REFUND, QR_REFUND, CASH_EXPENSE. Se usa UNION ALL
sin cargar las tablas completas en Python y sin crear una tabla de movimientos.

GET /movements también devuelve branches con id/name. Esta metadata permite
seleccionar sucursal desde djangoApi, sin añadir una ruta ni requerir permisos de
inventario o consumir el catálogo Flask. No devuelve datos clínicos/costos internos.

## Transacciones, errores y reintentos

El cierre usa transaction.atomic y una única sentencia ORM para sus cinco agregados
con subconsultas SQL: comparten la instantánea de esa sentencia bajo READ COMMITTED.
No se supone que atomic convierta varias consultas en una instantánea. Los cambios
posteriores pueden aparecer en el resumen actual y se señalan; el cierre queda intacto.

Egresos/cierres revierten completamente ante fallos. No hay commits independientes
ni bloqueos de caja que impidan operar en Flask. Los conflictos de la restricción
única se traducen a 409 después de salir del bloque atómico.

Formato central `{"error":{"code":"…","message":"…","fields":{...}}}`.
400 contrato/importes/filtros/fechas; 401 token; 403 permisos; 404 sucursal/cierre;
409 duplicado; 422 agregados diarios fuera del rango persistible; 503 base no disponible.

La UI impide doble envío y consulta estado ante respuesta desconocida. El cierre
duplicado está protegido por UNIQUE. Los egresos no tienen una clave durable aprobada
de idempotencia: no se promete reconocer un POST repetido frente a otro egreso legítimo.
No se reenvían automáticamente operaciones económicas.
