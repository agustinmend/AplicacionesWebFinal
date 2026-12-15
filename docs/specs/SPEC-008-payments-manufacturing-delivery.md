# SPEC-008 — Pagos, fabricación y entrega

## 1. Objetivo

Implementar el registro de pagos, la confirmación de pedidos mediante anticipos, la gestión de fabricación, la entrega de pedidos personalizados y la finalización de ventas directas.

Integrar estas operaciones con los servicios existentes de pedidos, inventario, prescripciones y políticas comerciales.

Garantizar la consistencia de los estados, importes económicos y movimientos de inventario.

## 2. Historias de usuario

- HU-56: Registrar pagos.
- HU-46: Gestionar fabricación.
- HU-53: Entregar pedidos y finalizar ventas directas.

Completar también los criterios pendientes de:

- HU-42: Consulta de pagos y saldo pendiente.
- HU-44: Modificación de pedidos confirmados.

Antes de comenzar, recuperar las historias mediante GitHub CLI y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Consultar RN-04, RN-05, RN-07, RN-08, RN-12 y RN-16 en REGLAS.md.

Informar cualquier contradicción entre las historias, reglas y especificaciones.

## 3. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-003: Productos y políticas comerciales.
- SPEC-005: Inventario.
- SPEC-006: Prescripciones.
- SPEC-007: Pedidos y descuentos.

Reutilizar las implementaciones existentes.

No duplicar los cálculos de pedidos ni las validaciones de inventario.

## 4. Modelo de datos

Crear únicamente la tabla payments mediante una migración de Django en el esquema content.

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| order_id | BIGINT | FK → orders |
| transaction_type | VARCHAR(20) | NOT NULL |
| payment_method | VARCHAR(20) | NOT NULL |
| amount | DECIMAL(12,2) | Mayor a cero |
| created_at | TIMESTAMPTZ | NOT NULL |

Mapear la tabla existente mediante SQLAlchemy.

Tipos de transacción:

- PAYMENT.
- REFUND.

Métodos de pago:

- CASH.
- QR.

Durante esta especificación únicamente se permitirá registrar transacciones PAYMENT.

REFUND se implementará en SPEC-009.

No añadir campos para:

- Estado del pago.
- Comprobante.
- Imagen.
- Responsable del registro.
- Verificador.
- Fecha de verificación.
- Identificador bancario.

No crear tablas adicionales.

## 5. Principios de registro de pagos

Todo pago registrado representa dinero efectivamente recibido.

Los pagos mediante QR se comprueban externamente antes de registrarse.

El sistema no deberá administrar la verificación bancaria.

No implementar:

- Pagos pendientes.
- Pagos rechazados.
- Pagos sujetos a aprobación.
- Subida de comprobantes.
- Integración bancaria.
- Pasarelas de pago.
- Créditos.
- Planes de cuotas.

Permitir registrar anticipos y pagos para completar el saldo del pedido.

Permitir combinar efectivo y QR.

Conservar cada componente como una transacción independiente.

## 6. HU-56 — Registro de pagos

Permitir registrar pagos asociados a pedidos existentes.

Validar:

- Existencia del pedido.
- Estado permitido.
- Método de pago válido.
- Importe positivo.
- Importe monetario válido y finito.
- Ausencia de sobrepagos.

Permitir registrar pagos en los siguientes estados:

- REGISTERED.
- CONFIRMED.
- IN_MANUFACTURING.
- READY.

Rechazar pagos en:

- PENDING_REVIEW.
- REJECTED.
- CANCELLED.
- DELIVERED.

No permitir que el navegador establezca arbitrariamente transaction_type o created_at.

Obtener la fecha desde el backend.

No implementar actualización o eliminación de pagos.

Las devoluciones posteriores se registrarán mediante transacciones REFUND independientes.

## 7. Pagos mixtos

Permitir que un mismo registro de pago contenga uno o varios componentes.

Ejemplo:

