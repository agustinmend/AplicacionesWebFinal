# SPEC-011 — Reportes y vistas administrativas

## 1. Objetivo

Implementar tres vistas administrativas personalizadas que permitan al administrador de Óptica Río consultar las utilidades comerciales, el estado del inventario y la situación financiera del negocio.

Completar la responsabilidad funcional de Django mediante consultas, agregaciones y reglas económicas sobre los datos compartidos de PostgreSQL.

Proporcionar información útil para la toma de decisiones sin incorporar funcionalidades contables avanzadas.

## 2. Historias de usuario

- HU-68: Consultar reporte de utilidades.
- HU-69: Consultar resumen de inventario.
- HU-70: Consultar resumen financiero.

Antes de comenzar, recuperar las tres historias mediante GitHub CLI y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Consultar RN-08, RN-09, RN-10, RN-16 y RN-17 en REGLAS.md.

Contrastar los requisitos con las historias vigentes.

Informar cualquier contradicción y no introducir reglas de negocio no aprobadas.

## 3. Backend responsable

Las tres funcionalidades deberán implementarse en Django, utilizando Django REST Framework y Django ORM.

Django será responsable de:

- Consultar y calcular utilidades.
- Generar resúmenes administrativos de inventario.
- Generar resúmenes financieros.
- Realizar agregaciones y consultas económicas.
- Exponer los endpoints correspondientes.

Flask conservará las responsabilidades operativas implementadas anteriormente.

Django consultará directamente las tablas compartidas de PostgreSQL.

No realizar solicitudes HTTP entre backends para obtener información disponible en la base de datos.

No duplicar las operaciones comerciales existentes.

## 4. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-003: Productos y políticas comerciales.
- SPEC-005: Inventario.
- SPEC-007: Pedidos y descuentos.
- SPEC-008: Pagos, fabricación y entrega.
- SPEC-009: Cancelaciones y reembolsos.
- SPEC-010: Gestión y cierre de caja.

Reutilizar los modelos Django y servicios existentes.

## 5. Modelo de datos

No crear tablas ni campos adicionales.

Utilizar las tablas existentes:

- users.
- branches.
- product_categories.
- products.
- inventory.
- inventory_movements.
- orders.
- order_items.
- payments.
- cash_expenses.
- cash_closings.

No almacenar reportes calculados en tablas independientes.

No crear tablas de estadísticas, indicadores, balances, utilidades ni dashboards.

No generar migraciones innecesarias.

Los reportes deberán calcularse a partir de los registros existentes.

## 6. Requisitos comunes de los reportes

Los reportes deberán permitir seleccionar la sucursal o consultar información consolidada de todas las sucursales.

Los reportes históricos deberán admitir filtros por período.

Utilizar America/La_Paz como zona horaria comercial.

Mantener los cálculos monetarios utilizando Decimal.

Ejecutar agregaciones, búsqueda, filtrado, paginación y ordenamiento desde PostgreSQL.

Los indicadores generales deberán considerar todos los registros que cumplan los filtros, no únicamente los registros de la página actualmente visible.

No generar datos ficticios cuando no existan resultados.

Mostrar indicadores en cero o estados vacíos según corresponda.

## 7. HU-68 — Reporte de utilidades

Implementar una vista administrativa que permita conocer el resultado económico de las operaciones comerciales.

Mostrar como mínimo:

- Ingresos netos de operaciones consideradas.
- Descuentos comerciales.
- Costos históricos de productos.
- Costos externos de fabricación.
- Costos de materiales consumidos en pedidos cancelados.
- Resultado económico.
- Margen de utilidad cuando corresponda.

Distinguir los pedidos entregados, cancelados y todavía activos.

No tratar automáticamente todos los anticipos como utilidades.

No utilizar el precio actual del catálogo para determinar costos históricos.

## 8. RN-16 — Ingresos netos

Obtener los importes económicos utilizando las transacciones existentes de payments.

Calcular:

net_paid_amount = total de PAYMENT - total de REFUND

Utilizar transacciones efectivamente registradas.

