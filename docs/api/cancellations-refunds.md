# Cancelaciones y reembolsos — SPEC-009

API Flask, mismo Access Token que Django. requires_auth valida permissions;
read:costs proyecta costos, sin sustituir los permisos de la operación.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /api/orders/{id}/cancellation-preview | cancel:orders | 200 |
| POST | /api/orders/{id}/cancel | cancel:orders | 200 |
| GET | /api/orders/{id}/refund-summary | create:refunds | 200 |
| POST | /api/orders/{id}/refunds | create:refunds | 201 |

## Consulta previa

Solo REGISTERED, CONFIRMED, IN_MANUFACTURING y READY. Ejemplo de estructura;
los identificadores dependen de los registros existentes:

```json
{
  "order_id": 12,
  "status": "IN_MANUFACTURING",
  "total": "800.00",
  "manufacturing_started": true,
  "paid_amount": "500.00",
  "refunded_amount": "0.00",
  "consumed_material_cost": "180.00",
  "maximum_refundable": "320.00",
  "releasable_items": [
    {"order_item_id": 23, "product_name": "Accesorio", "quantity": 1}
  ]
}
```

consumed_material_cost se omite sin read:costs. No se exponen mediciones clínicas,
costos unitarios ni manufacturing_cost. El límite permitido se comunica al usuario
autorizado a cancelar/devolver para que pueda realizar esa operación.

La consulta no escribe pedidos, movimientos ni pagos. Utiliza bloqueos cortos para
consultar las consecuencias de forma coherente; no mantiene bloqueos mientras el
usuario decide. El POST recalcula todo, sin aceptar valores de esta vista previa.

## Cancelación definitiva

POST /cancel recibe `{}` o un cuerpo vacío. Rechaza campos adicionales y cuerpos
que no sean objetos, incluyendo state/status, motivo, costos, importes y responsables.
No registra reembolso automáticamente. Retorna:

```text
{order: detalle actualizado, refund_summary: resumen económico autorizado}
```

El detalle conserva precios, costos, cantidades, descuentos, pagos, fechas y
manufacturing_cost. Cambia a CANCELLED, mantiene delivered_at vacío y genera RELEASE
solo por las reservas propias utilizables. No admite reactivación, cancelación de
DELIVERED/PENDING_REVIEW/REJECTED ni una segunda cancelación.

## Resumen y registro de reembolso

GET /refund-summary requiere CANCELLED. Retorna order_id, status, total,
paid_amount, refunded_amount y maximum_refundable; consumed_material_cost solo con
read:costs. Sin pagos recibidos, el resumen es 200 con máximo cero; no autoriza
una devolución. No requiere read:payments para consultar este resumen operativo.

POST /refunds acepta exactamente:

```json
{"payment_method": "CASH", "amount": "200.00"}
```

Métodos CASH/QR. Importe positivo, finito y dentro de NUMERIC(12,2), validado y
redondeado mediante la misma función de pagos. El tipo REFUND y created_at UTC se
asignan en el backend. Se rechazan tipos, fechas, costos, comprobantes y campos
adicionales. No se modifican ni eliminan transacciones originales.

El límite es `max(0, PAYMENT − costo histórico EXIT − REFUND)`. Puede devolverse
menos y registrar nuevas devoluciones hasta agotarlo. No se descuenta el gasto
externo manufacturing_cost ni se genera una deuda cuando el costo supera lo pagado.

Respuesta 201:

```text
{order: detalle actualizado, refund: transacción de seis campos, refund_summary: resumen actualizado}
```

El resumen no incluye el historial completo. GET /payments conserva read:payments,
paginación/ordenamiento de servidor y diferencia PAYMENT de REFUND. Los importes
son cadenas de dos decimales; REFUND se almacena positivo. Neto = PAYMENT − REFUND.

## Pedidos cancelados, errores y concurrencia

GET /orders, su detalle, las respuestas de pagos y las operaciones nuevas devuelven
pending_amount = "0.00" para CANCELLED. El total original es histórico, sin obligación
de completarlo. No se admiten PAYMENT, edición, fabricación ni entrega posteriores.

Formato central existente: `{"error":{"code":"…","message":"…","fields":{}}}`.
400: contrato/importes inválidos; 401: token inválido/ausente; 403: permiso ausente;
404: pedido inexistente; 409: estado, historial ambiguo o reservas inconsistentes;
422: importe superior al máximo, ausencia de dinero recibido o cantidad fuera de rango.

Cada POST bloquea el pedido y confirma una sola transacción. La cancelación bloquea
después productos e inventarios en el orden existente. Los repositorios no hacen
commits. Una excepción revierte RELEASE, contadores, estado o REFUND según corresponda.

El tope se vuelve a calcular bajo bloqueo: dos devoluciones concurrentes no pueden
superarlo. No existe una clave durable de idempotencia que distinga dos devoluciones
iguales legítimas de un reintento de red. La interfaz no reenvía automáticamente una
operación desconocida: consulta el estado y exige revisión antes de continuar.