```json
{
  "payments": [
    {
      "payment_method": "CASH",
      "amount": "200.00"
    },
    {
      "payment_method": "QR",
      "amount": "300.00"
    }
  ]
}
```

Cada componente deberá generar una fila independiente en payments.

Validar el importe conjunto antes de persistir.

Registrar todos los componentes dentro de una misma transacción.

Si alguno es inválido, rechazar toda la operación.

No crear tablas de agrupación de pagos.

## 8. Cálculos económicos

Reutilizar los cálculos existentes de pedidos.

Calcular:

total = subtotal - descuento

paid_amount = suma de transacciones PAYMENT

refunded_amount = suma de transacciones REFUND

net_paid_amount = paid_amount - refunded_amount

pending_amount = máximo entre cero y total - net_paid_amount

minimum_deposit = total × minimum_deposit_percentage / 100

El porcentaje mínimo deberá obtenerse de la copia histórica almacenada en orders.

No utilizar el porcentaje vigente de commercial_policies para modificar retroactivamente pedidos registrados.

Utilizar Decimal y el criterio de redondeo monetario existente.

No almacenar columnas adicionales para los importes calculados.

Aunque REFUND todavía no pueda registrarse, preparar el cálculo de importes netos para su integración posterior.

## 9. RN-04 — Confirmación mediante anticipo

Cuando un pedido REGISTERED alcance o supere el anticipo mínimo requerido:

- Cambiar automáticamente su estado a CONFIRMED.

Si el importe recibido es inferior al mínimo:

- Conservar el estado REGISTERED.

Permitir registrar pagos adicionales para completar el anticipo o saldo.

El cumplimiento del anticipo no deberá iniciar automáticamente la fabricación.

La fabricación requerirá una acción explícita del administrador.

Si el total del pedido es cero por un descuento válido, no exigir un pago positivo ficticio. Evaluar el cumplimiento del anticipo mediante el importe calculado y permitir la confirmación correspondiente.

No modificar el estado de pedidos IN_MANUFACTURING o READY únicamente porque se registre un pago adicional.

## 10. Prevención de sobrepagos

No permitir que la suma de los pagos nuevos supere el saldo pendiente.

Ejemplo:

- Total: Bs 1000.
- Pagado: Bs 700.
- Saldo pendiente: Bs 300.
- Nuevo pago: Bs 350.
- Resultado: operación rechazada.

Cuando se registren componentes de efectivo y QR, validar su suma.

Realizar la comprobación y persistencia dentro de una misma transacción.

Bloquear el pedido durante las operaciones económicas cuando corresponda.

Impedir que dos solicitudes concurrentes produzcan sobrepagos.

No afirmar que existe idempotencia completa ante reintentos de red si no se ha implementado un mecanismo específico.

## 11. HU-44 — Modificación de pedidos con pagos

Completar la integración del módulo de modificación de pedidos con payments.

Permitir modificaciones únicamente en los estados ya autorizados:

- REGISTERED.
- CONFIRMED.

Después de modificar un pedido:

- Recalcular los importes.
- Revalidar los descuentos.
- Ajustar las reservas.
- Recalcular el anticipo requerido.
- Conservar los pagos previamente registrados.

Si un pedido CONFIRMED deja de cumplir el anticipo mínimo, devolverlo a REGISTERED.

Si un pedido REGISTERED cumple el anticipo después de la modificación, cambiarlo a CONFIRMED.

No permitir que una modificación produzca un total inferior al importe neto pagado mientras no exista un mecanismo autorizado de devolución.

No eliminar pagos automáticamente para permitir una modificación.

Si falla alguna validación, conservar el pedido, los pagos y las reservas originales.

## 12. HU-42 — Consulta de pagos

Completar las respuestas del listado y detalle de pedidos con los importes económicos correspondientes.

Mostrar:

- Total del pedido.
- Anticipo requerido.
- Importe pagado.
- Saldo pendiente.
- Porcentaje pagado.

En el detalle del pedido, incorporar el historial de pagos:

- Método.
- Importe.
- Fecha de registro.

Proteger el historial de transacciones mediante read:payments.

