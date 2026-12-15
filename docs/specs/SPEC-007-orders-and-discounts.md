# SPEC-007 — Gestión de pedidos y descuentos

## 1. Objetivo

Implementar el registro, consulta y modificación de pedidos presenciales y ventas directas de Óptica Río, integrando clientes, productos, políticas comerciales, promociones, inventario y prescripciones.

Implementar la aplicación de descuentos comerciales y la reserva exclusiva de existencias.

Preparar los pedidos para su posterior integración con pagos, fabricación, entrega y cancelaciones.

## 2. Historias de usuario

- HU-17: Aplicar descuentos.
- HU-41: Registrar pedidos y ventas directas.
- HU-42: Consultar pedidos.
- HU-44: Modificar pedidos.

Antes de comenzar, recuperar las cuatro historias mediante GitHub CLI y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Revisar RN-01, RN-02, RN-03, RN-04, RN-07, RN-08 y RN-12 en REGLAS.md.

En caso de contradicciones, informar y no inventar requisitos.

## 3. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-002: Gestión de clientes.
- SPEC-003: Productos, precios y políticas comerciales.
- SPEC-004: Promociones.
- SPEC-005: Inventario.
- SPEC-006: Prescripciones.

Reutilizar los servicios, repositorios, modelos, permisos y componentes existentes.

## 4. Modelo de datos

Crear las siguientes tablas mediante migraciones de Django en el esquema content.

### orders

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| customer_id | BIGINT | FK → customers |
| branch_id | BIGINT | FK → branches |
| created_by_id | BIGINT | FK → users |
| promotion_id | BIGINT | FK → promotions, NULL |
| order_type | VARCHAR(20) | NOT NULL |
| origin | VARCHAR(20) | NOT NULL |
| status | VARCHAR(30) | NOT NULL |
| discount_amount | DECIMAL(12,2) | DEFAULT 0, no negativo |
| discount_reason | TEXT | NULL |
| discount_applied_by_id | BIGINT | FK → users, NULL |
| minimum_deposit_percentage | DECIMAL(5,2) | Mayor a cero y menor o igual a 100 |
| manufacturing_cost | DECIMAL(12,2) | DEFAULT 0, no negativo |
| estimated_delivery_date | DATE | NULL |
| delivered_at | TIMESTAMPTZ | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

### order_items

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| order_id | BIGINT | FK → orders |
| product_id | BIGINT | FK → products |
| prescription_id | BIGINT | FK → prescriptions, NULL |
| quantity | INTEGER | Mayor o igual a cero |
| unit_price | DECIMAL(12,2) | No negativo |
| unit_cost | DECIMAL(12,2) | No negativo |

### inventory_movements

Incorporar el campo pendiente:

- order_item_id: BIGINT, FK → order_items, NULL.

Actualizar los modelos SQLAlchemy correspondientes.

No añadir tablas ni campos adicionales.

No almacenar subtotal, total, saldo pendiente, ganancia ni manufacturing_started_at.

No crear todavía la tabla payments.

## 5. Tipos y origen de pedidos

Definir los siguientes tipos:

- DIRECT: venta que no requiere fabricación.
- CUSTOM: pedido que requiere fabricación.

Determinar el tipo de pedido a partir de las características de los productos seleccionados.

Cuando al menos uno de los productos requiera fabricación, el pedido será CUSTOM.

La necesidad de prescripción y la necesidad de fabricación deberán evaluarse independientemente.

Definir los siguientes orígenes:

- IN_STORE.
- ONLINE.

Durante esta especificación únicamente se registrarán pedidos de origen IN_STORE.

El origen ONLINE se implementará mediante HU-78.

No permitir que el consumidor establezca arbitrariamente el origen del pedido para eludir restricciones.

## 6. Estados de pedidos

Definir los estados aprobados:

- PENDING_REVIEW.
- REGISTERED.
- CONFIRMED.
- IN_MANUFACTURING.
- READY.
- DELIVERED.
- CANCELLED.
- REJECTED.

Durante esta etapa, los nuevos pedidos presenciales comenzarán en REGISTERED.

No implementar todavía las transiciones relacionadas con pagos, fabricación, entrega, cancelación o solicitudes en línea.

No permitir modificar directamente el estado mediante los endpoints de registro y actualización.

