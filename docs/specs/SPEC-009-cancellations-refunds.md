# SPEC-009 — Cancelaciones y reembolsos

## 1. Objetivo

Implementar la cancelación de pedidos y el registro de reembolsos autorizados, garantizando el cumplimiento de las políticas de devolución, la conservación de los movimientos históricos y la liberación correcta de existencias reservadas.

Completar el ciclo comercial de pedidos antes de implementar las funcionalidades administrativas y económicas.

## 2. Historias de usuario

- HU-54: Cancelar pedidos.
- HU-59: Registrar reembolsos.

Antes de comenzar, recuperar ambas historias mediante GitHub CLI y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Revisar RN-06, RN-08 y RN-16 en REGLAS.md.

Contrastar la especificación con las historias vigentes.

No modificar requisitos por iniciativa propia.

## 3. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-005: Inventario.
- SPEC-007: Pedidos y descuentos.
- SPEC-008: Pagos, fabricación y entrega.

Reutilizar los servicios, repositorios, modelos, permisos y componentes existentes.

## 4. Modelo de datos

No crear tablas ni campos adicionales.

Reutilizar:

- orders.
- order_items.
- payments.
- inventory.
- inventory_movements.

Utilizar el estado CANCELLED existente en orders.

Utilizar el tipo de transacción REFUND existente en payments.

No añadir:

- cancellation_reason.
- cancelled_at.
- cancelled_by_id.
- manufacturing_started_at.
- refund_status.
- refund_reason.
- refunded_by_id.
- Campos de importes calculados.
- Historial de estados.

No generar nuevas migraciones si el modelo existente coincide con el modelo aprobado.

## 5. HU-54 — Cancelación de pedidos

Permitir cancelar pedidos existentes mediante una operación específica.

La cancelación requerirá el permiso cancel:orders.

Estados desde los cuales se permite cancelar:

- REGISTERED.
- CONFIRMED.
- IN_MANUFACTURING.
- READY.

No permitir cancelar pedidos en los estados:

- PENDING_REVIEW.
- REJECTED.
- DELIVERED.
- CANCELLED.

La revisión y rechazo de solicitudes PENDING_REVIEW se implementarán posteriormente en HU-78.

La cancelación será una operación definitiva.

No implementar reactivación de pedidos cancelados.

## 6. Validación previa a la cancelación

Antes de cancelar, obtener el estado actual del pedido.

Determinar si ya inició fabricación:

- REGISTERED y CONFIRMED: fabricación no iniciada.
- IN_MANUFACTURING y READY: fabricación iniciada.

Obtener:

- Importe total del pedido.
- Pagos recibidos.
- Reembolsos anteriores.
- Materiales consumidos.
- Existencias todavía reservadas.
- Importe máximo reembolsable.

No modificar el estado hasta completar todas las validaciones correspondientes.

## 7. RN-06 — Cancelación antes de fabricación

Cuando el pedido todavía no haya iniciado fabricación:

- No aplicar deducciones por materiales no consumidos.
- Permitir un reembolso de hasta el importe recibido, descontando reembolsos anteriores.
- Liberar las unidades reservadas que continúen disponibles para comercialización.

El administrador determinará el importe definitivo que devolverá.

No imponer automáticamente una penalización.

No registrar automáticamente un reembolso al cancelar.

## 8. RN-06 — Cancelación después de iniciar fabricación

Cuando el pedido haya iniciado fabricación:

- Identificar los materiales efectivamente consumidos.
- Calcular su costo histórico.
- Deducir dicho costo del importe recibido para determinar el máximo reembolsable.
- Liberar únicamente las existencias reservadas que continúen siendo utilizables.

No devolver al inventario los materiales consumidos.

No utilizar los precios de venta para determinar el costo de los materiales.

No utilizar los costos actuales del catálogo cuando existan costos históricos registrados en movimientos.

No descontar automáticamente manufacturing_cost como parte de la deducción por materiales, porque representa un concepto económico diferente.

Si las historias de usuario o reglas aprobadas establecen otro criterio, informar la contradicción.

## 9. Identificación de materiales consumidos

Consultar los movimientos de inventario asociados a los detalles del pedido.

Utilizar los movimientos EXIT correspondientes al consumo durante fabricación.

Calcular el costo de los materiales mediante:

costo_materiales = suma de quantity × unit_cost

Los movimientos deberán pertenecer exclusivamente al pedido correspondiente.

No utilizar movimientos de otros pedidos.

No utilizar movimientos de reserva o liberación como costos de materiales consumidos.

No contabilizar dos veces los mismos movimientos.