No devolver datos financieros internos o costos de productos a usuarios sin autorización.

No mostrar estados de verificación inexistentes.

No mostrar comprobantes QR.

## 13. HU-46 — Inicio de fabricación

Permitir iniciar la fabricación de pedidos personalizados.

Requisitos:

- El pedido debe existir.
- Su tipo debe ser CUSTOM.
- Su estado debe ser CONFIRMED.
- Debe cumplir el anticipo mínimo.
- Debe disponer de las prescripciones requeridas.
- Debe mantener las existencias reservadas necesarias.
- El usuario debe poseer manufacture:orders.

Al iniciar la fabricación:

- Revalidar todas las condiciones.
- Registrar el consumo de materiales correspondientes.
- Actualizar los movimientos de inventario.
- Cambiar el estado a IN_MANUFACTURING.

Realizar estas operaciones dentro de una misma transacción.

No permitir iniciar fabricación de ventas directas.

No permitir ejecutar dos veces el inicio de fabricación de un mismo pedido.

## 14. Consumo de materiales

Reutilizar los movimientos EXIT definidos en SPEC-005.

Para los productos o materiales consumidos durante fabricación:

- Disminuir reserved_quantity.
- Registrar un movimiento EXIT.
- Establecer from_reserved en verdadero.
- Asociar el movimiento con order_item_id.
- Conservar cantidad y costo unitario histórico.

No disminuir nuevamente available_quantity, porque las unidades ya fueron retiradas del stock disponible durante la reserva.

Utilizar los movimientos asociados a cada detalle para determinar sus cantidades reservadas y consumidas.

No basarse únicamente en el contador global reserved_quantity.

No consumir unidades reservadas para otros pedidos.

No consumir automáticamente accesorios u otros productos que deban entregarse posteriormente sin haber participado en fabricación.

Determinar los detalles que se consumen a partir del caso de uso y las características aprobadas de los productos.

No asumir que requires_manufacturing identifica por sí solo todos los materiales utilizados. Contrastar este comportamiento con HU-46 y documentar cualquier ambigüedad.

## 15. Conservación de movimientos

Los movimientos de fabricación deberán conservarse históricamente.

No actualizar ni eliminar movimientos anteriores.

No añadir manufacturing_started_at a orders.

La condición de fabricación iniciada se determinará mediante el estado del pedido durante su ciclo activo.

Los movimientos EXIT permitirán identificar posteriormente los materiales consumidos para calcular las deducciones correspondientes a cancelaciones.

No implementar todavía las cancelaciones ni reembolsos.

## 16. Costo de fabricación

Utilizar el campo manufacturing_cost existente en orders.

Permitir al administrador registrar el costo real agregado de fabricación externa.

Validar que sea un importe monetario válido, finito y no negativo.

El costo deberá representar gastos externos de fabricación que no estén contabilizados previamente en order_items.unit_cost.

Evitar contabilizar dos veces el mismo costo.

No crear tablas de laboratorios, órdenes de laboratorio ni facturas de proveedores.

Permitir registrar o completar el costo durante la gestión de fabricación, conforme al flujo aprobado en HU-46.

No modificar automáticamente los precios de venta al registrar el costo real.

## 17. Finalización de fabricación

Permitir cambiar un pedido de IN_MANUFACTURING a READY.

Validar:

- Existencia del pedido.
- Tipo CUSTOM.
- Estado IN_MANUFACTURING.
- Permiso manufacture:orders.

Registrar el costo de fabricación correspondiente cuando resulte necesario.

No exigir el pago completo para marcar un pedido como READY.

El pago completo será obligatorio para su entrega.

No implementar notificaciones mediante WhatsApp, correo electrónico o SMS.

No cambiar automáticamente el estado por alcanzar la fecha estimada de entrega.

## 18. RN-07 — Bloqueo de modificaciones

Cuando el pedido pase a IN_MANUFACTURING:

- Impedir modificaciones comerciales de productos.
- Impedir modificaciones de cantidades.
- Impedir modificaciones de prescripciones.
- Impedir modificaciones de precios y descuentos.

