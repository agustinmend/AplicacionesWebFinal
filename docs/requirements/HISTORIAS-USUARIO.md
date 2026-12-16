# Historias de usuario vigentes

Consulta de solo lectura mediante GitHub CLI del 16/12/2026. Se conservan las historias oficiales, incluidos sus criterios y fuentes; no se han modificado ni cerrado issues. Las casillas de GitHub son su estado documental original, no un nuevo certificado de cumplimiento.

Los resultados de implementación y limitaciones están en las matrices por incremento, la auditoría y el informe de entrega.

## HU-01 · issue #1

[HU-01 — Gestionar clientes](https://github.com/agustinmend/AplicacionesWebFinal/issues/1) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero registrar, buscar y actualizar los datos de los clientes, para mantener su información centralizada y facilitar su atención.

## Rol

Recepcionista.

## Fuente

- ENT-01, 06:45–07:05: errores de transcripción de nombres y teléfonos.
- ENT-01, 31:11–31:49: búsqueda mediante apellidos.
- ENT-02, 02:38–03:10: registro de datos y dificultad para identificar clientes antiguos.

## Reglas de negocio relacionadas

Ninguna directamente.

## Criterios de aceptación

- [ ] CA-01: Registrar clientes con sus datos personales y de contacto.
- [ ] CA-02: Consultar y buscar clientes por nombre, apellido o teléfono.
- [ ] CA-03: Actualizar los datos de clientes existentes.
- [ ] CA-04: Realizar búsqueda, paginación y ordenamiento desde el servidor.
- [ ] CA-05: Validar los datos desde el backend.
- [ ] CA-06: Conservar los datos del formulario cuando ocurra un error.
- [ ] CA-07: Reflejar los cambios en las vistas relacionadas.
- [ ] CA-08: Restringir las modificaciones a los roles autorizados.

## Consideraciones

No implementar eliminación de clientes ni un módulo independiente de historial comercial. El historial comercial se consultará mediante el listado de pedidos.

Absorbe HU-02 y HU-03.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-05 · issue #5

[HU-05 — Gestionar productos](https://github.com/agustinmend/AplicacionesWebFinal/issues/5) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero registrar, consultar y actualizar los productos comercializados por la óptica, para mantener actualizada su información comercial y facilitar la atención de los clientes.

## Roles

Administrador y recepcionista, con permisos diferenciados.

## Fuente

- ENT-01, 08:18–10:12: clasificación de productos y materiales.
- ENT-01, 11:49–12:42: variabilidad de costos.
- ENT-02, 05:20–05:34: consulta de precios.
- ENT-02, 06:39–06:55: consulta de disponibilidad.
- Decisión de diseño: desactivación de productos.

## Reglas de negocio relacionadas

RN-01, RN-08, RN-09 y RN-16.

## Criterios de aceptación

- [ ] CA-01: El administrador puede registrar y actualizar productos indicando categoría, características y costo.
- [ ] CA-02: Se permite consultar, buscar y filtrar productos mediante paginación desde el servidor.
- [ ] CA-03: El administrador puede desactivar productos sin eliminar su información histórica.
- [ ] CA-04: Los productos desactivados no pueden utilizarse en nuevas ventas.
- [ ] CA-05: Los cambios de costos no alteran las operaciones históricas.
- [ ] CA-06: La recepcionista puede consultar productos activos, precios y existencias disponibles.
- [ ] CA-07: La recepcionista no puede modificar productos ni consultar sus costos internos.
- [ ] CA-08: Las existencias disponibles excluyen unidades reservadas, defectuosas y perdidas.

## Consideraciones

Reutilizar los servicios de consulta de productos para los distintos roles, aplicando las restricciones desde el backend.

Absorbe HU-06, HU-07, HU-08 y HU-15.

La determinación del precio corresponde a HU-09 y los movimientos de existencias al módulo de inventario.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-09 · issue #9

[HU-09 — Establecer el precio de venta](https://github.com/agustinmend/AplicacionesWebFinal/issues/9) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero establecer el precio de venta de un producto o pedido considerando sus costos y la ganancia que deseo obtener, para adaptar los precios a las condiciones del mercado.

## Rol

Administrador

## Fuente

ENT-01, 10:26–12:42 y aclaraciones posteriores de la RN-01.

## Reglas de negocio relacionadas

RN-01 — Determinación flexible del precio de venta.

## Dependencias

HU-05 y HU-10.

## Criterios de aceptación

- [ ] CA-01: El sistema calcula y muestra los costos asociados.
- [ ] CA-02: El sistema sugiere un precio utilizando el porcentaje de ganancia predeterminado.
- [ ] CA-03: El administrador puede establecer el precio mediante un porcentaje de ganancia.
- [ ] CA-04: El administrador puede establecer una ganancia monetaria fija.
- [ ] CA-05: El administrador puede introducir directamente el precio de venta.
- [ ] CA-06: El sistema muestra la ganancia estimada según el precio establecido.
- [ ] CA-07: Si el precio es inferior al costo, el sistema advierte sobre la pérdida sin bloquear la operación.
- [ ] CA-08: Los cálculos se realizan en el backend.
- [ ] CA-09: Los cambios no alteran los precios de pedidos previamente confirmados.

## Consideraciones

Las tres modalidades de cálculo tienen una misma responsabilidad. Se propone utilizar el patrón Strategy.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-10 · issue #10

[HU-10 — Configurar políticas comerciales](https://github.com/agustinmend/AplicacionesWebFinal/issues/10) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero configurar las políticas comerciales de la óptica, para modificar las condiciones de precios, descuentos y anticipos sin realizar cambios en el código del sistema.

## Rol

Administrador.

## Fuente

- ENT-01, 10:26–12:42: determinación de precios y ganancias.
- ENT-02, 07:17–08:03: límites de descuentos de recepción.
- ENT-01: política de anticipo mínimo.
- Aclaraciones posteriores de RN-01, RN-03 y RN-04.
- Rúbrica: configuración centralizada de reglas de negocio.

## Reglas de negocio relacionadas

RN-01, RN-03 y RN-04.

## Criterios de aceptación

- [ ] CA-01: Configurar el porcentaje de ganancia sugerido.
- [ ] CA-02: Configurar el importe límite de venta para descuentos de recepción.
- [ ] CA-03: Configurar el descuento máximo autorizado a recepción.
- [ ] CA-04: Configurar el porcentaje mínimo de anticipo.
- [ ] CA-05: Utilizar inicialmente un límite exclusivo de venta de Bs 1.000, descuento máximo de Bs 20 y anticipo del 50 %.
- [ ] CA-06: Validar los valores configurados desde el backend.
- [ ] CA-07: Aplicar los cambios a las operaciones posteriores sin modificar los valores históricos.
- [ ] CA-08: Restringir la configuración a administradores.
- [ ] CA-09: Registrar el responsable de los cambios.

## Consideraciones

La configuración se administra de manera centralizada.

El porcentaje de ganancia es una sugerencia, no una restricción obligatoria.

Absorbe HU-20 y HU-63.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-11 · issue #11

[HU-11 — Gestionar promociones](https://github.com/agustinmend/AplicacionesWebFinal/issues/11) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero registrar, consultar y actualizar las promociones de la óptica, para establecer beneficios comerciales durante períodos determinados.

## Roles

Administrador y recepcionista, con permisos diferenciados.

## Fuente

- ENT-01, 12:43–13:25: promociones de temporada.
- ENT-02, 04:51–05:20: comunicación de promociones durante la atención.
- Aclaraciones posteriores de RN-02.

## Reglas de negocio relacionadas

RN-02.

## Criterios de aceptación

- [ ] CA-01: Registrar promociones indicando nombre, descuento y período de vigencia.
- [ ] CA-02: Validar las fechas y el valor del descuento.
- [ ] CA-03: Consultar las promociones registradas y su vigencia.
- [ ] CA-04: Modificar o desactivar promociones existentes.
- [ ] CA-05: Permitir que recepción consulte únicamente las promociones disponibles para su aplicación.
- [ ] CA-06: Impedir la aplicación de promociones vencidas, futuras o desactivadas.
- [ ] CA-07: Conservar los descuentos históricos aunque cambien las promociones.
- [ ] CA-08: Restringir las modificaciones a administradores.

## Consideraciones

Absorbe HU-12, HU-13, HU-14 y HU-16.

No implementar un módulo de campañas publicitarias ni programación de notificaciones.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-17 · issue #17

[HU-17 — Aplicar descuentos y promociones](https://github.com/agustinmend/AplicacionesWebFinal/issues/17) — estado consultado: OPEN.

## Historia de usuario

Como usuario autorizado, quiero aplicar promociones o descuentos a un pedido, para ofrecer beneficios comerciales respetando las condiciones y límites establecidos por la óptica.

## Roles

Recepcionista y administrador.

## Fuente

- ENT-01, 12:43–13:25: promociones de temporada.
- ENT-01, 24:04–24:36: restricciones sobre modificaciones de precios.
- ENT-02, 04:51–05:20: promociones durante la atención.
- ENT-02, 07:17–08:03: descuentos autorizados a recepción.

## Reglas de negocio relacionadas

RN-02 y RN-03.

## Dependencias

HU-10, HU-11 y HU-41.

## Criterios de aceptación

- [ ] CA-01: Permitir aplicar una promoción vigente o un descuento negociado.
- [ ] CA-02: Impedir la acumulación de promociones y descuentos.
- [ ] CA-03: Validar los límites configurados para recepción.
- [ ] CA-04: Permitir inicialmente descuentos de hasta Bs 20 en pedidos inferiores a Bs 1.000.
- [ ] CA-05: Requerir intervención del administrador para descuentos fuera de los límites autorizados.
- [ ] CA-06: Permitir al administrador aplicar descuentos extraordinarios.
- [ ] CA-07: Recalcular el importe final desde el backend.
- [ ] CA-08: Conservar el descuento aplicado y el usuario responsable.
- [ ] CA-09: Impedir descuentos que produzcan importes finales negativos.

## Consideraciones

Reutilizar el formulario de pedidos.

No crear un flujo independiente de solicitudes de autorización.

Absorbe HU-18 y HU-19.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-24 · issue #24

[HU-24 — Registrar entradas de inventario](https://github.com/agustinmend/AplicacionesWebFinal/issues/24) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero registrar entradas de productos al inventario de una sucursal, para mantener actualizadas las existencias disponibles.

## Rol

Administrador

## Fuente

ENT-01, 15:35–16:39.

## Reglas de negocio relacionadas

RN-09, RN-10.

## Dependencias

HU-05.

## Criterios de aceptación

- [ ] CA-01: Seleccionar el producto y la sucursal correspondiente.
- [ ] CA-02: Registrar una cantidad positiva de unidades ingresadas y su costo unitario.
- [ ] CA-03: Diferenciar las unidades disponibles de las defectuosas.
- [ ] CA-04: Actualizar las existencias correspondientes.
- [ ] CA-05: Registrar el movimiento, fecha y usuario responsable.
- [ ] CA-06: Actualizar la condición de stock mínimo.
- [ ] CA-07: Impedir movimientos duplicados o cantidades inválidas.
- [ ] CA-08: Ejecutar la entrada y actualización de inventario dentro de una misma transacción.

## Consideraciones

No se gestionarán proveedores, órdenes de compra pendientes ni conciliaciones entre cantidades solicitadas y recibidas.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-28 · issue #28

[HU-28 — Registrar defectos y pérdidas de inventario](https://github.com/agustinmend/AplicacionesWebFinal/issues/28) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero registrar productos defectuosos o perdidos, para mantener las existencias correctas y conocer los costos asumidos por la óptica.

## Rol

Administrador.

## Fuente

ENT-01, 15:35–15:42: productos defectuosos y pérdidas asumidas por el negocio.

## Reglas de negocio relacionadas

RN-09.

## Criterios de aceptación

- [ ] CA-01: Seleccionar producto, sucursal y cantidad afectada.
- [ ] CA-02: Identificar el movimiento como defecto o pérdida.
- [ ] CA-03: Registrar una descripción del motivo.
- [ ] CA-04: Excluir las unidades afectadas del stock disponible.
- [ ] CA-05: Registrar el costo económico asociado.
- [ ] CA-06: Conservar el movimiento, fecha y administrador responsable.
- [ ] CA-07: Impedir existencias negativas y descuentos duplicados de unidades.

## Consideraciones

Utilizar un único formulario de movimientos de inventario diferenciando el tipo de movimiento.

Absorbe HU-29.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-30 · issue #30

[HU-30 — Configurar stock mínimo y consultar alertas](https://github.com/agustinmend/AplicacionesWebFinal/issues/30) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero configurar la cantidad mínima de existencias de un producto, para establecer cuándo será necesario considerar su reposición.

## Rol

Administrador

## Fuente

ENT-01, 15:52–16:02.

## Reglas de negocio relacionadas

RN-10.

## Dependencias

HU-05 y HU-21.

## Criterios de aceptación

- [ ] CA-01: Establecer el stock mínimo por producto y sucursal.
- [ ] CA-02: Actualizar el stock mínimo establecido.
- [ ] CA-03: Evaluar existencias utilizando el nuevo valor.
- [ ] CA-04: No modificar existencias reales al cambiar la configuración.
- [ ] CA-05: Almacenar el valor de manera centralizada en el backend.
- [ ] CA-06: Restringir la configuración a administradores.
- [ ] CA-07: Identificar productos cuyo stock disponible sea igual o inferior al mínimo configurado.
- [ ] CA-08: Excluir unidades reservadas, defectuosas y perdidas del cálculo.
- [ ] CA-09: Actualizar las alertas cuando cambien las existencias o el stock mínimo.
- [ ] CA-10: Dejar de mostrar la alerta cuando el stock disponible supere el mínimo.

## Consideraciones

Absorbe HU-31.

Las alertas se mostrarán en la vista administrativa de inventario HU-69.

No se generarán órdenes de compra ni notificaciones automáticamente.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-32 · issue #32

[HU-32 — Consultar historial de graduaciones](https://github.com/agustinmend/AplicacionesWebFinal/issues/32) — estado consultado: OPEN.

## Historia de usuario

Como optometrista, quiero consultar las graduaciones anteriores de un cliente, para conocer sus medidas registradas y comparar su evolución.

## Rol

Optometrista.

## Fuente

ENT-01, 26:43–27:20 y 32:58–33:25, 38:38–39:28: prescripciones externas.
ENT-03, 02:27–04:12: necesidad de recuperar graduaciones anteriores.

## Reglas de negocio relacionadas

RN-12.

## Dependencias

HU-01 y HU-73.

## Criterios de aceptación

- [ ] CA-01: Buscar un cliente registrado.
- [ ] CA-02: Consultar sus graduaciones internas y externas.
- [ ] CA-03: Mostrar las medidas, fechas, origen y profesional correspondiente.
- [ ] CA-04: Ordenar cronológicamente los resultados.
- [ ] CA-05: Realizar búsqueda, filtrado y paginación desde el servidor.
- [ ] CA-06: Restringir el acceso al personal autorizado.
- [ ] CA-07: Mostrar estados de carga, error y ausencia de resultados.

## Consideraciones

No se gestionarán consultas clínicas completas, antecedentes médicos ni anamnesis.

Absorbe HU-38.

## Definición de terminado

- [ ] Backend implementado por capas en Flask.
- [ ] Interfaz React implementada.
- [ ] Autenticación y autorización validadas en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-33 · issue #33

[HU-33 — Registrar prescripciones internas](https://github.com/agustinmend/AplicacionesWebFinal/issues/33) — estado consultado: OPEN.

## Historia de usuario

Como optometrista, quiero registrar las graduaciones obtenidas durante una evaluación visual, para conservar las medidas del cliente y utilizarlas en futuros pedidos.

## Rol

Optometrista.

## Fuente

- ENT-01, 29:10–30:20 y 32:58–34:22: atención y antecedentes clínicos.
- ENT-01, 34:02–36:19: mediciones visuales.
- ENT-01, 36:55–37:30 y 41:26–42:16: prescripciones.
- ENT-01, 28:05–28:50 y 34:13–34:46: derivaciones externas.

## Reglas de negocio relacionadas

RN-12.

## Dependencias

HU-01 y HU-73.

## Criterios de aceptación

- [ ] CA-01: Seleccionar un cliente registrado.
- [ ] CA-02: Registrar las medidas correspondientes al ojo derecho e izquierdo.
- [ ] CA-03: Registrar la fecha y el optometrista responsable.
- [ ] CA-04: Identificar la prescripción como interna.
- [ ] CA-05: Validar los campos requeridos desde el backend.
- [ ] CA-06: Incorporar la prescripción al historial de graduaciones.
- [ ] CA-07: Conservar las medidas históricas utilizadas en pedidos.
- [ ] CA-08: Impedir el registro por personal no autorizado.

## Consideraciones

No se registrarán consultas clínicas independientes ni se generarán documentos impresos. Las mediciones específicas deberán corresponder a las utilizadas por la óptica.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-37 · issue #37

[HU-37 — Registrar una prescripción externa](https://github.com/agustinmend/AplicacionesWebFinal/issues/37) — estado consultado: OPEN.

## Historia de usuario

Como optometrista, quiero registrar las prescripciones emitidas por profesionales externos, para permitir que los clientes soliciten lentes graduados utilizando medidas obtenidas fuera de la óptica.

## Rol

Optometrista.

## Fuente

ENT-01, 38:38–39:28.

## Reglas de negocio relacionadas

RN-12.

## Dependencias

HU-01 y HU-13.

## Criterios de aceptación

- [ ] CA-01: Seleccionar un cliente registrado.
- [ ] CA-02: Registrar las medidas de la prescripción externa.
- [ ] CA-03: Registrar su fecha de emisión y profesional externo, cuando esté identificado.
- [ ] CA-04: Identificar la prescripción como externa.
- [ ] CA-05: Registrar al usuario responsable de introducir la información.
- [ ] CA-06: Validar las medidas requeridas.
- [ ] CA-07: Permitir utilizar la prescripción en pedidos del cliente correspondiente.
- [ ] CA-08: Conservar las medidas históricas utilizadas en pedidos.

## Consideraciones

No será necesario registrar una consulta clínica interna para introducir una prescripción externa.

## Definición de terminado

- [ ] Backend implementado por capas en Flask.
- [ ] Interfaz React implementada.
- [ ] Autenticación y autorización validadas en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-41 · issue #41

[HU-41 — Registrar ventas y pedidos](https://github.com/agustinmend/AplicacionesWebFinal/issues/41) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero registrar ventas directas y pedidos personalizados, para gestionar las operaciones comerciales de los clientes respetando las condiciones del negocio.

## Rol

Recepcionista.

## Fuente

- ENT-01: comercialización de productos, elaboración de lentes y reserva de mercadería.
- ENT-02: registro de pedidos, ventas y fichas de entrega.

## Reglas de negocio relacionadas

RN-01, RN-02, RN-03, RN-04, RN-08 y RN-12.

## Dependencias

HU-01, HU-05, HU-09, HU-17, HU-33 y HU-37.

## Criterios de aceptación

- [ ] CA-01: Seleccionar un cliente y los productos o servicios solicitados.
- [ ] CA-02: Identificar si la operación corresponde a una venta directa o a un pedido que requiere fabricación.
- [ ] CA-03: Calcular el importe total utilizando los precios establecidos y descuentos autorizados.
- [ ] CA-04: Exigir una prescripción válida correspondiente al cliente cuando se requieran lentes graduados.
- [ ] CA-05: Verificar las existencias disponibles y reservar las unidades correspondientes.
- [ ] CA-06: Impedir reservas superiores al stock disponible, incluso ante operaciones simultáneas.
- [ ] CA-07: Conservar los precios y costos históricos de la operación.
- [ ] CA-08: Registrar fecha, sucursal y recepcionista responsable.
- [ ] CA-09: Registrar inicialmente el pedido sin autorizar automáticamente su fabricación.
- [ ] CA-10: Conservar los movimientos históricos de las reservas.
- [ ] CA-11: Garantizar que el registro y sus reservas se realicen de manera consistente y transaccional.

## Consideraciones

Las ventas directas reutilizan el mismo modelo comercial, pero no requieren pasar por fabricación.

La confirmación mediante anticipo corresponde a HU-56 y la finalización o entrega a HU-53.

Absorbe HU-26 y parte de HU-55.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-42 · issue #42

[HU-42 — Consultar pedidos y su detalle](https://github.com/agustinmend/AplicacionesWebFinal/issues/42) — estado consultado: OPEN.

## Historia de usuario

Como usuario autorizado, quiero consultar los pedidos y sus detalles, para conocer su información comercial, estado, pagos y progreso según mis responsabilidades.

## Roles

Recepcionista y administrador.

## Fuente

- ENT-02: consulta de fichas, historial comercial, pagos y pedidos pendientes de entrega.
- ENT-01: preparación y elaboración de lentes.

## Reglas de negocio relacionadas

RN-04, RN-05 y RN-08.

## Dependencias

HU-41 y HU-56.

## Criterios de aceptación

- [ ] CA-01: Consultar los pedidos registrados y su estado.
- [ ] CA-02: Buscar por identificador, cliente o teléfono.
- [ ] CA-03: Filtrar por sucursal, fecha, cliente y estado.
- [ ] CA-04: Realizar búsqueda, paginación, filtrado y ordenamiento desde el servidor.
- [ ] CA-05: Consultar productos, precios y descuentos de un pedido.
- [ ] CA-06: Mostrar los pagos asociados al pedido, indicando importe, método de pago y fecha.
- [ ] CA-07: Mostrar importe total, importe abonado y saldo pendiente.
- [ ] CA-08: Permitir consultar pedidos pendientes de fabricación y entrega mediante filtros.
- [ ] CA-09: Mostrar el historial comercial de un cliente mediante los pedidos asociados.
- [ ] CA-10: Restringir los costos internos y la información clínica según el rol.
- [ ] CA-11: Actualizar la información tras cambios en pagos o estados.

## Consideraciones

Reutilizar un listado de pedidos con filtros y una vista de detalle.

Las interfaces de administrador y recepcionista tendrán acciones diferenciadas.

Absorbe HU-04, HU-43, HU-47, HU-52 y HU-58.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-44 · issue #44

[HU-44 — Modificar un pedido antes de su fabricación](https://github.com/agustinmend/AplicacionesWebFinal/issues/44) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero modificar las características de un pedido antes de que comience su fabricación, para atender cambios solicitados por el cliente.

## Rol

Recepcionista.

## Fuente

ENT-01 y aclaración posterior de RN-07.

## Reglas de negocio relacionadas

RN-01, RN-02, RN-03, RN-04, RN-07, RN-08 y RN-12.

## Dependencias

HU-41.

## Criterios de aceptación

- [ ] CA-01: Modificar productos, materiales y tratamientos antes de fabricar.
- [ ] CA-02: Actualizar reservas de inventario.
- [ ] CA-03: Validar disponibilidad de nuevos productos.
- [ ] CA-04: Recalcular importe total y saldo pendiente.
- [ ] CA-05: Verificar nuevamente el anticipo mínimo.
- [ ] CA-06: Validar la prescripción cuando corresponda.
- [ ] CA-07: Rechazar modificaciones ordinarias después de iniciar fabricación.
- [ ] CA-08: Validar nuevamente las condiciones del descuento aplicado cuando se modifique el importe del pedido.
- [ ] CA-09: Mantener datos y reservas originales si la operación falla.

## Consideraciones

Si aumenta el importe y el anticipo resulta insuficiente, el pedido regresará a REGISTRADO.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-46 · issue #46

[HU-46 — Gestionar fabricación de pedidos](https://github.com/agustinmend/AplicacionesWebFinal/issues/46) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero gestionar el proceso de fabricación de los pedidos personalizados, para controlar cuándo comienza su elaboración y cuándo están disponibles para recoger.

## Rol

Administrador.

## Fuente

- ENT-01: procesamiento de materiales, elaboración de lentes y órdenes de trabajo externas.
- ENT-02: identificación de pedidos terminados.

## Reglas de negocio relacionadas

RN-04, RN-06, RN-07, RN-08, RN-12 y RN-16.

## Dependencias

HU-41 y HU-56.

## Criterios de aceptación

- [ ] CA-01: Consultar los pedidos pendientes de fabricación.
- [ ] CA-02: Permitir iniciar la fabricación únicamente cuando se cumpla el anticipo requerido.
- [ ] CA-03: Verificar las prescripciones necesarias.
- [ ] CA-04: Registrar el consumo de los materiales comprometidos.
- [ ] CA-05: Registrar el costo externo de fabricación cuando corresponda.
- [ ] CA-06: Impedir modificaciones ordinarias una vez comenzada la fabricación.
- [ ] CA-07: Permitir marcar el pedido como listo cuando finalice su elaboración.
- [ ] CA-08: Impedir transiciones de estado inválidas.

## Consideraciones

No se gestionarán envíos individuales a laboratorios, recepción de trabajos ni reprocesamientos.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API y trazabilidad actualizados.

## HU-53 · issue #53

[HU-53 — Finalizar ventas y entregar pedidos](https://github.com/agustinmend/AplicacionesWebFinal/issues/53) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero finalizar las ventas directas y entregar los pedidos que cumplan las condiciones comerciales, para registrar correctamente las salidas de productos.

## Rol

Recepcionista.

## Fuente

ENT-01: prohibición de entregar pedidos con saldo pendiente.
ENT-02: registro de saldos durante la entrega.

## Reglas de negocio relacionadas

RN-05, RN-08.

## Dependencias

HU-41, HU-46 y HU-56.

## Criterios de aceptación

- [ ] CA-01: Verificar que el pedido se encuentre completamente pagado.
- [ ] CA-02: Verificar que los pedidos personalizados estén listos para entregar.
- [ ] CA-03: Permitir finalizar ventas directas sin pasar por fabricación.
- [ ] CA-04: Registrar la salida de las unidades correspondientes que todavía estén reservadas.
- [ ] CA-05: Evitar descontar nuevamente materiales consumidos durante la fabricación.
- [ ] CA-06: Registrar el estado ENTREGADO y la fecha de entrega.
- [ ] CA-07: Impedir entregas duplicadas.
- [ ] CA-08: Ejecutar la entrega y los movimientos correspondientes dentro de una misma transacción.

## Consideraciones

Absorbe la finalización de ventas directas correspondiente a HU-55.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-54 · issue #54

[HU-54 — Cancelar pedido y liberar reservas](https://github.com/agustinmend/AplicacionesWebFinal/issues/54) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero cancelar pedidos y determinar los costos comprometidos, para liberar las existencias reutilizables y establecer cuánto puede devolverse al cliente.

## Rol

Administrador.

## Fuente

ENT-01: cancelaciones y retención de costos de materiales.

## Reglas de negocio relacionadas

RN-06, RN-08 y RN-09.

## Criterios de aceptación

- [ ] CA-01: Permitir cancelar únicamente pedidos registrados, confirmados, en fabricación o listos para entregar.
- [ ] CA-02: Determinar, a partir del estado actual del pedido, si comenzó su fabricación antes de efectuar la cancelación.
- [ ] CA-03: Determinar los costos históricos de los materiales comprometidos.
- [ ] CA-04: Calcular el importe máximo que puede reembolsarse.
- [ ] CA-05: Liberar únicamente las unidades reservadas que continúen siendo reutilizables.
- [ ] CA-06: Impedir la reincorporación de materiales consumidos, perdidos o defectuosos.
- [ ] CA-07: Impedir cancelaciones y liberaciones duplicadas.

## Dependencias

HU-41 y HU-56.

## Consideraciones

El reembolso efectivo se gestionará mediante HU-59. No se requerirá consultar registros individuales de laboratorio.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-56 · issue #56

[HU-56 — Registrar pagos y confirmar pedidos](https://github.com/agustinmend/AplicacionesWebFinal/issues/56) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero registrar los pagos realizados por un cliente mediante efectivo, QR o una combinación de ambos, para mantener actualizado el importe abonado y el saldo pendiente de su pedido.

## Rol

Recepcionista.

## Fuente

ENT-01: política de anticipos, métodos de pago y prohibición de ventas a crédito.
ENT-02: registro de pagos en efectivo y QR, comprobantes y cálculo de saldos.

## Reglas de negocio relacionadas

RN-04, RN-05.

## Criterios de aceptación

- [ ] CA-01: Permitir registrar pagos en efectivo, mediante QR o combinando ambos métodos.
- [ ] CA-02: Registrar los importes correspondientes a cada método de pago.
- [ ] CA-03: Calcular automáticamente el importe abonado y el saldo pendiente.
- [ ] CA-04: Confirmar el pedido al alcanzar el anticipo mínimo conforme a RN-04.
- [ ] CA-05: Impedir pagos superiores al saldo pendiente, considerando el importe aplicado al pedido y no el efectivo recibido para dar cambio.
- [ ] CA-06: Permitir el anticipo y la liquidación del saldo sin establecer planes de cuotas ni créditos.
- [ ] CA-07: Registrar la fecha, importe y método de pago de cada operación.
- [ ] CA-08: Impedir que un mismo registro de pago se contabilice dos veces.
- [ ] CA-09: Calcular el anticipo mínimo utilizando la política comercial correspondiente al pedido.
- [ ] CA-10: Mantener el estado REGISTRADO cuando el importe abonado sea insuficiente.
- [ ] CA-11: Impedir confirmaciones manuales que incumplan la política de anticipo.

## Dependencias

HU-10 y HU-41.

## Consideraciones

Absorbe HU-45.

La confirmación del pedido será una consecuencia automática del registro del pago, no una operación independiente.

La comprobación de los pagos QR se realizará fuera del sistema mediante el procedimiento habitual de la óptica. El sistema únicamente registrará pagos efectivamente recibidos, sin almacenar comprobantes ni estados de verificación.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-59 · issue #59

[HU-59 — Registrar un reembolso](https://github.com/agustinmend/AplicacionesWebFinal/issues/59) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero registrar reembolsos asociados a pedidos cancelados, para devolver al cliente los importes autorizados sin superar los límites comerciales.

## Rol

Administrador.

## Fuente

ENT-01: devoluciones y deducción del costo de materiales.
ENT-02: autorización de devoluciones por los propietarios.

## Reglas de negocio relacionadas

RN-06.

## Dependencias

HU-54, HU-56.

## Criterios de aceptación

- [ ] CA-01: Seleccionar un pedido cancelado.
- [ ] CA-02: Consultar los importes efectivamente recibidos y los reembolsos anteriores.
- [ ] CA-03: Calcular el importe máximo disponible para reembolso.
- [ ] CA-04: Considerar los costos de materiales comprometidos cuando corresponda.
- [ ] CA-05: Impedir reembolsos superiores al importe autorizado.
- [ ] CA-06: Registrar el pedido asociado, importe, método y fecha del reembolso.
- [ ] CA-07: Conservar los registros originales de los pagos.
- [ ] CA-08: Reflejar el reembolso en los resultados económicos correspondientes.

## Consideraciones

No se gestionarán reembolsos asociados a reclamos.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-61 · issue #61

[HU-61 — Gestionar movimientos y cierre diario de caja](https://github.com/agustinmend/AplicacionesWebFinal/issues/61) — estado consultado: OPEN.

## Historia de usuario

Como recepcionista, quiero realizar el cierre diario de caja comparando el efectivo esperado con el efectivo contado, para rendir cuentas a los propietarios e identificar posibles diferencias.

## Rol

Recepcionista.

## Fuente

ENT-02: conteo de efectivo y rendición diaria mediante registros físicos.
ENT-01: control económico diario.
Aclaración posterior de RN-17.

## Reglas de negocio relacionadas

RN-17.

## Dependencias

HU-56, HU-59.

## Criterios de aceptación

- [ ] CA-01: Identificar la sucursal y jornada que se está cerrando.
- [ ] CA-02: Permitir registrar el efectivo inicial de la jornada.
- [ ] CA-03: Calcular automáticamente los ingresos en efectivo registrados.
- [ ] CA-04: Considerar los egresos y reembolsos realizados en efectivo.
- [ ] CA-05: Mostrar los pagos QR por separado, sin sumarlos al efectivo físico.
- [ ] CA-06: Permitir introducir el importe de efectivo contado.
- [ ] CA-07: Calcular la diferencia entre el efectivo contado y el esperado.
- [ ] CA-08: Permitir finalizar el cierre aunque exista una diferencia.
- [ ] CA-09: Permitir registrar observaciones sobre las diferencias.
- [ ] CA-10: Conservar los importes calculados, fecha y recepcionista responsable.
- [ ] CA-11: Evitar cierres duplicados para la misma sucursal y jornada.
- [ ] CA-12: Registrar egresos de efectivo indicando concepto, importe y responsable.
- [ ] CA-13: Exigir importes de egreso mayores que cero.
- [ ] CA-14: Asociar los movimientos a la sucursal y jornada correspondiente.
- [ ] CA-15: Evitar contabilizar dos veces los movimientos generados por pagos y reembolsos.

## Consideraciones

Absorbe HU-60.

Utilizar una misma vista de caja para registrar los movimientos y efectuar el cierre diario.

No implementar categorías de gastos, sanciones automáticas ni procesos contables adicionales.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada cuando corresponda.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-68 · issue #68

[HU-68 — Consultar rendimiento comercial](https://github.com/agustinmend/AplicacionesWebFinal/issues/68) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero consultar el rendimiento económico de las operaciones comerciales, para conocer los ingresos, costos y utilidades de la óptica.

## Rol

Administrador.

## Fuente

ENT-01: control económico y cálculo de ganancias descontando costos.

## Reglas de negocio relacionadas

RN-16.

## Dependencias

HU-09, HU-41, HU-46, HU-53 y HU-59.

## Criterios de aceptación

- [ ] CA-01: Consultar ingresos correspondientes a las operaciones comerciales.
- [ ] CA-02: Considerar los costos históricos de los productos y materiales.
- [ ] CA-03: Considerar los costos externos de fabricación cuando correspondan.
- [ ] CA-04: Descontar los reembolsos sin contabilizarlos dos veces.
- [ ] CA-05: Diferenciar los anticipos de las ventas finalizadas.
- [ ] CA-06: Calcular los resultados desde el backend Django.
- [ ] CA-07: Permitir filtrar por sucursal y período.
- [ ] CA-08: Restringir el acceso a administradores.

## Consideraciones

Esta funcionalidad corresponde a una de las tres vistas administrativas personalizadas de React respaldadas por Django. No se gestionarán costos mediante trabajos individuales de laboratorio.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Vista administrativa personalizada en React.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-69 · issue #69

[HU-69 — Consultar y controlar inventario](https://github.com/agustinmend/AplicacionesWebFinal/issues/69) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero consultar el estado y los movimientos de inventario de las sucursales, para identificar existencias disponibles, reservas, pérdidas y necesidades de reposición.

## Rol

Administrador.

## Fuente

ENT-01: control de existencias, reservas, pérdidas y stock mínimo.
ENT-01, 14:58–16:39 y 25:25–27:27.

## Reglas de negocio relacionadas

RN-08, RN-09 y RN-10.

## Dependencias

HU-05, HU-24, HU-28 y HU-30.

## Criterios de aceptación

- [ ] CA-01: Consultar las existencias por producto y sucursal.
- [ ] CA-02: Diferenciar cantidades disponibles, reservadas y defectuosas.
- [ ] CA-03: Identificar los productos con stock igual o inferior al mínimo.
- [ ] CA-04: Consultar el historial de movimientos de inventario.
- [ ] CA-05: Consultar las pérdidas y sus costos registrados.
- [ ] CA-06: Permitir filtrar por producto, categoría, sucursal y tipo de movimiento.
- [ ] CA-07: Realizar paginación, búsqueda y ordenamiento desde el servidor.
- [ ] CA-08: Restringir el acceso a administradores.

## Consideraciones

Esta funcionalidad corresponde a una vista administrativa personalizada respaldada por Django. Django consulta los datos operativos, mientras que Flask ejecuta los movimientos y modificaciones de inventario.

No se gestionarán órdenes de compra ni proveedores.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Vista administrativa personalizada en React.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-70 · issue #70

[HU-70 — Consultar resumen financiero y cierres de caja](https://github.com/agustinmend/AplicacionesWebFinal/issues/70) — estado consultado: OPEN.

## Historia de usuario

Como administrador, quiero consultar un resumen de los ingresos, egresos y cierres de caja, para supervisar los movimientos económicos de las sucursales.

## Rol

Administrador.

## Fuente

ENT-01 y ENT-02: control económico y rendición diaria de caja.
Rúbrica: vistas administrativas personalizadas.

## Reglas de negocio relacionadas

RN-17 — Conciliación diaria de caja.

## Dependencias

HU-56, HU-59 y HU-61.

## Criterios de aceptación

- [ ] CA-01: Mostrar ingresos en efectivo y QR por separado.
- [ ] CA-02: Mostrar egresos y reembolsos sin duplicarlos.
- [ ] CA-03: Mostrar cierres de caja y diferencias.
- [ ] CA-05: Filtrar por sucursal y período.
- [ ] CA-06: Realizar los cálculos en el backend.
- [ ] CA-07: Restringir el acceso a administradores.
- [ ] CA-08: Consultar el detalle de los cierres diarios registrados.
- [ ] CA-09: Mostrar efectivo inicial, esperado, contado y diferencia.
- [ ] CA-10: Mostrar las observaciones y responsables de los cierres.
- [ ] CA-11: Conservar los valores originales registrados durante el cierre.
- [ ] CA-12: Permitir filtrar y paginar los cierres desde el servidor.

## Consideraciones

Absorbe HU-62.

Las diferencias de caja serán evaluadas por los propietarios fuera del sistema.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Vista administrativa personalizada en React.
- [ ] Autorización validada en el backend.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-71 · issue #71

[HU-71 — Iniciar y cerrar sesión](https://github.com/agustinmend/AplicacionesWebFinal/issues/71) — estado consultado: OPEN.

## Historia de usuario

Como usuario del sistema, quiero iniciar y cerrar mi sesión de forma segura, para acceder a las funcionalidades correspondientes a mi rol y proteger mi información.

## Rol

Usuario del sistema.

## Fuente

Rúbrica: autenticación compartida, tres modalidades de autenticación y aislamiento entre sesiones.

## Criterios de aceptación

- [ ] CA-01: Permitir autenticarse mediante Google, GitHub y usuario y contraseña.
- [ ] CA-02: Utilizar una fuente de identidad compartida.
- [ ] CA-03: Validar el mismo token de acceso en Django y Flask.
- [ ] CA-04: Identificar al usuario y sus roles.
- [ ] CA-05: Rechazar credenciales o tokens inválidos.
- [ ] CA-06: Dirigir al usuario a la interfaz correspondiente a sus roles.
- [ ] CA-07: Permitir cerrar sesión desde cualquier vista privada.
- [ ] CA-08: Eliminar las credenciales y limpiar la caché, formularios y estado del usuario anterior.
- [ ] CA-09: Impedir que un nuevo usuario visualice información de la sesión anterior.

## Consideraciones

Absorbe HU-72.

No implementar mecanismos propios de autenticación o recuperación de contraseñas si el proveedor seleccionado permite resolverlos.

## Definición de terminado

- [ ] Funcionalidad implementada.
- [ ] Autenticación compartida verificada.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Documentación y trazabilidad actualizadas.

## HU-73 · issue #73

[HU-73 — Acceder a funcionalidades según el rol](https://github.com/agustinmend/AplicacionesWebFinal/issues/73) — estado consultado: CLOSED.

## Historia de usuario

Como usuario autenticado, quiero acceder únicamente a las funcionalidades e información correspondientes a mis roles, para trabajar dentro de mis responsabilidades y proteger la información de otros usuarios.

## Rol

Usuario autenticado.

## Fuente

ENT-01: restricciones comerciales y acceso a información clínica.
Rúbrica: cuatro roles, vistas diferenciadas, autorización en endpoints y control de propiedad.

## Dependencias

HU-71

## Criterios de aceptación

- [ ] CA-01: Presentar interfaces y navegación diferenciadas para los cuatro roles.
- [ ] CA-02: Permitir a usuarios con múltiples roles acceder a sus funciones autorizadas.
- [ ] CA-03: Validar los permisos desde los endpoints de Django y Flask.
- [ ] CA-04: Responder HTTP 401 ante solicitudes sin autenticación realizadas a endpoints privados.
- [ ] CA-05: Responder HTTP 403 ante operaciones sin permisos.
- [ ] CA-06: Restringir al cliente a sus propios recursos privados.
- [ ] CA-07: Impedir que recepción acceda al historial de graduaciones restringido, permitiendo únicamente consultar la información necesaria para gestionar pedidos.
- [ ] CA-08: No conceder automáticamente permisos clínicos a administradores.
- [ ] CA-09: Aplicar las restricciones incluso mediante peticiones directas a la API.
- [ ] CA-10: Utilizar cuatro roles fijos: administrador, recepcionista, optometrista y cliente.
- [ ] CA-11: Administrar las asignaciones de roles desde una única fuente de identidad.
- [ ] CA-12: Impedir que un usuario se asigne privilegios por cuenta propia.
- [ ] CA-13: Aplicar las asignaciones de roles de forma consistente en Django y Flask.
- [ ] CA-14: Verificar mediante pruebas que un cliente no pueda acceder a recursos privados de otro cliente.

## Consideraciones

No implementar un CRUD de roles.

La asignación de roles podrá realizarse mediante las herramientas administrativas del proveedor de identidad seleccionado, siempre que se cumplan las restricciones de seguridad y administración compartida de la rúbrica.

## Definición de terminado

- [ ] Funcionalidad implementada.
- [ ] Integración con los componentes correspondientes.
- [ ] Pruebas de autenticación y autorización aprobadas.
- [ ] Documentación técnica actualizada.
- [ ] Matriz de trazabilidad actualizada.

## HU-75 · issue #74

[HU-75 — Consultar catálogo público](https://github.com/agustinmend/AplicacionesWebFinal/issues/74) — estado consultado: OPEN.

## Historia de usuario

Como visitante de la página web, quiero consultar los productos, modelos, materiales y tratamientos ofrecidos por la óptica, para conocer las alternativas disponibles antes de realizar una compra o solicitar un pedido.

## Actor

Visitante, autenticado o no autenticado.

## Fuente

- ENT-03, 03:10–03:50: consulta y selección de modelos y características.
- ENT-03, 05:32–05:59: interés en conocer los materiales y tratamientos disponibles.

## Reglas de negocio relacionadas

RN-01, RN-02, RN-08 y RN-09, mediante la consulta de información comercial.

## Dependencias

HU-05, HU-09 y HU-11.

## Criterios de aceptación

- [ ] CA-01: Permitir consultar el catálogo sin iniciar sesión.
- [ ] CA-02: Mostrar los productos activos ofrecidos por la óptica.
- [ ] CA-03: Mostrar modelos, características, materiales y tratamientos disponibles.
- [ ] CA-04: Mostrar los precios de venta establecidos cuando corresponda.
- [ ] CA-05: Mostrar las promociones vigentes.
- [ ] CA-06: Permitir buscar y filtrar los productos.
- [ ] CA-07: Realizar paginación, filtrado y ordenamiento desde el servidor.
- [ ] CA-08: No exponer costos internos ni información administrativa.
- [ ] CA-09: Mostrar estados de carga, error y ausencia de resultados.

## Consideraciones

La consulta del catálogo es pública. Solamente se requerirá autenticación cuando el visitante quiera realizar una operación privada, como solicitar un pedido.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Acceso público y restricciones de información verificados.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-76 · issue #75

[HU-76 — Consultar historial de graduaciones](https://github.com/agustinmend/AplicacionesWebFinal/issues/75) — estado consultado: OPEN.

## Historia de usuario

Como cliente, quiero consultar mis graduaciones anteriores, para conocer la evolución de mis medidas y recuperar la información utilizada en la elaboración de mis lentes.

## Rol

Cliente.

## Fuente

- ENT-03, 02:27–03:50: necesidad de recuperar las medidas utilizadas anteriormente.
- ENT-03, 03:50–04:12: interés en conocer la evolución de sus graduaciones.

## Reglas de negocio relacionadas

RN-12.

Control de propiedad de recursos exigido por la rúbrica.

## Dependencias

HU-32, HU-33, HU-37, HU-71 y HU-73.

## Criterios de aceptación

- [ ] CA-01: Requerir autenticación para acceder a las graduaciones.
- [ ] CA-02: Mostrar únicamente las graduaciones correspondientes al cliente autenticado.
- [ ] CA-03: Mostrar las fechas y medidas registradas.
- [ ] CA-04: Permitir consultar las graduaciones utilizadas en pedidos anteriores.
- [ ] CA-05: Ordenar cronológicamente los resultados.
- [ ] CA-06: Impedir que el cliente modifique sus graduaciones.
- [ ] CA-07: Impedir el acceso a graduaciones de otros clientes desde el backend.
- [ ] CA-08: Mostrar un estado informativo cuando no existan graduaciones registradas.

## Consideraciones

La consulta de una graduación anterior no implica que esta continúe siendo adecuada para fabricar nuevos lentes.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autenticación, autorización y propiedad verificadas.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-77 · issue #76

[HU-77 — Consultar historial y estado de pedidos propios](https://github.com/agustinmend/AplicacionesWebFinal/issues/76) — estado consultado: OPEN.

## Historia de usuario

Como cliente, quiero consultar mis pedidos actuales y anteriores, para recuperar las características de los productos adquiridos y conocer el progreso de mis pedidos.

## Rol

Cliente.

## Fuente

- ENT-03, 01:32–01:45: información sobre la fecha aproximada de entrega y disponibilidad del pedido.
- ENT-03, 02:27–03:50: recuperación de modelos, medidas y características de pedidos anteriores.

## Reglas de negocio relacionadas

RN-04, RN-05 y RN-12.

## Dependencias

HU-42, HU-71 y HU-73.

## Criterios de aceptación

- [ ] CA-01: Requerir autenticación para consultar pedidos personales.
- [ ] CA-02: Mostrar únicamente los pedidos correspondientes al cliente autenticado.
- [ ] CA-03: Consultar los productos, modelos, materiales y tratamientos adquiridos.
- [ ] CA-04: Consultar las medidas utilizadas cuando corresponda.
- [ ] CA-05: Mostrar el estado actual del pedido.
- [ ] CA-06: Mostrar la fecha estimada de entrega cuando esté disponible.
- [ ] CA-07: Informar cuando el pedido esté listo para recoger.
- [ ] CA-08: Mostrar el importe total, importe abonado y saldo pendiente.
- [ ] CA-09: Permitir consultar el historial mediante paginación, filtrado y ordenamiento desde el servidor.
- [ ] CA-10: Impedir el acceso a pedidos de otros clientes.

## Consideraciones

La consulta de importes y saldos constituye una decisión de diseño complementaria.

No se proporcionará acceso a costos internos, observaciones administrativas ni información privada de terceros.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autenticación, autorización y propiedad verificadas.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.

## HU-78 · issue #77

[HU-78 — Solicitar un pedido en línea](https://github.com/agustinmend/AplicacionesWebFinal/issues/77) — estado consultado: OPEN.

## Historia de usuario

Como cliente, quiero solicitar productos o lentes personalizados desde la página web, utilizando las características de productos y graduaciones anteriores cuando corresponda, para evitar desplazamientos innecesarios a la óptica.

## Roles

Cliente y personal autorizado de la óptica.

## Fuente

- ENT-03, 02:27–03:50: necesidad de solicitar lentes similares en caso de urgencia.
- ENT-03, 04:20–04:45: interés en seleccionar modelos y solicitar lentes en línea utilizando medidas anteriores.

## Reglas de negocio relacionadas

RN-01, RN-02, RN-03, RN-04, RN-05, RN-08 y RN-12.

## Dependencias

HU-41, HU-56, HU-71, HU-73, HU-75, HU-76 y HU-77.

## Criterios de aceptación

- [ ] CA-01: Requerir autenticación para enviar una solicitud.
- [ ] CA-02: Permitir seleccionar productos ofrecidos por la óptica.
- [ ] CA-03: Permitir seleccionar los materiales, modelos y tratamientos correspondientes.
- [ ] CA-04: Permitir utilizar las características de un pedido anterior como referencia.
- [ ] CA-05: Permitir indicar una graduación propia previamente registrada cuando corresponda.
- [ ] CA-06: Permitir enviar la solicitud a la óptica.
- [ ] CA-07: Permitir al personal autorizado consultar y revisar las solicitudes recibidas.
- [ ] CA-08: Verificar la disponibilidad, condiciones comerciales y requisitos de prescripción antes de autorizar el procesamiento.
- [ ] CA-09: Permitir al cliente conocer el resultado de su solicitud.
- [ ] CA-10: Impedir que una solicitud autorice directamente la fabricación incumpliendo las reglas de negocio.
- [ ] CA-11: Aplicar las reglas comerciales existentes a los pedidos originados en línea.

## Consideraciones

No se establecerá una vigencia automática para las graduaciones anteriores sin aprobación de los propietarios.

El procedimiento específico de revisión y aceptación de solicitudes deberá validarse con los responsables de la óptica.

No se contempla una pasarela de pagos en línea ni un servicio de entrega a domicilio.

## Definición de terminado

- [ ] Backend implementado por capas.
- [ ] Interfaz React implementada.
- [ ] Autenticación, autorización y propiedad verificadas.
- [ ] Reglas de negocio aplicadas.
- [ ] Pruebas automatizadas aprobadas.
- [ ] Contrato API actualizado.
- [ ] Matriz de trazabilidad actualizada.