No considerar pagos pendientes, rechazados o sujetos a verificación, porque estos estados no existen en el modelo aprobado.

No deducir dos veces los descuentos.

Los descuentos ya se encuentran reflejados en el total comercial que debe pagar el cliente.

Distinguir el importe comercial del pedido del importe efectivamente recibido.

## 9. RN-16 — Costos históricos

Para pedidos entregados, obtener el costo histórico de los detalles activos mediante:

product_cost = suma de quantity × unit_cost

Utilizar los valores almacenados en order_items.

Excluir los detalles retirados cuya cantidad sea cero.

Incorporar manufacturing_cost cuando corresponda.

El costo externo de fabricación no deberá duplicar costos ya incluidos en los detalles.

No sumar nuevamente los movimientos EXIT de productos cuyo costo ya se encuentre contabilizado en order_items.

No obtener los costos históricos desde products.cost.

## 10. Utilidad de pedidos entregados

Para cada pedido entregado, calcular el resultado comercial mediante:

order_profit = net_paid_amount - product_cost - manufacturing_cost

Utilizar delivered_at como referencia temporal del reporte de operaciones entregadas.

Un pedido registrado en una fecha y entregado posteriormente deberá incorporarse al período correspondiente a su entrega.

Los importes de todos los pagos asociados al pedido deberán considerarse para obtener su resultado comercial, aunque los pagos se hayan registrado en fechas diferentes.

No presentar el resultado de pedidos todavía activos como utilidad realizada.

Permitir resultados negativos.

No convertir automáticamente pérdidas en cero.

## 11. Resultado de pedidos cancelados

Para pedidos cancelados, calcular de forma separada:

cancelled_order_result = net_paid_amount - consumed_material_cost - manufacturing_cost

Obtener el costo de materiales consumidos utilizando los movimientos históricos asociados al pedido.

No utilizar el costo de todos los detalles originalmente reservados, porque parte de los productos puede haber regresado al inventario.

Reutilizar los criterios implementados en SPEC-009.

No contabilizar como pérdida los productos liberados y recuperados correctamente.

No asumir que un importe todavía reembolsable representa una utilidad definitiva.

Mostrar los importes retenidos y los reembolsos efectuados, diferenciando aquellos pedidos cuya devolución todavía pueda requerir intervención administrativa.

## 12. Limitación temporal de pedidos cancelados

El modelo aprobado no contiene cancelled_at ni historial de estados.

Por lo tanto, no utilizar created_at como si representara la fecha de cancelación.

No inferir la fecha de cancelación mediante el último movimiento de inventario o último pago cuando esa relación no esté garantizada.

Mostrar el resultado de pedidos cancelados como un indicador separado, especificando claramente el criterio temporal utilizado, por ejemplo, fecha de registro del pedido.

No presentar este resultado como utilidad realizada específicamente durante un período de cancelación que el modelo no permite determinar.

Documentar esta limitación.

No añadir campos nuevos sin autorización.

## 13. Costos por defectos y pérdidas

Obtener los costos económicos de movimientos DEFECT y LOSS mediante:

movement_cost = quantity × unit_cost

Considerar el período de registro de los movimientos.

Mostrar estos costos de manera diferenciada en el reporte.

Evitar contabilizar dos veces las mismas pérdidas cuando ya formen parte del costo de un pedido.

No considerar movimientos RESERVE, RELEASE o ENTRY como pérdidas económicas.

No sumar nuevamente los movimientos EXIT que correspondan a ventas cuyo costo ya esté incluido en los detalles.

## 14. Resultado comercial y egresos

Mostrar separadamente:

- Utilidad de ventas entregadas.
- Resultado de pedidos cancelados.
- Costos por defectos y pérdidas.
- Egresos de caja.

No sumar indiscriminadamente todos los costos y egresos para presentar una utilidad neta contable.

Los egresos pueden incluir conceptos que ya estén considerados en costos comerciales.

La estructura actual no permite clasificar completamente estos conceptos.

No presentar un resultado contable exacto si los datos disponibles únicamente permiten calcular un resultado comercial operativo.