Mantener bloqueadas estas modificaciones en READY y DELIVERED.

Permitir únicamente las operaciones específicas autorizadas de pagos, fabricación y entrega según el estado correspondiente.

No permitir que una actualización genérica del pedido modifique su estado.

## 19. HU-53 y RN-05 — Entrega de pedidos personalizados

Permitir entregar pedidos de tipo CUSTOM únicamente cuando:

- El pedido se encuentre en READY.
- El saldo pendiente sea cero.
- El usuario posea deliver:orders.
- Las existencias pendientes de salida sean consistentes.

Al entregar:

- Registrar las salidas definitivas de unidades todavía reservadas.
- Evitar descontar nuevamente materiales consumidos durante fabricación.
- Cambiar el estado a DELIVERED.
- Registrar delivered_at desde el backend.

Realizar todas las operaciones dentro de una única transacción.

Rechazar entregas anticipadas o con saldo pendiente.

No permitir entregar dos veces el mismo pedido.

## 20. Finalización de ventas directas

Las ventas DIRECT no deberán pasar por los estados:

- IN_MANUFACTURING.
- READY.

Permitir finalizar ventas directas desde REGISTERED o CONFIRMED cuando:

- El pedido esté completamente pagado.
- El usuario posea deliver:orders.
- Las existencias reservadas correspondientes estén disponibles.

Al finalizar:

- Registrar los movimientos EXIT correspondientes.
- Descontar las unidades reservadas.
- Cambiar el estado a DELIVERED.
- Registrar delivered_at.

No requerir una fabricación ficticia.

No crear una tabla independiente de ventas.

## 21. RN-08 — Salidas definitivas de inventario

Mantener la siguiente lógica:

### Reserva

- available_quantity disminuye.
- reserved_quantity aumenta.

### Consumo durante fabricación o salida por entrega

- reserved_quantity disminuye.
- available_quantity permanece sin cambios.
- Se registra EXIT.

Calcular las unidades pendientes de salida utilizando los movimientos asociados al detalle.

No registrar salidas por cantidades ya consumidas.

No generar movimientos para productos que no controlan stock.

Al finalizar correctamente un pedido, no deberán quedar unidades reservadas activas asociadas a sus detalles.

No afectar las reservas de otros pedidos.

## 22. Transiciones de estados

Centralizar las transiciones permitidas.

| Estado inicial | Estado final | Condición |
|---|---|---|
| REGISTERED | CONFIRMED | Anticipo alcanzado |
| CONFIRMED | REGISTERED | Edición que deja el anticipo insuficiente |
| CONFIRMED | IN_MANUFACTURING | Inicio autorizado de fabricación |
| IN_MANUFACTURING | READY | Fabricación finalizada |
| READY | DELIVERED | Pedido personalizado completamente pagado |
| REGISTERED | DELIVERED | Venta directa completamente pagada |
| CONFIRMED | DELIVERED | Venta directa completamente pagada |

No implementar transiciones hacia CANCELLED o REJECTED en esta etapa.

No implementar transiciones arbitrarias proporcionadas por el navegador.

Utilizar los estados existentes.

No crear una nueva tabla de historial de estados.

## 23. Consistencia transaccional

Cada operación deberá realizarse de forma atómica.

Utilizar transacciones para:

- Registro de pagos y confirmación.
- Modificación de pedidos con pagos existentes.
- Inicio de fabricación y consumo de materiales.
- Finalización de fabricación.
- Entrega y salida definitiva de inventario.

Bloquear las filas correspondientes cuando resulte necesario.

Mantener un orden consistente de adquisición de bloqueos.

Reutilizar una misma transacción al coordinar servicios de pedidos, pagos e inventario.

No ejecutar commits independientes en servicios internos que formen parte de una operación comercial atómica.

Ante cualquier excepción, realizar rollback de todos los cambios.

No introducir sistemas de mensajería ni bloqueos distribuidos.

## 24. Endpoints