Centralizar las validaciones de estado para reutilizarlas posteriormente.

No introducir tablas de estados ni historial de transiciones.

## 7. HU-41 — Registro de pedidos

Permitir registrar un pedido seleccionando:

- Cliente.
- Sucursal.
- Productos.
- Cantidades.
- Prescripciones cuando correspondan.
- Fecha estimada de entrega cuando corresponda.
- Promoción o descuento negociado opcional.

Obtener el usuario responsable desde el contexto autenticado.

Validar la existencia del cliente y sucursal.

Validar que exista al menos un detalle con cantidad positiva.

Validar que los productos seleccionados existan y estén activos.

Determinar automáticamente el tipo de pedido.

Obtener precios, costos y políticas comerciales desde los servicios existentes.

Validar las prescripciones requeridas.

Validar la disponibilidad de inventario.

Calcular los importes correspondientes.

Registrar el pedido, sus detalles y las reservas de inventario dentro de una misma transacción.

Si alguna operación falla, revertir todos los cambios.

## 8. Precios y costos históricos

Obtener el precio de venta y costo de cada producto desde el catálogo vigente al momento de incorporarlo al pedido.

Persistir estos valores en:

- order_items.unit_price.
- order_items.unit_cost.

No aceptar precios o costos arbitrarios enviados desde el navegador.

Los cambios posteriores de precios o costos en el catálogo no deberán modificar automáticamente los valores históricos de los pedidos.

Durante una modificación:

- Conservar el precio y costo históricos de los detalles existentes.
- Utilizar los precios y costos vigentes para productos nuevos incorporados al pedido.
- No modificar los precios de todos los detalles por el simple hecho de editar el pedido.

Si las historias de usuario establecen un comportamiento diferente, informar la contradicción antes de modificar esta decisión.

No implementar un historial independiente de precios.

## 9. Cálculo de importes

Calcular el subtotal mediante la suma de:

quantity × unit_price

Calcular el total:

total = subtotal - discount_amount

Calcular el anticipo mínimo:

minimum_deposit = total × minimum_deposit_percentage / 100

Utilizar Decimal y el criterio de redondeo establecido en los módulos anteriores.

No utilizar float para cálculos monetarios.

No almacenar subtotal, total ni anticipo calculado como columnas adicionales.

Garantizar que el descuento no produzca un total negativo.

El costo de fabricación permanecerá inicialmente en cero.

No registrar pagos ficticios ni simular confirmaciones.

## 10. RN-04 — Política de anticipo

Obtener minimum_deposit_percentage desde commercial_policies al registrar el pedido.

Conservar este porcentaje como una copia histórica en orders.

Los cambios posteriores en las políticas comerciales no deberán modificar automáticamente el porcentaje aplicable a pedidos existentes.

Mostrar el importe correspondiente al anticipo mínimo cuando sea aplicable.

La confirmación mediante pagos se implementará en HU-56.

Para ventas directas, la entrega posterior requerirá el pago completo.

No marcar RN-04 como completamente implementada durante esta etapa.

## 11. HU-17 y RN-02 — Aplicación de descuentos

Admitir tres modalidades:

- NONE: sin descuento.
- PROMOTION: promoción vigente.
- NEGOTIATED: descuento negociado.

Las modalidades representan datos del caso de uso y no requieren una columna adicional.

No permitir combinar una promoción con un descuento negociado.

No permitir aplicar varias promociones a un pedido.

### Sin descuento

- promotion_id será nulo.
- discount_amount será cero.
- discount_reason será nulo.
- discount_applied_by_id será nulo.

### Promoción

Validar que la promoción exista y esté vigente.

Reutilizar el servicio de promociones implementado en SPEC-004.

Calcular el descuento desde el backend.

Registrar promotion_id, discount_amount y el usuario responsable de la aplicación.

No aceptar desde el navegador un importe promocional calculado arbitrariamente.

### Descuento negociado

Validar el importe y los permisos correspondientes.

Registrar discount_amount, discount_reason y discount_applied_by_id.

promotion_id deberá ser nulo.

El descuento no podrá superar el subtotal.

## 12. RN-03 — Límites de descuentos negociados

Reutilizar los parámetros almacenados en commercial_policies:

- receptionist_sale_limit.
- receptionist_max_discount.