Como los pedidos entregados no pueden cancelarse, las salidas definitivas registradas durante el proceso de fabricación deberán conservar una interpretación consistente para los pedidos cancelables.

Si existen movimientos ambiguos cuya finalidad no pueda determinarse con la implementación actual, documentar el problema y resolver únicamente lo necesario para garantizar esta operación.

No añadir campos de auditoría o historial de estados para resolverlo sin autorización.

## 10. Cálculo del importe máximo reembolsable

Centralizar el cálculo en un servicio reutilizable.

Utilizar:

- paid_amount: suma de transacciones PAYMENT.
- refunded_amount: suma de transacciones REFUND.
- consumed_material_cost: costo histórico de materiales consumidos.

Calcular:

maximum_refundable = max(0, paid_amount - consumed_material_cost - refunded_amount)

Antes de fabricación, consumed_material_cost será cero.

Después de cancelar, recuperar el costo de materiales consumidos desde los movimientos históricos.

No depender exclusivamente del estado CANCELLED para determinar si anteriormente existió fabricación.

Utilizar Decimal y el criterio de redondeo monetario establecido.

Si el costo de materiales consumidos supera el importe recibido, el máximo reembolsable será cero.

No generar automáticamente una deuda a favor de la óptica.

No almacenar maximum_refundable como una columna adicional.

## 11. RN-08 — Liberación de existencias

Durante la cancelación, identificar las unidades todavía reservadas para cada detalle del pedido.

Determinar las reservas pendientes utilizando los movimientos asociados al detalle:

- RESERVE.
- RELEASE.
- EXIT.
- Otros movimientos que afecten las reservas, si ya existen.

No basarse exclusivamente en reserved_quantity global.

Para las unidades reservadas que puedan regresar al inventario:

- Disminuir reserved_quantity.
- Incrementar available_quantity.
- Registrar un movimiento RELEASE.
- Asociar el movimiento al order_item correspondiente.
- Conservar el costo unitario histórico.
- Registrar el responsable desde el contexto autenticado.

No liberar unidades ya consumidas, perdidas o defectuosas.

No afectar las reservas de otros pedidos.

No crear reservas negativas.

Los productos que no controlan stock no deberán generar movimientos.

Al finalizar la cancelación, no deberán quedar reservas activas asociadas al pedido.

## 12. Persistencia de la cancelación

Después de validar las condiciones y liberar las reservas correspondientes:

- Cambiar el estado del pedido a CANCELLED.
- Conservar sus detalles.
- Conservar los precios y costos históricos.
- Conservar los descuentos registrados.
- Conservar los pagos existentes.
- Conservar los movimientos de inventario.
- Conservar manufacturing_cost.

No eliminar físicamente el pedido.

No eliminar sus detalles.

No eliminar transacciones económicas.

No registrar delivered_at durante una cancelación.

No registrar automáticamente transacciones REFUND.

La cancelación y el reembolso serán operaciones separadas.

## 13. HU-59 — Registro de reembolsos

Permitir al administrador registrar devoluciones de dinero asociadas a pedidos cancelados.

Requerir el permiso create:refunds.

Validar:

- Existencia del pedido.
- Estado CANCELLED.
- Existencia de pagos previamente registrados.
- Importe positivo.
- Método permitido.
- Importe no superior al máximo reembolsable restante.

Utilizar la tabla payments con transaction_type igual a REFUND.

Métodos permitidos:

- CASH.
- QR.

Registrar created_at desde el backend.

No aceptar fechas o tipos de transacción arbitrarios enviados por el navegador.

No permitir modificar o eliminar reembolsos existentes.

No implementar reembolsos de pedidos entregados ni procesos de garantía o reclamos.

## 14. Reembolsos parciales y múltiples

Permitir que el administrador registre un importe menor al máximo permitido.

Permitir registrar reembolsos adicionales siempre que exista un importe reembolsable restante.

Ejemplo:

- Importe recibido: Bs 500.
- Costo de materiales consumidos: Bs 180.
- Máximo reembolsable inicial: Bs 320.
- Primer reembolso: Bs 200.
- Máximo reembolsable restante: Bs 120.

Rechazar cualquier operación posterior que supere el máximo restante.

No confundir el máximo reembolsable restante con una obligación automática de devolver dicho importe.

El máximo representa un límite, no una deuda registrada.

## 15. Pagos y reembolsos

Mantener independientes los tipos de transacción:

- PAYMENT: dinero recibido.
- REFUND: dinero devuelto.

Los importes de ambos tipos deberán almacenarse como valores positivos.