Implementar las siguientes operaciones, adaptándolas a las convenciones existentes.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/orders/{id}/payments | read:payments |
| POST | /api/orders/{id}/payments | create:payments |
| POST | /api/orders/{id}/manufacturing/start | manufacture:orders |
| POST | /api/orders/{id}/manufacturing/complete | manufacture:orders |
| POST | /api/orders/{id}/deliver | deliver:orders |

Actualizar los endpoints existentes de consulta y modificación de pedidos.

Reutilizar los decoradores requires_auth.

No implementar un endpoint genérico para modificar directamente el estado de un pedido.

No crear permisos adicionales en Auth0 sin una necesidad justificada.

## 25. Contratos de fabricación

Ejemplo orientativo para iniciar fabricación:

```json
{
  "manufacturing_cost": "150.00"
}
```

Adaptar el contrato si resulta necesario identificar los detalles y cantidades que se consumirán.

Validar cualquier selección de materiales desde el backend.

No aceptar cantidades superiores a las reservadas para el pedido.

Ejemplo orientativo para finalizar fabricación:

```json
{
  "manufacturing_cost": "180.00"
}
```

El importe representa el costo total real de fabricación externa, no un incremento que deba sumarse automáticamente al costo registrado anteriormente.

No añadir campos para representar costos estimados y reales por separado.

## 26. Arquitectura

Mantener la arquitectura por capas existente.

### API

- Endpoints de pagos.
- Operaciones de fabricación.
- Operaciones de entrega.
- Decoradores.
- Respuestas HTTP.

### Servicios

- Registro de pagos.
- Cálculo de saldos.
- Confirmación mediante anticipo.
- Gestión de fabricación.
- Validación de transiciones.
- Finalización de ventas.
- Entrega de pedidos.
- Coordinación de inventario.

### Repositorios

- Persistencia y consulta de pagos.
- Actualización de pedidos.
- Consulta de movimientos asociados.
- Bloqueos y acceso a datos.

### Modelos

- Payment.
- Reutilización de Order, OrderItem e InventoryMovement.

Evitar duplicar servicios existentes.

No introducir patrones de diseño adicionales sin una utilidad concreta.

## 27. Frontend — Detalle de pedidos

Ampliar las interfaces existentes.

Mostrar:

- Estado actual.
- Total del pedido.
- Anticipo requerido.
- Importe pagado.
- Saldo pendiente.
- Fecha estimada de entrega.
- Fecha efectiva de entrega, cuando corresponda.

Mostrar el historial de pagos únicamente a usuarios autorizados.

Incorporar acciones según estado y permisos:

- Registrar pago.
- Iniciar fabricación.
- Finalizar fabricación.
- Entregar pedido.
- Finalizar venta directa.

No mostrar acciones que el usuario no pueda ejecutar.

La interfaz no sustituye las validaciones del backend.

## 28. Frontend — Registro de pagos

Implementar un formulario sencillo dentro del módulo de pedidos.

Permitir:

- Pago en efectivo.
- Pago mediante QR.
- Combinación de ambos métodos.

Mostrar el saldo pendiente antes de registrar.

Mostrar el importe total que se registrará.

Mostrar el importe restante después del pago propuesto.

No solicitar comprobantes QR.

No solicitar información bancaria.

No implementar un proceso independiente de validación de pagos.

Actualizar los importes y estado del pedido después de una operación exitosa.

## 29. Frontend — Fabricación y entrega

Integrar las acciones en el detalle o listado de pedidos existente.

Permitir filtrar pedidos por estados de fabricación.

Mostrar al administrador las operaciones disponibles según el estado.

Solicitar el costo real de fabricación correspondiente.

Mostrar las condiciones que impiden iniciar fabricación o entregar un pedido.

Solicitar confirmación antes de ejecutar operaciones definitivas.

No crear dashboards adicionales ni un módulo independiente de laboratorios.

## 30. Experiencia de usuario