El usuario que posea apply:discounts podrá aplicar descuentos negociados cuando:

- El subtotal sea estrictamente inferior al límite de venta configurado.
- El descuento no supere el máximo configurado.

El usuario que posea apply:special-discounts podrá aplicar descuentos negociados superiores a estos límites, respetando siempre que el descuento sea válido y no supere el subtotal.

No definir los valores 1000 y 20 directamente dentro de los servicios de pedidos.

No aplicar estos límites a promociones válidas cuando RN-03 únicamente regule descuentos negociados.

La aplicación de promociones deberá exigir el permiso apply:discounts.

No implementar flujos de solicitud o aprobación de descuentos.

No permitir que recepción indique arbitrariamente un usuario administrador como responsable.

El responsable deberá obtenerse desde el contexto autenticado.

## 13. Autorización de descuentos

Los permisos de descuentos deberán verificarse adicionalmente a los permisos generales de registro o modificación de pedidos.

Poseer create:orders o update:orders no implica autorización para aplicar descuentos.

Un usuario sin permisos de descuento podrá registrar pedidos sin descuento.

Los endpoints deberán reutilizar requires_auth.

Las verificaciones condicionales de permisos deberán utilizar los permisos autenticados por el mecanismo de seguridad existente.

No aceptar roles o permisos enviados desde el frontend.

No introducir una asignación local de permisos por rol.

## 14. RN-12 — Prescripción obligatoria

Para cada detalle, consultar requires_prescription del producto.

Cuando el producto requiera prescripción:

- Exigir prescription_id.
- Validar que la prescripción exista.
- Validar que corresponda al cliente del pedido.

Reutilizar el servicio de prescripciones implementado en SPEC-006.

No imponer una expiración automática de prescripciones.

No permitir utilizar prescripciones pertenecientes a otros clientes.

Los productos que no requieran prescripción podrán registrarse sin ella.

La selección de prescripciones no deberá exponer innecesariamente el historial clínico completo a recepción.

## 15. Selección limitada de prescripciones

Preparar una consulta operativa para seleccionar prescripciones de un cliente durante el registro o modificación de pedidos.

La consulta deberá utilizar permisos comerciales existentes.

Devolver únicamente la información necesaria para identificar una prescripción, por ejemplo:

- Identificador.
- Fecha.
- Origen.

No devolver las mediciones completas ni habilitar la consulta general del historial clínico mediante permisos comerciales.

Mantener las rutas de SPEC-006 protegidas mediante read:prescriptions.

La validación de pertenencia deberá ejecutarse siempre durante el registro y actualización, aunque el frontend haya utilizado un selector previamente filtrado.

Contrastar este comportamiento con las restricciones de HU-73.

## 16. RN-08 — Reserva exclusiva de productos

Para cada producto que requiera control de stock:

1. Consultar inventario de la sucursal del pedido.
2. Validar que existan suficientes unidades disponibles.
3. Descontar la cantidad correspondiente de available_quantity.
4. Incrementar reserved_quantity.
5. Registrar un movimiento RESERVE asociado al order_item.

Los productos sin control de stock no deberán generar reservas ni movimientos de inventario.

Las unidades reservadas para un pedido no podrán utilizarse simultáneamente para otro.

El movimiento deberá conservar el costo unitario histórico correspondiente.

Validar que el producto y sucursal del movimiento coincidan con los del pedido y su detalle.

No realizar todavía movimientos EXIT relacionados con ventas o fabricación.

No permitir generar existencias negativas.

## 17. Consistencia transaccional

El registro y modificación de pedidos deberán ejecutarse mediante transacciones atómicas.

Las operaciones incluyen:

- Persistencia del pedido.
- Persistencia de detalles.
- Aplicación de descuentos.
- Modificación de inventario.
- Registro de movimientos.

Reutilizar los servicios de inventario existentes.

Utilizar bloqueos de filas cuando corresponda para evitar reservar simultáneamente las mismas existencias.

Cuando existan varios productos, adquirir los bloqueos en un orden consistente para reducir riesgos de interbloqueo.

Validar las cantidades agregadas cuando un producto aparezca en varios detalles del mismo pedido.

No permitir confirmar parcialmente una operación.

No ejecutar commits independientes desde servicios internos que participen en la misma transacción.