Para calcular el importe neto recibido:

net_paid_amount = paid_amount - refunded_amount

No almacenar reembolsos como pagos negativos.

No modificar los registros PAYMENT originales.

En pedidos cancelados no mostrar el total comercial original menos los pagos como una deuda pendiente de cobro.

La cancelación finaliza la obligación comercial de completar el pedido.

Mostrar los importes económicos históricos y la información de devolución correspondiente.

## 16. Consistencia transaccional

La cancelación deberá ejecutarse dentro de una única transacción que incluya:

- Validación del estado.
- Bloqueo del pedido cuando corresponda.
- Validación de reservas.
- Actualización de inventario.
- Registro de movimientos RELEASE.
- Cambio de estado a CANCELLED.

El registro de reembolsos deberá ejecutar dentro de una única transacción:

- Bloqueo del pedido.
- Consulta de pagos y reembolsos existentes.
- Cálculo del máximo restante.
- Validación del importe.
- Registro de transacciones REFUND.

No ejecutar commits independientes dentro de una operación que deba ser atómica.

Impedir cancelaciones duplicadas y devoluciones concurrentes superiores al máximo permitido.

Mantener un orden de bloqueos consistente con SPEC-007 y SPEC-008.

Ante un error, realizar rollback completo.

## 17. Endpoints

Implementar las siguientes operaciones, adaptándolas a las convenciones existentes.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/orders/{id}/cancellation-preview | cancel:orders |
| POST | /api/orders/{id}/cancel | cancel:orders |
| GET | /api/orders/{id}/refund-summary | create:refunds |
| POST | /api/orders/{id}/refunds | create:refunds |

Reutilizar los decoradores requires_auth existentes.

Actualizar los endpoints de consulta de pedidos y transacciones cuando corresponda.

No implementar un endpoint genérico para cambiar directamente el estado del pedido.

No crear permisos adicionales en Auth0.

## 18. Consulta previa de cancelación

La consulta de cancelación permitirá conocer las consecuencias de cancelar el pedido antes de confirmar la operación.

Mostrar:

- Estado actual.
- Indicador de fabricación iniciada.
- Total pagado.
- Costo de materiales consumidos.
- Reembolsos anteriores.
- Importe máximo reembolsable.
- Unidades que podrán liberarse.

La consulta no deberá modificar estados, inventario ni pagos.

El backend deberá recalcular y validar nuevamente toda la información al ejecutar la cancelación.

No confiar en los resultados de una consulta anterior para ejecutar una operación definitiva.

No exponer costos internos a usuarios sin los permisos correspondientes.

## 19. Contrato de cancelación

POST /api/orders/{id}/cancel

No requerir información que ya pueda obtenerse desde el pedido y el contexto autenticado.

No aceptar un importe arbitrario de deducción calculado por el frontend.

No aceptar un estado de destino arbitrario.

No solicitar motivo de cancelación ni incorporar campos que fueron eliminados del modelo aprobado.

Devolver el pedido actualizado y la información económica autorizada correspondiente.

## 20. Contrato de reembolso

POST /api/orders/{id}/refunds

Ejemplo orientativo:

```json
{
  "payment_method": "CASH",
  "amount": "200.00"
}
```

El backend deberá determinar transaction_type igual a REFUND.

Reutilizar las validaciones monetarias y de métodos de pago existentes.

No solicitar comprobantes QR, estados de verificación ni información bancaria.

Devolver el resumen económico actualizado.

## 21. Arquitectura

Respetar la arquitectura por capas existente.

### API

- Consulta previa de cancelación.
- Operación de cancelación.
- Consulta del importe reembolsable.
- Registro de reembolsos.
- Decoradores de autorización.
- Respuestas HTTP.

### Servicios

- Validación de cancelación.
- Cálculo de materiales consumidos.
- Cálculo del máximo reembolsable.
- Liberación de reservas.
- Registro de reembolsos.
- Coordinación transaccional.

### Repositorios

- Consulta de pedidos.
- Consulta de detalles.
- Consulta de movimientos.
- Consulta y persistencia de transacciones.
- Bloqueos de filas.

Reutilizar los modelos existentes.

No duplicar los servicios de pedidos, pagos e inventario.

No introducir patrones de diseño innecesarios.

## 22. Frontend — Cancelación

Integrar la acción de cancelar dentro del módulo de pedidos existente.

Mostrar la acción únicamente cuando:

- El usuario posea el permiso correspondiente.
- El estado del pedido permita cancelar.

Antes de confirmar, mostrar un resumen con:

- Pedido seleccionado.
- Importe pagado.
- Materiales consumidos.
- Deducción correspondiente.
- Importe máximo reembolsable.
- Existencias que se liberarán.

Advertir que la cancelación será definitiva.

Solicitar confirmación explícita.

Después de cancelar:

- Actualizar el detalle del pedido.
- Actualizar el listado.
- Mostrar el estado CANCELLED.
- Deshabilitar las operaciones incompatibles con el nuevo estado.

No registrar automáticamente un reembolso desde el formulario de cancelación.

## 23. Frontend — Reembolsos

Integrar la acción de registrar reembolso en el detalle del pedido cancelado.

Mostrar:

- Total recibido.
- Costo de materiales consumidos.
- Reembolsos anteriores.
- Importe máximo reembolsable restante.

Permitir introducir:

- Importe a devolver.
- Método de devolución.

Actualizar los importes y el historial después de registrar la devolución.

Ocultar la acción de registrar nuevos reembolsos cuando el máximo disponible sea cero.

No implementar un módulo independiente de devoluciones si el detalle del pedido cubre las necesidades de la HU.

## 24. Consulta de transacciones

Actualizar las interfaces de pagos existentes para distinguir:

- Pago recibido.
- Reembolso realizado.

Mostrar método, importe y fecha.

Utilizar una representación visual sencilla para diferenciar ingresos y devoluciones.

No incorporar estados de verificación.

No mostrar pedidos cancelados como pedidos pendientes de pago.

No permitir nuevas transacciones PAYMENT sobre pedidos cancelados.

Mantener las restricciones de acceso mediante read:payments.

## 25. Experiencia de usuario

Mantener los requisitos transversales:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas fallidas.
- Conservación de datos de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización de información después de operaciones.
- Protección contra respuestas antiguas.
- Adaptación a pantallas pequeñas.
- Navegación mediante teclado.
- Limpieza de información privada al cerrar sesión.

No repetir automáticamente una cancelación o un reembolso cuando el resultado de una solicitud sea desconocido.

Consultar primero el estado actualizado del pedido.

## 26. Pruebas de HU-54

Verificar:

- Cancelación desde REGISTERED.
- Cancelación desde CONFIRMED.
- Cancelación desde IN_MANUFACTURING.
- Cancelación desde READY.
- Cancelación sin pagos registrados.
- Rechazo de cancelación desde DELIVERED.
- Rechazo de cancelaciones duplicadas.
- Rechazo de cancelación de solicitudes pendientes de revisión.
- Conservación de detalles y pagos históricos.
- Ausencia de reembolsos automáticos.
- Conservación de datos ante errores.

## 27. Pruebas de RN-06

Verificar los siguientes escenarios.

| Pagado | Materiales consumidos | Reembolsado | Máximo restante |
|---:|---:|---:|---:|
| 500 | 0 | 0 | 500 |
| 500 | 180 | 0 | 320 |
| 500 | 180 | 200 | 120 |
| 500 | 180 | 320 | 0 |
| 100 | 150 | 0 | 0 |
| 0 | 0 | 0 | 0 |

Verificar adicionalmente:

- Utilización de costos históricos.
- Exclusión de materiales no consumidos.
- Exclusión de movimientos de otros pedidos.
- Ausencia de deducciones automáticas no aprobadas.
- Cálculo correcto después de cambiar el estado a CANCELLED.
- Conservación del costo histórico ante cambios posteriores del catálogo.
- Redondeo monetario consistente.

## 28. Pruebas de HU-59

Verificar:

- Registro exitoso de reembolso en efectivo.
- Registro exitoso de reembolso mediante QR.
- Registro de devolución parcial.
- Registro de devoluciones adicionales.
- Reembolso exactamente igual al máximo disponible.
- Rechazo de importe superior al máximo.
- Rechazo de importes negativos o iguales a cero.
- Rechazo de métodos inválidos.
- Rechazo de reembolsos en pedidos no cancelados.
- Rechazo cuando no existan pagos.
- Conservación de las transacciones PAYMENT originales.
- Prevención de reembolsos concurrentes superiores al máximo.

Utilizar PostgreSQL para verificar los escenarios de concurrencia.

## 29. Pruebas de RN-08

Verificar:

- Liberación completa de reservas antes de fabricación.
- Liberación parcial de reservas después de fabricación.
- Ausencia de devolución de materiales consumidos.
- Registro correcto de movimientos RELEASE.
- Conservación de movimientos históricos.
- Ausencia de movimientos para productos sin control de stock.
- Conservación de reservas pertenecientes a otros pedidos.
- Ausencia de existencias negativas.
- Ausencia de reservas activas después de cancelar.
- Rollback de inventario cuando falle la cancelación.