Si HU-68 establece una fórmula específica, utilizarla y documentar sus componentes para impedir dobles contabilizaciones.

## 15. Margen de utilidad

Cuando el ingreso neto considerado sea mayor a cero, calcular:

profit_margin_percentage = profit / net_revenue × 100

Cuando el ingreso neto sea cero o negativo, representar el margen como no aplicable.

No generar divisiones por cero.

Mantener una precisión decimal consistente.

Distinguir margen de utilidad de porcentaje de ganancia aplicado al costo en RN-01.

## 16. Consulta detallada de utilidades

Permitir consultar las operaciones que componen el reporte.

Mostrar:

- Identificador del pedido.
- Sucursal.
- Tipo de pedido.
- Estado.
- Fecha de referencia correspondiente.
- Ingreso neto.
- Costo de productos o materiales consumidos.
- Costo externo de fabricación.
- Resultado económico.

Permitir filtros y ordenamiento desde el servidor.

Utilizar paginación.

No devolver información clínica.

No cargar todos los pedidos en memoria.

## 17. HU-69 — Resumen administrativo de inventario

Implementar una vista administrativa para conocer el estado del inventario por sucursal.

Mostrar:

- Cantidad total de unidades disponibles.
- Cantidad total de unidades reservadas.
- Cantidad total de unidades defectuosas.
- Productos con stock igual o inferior al mínimo.
- Productos sin disponibilidad.
- Costos registrados de defectos y pérdidas.

Distinguir claramente la situación actual del inventario de los movimientos históricos.

## 18. Existencias actuales

Consultar los campos existentes de inventory.

Obtener:

- available_quantity.
- reserved_quantity.
- defective_quantity.
- minimum_stock.

Reutilizar el criterio implementado en RN-10:

available_quantity <= minimum_stock

No crear estados adicionales de inventario.

No contar las unidades reservadas como disponibles para venta.

No contar las unidades defectuosas como comercializables.

No contabilizar las unidades perdidas como existencias físicas.

La condición de stock mínimo deberá calcularse desde PostgreSQL.

## 19. Productos sin registros de inventario

Considerar los productos que requieran control de stock y todavía no posean un registro de inventario en la sucursal seleccionada.

Representar su disponibilidad como cero cuando corresponda.

No generar registros de inventario únicamente para elaborar un reporte.

Excluir los productos que no requieran control de stock de los indicadores de existencias.

Mantener la coherencia con la consulta de disponibilidad implementada anteriormente.

## 20. Valoración referencial del inventario

Cuando los criterios de HU-69 requieran una valoración económica, calcular una estimación utilizando el costo vigente del producto.

Distinguir:

- Valor referencial de existencias disponibles.
- Valor referencial de existencias reservadas.
- Valor referencial de existencias defectuosas.

Identificar estos valores como estimaciones basadas en costos actuales.

No presentarlos como valoración contable histórica exacta.

El modelo no implementa FIFO, promedio ponderado ni gestión de lotes.

No incorporar estos mecanismos en esta etapa.

## 21. Defectos y pérdidas históricas

Consultar movimientos DEFECT y LOSS.

Permitir filtrar por:

- Sucursal.
- Producto.
- Categoría.
- Período.

Mostrar cantidades y costos históricos.

No confundir la cantidad actualmente defectuosa con la suma histórica de todos los defectos registrados durante un período.

No almacenar indicadores calculados.

## 22. Consulta detallada de inventario

Mostrar:

- Producto.
- Categoría.
- Sucursal.
- Cantidad disponible.
- Cantidad reservada.
- Cantidad defectuosa.
- Stock mínimo.
- Condición de disponibilidad.

Permitir búsqueda por producto.

Permitir filtros por sucursal, categoría y condición de stock.

Permitir ordenamiento por disponibilidad, cantidades reservadas y stock mínimo.

Realizar paginación directamente desde PostgreSQL.

No duplicar las funcionalidades operativas de registro de entradas o ajustes de inventario.

Esta vista administrativa será de consulta.

## 23. HU-70 — Resumen financiero

Implementar una vista administrativa que permita conocer los movimientos monetarios del negocio durante un período determinado.