Ante cualquier error, realizar rollback de todos los cambios.

## 18. HU-42 — Consulta de pedidos

Implementar listado y consulta individual de pedidos.

El listado deberá mostrar:

- Identificador.
- Cliente.
- Sucursal.
- Tipo.
- Origen.
- Estado.
- Fecha de registro.
- Fecha estimada de entrega.
- Total.

La consulta individual deberá mostrar:

- Información general del pedido.
- Productos y cantidades.
- Precios unitarios.
- Subtotal.
- Descuento aplicado.
- Total.
- Información de prescripciones estrictamente autorizada.
- Estado actual.
- Fecha estimada de entrega.

Proteger costos internos mediante read:costs.

No devolver unit_cost, manufacturing_cost ni ganancias a usuarios sin autorización.

No simular pagos ni mostrar información de transacciones inexistentes.

Los importes pagados, saldo pendiente e historial de pagos se incorporarán mediante HU-56.

Documentar los criterios de HU-42 pendientes de dicha integración.

## 19. Búsqueda, filtros y paginación

Reutilizar el contrato existente.

Permitir filtros por:

- Cliente.
- Sucursal.
- Estado.
- Tipo.
- Origen.
- Período de registro.

Permitir búsqueda por identificador de pedido y datos relevantes del cliente.

Permitir ordenamiento por identificador, fecha de registro y fecha estimada de entrega.

Realizar búsqueda, filtros, paginación y ordenamiento directamente desde PostgreSQL.

Mantener un orden estable.

Evitar consultas N+1 al recuperar detalles y datos de clientes.

No cargar todos los pedidos en memoria para calcular o filtrar resultados.

## 20. HU-44 y RN-07 — Modificación de pedidos

Permitir modificar pedidos que todavía no hayan iniciado fabricación.

Los estados comerciales permitidos serán REGISTERED y CONFIRMED.

Durante esta etapa, únicamente REGISTERED será alcanzable mediante el flujo implementado.

Rechazar modificaciones cuando el pedido se encuentre en:

- IN_MANUFACTURING.
- READY.
- DELIVERED.
- CANCELLED.
- REJECTED.

La edición de solicitudes PENDING_REVIEW se resolverá en el módulo correspondiente.

Permitir modificar los datos comerciales contemplados por HU-44.

No permitir modificar directamente:

- Identificador.
- Usuario creador.
- Fecha original de registro.
- Estado.
- Costo de fabricación.
- Fecha de entrega efectiva.
- Porcentaje histórico de anticipo.

Mantener las relaciones y datos históricos de manera consistente.

## 21. Modificación de detalles y reservas

Cuando se modifique un pedido:

- Comparar los detalles existentes con los solicitados.
- Reservar únicamente las cantidades adicionales necesarias.
- Liberar las cantidades que ya no sean requeridas.
- Registrar movimientos RESERVE o RELEASE según corresponda.
- Validar nuevamente la disponibilidad.
- Validar las prescripciones.
- Recalcular subtotal y descuentos.
- Determinar nuevamente el tipo de pedido.

Para liberar existencias:

- Disminuir reserved_quantity.
- Incrementar available_quantity.
- Registrar un movimiento RELEASE asociado al detalle correspondiente.

No eliminar físicamente detalles que posean movimientos históricos asociados.

Cuando se retire completamente un detalle, conservarlo con quantity igual a cero.

Excluir los detalles con cantidad cero de los cálculos comerciales activos.

No permitir que el pedido quede sin detalles activos.

La modificación deberá realizarse dentro de una única transacción.

Si no existe stock suficiente o falla una validación, conservar íntegramente el pedido y sus reservas anteriores.

## 22. Revalidación de descuentos

Cuando se modifique un pedido:

- Recalcular el subtotal.
- Validar nuevamente el descuento.
- Validar la vigencia de la promoción seleccionada cuando corresponda.
- Validar los límites configurados para descuentos negociados.
- Impedir acumulación de descuentos.

No eliminar, reducir o reemplazar silenciosamente un descuento inválido.

Informar al consumidor para que pueda corregir la operación.

Una modificación que no sea válida deberá rechazarse sin alterar el pedido existente.

No implementar todavía la pérdida del estado CONFIRMED cuando el anticipo sea insuficiente después de una modificación.

