# Pagos, fabricación y entrega — SPEC-008

API operativa Flask; mismo Access Token Auth0 aceptado por Django. Los endpoints
utilizan requires_auth con el claim permissions validado. No hay asignación local
de permisos por rol ni parámetros para elegir un responsable distinto.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /api/orders/{id}/payments | read:payments | 200 |
| POST | /api/orders/{id}/payments | create:payments | 201 |
| POST | /api/orders/{id}/manufacturing/start | manufacture:orders | 200 |
| POST | /api/orders/{id}/manufacturing/complete | manufacture:orders | 200 |
| POST | /api/orders/{id}/deliver | deliver:orders | 200 |

Se amplían las consultas, creación y modificación de pedidos de SPEC-007. No
existe endpoint genérico de cambio de estado ni de edición/eliminación de pagos.

## Registrar dinero recibido

```json
{
  "payments": [
    {"payment_method": "CASH", "amount": "200.00"},
    {"payment_method": "QR", "amount": "300.00"}
  ]
}
```

La lista debe contener al menos un componente. Métodos CASH/QR; importes positivos,
finitos y dentro de NUMERIC(12,2), normalizados con el redondeo existente. Se valida
la suma de los componentes contra el saldo dentro de la transacción del pedido.
Cada componente genera su propia fila PAYMENT, con fecha del servidor. Si uno
falla se revierte el conjunto completo, incluida la confirmación.

Solo se admiten los campos anteriores. Se rechazan transaction_type, created_at,
comprobantes, datos bancarios, estados o campos adicionales. REFUND se registra
mediante el endpoint específico de [SPEC-009](cancellations-refunds.md), no por este endpoint.

Estados admitidos: REGISTERED, CONFIRMED, IN_MANUFACTURING y READY. Se rechazan
PENDING_REVIEW, REJECTED, CANCELLED y DELIVERED. Efectivo significa importe aplicado
al pedido; no efectivo recibido antes de dar cambio. QR ya fue comprobado fuera
del sistema. No hay pagos pendientes, rechazados o sujetos a aprobación.

La respuesta contiene `order`, resumen con importes/estado actualizados, y
`payments`, únicamente las filas nuevas de la operación. No expone el historial
anterior al usuario que solo tiene create:payments.

## Consultar pagos e importes

GET /payments admite page (1) y limit (20, máximo 100), ordenado por fecha e id
descendentes. Retorna `{order, items, pagination}`. Cada fila expone exactamente
id, order_id, transaction_type, payment_method, amount y created_at. El historial
requiere read:payments; los endpoints read:orders no lo incorporan automáticamente.

Los resúmenes y detalles de pedidos agregan:

- paid_amount: suma SQL de PAYMENT.
- refunded_amount: suma SQL de REFUND.
- net_paid_amount: pagado menos reembolsado.
- pending_amount: max(0, total menos neto); cero para CANCELLED, sin deuda comercial.
- paid_percentage: neto/total × 100, dos decimales; total cero se considera 100%.
- minimum_deposit: total × porcentaje histórico / 100, también calculado en DIRECT.

Se conservan subtotal, total y minimum_deposit_percentage existentes. Los valores
monetarios se serializan como cadenas de dos decimales. El listado obtiene una
agregación para los pedidos de la página; no carga todas las transacciones ni
ejecuta una consulta de pagos por cada pedido.

Un pedido REGISTERED alcanza CONFIRMED al cumplir el mínimo histórico. Los pagos
no inician fabricación ni cambian IN_MANUFACTURING/READY por sí solos. Un total
cero puede confirmarse sin transacciones ficticias. Una edición válida recalcula
anticipo, conserva pagos y actualiza REGISTERED/CONFIRMED según el neto actual.
Se rechaza la edición si el nuevo total sería inferior al neto ya pagado.

## Iniciar fabricación

Ejemplo ilustrativo; los identificadores deben pertenecer al pedido:

```json
{
  "manufacturing_cost": "150.00",
  "consumptions": [
    {"order_item_id": 11, "quantity": 1}
  ]
}
```

consumptions es obligatorio y puede estar vacío si no se consumen materiales
internos. La selección es explícita, porque el modelo no clasifica todos los
materiales y requires_manufacturing no identifica por sí solo los consumos.
Los accesorios no se consumen automáticamente. Cantidades positivas, identificadores
sin repetir y pertenecientes a detalles activos con reservas propias suficientes.

Se exige CUSTOM, CONFIRMED, anticipo suficiente y prescripciones válidas del
cliente cuando el producto las requiere. Se vuelven a comprobar las reservas por
detalle/producto/sucursal y el contador de inventario bajo bloqueo. Cada consumo
produce EXIT con from_reserved=true y costo histórico; reduce reservado sin tocar
disponible. El estado pasa a IN_MANUFACTURING, bloqueando la edición comercial.

manufacturing_cost es opcional: importe externo real agregado, finito y no
negativo, excluyendo costos ya contenidos en unit_cost. Su valor sustituye el total
anterior; no se suma automáticamente. No cambia precios de venta ni crea facturas.

## Finalizar fabricación

```json
{"manufacturing_cost": "180.00"}
```

Solo CUSTOM en IN_MANUFACTURING puede pasar a READY. El costo es opcional y puede
completarse en esta operación; omitido conserva el anterior. No se exige el pago
completo para marcar READY. Se rechazan inicios/finalizaciones repetidos o estados
incompatibles. No hay cambio automático por fecha ni notificaciones.

## Entregar o finalizar venta directa

POST /deliver recibe un objeto vacío. No acepta delivered_at, costos ni estados
del navegador. CUSTOM requiere READY y saldo cero; DIRECT admite REGISTERED o
CONFIRMED con saldo cero, sin fabricación ficticia.

Se calculan reservas propias restantes como RESERVE − RELEASE − EXIT desde
reservas. Se validan contra cantidades de detalles, consumos previos y sucursal.
Se registran EXIT solo para lo que todavía está reservado. Las unidades consumidas
en fabricación no vuelven a descontarse; disponible permanece sin cambios y al
final no quedan reservas activas de ese pedido. Otras reservas no se afectan.

Estado final DELIVERED y delivered_at UTC del servidor. Las repeticiones se
rechazan antes de descontar inventario. Fabricación/entrega retornan el detalle
actualizado, con reserved_quantity/consumed_quantity por detalle. No son columnas
nuevas. Los costos se serializan solo con read:costs; no se incluyen mediciones
clínicas. Las referencias permanecen bajo los permisos de SPEC-006/SPEC-007.

## Errores, concurrencia y reintentos

Formato existente `{"error":{"code":"…","message":"…","fields":{...}}}`.
400: contrato/importes inválidos; 401: token ausente/inválido; 403: permiso ausente;
404: pedido/referencia inexistente; 409: estado, reservas o transición incompatibles;
422: anticipo/saldo, prescripción o regla comercial incumplida.

Pagos y operaciones del ciclo bloquean el pedido; los consumos bloquean productos
y existencias en orden estable. No hay commits independientes de repositorios
internos. Una excepción revierte pagos, estados, costos e inventario afectados.

La misma fila se suma una vez y la UI impide doble envío simultáneo. No existe
idempotencia durable de POST ante reintentos de red: el modelo no tiene una clave
que permita distinguir un reintento de otro pago legítimo. Ante un resultado
desconocido React consulta el estado, conserva datos y bloquea el reenvío hasta
revisión explícita; nunca reenvía automáticamente el pago.