Mostrar como mínimo:

- Ingresos en efectivo.
- Ingresos QR.
- Reembolsos en efectivo.
- Reembolsos QR.
- Egresos de caja.
- Ingresos netos.
- Flujo neto registrado.
- Información de cierres.
- Diferencias de caja.

Reutilizar los servicios y consultas de SPEC-010.

No duplicar las fórmulas de RN-17.

## 24. Ingresos y reembolsos

Obtener los ingresos desde payments con transaction_type igual a PAYMENT.

Obtener los reembolsos desde payments con transaction_type igual a REFUND.

Agrupar los importes por método de pago y período.

Utilizar la fecha de cada transacción económica.

No utilizar la fecha del pedido para determinar cuándo ingresó o salió el dinero.

No excluir los pagos de pedidos que posteriormente fueron cancelados.

No considerar los importes comerciales pendientes como dinero recibido.

## 25. Flujo financiero

Calcular:

cash_net = cash_income - cash_refunds - cash_expenses

qr_net = qr_income - qr_refunds

total_net_flow = cash_net + qr_net

No incorporar el efectivo inicial de los cierres como un ingreso comercial.

No considerar el flujo financiero como equivalente a utilidad.

No contabilizar nuevamente los reembolsos como egresos de caja.

No descontar automáticamente el costo de los productos vendidos o fabricados del flujo de efectivo, salvo que exista una salida monetaria registrada.

Permitir resultados negativos.

## 26. Resumen de cierres

Consultar los registros de cash_closings correspondientes a los filtros seleccionados.

Mostrar:

- Cantidad de cierres.
- Cantidad de cierres con faltantes.
- Cantidad de cierres con sobrantes.
- Cantidad de cierres cuadrados.
- Importe acumulado de faltantes.
- Importe acumulado de sobrantes.

Calcular las diferencias utilizando los importes históricos de cada cierre.

No reemplazar los importes históricos por movimientos actuales.

No ocultar faltantes compensándolos visualmente con sobrantes de otras sucursales o fechas.

Cuando se muestre una diferencia neta consolidada, conservar también los importes separados.

## 27. Evolución financiera

Cuando los datos y criterios de HU-70 lo justifiquen, proporcionar una consulta agrupada por día o mes.

Mostrar:

- Ingresos.
- Reembolsos.
- Egresos.
- Flujo neto.

Realizar las agrupaciones desde PostgreSQL.

Evitar consultas independientes por cada día del período.

No introducir bibliotecas de análisis de datos ni procesamiento masivo en memoria.

No implementar predicciones financieras.

## 28. Endpoints

Implementar los siguientes endpoints en Django, adaptándolos a las convenciones existentes.

| Método | Ruta                           | Permiso                |
| ------ | ------------------------------ | ---------------------- |
| GET    | /api/reports/profits           | read\:profits          |
| GET    | /api/reports/profits/details   | read\:profits          |
| GET    | /api/reports/inventory         | read\:inventory-report |
| GET    | /api/reports/inventory/details | read\:inventory-report |
| GET    | /api/reports/financial         | read\:financial-report |
| GET    | /api/reports/financial/details | read\:financial-report |

Incorporar únicamente los endpoints auxiliares que sean necesarios para cumplir los criterios de las HU.

Reutilizar el decorador requires_auth de Django.

No implementar estos endpoints en Flask.

No crear permisos adicionales en Auth0.

## 29. Parámetros comunes

Admitir los parámetros aplicables a cada reporte:

- branch_id.
- date_from.
- date_to.
- search.
- page.
- limit.
- sort_by.
- sort_order.

Validar:

- Existencia de la sucursal.
- Fechas válidas.
- Coherencia del período.
- Parámetros de paginación.
- Campos de ordenamiento permitidos.

No aplicar filtros temporales directamente a las existencias actuales.

Los filtros de período de inventario deberán afectar únicamente los movimientos históricos correspondientes.

No introducir límites de períodos arbitrarios que impidan consultar los datos requeridos.

## 30. Arquitectura por capas en Django

Respetar la arquitectura existente.