Mantener los requisitos transversales existentes:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas.
- Conservación de datos de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización de información después de operaciones.
- Protección contra respuestas antiguas.
- Adaptación a pantallas pequeñas.
- Navegación mediante teclado.
- Limpieza de datos privados al cerrar sesión.

Ante un fallo de red durante un registro de pago, consultar el estado actualizado antes de recomendar repetir la operación.

No reenviar automáticamente operaciones económicas cuyo resultado sea desconocido.

## 31. Pruebas de RN-04

Verificar:

- Pago inferior al anticipo mínimo.
- Pago exactamente igual al anticipo mínimo.
- Pago superior al anticipo mínimo.
- Confirmación mediante múltiples pagos.
- Confirmación mediante efectivo y QR.
- Uso del porcentaje histórico del pedido.
- Cambios de políticas comerciales sin efecto retroactivo.
- Pedido con total igual a cero.
- Rechazo de fabricación con anticipo insuficiente.
- Ausencia de fabricación automática después del pago.

## 32. Pruebas de pagos

Verificar:

- Registro exitoso en efectivo.
- Registro exitoso mediante QR.
- Registro mixto.
- Rechazo de importes negativos o iguales a cero.
- Rechazo de métodos desconocidos.
- Rechazo de importes inválidos.
- Rechazo de sobrepagos.
- Rechazo de pagos en estados no autorizados.
- Rollback completo cuando falla un componente.
- Conservación de transacciones históricas.
- Rechazo de registros REFUND en esta etapa.
- Prevención de sobrepagos concurrentes.

Utilizar PostgreSQL para las pruebas de concurrencia.

## 33. Pruebas de modificación de pedidos

Verificar:

- Modificación válida de un pedido con pagos.
- Conservación de los pagos existentes.
- Pérdida del estado CONFIRMED cuando el nuevo anticipo es insuficiente.
- Confirmación cuando la modificación permite alcanzar el anticipo.
- Rechazo de totales inferiores al importe pagado.
- Revalidación de descuentos.
- Ajuste correcto de reservas.
- Rollback completo ante errores.

## 34. Pruebas de fabricación

Verificar:

- Inicio exitoso de fabricación.
- Rechazo de fabricación de ventas directas.
- Rechazo de fabricación sin anticipo suficiente.
- Rechazo de fabricación desde estados no permitidos.
- Validación de prescripciones requeridas.
- Consumo correcto de materiales reservados.
- Registro de movimientos EXIT.
- Conservación de costos históricos.
- Registro del costo externo de fabricación.
- Rechazo de costos inválidos.
- Finalización exitosa de fabricación.
- Rechazo de inicio o finalización duplicados.
- Bloqueo de modificaciones comerciales después de iniciar fabricación.

## 35. Pruebas de RN-05

Verificar:

- Rechazo de entrega de pedidos personalizados no finalizados.
- Rechazo de entrega con saldo pendiente.
- Entrega exitosa de pedido READY completamente pagado.
- Finalización exitosa de venta directa completamente pagada.
- Rechazo de finalización de venta directa con saldo pendiente.
- Registro correcto de delivered_at.
- Rechazo de entregas duplicadas.
- Ausencia de cambios cuando una operación es rechazada.

## 36. Pruebas de RN-08

Verificar:

- Salida definitiva desde unidades reservadas.
- Conservación del stock disponible durante la salida.
- Asociación de movimientos con order_items.
- Ausencia de consumo duplicado durante fabricación y entrega.
- Conservación de unidades reservadas para otros pedidos.
- Ausencia de reservas activas después de entregar.
- Ausencia de movimientos para productos sin control de stock.
- Rollback de inventario cuando falla una transición.
- Prevención de entregas concurrentes duplicadas.

## 37. Pruebas de autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permiso requerido.
- Consulta mediante read:payments.
- Registro mediante create:payments.
- Fabricación mediante manufacture:orders.
- Entrega mediante deliver:orders.
- Imposibilidad de iniciar fabricación desde recepción.
- Imposibilidad de modificar estados mediante endpoints genéricos.
- Protección de costos internos.
- Protección de información clínica.
- Imposibilidad de registrar pagos mediante permisos exclusivos de CUSTOMER.