## 30. Pruebas de autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permisos suficientes.
- Cancelación mediante cancel:orders.
- Registro de reembolsos mediante create:refunds.
- Imposibilidad de cancelar desde recepción sin autorización.
- Imposibilidad de registrar reembolsos mediante permisos exclusivos de recepción.
- Protección de costos internos.
- Protección de información clínica.
- Imposibilidad de cancelar o devolver mediante permisos exclusivos de CUSTOMER.

Reutilizar los mecanismos de pruebas de autenticación existentes.

## 31. Pruebas de integración

Verificar un ciclo completo:

1. Registrar un pedido personalizado.
2. Reservar existencias.
3. Registrar el anticipo.
4. Iniciar fabricación.
5. Consumir los materiales correspondientes.
6. Cancelar el pedido.
7. Liberar las reservas utilizables.
8. Calcular el máximo reembolsable.
9. Registrar un reembolso autorizado.
10. Consultar el pedido cancelado y sus transacciones.

Verificar también el ciclo de cancelación de un pedido que todavía no haya iniciado fabricación.

Comprobar que los módulos existentes de registro, modificación, pagos, fabricación y entrega continúen funcionando.

## 32. Preparación de RN-16 y RN-17

Las transacciones REFUND deberán conservarse de manera que puedan utilizarse posteriormente para:

- Cálculo de ingresos netos.
- Cálculo de utilidades.
- Cierres diarios de caja.
- Separación de devoluciones en efectivo y QR.

No implementar todavía reportes económicos ni operaciones de cierre de caja.

No marcar RN-16 o RN-17 como completamente implementadas.

## 33. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Diagrama de estados.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Referencias a RN-06 y RN-08.

Documentar cómo se calcula el máximo reembolsable después de cancelar un pedido sin utilizar manufacturing_started_at.

Registrar los escenarios pendientes de integración económica.

Mantener los identificadores de las HU y sus números reales de issues.

No modificar el significado de las reglas de negocio aprobadas.

## 34. Fuera de alcance

- Reclamos.
- Garantías.
- Devoluciones de pedidos entregados.
- Reactivación de pedidos cancelados.
- Eliminación de pagos.
- Modificación de reembolsos.
- Aprobaciones mediante flujos independientes.
- Verificación de comprobantes QR.
- Caja.
- Reportes económicos.
- Notificaciones automáticas.
- Generación masiva de datos.
- Refactorizaciones generales de módulos anteriores.

## 35. Criterios de aceptación

- [ ] CA-01: Se pueden cancelar pedidos en los estados permitidos.
- [ ] CA-02: Se impide cancelar pedidos entregados o previamente cancelados.
- [ ] CA-03: Se distingue la cancelación antes y después de fabricación.
- [ ] CA-04: Se calcula correctamente el costo histórico de materiales consumidos.
- [ ] CA-05: Se calcula correctamente el máximo reembolsable.
- [ ] CA-06: Se liberan únicamente las reservas utilizables.
- [ ] CA-07: No se devuelven materiales consumidos al stock disponible.
- [ ] CA-08: Se conservan los registros históricos.
- [ ] CA-09: Se pueden registrar reembolsos autorizados.
- [ ] CA-10: Se admiten reembolsos parciales.
- [ ] CA-11: Se impiden devoluciones superiores al máximo disponible.
- [ ] CA-12: Los pagos originales no se modifican.
- [ ] CA-13: Los importes utilizan Decimal.
- [ ] CA-14: Las operaciones son transaccionales.
- [ ] CA-15: Se impiden cancelaciones duplicadas y reembolsos concurrentes inválidos.
- [ ] CA-16: Los endpoints utilizan requires_auth.
- [ ] CA-17: React integra las operaciones dentro del módulo de pedidos.
- [ ] CA-18: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-19: Se actualiza la documentación y trazabilidad.
- [ ] CA-20: Se cumplen los criterios vigentes de HU-54 y HU-59.
- [ ] CA-21: No se añaden tablas ni campos innecesarios.
- [ ] CA-22: No se implementan funcionalidades fuera de alcance.

## 36. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas hayan sido implementadas y verificadas, las pruebas automatizadas sean satisfactorias y las operaciones puedan ejecutarse desde la interfaz existente.

Priorizar código sencillo, legible, organizado y fácil de explicar durante la defensa académica.

Realizar commits pequeños, coherentes y descriptivos.

No realizar push, Pull Request ni merge de SPEC-009 hasta recibir autorización.