### Presentación

- Endpoints de reportes.
- Decoradores.
- Lectura de parámetros.
- Invocación de servicios.
- Respuestas HTTP.

Las vistas no deberán consultar directamente el ORM.

### Servicios

- Cálculo de utilidades.
- Interpretación de indicadores de inventario.
- Cálculo de flujo financiero.
- Validación de filtros.
- Coordinación de consultas.

Los servicios no deberán depender de request ni Response.

### Repositorios

- Agregaciones mediante Django ORM.
- Consultas de pedidos y pagos.
- Consultas de inventario y movimientos.
- Consultas de egresos y cierres.
- Paginación, filtros y ordenamiento.

No implementar reglas de negocio dentro de los repositorios.

### Modelos

Reutilizar los modelos existentes.

No crear modelos nuevos para representar reportes.

## 31. Rendimiento de consultas

Utilizar las herramientas de agregación de Django ORM cuando corresponda:

- Sum.
- Count.
- F.
- Q.
- Case.
- When.
- Subquery.
- Coalesce.

Utilizar únicamente las herramientas necesarias para cada consulta.

Evitar sobreingeniería.

Prestar especial atención a las agregaciones que relacionen orders, order_items y payments.

Evitar multiplicar artificialmente importes al combinar relaciones de uno a muchos.

Por ejemplo, un pedido con dos detalles y tres pagos no deberá contabilizar seis pagos ni repetir el costo de cada detalle tres veces.

Utilizar agregaciones independientes, subconsultas u otra estrategia correctamente justificada.

No resolver estos problemas recorriendo todos los registros en Python.

## 32. Autorización

Utilizar los permisos existentes:

- read\:profits.
- read\:inventory-report.
- read\:financial-report.

Los endpoints serán accesibles únicamente mediante los permisos correspondientes.

El administrador tendrá acceso a las tres vistas según la configuración existente de Auth0.

No conceder acceso a los reportes administrativos mediante permisos generales de consulta operativa.

Por ejemplo, read\:inventory no implica read\:inventory-report.

No confiar exclusivamente en la protección de rutas de React.

## 33. Frontend — Vista administrativa de utilidades

Crear una página de utilidades integrada en la navegación del administrador.

Incorporar:

- Filtros por sucursal y período.
- Indicadores económicos.
- Desglose de costos.
- Resultado de pedidos entregados.
- Resultado separado de pedidos cancelados.
- Tabla paginada de operaciones.

Mostrar resultados positivos y negativos de manera clara.

No incluir información redundante o indicadores sin una interpretación concreta.

## 34. Frontend — Vista administrativa de inventario

Crear una página de resumen de inventario.

Incorporar:

- Filtro por sucursal.
- Filtro por categoría.
- Indicadores de existencias.
- Cantidad de productos con stock bajo.
- Cantidad de productos sin disponibilidad.
- Listado paginado de productos que requieren atención.
- Resumen de defectos y pérdidas.

Permitir identificar fácilmente productos cuyo stock disponible sea igual o inferior al mínimo.

No duplicar formularios del módulo operativo de inventario.

La finalidad será facilitar la supervisión y toma de decisiones.

## 35. Frontend — Vista administrativa financiera

Crear una página de resumen financiero.

Incorporar:

- Filtros por sucursal y período.
- Ingresos separados por efectivo y QR.
- Reembolsos.
- Egresos.
- Flujo financiero neto.
- Resumen de cierres.
- Faltantes y sobrantes.
- Listado paginado de movimientos relevantes.

## 36. Integración de React con Django

Consumir los nuevos endpoints mediante el cliente HTTP de Django existente.

Utilizar el mismo Access Token de Auth0.

Reutilizar los componentes existentes de:

- Filtros.
- Selectores de sucursales.
- Tablas.
- Paginación.
- Indicadores.
- Estados de carga y error.

No refactorizar globalmente la interfaz.

## 37. Experiencia de usuario

Mantener los requisitos transversales:

- Estados de carga.
- Estados sin resultados.
- Errores claros.
- Reintento de consultas.
- Protección contra respuestas antiguas de filtros.
- Consistencia de indicadores y filtros.
- Navegación mediante teclado.
- Adaptación a pantallas pequeñas.
- Limpieza de información privada al cerrar sesión.

Los indicadores y las tablas deberán utilizar criterios de filtrado consistentes.

No mostrar resultados pertenecientes a filtros anteriores como si correspondieran a la selección actual.

## 38. Pruebas de RN-16

Verificar:

- Cálculo correcto de ingresos netos.
- Utilización de costos históricos.
- Incorporación del costo externo de fabricación.
- Conservación del resultado ante cambios posteriores del catálogo.
- Ausencia de deducción duplicada de descuentos.
- Exclusión de anticipos de la utilidad de pedidos todavía activos.
- Cálculo de utilidad negativa.
- Cálculo correcto del margen.
- Ausencia de divisiones por cero.
- Tratamiento separado de pedidos cancelados.
- Exclusión de materiales recuperados del costo de cancelación.
- Ausencia de contabilización duplicada de costos.
- Tratamiento de reembolsos efectuados.
- Identificación de importes todavía potencialmente reembolsables.

## 39. Pruebas del reporte de inventario

Verificar:

- Agregación correcta de unidades disponibles.
- Agregación correcta de unidades reservadas.
- Agregación correcta de unidades defectuosas.
- Identificación de stock inferior al mínimo.
- Identificación de stock igual al mínimo.
- Identificación de productos sin disponibilidad.
- Exclusión de productos sin control de stock.
- Tratamiento de productos sin registro de inventario.
- Independencia de sucursales.
- Filtros por categoría.
- Cálculo histórico de defectos y pérdidas.
- Diferenciación entre existencias actuales y movimientos históricos.
- Paginación y ordenamiento.

## 40. Pruebas del reporte financiero

Verificar:

- Ingresos correctos en efectivo.
- Ingresos correctos mediante QR.
- Reembolsos separados por método.
- Egresos correctos.
- Cálculo de flujo financiero neto.
- Exclusión del efectivo inicial como ingreso comercial.
- Inclusión de transacciones de pedidos cancelados.
- Ausencia de duplicación de reembolsos.
- Agregación correcta de cierres.
- Faltantes y sobrantes separados.
- Conservación de información histórica.
- Comportamiento de fechas en America/La_Paz.
- Filtros por sucursal y período.

## 41. Pruebas de agregaciones y rendimiento

Crear escenarios con:

- Pedidos con múltiples detalles.
- Pedidos con múltiples pagos.
- Pagos y reembolsos registrados en fechas diferentes.
- Productos presentes en varias sucursales.
- Diferentes movimientos de inventario.
- Períodos sin resultados.

Verificar que las consultas no multipliquen importes debido a relaciones de uno a muchos.

Comprobar que los indicadores generales no dependan de la página actualmente consultada.

Verificar la ausencia de consultas N+1 cuando corresponda.

Utilizar PostgreSQL para probar las consultas reales.

## 42. Pruebas de autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permiso correspondiente.
- Acceso permitido mediante read\:profits.
- Acceso permitido mediante read\:inventory-report.
- Acceso permitido mediante read\:financial-report.
- Rechazo de acceso mediante permisos exclusivos de recepción.
- Rechazo de acceso mediante permisos exclusivos de optometría.
- Rechazo de acceso mediante permisos exclusivos de cliente.
- Compatibilidad con el Access Token compartido.

Reutilizar el mecanismo de pruebas existente de Django.

## 43. Pruebas de integración

Verificar que las operaciones registradas por Flask se reflejen correctamente en los reportes de Django.

Incluir escenarios de:

- Venta directa finalizada.
- Pedido personalizado entregado.
- Pedido con anticipo todavía activo.
- Pedido cancelado antes de fabricación.
- Pedido cancelado después de fabricación.
- Reembolso parcial.
- Registro de defecto o pérdida.
- Registro de egreso.
- Cierre de caja con diferencia.

No utilizar valores ficticios desconectados de los registros reales de PostgreSQL para demostrar la integración.

