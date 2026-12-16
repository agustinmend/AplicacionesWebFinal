# SPEC-012 — Catálogo y portal del cliente

## 1. Objetivo

Implementar el catálogo público y las funcionalidades del rol CUSTOMER, permitiendo consultar productos, promociones, graduaciones propias, pedidos y registrar solicitudes en línea.

## 2. Historias de usuario

- HU-75: Consultar catálogo público.
- HU-76: Consultar historial propio de graduaciones.
- HU-77: Consultar historial y seguimiento de pedidos propios.
- HU-78: Solicitar pedidos en línea.
- HU-73: Completar la autorización por pertenencia de recursos.

Recuperar las historias mediante GitHub CLI y revisar sus criterios de aceptación, dependencias y reglas de negocio en REGLAS.md.

## 3. Modelo de datos

Reutilizar las tablas existentes.

Incorporar únicamente el campo description de tipo TEXT nullable en promotions, si todavía no existe.

Realizar este cambio mediante una migración de Django y actualizar el modelo SQLAlchemy, servicios y formulario de promociones.

No crear nuevas tablas.

## 4. HU-75 — Catálogo público

Implementar un catálogo accesible sin autenticación.

Mostrar los productos activos destinados a la comercialización pública con:

- Nombre.
- Categoría.
- Imagen.
- Descripción.
- Marca.
- Material.
- Color.
- Tamaño.
- Precio normal de venta.
- Disponibilidad por sucursal.

Mostrar únicamente las características correspondientes a cada producto.

Permitir búsqueda, filtros por categoría, sucursal y características comerciales, paginación y ordenamiento desde PostgreSQL.

No exponer costos internos, márgenes de ganancia, políticas comerciales, cantidades reservadas, cantidades defectuosas ni movimientos de inventario.

## 5. Promociones públicas

Mostrar las promociones vigentes con:

- Nombre.
- Descripción.
- Período de vigencia.

Las promociones tendrán una finalidad exclusivamente informativa.

El catálogo siempre mostrará los precios normales de venta.

Los visitantes y clientes autenticados no podrán seleccionar ni aplicar promociones o descuentos.

El personal autorizado determinará si corresponde aplicar una promoción según sus condiciones y los productos solicitados.

No calcular precios promocionales en el catálogo ni asociar automáticamente promociones con productos.

## 6. Autenticación e identificación del cliente

Utilizar las cuentas y roles previamente configurados en Auth0.

Reutilizar los mecanismos existentes de autenticación mediante Google, GitHub y usuario/contraseña.

Identificar al usuario mediante auth0_sub y resolver su registro de cliente mediante customers.user_id.

Preparar las asociaciones de las cuentas de demostración mediante un mecanismo reproducible de inicialización, utilizando las identidades Auth0 previamente confirmadas.

No vincular cuentas automáticamente por coincidencias de correo electrónico, nombre o teléfono.

Los usuarios sin los permisos o asociaciones correspondientes no podrán acceder a las funcionalidades privadas.

Conservar la sincronización local de identidades existente.

## 7. HU-76 — Historial propio de graduaciones

Permitir al cliente consultar exclusivamente sus prescripciones.

Mostrar:

- Fecha.
- Origen.
- Medidas del ojo derecho.
- Medidas del ojo izquierdo.
- Profesional externo, cuando corresponda.
- Pedidos propios relacionados, cuando corresponda.

Permitir consulta individual, ordenamiento cronológico y paginación.

Las graduaciones serán de solo lectura.

No establecer períodos automáticos de expiración.

## 8. HU-77 — Historial y seguimiento de pedidos propios

Permitir consultar pedidos actuales y anteriores.

Mostrar:

- Identificador.
- Fecha de registro.
- Sucursal.
- Productos y características.
- Cantidades.
- Precios históricos.
- Descuento aplicado por la óptica.
- Total.
- Importe pagado.
- Saldo pendiente.
- Estado.
- Fecha efectiva de entrega, cuando corresponda.

Mostrar la fecha estimada de entrega únicamente si forma parte del modelo vigente.

Permitir búsqueda, filtros por estado y período, paginación y ordenamiento desde el servidor.

No exponer costos internos.