Reutilizar los mecanismos de pruebas existentes.

## 38. Rendimiento

Preparar payments para soportar al menos 100.000 transacciones.

Realizar agregaciones económicas directamente en PostgreSQL cuando corresponda.

Evitar consultas N+1 al calcular los importes de pedidos.

No cargar todas las transacciones en memoria para calcular saldos de listados paginados.

Utilizar índices apropiados para order_id y consultas frecuentes.

No generar todavía los datos sintéticos definitivos.

## 39. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Diagrama de estados.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Referencias a RN-04, RN-05, RN-07, RN-08, RN-12 y RN-16.

Actualizar los criterios pendientes de HU-42 y HU-44.

Documentar los escenarios de RN-08 pendientes de cancelaciones.

Documentar que manufacturing_cost será utilizado posteriormente para el cálculo económico de RN-16.

No marcar RN-16 como completamente implementada mientras no exista el reporte de utilidades.

No cerrar historias de usuario con criterios obligatorios pendientes.

## 40. Fuera de alcance

- Cancelaciones.
- Reembolsos.
- Correcciones manuales de pagos.
- Verificación de comprobantes QR.
- Pasarelas de pago.
- Créditos.
- Planes de cuotas.
- Gestión de laboratorios.
- Gestión de órdenes externas independientes.
- Notificaciones automáticas.
- Caja y cierres diarios.
- Reportes de utilidades.
- Solicitudes de pedidos en línea.
- Generación masiva definitiva de datos.

## 41. Criterios de aceptación

- [ ] CA-01: Django crea la tabla payments mediante una migración.
- [ ] CA-02: Se pueden registrar pagos en efectivo y QR.
- [ ] CA-03: Se admiten pagos mixtos.
- [ ] CA-04: No se permiten sobrepagos.
- [ ] CA-05: Los importes se calculan mediante Decimal.
- [ ] CA-06: Los pedidos se confirman al alcanzar el anticipo.
- [ ] CA-07: La política histórica de anticipo se conserva.
- [ ] CA-08: Los pedidos pueden volver a REGISTERED si una edición deja el anticipo insuficiente.
- [ ] CA-09: Se muestran los pagos y saldos pendientes.
- [ ] CA-10: Se puede iniciar fabricación únicamente cuando corresponde.
- [ ] CA-11: Se registran correctamente los materiales consumidos.
- [ ] CA-12: Se puede registrar el costo real de fabricación.
- [ ] CA-13: Se pueden finalizar pedidos en fabricación.
- [ ] CA-14: Se bloquean modificaciones comerciales después de iniciar fabricación.
- [ ] CA-15: No se permiten entregas con saldo pendiente.
- [ ] CA-16: Se pueden entregar pedidos personalizados en READY.
- [ ] CA-17: Se pueden finalizar ventas directas sin fabricación.
- [ ] CA-18: Se registra delivered_at correctamente.
- [ ] CA-19: No se producen salidas duplicadas de inventario.
- [ ] CA-20: Las operaciones son transaccionales.
- [ ] CA-21: Los endpoints utilizan requires_auth.
- [ ] CA-22: Se respetan las restricciones de costos e información clínica.
- [ ] CA-23: React cumple los requisitos transversales.
- [ ] CA-24: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-25: Se actualiza la documentación y trazabilidad.
- [ ] CA-26: Se completan los criterios correspondientes de HU-42 y HU-44.
- [ ] CA-27: Se documentan las integraciones pendientes.
- [ ] CA-28: No se implementan funcionalidades fuera de alcance.

## 42. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas hayan sido implementadas y verificadas, las migraciones funcionen correctamente y las pruebas automatizadas sean satisfactorias.

Priorizar código sencillo, organizado, legible y fácil de explicar durante la defensa académica.

Realizar commits pequeños, coherentes y descriptivos.

No realizar push, Pull Request ni merge de SPEC-008 hasta recibir autorización.