Esa integración deberá completarse cuando exista la tabla payments.

## 23. Endpoints

Implementar las siguientes operaciones, adaptándolas a las convenciones existentes.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/orders | read:orders |
| GET | /api/orders/{id} | read:orders |
| POST | /api/orders | create:orders |
| PUT | /api/orders/{id} | update:orders |
| POST | /api/orders/quote | create:orders o autorización equivalente para edición |
| GET | /api/orders/customer-prescriptions | Permiso comercial correspondiente |

Los endpoints de cotización y selección son auxiliares de los flujos comerciales.

Si se requieren permisos alternativos entre creación y edición, reutilizar o ampliar justificadamente el mecanismo de autorización existente, manteniendo el comportamiento AND de requires_auth cuando recibe múltiples permisos.

No cambiar silenciosamente la semántica del decorador.

No crear permisos nuevos en Auth0 sin necesidad.

## 24. Contrato de registro

Ejemplo de solicitud:

```json
{
  "customer_id": 15,
  "branch_id": 1,
  "estimated_delivery_date": "2026-12-22",
  "items": [
    {
      "product_id": 10,
      "quantity": 1,
      "prescription_id": null
    },
    {
      "product_id": 25,
      "quantity": 2,
      "prescription_id": 8
    }
  ],
  "discount": {
    "mode": "PROMOTION",
    "promotion_id": 3
  }
}
```

Ejemplo de descuento negociado:

```json
{
  "mode": "NEGOTIATED",
  "amount": "20.00",
  "reason": "Descuento acordado con el cliente"
}
```

Los contratos son orientativos y deberán adaptarse al diseño existente.

No aceptar precios, costos, totales, permisos ni estados calculados por el frontend como fuentes de verdad.

## 25. Cotización previa

Implementar una operación de cálculo previo que permita mostrar el resultado comercial antes de guardar un pedido.

La cotización deberá utilizar los mismos servicios de cálculo y validación empleados durante el registro.

Mostrar:

- Detalles.
- Precios.
- Subtotal.
- Descuento.
- Total.
- Anticipo mínimo cuando corresponda.

No persistir pedidos ni movimientos durante una cotización.

No reservar inventario durante la cotización.

La disponibilidad deberá validarse nuevamente al registrar el pedido.

No introducir una tabla quotations.

## 26. Arquitectura

Mantener la arquitectura por capas existente.

### API

- Endpoints de pedidos.
- Decoradores.
- Lectura de solicitudes.
- Respuestas HTTP.

### Servicios

- Registro y modificación de pedidos.
- Cálculo de importes.
- Validación y aplicación de descuentos.
- Coordinación de reservas.
- Validación de prescripciones.
- Validaciones de estados.

### Repositorios

- Persistencia de pedidos.
- Persistencia de detalles.
- Consultas y filtros.
- Operaciones transaccionales según las convenciones existentes.

### Modelos

- Order.
- OrderItem.
- Relación de InventoryMovement con OrderItem.

Reutilizar la lógica de precios, promociones, inventario y prescripciones.

No duplicar las reglas de negocio dentro de múltiples servicios.

No introducir clases abstractas o patrones adicionales sin una necesidad concreta.

## 27. Frontend — Listado de pedidos

Crear una página de gestión de pedidos integrada en la navegación existente.

Mostrar los datos comerciales correspondientes.

Incluir:

- Búsqueda.
- Filtros.
- Paginación.
- Ordenamiento.
- Registro de pedido.
- Consulta de detalle.
- Edición cuando el estado y los permisos lo permitan.

No mostrar acciones de fabricación, pago, entrega o cancelación que todavía no estén implementadas.

No simular funcionalidades pendientes mediante botones sin comportamiento real.

## 28. Frontend — Formulario de pedidos

Reutilizar un formulario para registro y modificación.

Organizarlo en las siguientes secciones:

- Cliente y sucursal.
- Selección de productos.
- Detalles y cantidades.
- Prescripciones requeridas.
- Descuento.
- Resumen comercial.

Permitir buscar productos y clientes mediante los servicios existentes.

No descargar la totalidad del catálogo o de clientes para utilizar selectores locales.

Mostrar la disponibilidad de productos por sucursal.