No mostrar pedidos cancelados o rechazados como obligaciones pendientes de pago.

Reutilizar los cálculos económicos existentes.

## 9. HU-78 — Solicitudes de pedidos en línea

Permitir al cliente seleccionar:

- Sucursal.
- Productos.
- Cantidades.
- Prescripciones propias cuando corresponda.
- Productos de pedidos anteriores propios como referencia.

Reutilizar orders y order_items.

Registrar las solicitudes con:

- origin = ONLINE.
- status = PENDING_REVIEW.
- promotion_id = NULL.
- discount_amount = 0.
- discount_reason = NULL.
- discount_applied_by_id = NULL.

Determinar customer_id y created_by_id desde el contexto autenticado.

Determinar el tipo DIRECT o CUSTOM según los productos seleccionados.

Obtener precios y costos desde el backend.

Mostrar los importes preliminares utilizando los precios normales de venta.

Validar productos activos, cantidades, sucursal y pertenencia de las prescripciones.

No reservar inventario, registrar pagos ni iniciar fabricación durante la solicitud.

Rechazar intentos de establecer descuentos, precios, estados o identidades mediante solicitudes manipuladas.

## 10. Reutilización de pedidos anteriores

Permitir utilizar productos y prescripciones de pedidos propios anteriores como referencia para una nueva solicitud.

Validar que los productos continúen activos y utilizar sus precios vigentes.

No copiar pagos, descuentos, estados ni movimientos históricos.

Permitir modificar las cantidades antes de enviar la solicitud.

## 11. Revisión de solicitudes

Integrar la revisión de solicitudes en el módulo operativo de pedidos existente.

Permitir al personal autorizado revisar:

- Cliente.
- Productos y cantidades.
- Prescripciones correspondientes.
- Disponibilidad.
- Precios.
- Promociones y descuentos aplicables.

El personal determinará si corresponde aplicar una promoción o descuento, respetando RN-02, RN-03 y los permisos existentes.

Requerir review:orders para aceptar o rechazar solicitudes.

La autorización de revisión no sustituye los permisos necesarios para aplicar descuentos.

## 12. Aceptación de solicitudes

Permitir la transición:

PENDING_REVIEW → REGISTERED

Antes de aceptar:

- Validar productos y cantidades.
- Validar las prescripciones requeridas.
- Verificar disponibilidad real.
- Confirmar precios y políticas comerciales.
- Validar los descuentos seleccionados por el personal.

Actualizar los importes definitivos y registrar las reservas mediante movimientos RESERVE.

Ejecutar toda la operación dentro de una única transacción.

Si alguna validación falla, conservar la solicitud sin modificaciones.

Las solicitudes aceptadas reutilizarán el flujo existente de pagos, fabricación, entrega y cancelaciones.

## 13. Rechazo de solicitudes

Permitir la transición:

PENDING_REVIEW → REJECTED

Conservar el pedido y sus detalles.

No generar movimientos de inventario, pagos ni reembolsos.

Impedir aceptar o rechazar repetidamente una misma solicitud.

## 14. HU-73 — Autorización por pertenencia

Centralizar la resolución del cliente autenticado y verificar la pertenencia de todos los recursos consultados.

El cliente únicamente podrá acceder a sus propios pedidos y prescripciones.

Aplicar esta restricción desde las consultas del backend.

No utilizar customer_id proporcionado por el navegador como fuente de identidad.

Las consultas de recursos ajenos deberán responder sin revelar información privada.

Mantener separados los permisos administrativos y los permisos propios del cliente.

## 15. Endpoints

Adaptar las rutas a las convenciones existentes.

### Catálogo público

| Método | Ruta |
|---|---|
| GET | /api/catalog/products |
| GET | /api/catalog/products/{id} |
| GET | /api/catalog/categories |
| GET | /api/catalog/promotions |
| GET | /api/catalog/branches |

### Portal privado

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/me/prescriptions | read:own-prescriptions |
| GET | /api/me/prescriptions/{id} | read:own-prescriptions |
| GET | /api/me/orders | read:own-orders |
| GET | /api/me/orders/{id} | read:own-orders |
| POST | /api/me/orders | create:own-orders |

### Revisión de solicitudes