## 44. Preparación para datos masivos

Preparar las consultas para trabajar con al menos 100.000 registros por tabla de dominio aplicable.

Ejecutar agregaciones directamente desde PostgreSQL.

Crear índices únicamente cuando exista una necesidad justificada.

No generar todavía los datos sintéticos definitivos.

No implementar cachés complejas, vistas materializadas o procesos asíncronos sin comprobar que sean necesarios.

Priorizar consultas sencillas y eficientes.

## 45. Documentación y trazabilidad

Actualizar:

- Contrato API de Django.
- Matriz de trazabilidad.
- Documentación de RN-16.
- Referencias a RN-08, RN-09, RN-10 y RN-17.
- Evidencias de pruebas.
- Diagrama de arquitectura.
- Distribución de responsabilidades entre backends.

Documentar las tres vistas administrativas personalizadas.

Documentar las fórmulas de los indicadores y sus fuentes de datos.

Identificar las limitaciones del modelo actual relacionadas con:

- Fecha de cancelación.
- Valoración histórica del inventario.
- Clasificación contable de egresos.

No ocultar estas limitaciones mediante cálculos artificiales.

## 46. Fuera de alcance

- Nuevas tablas de dominio.
- Contabilidad general.
- Facturación.
- Impuestos.
- Conciliación bancaria.
- Predicciones financieras.
- Gestión de proveedores.
- Exportación avanzada de reportes.
- Valoración de inventario mediante FIFO o promedio ponderado.
- Reportes programados.
- Nuevas funcionalidades operativas de Flask.
- Generación masiva definitiva de datos.
- Refactorizaciones generales de módulos anteriores.

## 47. Criterios de aceptación

- [ ] CA-01: Las tres funcionalidades se implementan en Django.
- [ ] CA-02: Existen tres vistas administrativas personalizadas en React.
- [ ] CA-03: Django consulta directamente la base de datos compartida.
- [ ] CA-04: Se calcula correctamente la utilidad comercial.
- [ ] CA-05: Se utilizan los costos históricos de pedidos.
- [ ] CA-06: Se consideran los reembolsos correspondientes.
- [ ] CA-07: Se diferencian anticipos de utilidades realizadas.
- [ ] CA-08: Se evita contabilizar costos e ingresos duplicados.
- [ ] CA-09: Se muestran resultados económicos negativos cuando corresponda.
- [ ] CA-10: Se consultan existencias disponibles, reservadas y defectuosas.
- [ ] CA-11: Se identifican productos con stock bajo o inexistente.
- [ ] CA-12: Se consultan defectos y pérdidas históricos.
- [ ] CA-13: Se distinguen ingresos en efectivo y QR.
- [ ] CA-14: Se calcula correctamente el flujo financiero neto.
- [ ] CA-15: Se consultan cierres y diferencias históricas.
- [ ] CA-16: Los endpoints utilizan requires_auth de Django.
- [ ] CA-17: Las consultas utilizan agregaciones y paginación desde PostgreSQL.
- [ ] CA-18: Los indicadores respetan los filtros seleccionados.
- [ ] CA-19: React consume los endpoints de Django.
- [ ] CA-20: RN-16 cuenta con pruebas automatizadas.
- [ ] CA-21: Se verifica la integración entre Flask y Django.
- [ ] CA-22: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-23: Se actualiza la documentación y trazabilidad.
- [ ] CA-24: Se cumplen los criterios vigentes de las HU correspondientes.
- [ ] CA-25: No se crean tablas ni campos innecesarios.
- [ ] CA-26: No se implementan funcionalidades fuera de alcance.

## 48. Definición de terminado

La especificación estará terminada cuando las tres vistas administrativas puedan utilizarse correctamente, los indicadores sean coherentes con los datos registrados, las reglas económicas estén respaldadas por pruebas y los criterios de las historias correspondientes hayan sido verificados.

Priorizar código sencillo, organizado, legible y fácil de explicar durante la defensa académica.

Realizar commits pequeños, coherentes y descriptivos.

No realizar push, Pull Request ni merge de SPEC-011 hasta recibir autorización.