Mostrar únicamente las prescripciones necesarias para seleccionar las referencias correspondientes.

Permitir agregar y retirar detalles.

Calcular el resumen comercial utilizando los resultados del backend.

Mantener visibles los errores de validación.

## 29. Frontend — Descuentos

Permitir seleccionar:

- Sin descuento.
- Promoción.
- Descuento negociado.

No permitir seleccionar simultáneamente promoción y descuento negociado.

Mostrar únicamente promociones vigentes disponibles.

Las acciones deberán adaptarse a los permisos autenticados.

Mostrar los errores cuando un descuento exceda los límites comerciales permitidos.

No realizar la validación definitiva de descuentos exclusivamente en React.

## 30. Experiencia de usuario

Mantener los requisitos transversales:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas.
- Conservación de datos ante errores.
- Prevención de envíos simultáneos.
- Protección contra respuestas antiguas de búsquedas y cotizaciones.
- Actualización del listado después de modificaciones.
- Navegación mediante teclado.
- Adaptación a pantallas pequeñas.
- Limpieza de información privada al cerrar sesión.

No introducir dependencias innecesarias.

## 31. Pruebas de registro

Verificar:

- Registro exitoso de venta directa.
- Registro exitoso de pedido personalizado.
- Determinación automática del tipo de pedido.
- Asociación correcta de cliente y sucursal.
- Registro de múltiples detalles.
- Rechazo de pedidos sin productos.
- Rechazo de productos inexistentes o inactivos.
- Rechazo de cantidades inválidas.
- Obtención de precios y costos desde el catálogo.
- Conservación histórica de precios y costos.
- Conservación de la política histórica de anticipo.
- Imposibilidad de modificar arbitrariamente el estado inicial.
- Rollback ante errores.

## 32. Pruebas de RN-02

Verificar:

- Pedido sin descuento.
- Aplicación de promoción vigente.
- Rechazo de promoción expirada.
- Rechazo de promoción deshabilitada.
- Aplicación de descuento negociado.
- Rechazo de acumulación de promociones.
- Rechazo de combinación de promoción y descuento negociado.
- Imposibilidad de generar totales negativos.
- Cálculo monetario correcto.
- Conservación del descuento histórico ante cambios posteriores de la promoción.

## 33. Pruebas de RN-03

Verificar utilizando los valores iniciales de configuración:

- Subtotal de Bs 800 y descuento de Bs 20: permitido para recepción.
- Subtotal de Bs 800 y descuento de Bs 21: rechazado para recepción.
- Subtotal de Bs 999,99 y descuento de Bs 20: permitido.
- Subtotal de Bs 1000 y descuento negociado positivo: rechazado para recepción.
- Descuento superior al límite aplicado por usuario con apply:special-discounts: permitido cuando sea válido.
- Rechazo de descuentos superiores al subtotal.
- Rechazo de descuentos sin los permisos correspondientes.
- Utilización de valores modificados en commercial_policies.

Las pruebas no deberán depender de constantes duplicadas en los servicios.

## 34. Pruebas de RN-08

Verificar:

- Reserva exitosa.
- Disminución correcta de existencias disponibles.
- Incremento correcto de existencias reservadas.
- Registro de movimientos asociados a detalles.
- Rechazo de stock insuficiente.
- Exclusión de productos sin control de stock.
- Independencia de inventario por sucursal.
- Liberación correcta de reservas al modificar cantidades.
- Reserva de cantidades adicionales.
- Liberación al retirar completamente un detalle.
- Conservación de movimientos históricos.
- Rechazo de reservas simultáneas que excedan las existencias.

Utilizar PostgreSQL para verificar las operaciones concurrentes.

## 35. Pruebas de RN-12

Verificar:

- Registro de productos sin necesidad de prescripción.
- Registro de productos con prescripción válida.
- Rechazo de productos que requieren una prescripción no proporcionada.
- Rechazo de prescripciones inexistentes.
- Rechazo de prescripciones pertenecientes a otro cliente.
- Validación independiente para múltiples detalles.
- Revalidación al modificar el pedido.
- Ausencia de exposición del historial clínico completo a recepción.

## 36. Pruebas de modificación y RN-07

Verificar:

- Modificación exitosa en estado REGISTERED.
- Validación de edición permitida antes de fabricación.
- Rechazo de modificación en estados no permitidos.
- Conservación de precios históricos.
- Recalculo de importes.
- Revalidación de descuentos.
- Actualización transaccional de reservas.
- Conservación de detalles retirados con movimientos asociados.
- Conservación íntegra del pedido anterior ante cualquier error.

## 37. Pruebas de consultas y autorización

Verificar:

- Listado y consulta individual.
- Pedido inexistente.
- Búsqueda, filtros, paginación y ordenamiento.
- HTTP 401 sin token válido.
- HTTP 403 sin permisos correspondientes.
- Protección de costos internos.
- Protección de información clínica.
- Rechazo de modificación arbitraria de estados.
- Rechazo de acceso general a pedidos desde cuentas CUSTOMER.
- Compatibilidad con el mecanismo existente de usuarios con múltiples roles.

## 38. Rendimiento

Preparar las consultas para soportar al menos 100.000 pedidos y detalles.

Realizar las consultas de forma paginada desde PostgreSQL.

Evitar consultas N+1.

Utilizar índices justificados para claves foráneas, estados y consultas frecuentes.

No generar todavía los datos sintéticos definitivos.

## 39. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Diagrama de estados de pedidos.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Referencias a las reglas de negocio.

Documentar las reglas implementadas y las integraciones pendientes.

No marcar como completadas RN-04, RN-07, RN-08 u otras reglas cuando todavía falten escenarios relacionados con pagos, fabricación, entrega o cancelaciones.

Mantener los identificadores de las historias y números reales de issues.

## 40. Fuera de alcance

- Registro de pagos.
- Reembolsos.
- Confirmación mediante anticipos.
- Fabricación.
- Consumo definitivo de materiales.
- Entrega de pedidos.
- Cancelaciones.
- Pérdidas de unidades reservadas.
- Solicitudes de pedidos en línea.
- Portal del cliente.
- Reportes económicos.
- Impresión de documentos comerciales.
- Generación masiva definitiva de datos.

## 41. Criterios de aceptación

- [ ] CA-01: Django crea orders y order_items mediante migraciones.
- [ ] CA-02: Se incorpora order_item_id a inventory_movements.
- [ ] CA-03: Se pueden registrar pedidos presenciales y ventas directas.
- [ ] CA-04: Los precios y costos históricos se conservan.
- [ ] CA-05: Se pueden aplicar promociones vigentes.
- [ ] CA-06: Se pueden aplicar descuentos negociados autorizados.
- [ ] CA-07: Se impide acumular descuentos.
- [ ] CA-08: Se respetan los límites comerciales configurables.
- [ ] CA-09: Se conserva el porcentaje histórico de anticipo.
- [ ] CA-10: Se exige prescripción cuando corresponde.
- [ ] CA-11: Se comprueba la pertenencia de prescripciones.
- [ ] CA-12: Se reservan las existencias necesarias.
- [ ] CA-13: No se permiten reservas superiores a las existencias.
- [ ] CA-14: Las operaciones comerciales son transaccionales.
- [ ] CA-15: Se pueden consultar pedidos de forma paginada.
- [ ] CA-16: Se pueden modificar pedidos antes de fabricación.
- [ ] CA-17: Las reservas se ajustan correctamente durante las modificaciones.
- [ ] CA-18: Se conservan los movimientos históricos.
- [ ] CA-19: Los descuentos se revalidan durante la edición.
- [ ] CA-20: Los endpoints utilizan requires_auth y los permisos existentes.
- [ ] CA-21: Se protegen los costos internos y la información clínica.
- [ ] CA-22: React cumple los requisitos transversales.
- [ ] CA-23: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-24: Se actualiza la documentación y trazabilidad.
- [ ] CA-25: Se documentan los criterios pendientes de integración.
- [ ] CA-26: No se implementan funcionalidades fuera de alcance.

## 42. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas hayan sido implementadas y verificadas, las migraciones funcionen correctamente y las pruebas automatizadas sean satisfactorias.

Distinguir los criterios completos de aquellos que dependan de especificaciones posteriores.

Priorizar código sencillo, legible, organizado y fácil de explicar durante la defensa académica.

Realizar commits pequeños y descriptivos durante la implementación.

No realizar push, Pull Request ni merge de esta especificación hasta recibir autorización.