| Método | Ruta | Permiso |
|---|---|---|
| POST | /api/orders/{id}/accept | review:orders |
| POST | /api/orders/{id}/reject | review:orders |

Reutilizar los decoradores requires_auth existentes.

## 16. Frontend

Integrar las funcionalidades dentro de la aplicación React existente.

### Visitante

- Catálogo público.
- Detalles de productos.
- Promociones informativas.
- Acceso al inicio de sesión.

### Cliente autenticado

- Catálogo.
- Mis graduaciones.
- Mis pedidos.
- Formulario de solicitud de pedido.

### Personal autorizado

- Consulta de solicitudes pendientes.
- Revisión comercial.
- Aplicación autorizada de descuentos.
- Aceptación o rechazo.

Reutilizar componentes, formularios y estilos existentes.

Mantener los requisitos transversales de carga, errores, estados vacíos, reintentos, conservación de formularios, prevención de respuestas antiguas, accesibilidad y adaptación a pantallas pequeñas.

Limpiar los datos privados al cerrar sesión.

## 17. Arquitectura y rendimiento

Mantener la arquitectura por capas:

API → Servicios → Repositorios → Modelos.

Reutilizar los servicios de clientes, productos, promociones, inventario, prescripciones y pedidos.

Centralizar las reglas de negocio y las validaciones de pertenencia.

Realizar operaciones críticas mediante transacciones.

Evitar reservas duplicadas y transiciones concurrentes inconsistentes.

Realizar filtros, búsqueda, paginación y ordenamiento directamente desde PostgreSQL.

Preparar las consultas para soportar el volumen de datos requerido por la rúbrica.

## 18. Pruebas automatizadas

Verificar:

### Catálogo

- Acceso sin autenticación.
- Exclusión de productos inactivos.
- Búsqueda, filtros y paginación.
- Protección de costos internos.
- Consulta de promociones vigentes.
- Visualización exclusiva de precios normales.

### Autorización

- Acceso a recursos propios.
- Rechazo de acceso a recursos ajenos.
- Rechazo de solicitudes sin token o permisos.
- Imposibilidad de manipular customer_id.
- Protección de endpoints administrativos.
- Ausencia de asignación automática de roles.

Utilizar al menos dos identidades de cliente controladas para probar la pertenencia, sin crear automáticamente cuentas reales en Auth0.

### Solicitudes

- Registro en PENDING_REVIEW.
- Ausencia de descuentos y reservas iniciales.
- Rechazo de descuentos introducidos por el cliente.
- Validación de productos y prescripciones.
- Aceptación con reservas correctas.
- Aplicación de descuentos únicamente por personal autorizado.
- Rechazo de aceptación con stock insuficiente.
- Rechazo de operaciones duplicadas.
- Rollback ante errores.

Verificar la integración con el flujo comercial existente y ejecutar pruebas de regresión.

## 19. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Diagrama de estados.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Procedimiento de inicialización de cuentas de demostración.

Relacionar los endpoints y pruebas con las HU y reglas correspondientes.

## 20. Fuera de alcance

- Registro y administración de usuarios.
- Asignación automática de roles.
- Interfaces de vinculación de cuentas.
- Auth0 Management API.
- Aplicación de promociones por el cliente.
- Motor automático de elegibilidad de promociones.
- Pagos en línea.
- Carritos persistentes.
- Envíos a domicilio.
- Reclamos y garantías.
- Gestión de citas.
- Notificaciones automáticas.
- Generación masiva de datos.
- Refactorizaciones generales de módulos anteriores.

## 21. Definición de terminado

- [ ] Catálogo público funcional.
- [ ] Promociones exclusivamente informativas.
- [ ] Portal del cliente funcional.
- [ ] Autorización por pertenencia verificada.
- [ ] Solicitudes en línea funcionales.
- [ ] Revisión comercial integrada con pedidos e inventario.
- [ ] Criterios de aceptación de las HU verificados.
- [ ] Pruebas automatizadas ejecutadas.
- [ ] Documentación y trazabilidad actualizadas.

Priorizar código sencillo, organizado y fácil de explicar durante la defensa.

Realizar commits pequeños y descriptivos.

No realizar push, Pull Request ni merge de esta especificación hasta recibir autorización.