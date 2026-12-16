# SPEC-010 — Gestión y cierre de caja

## 1. Objetivo

Implementar la gestión de egresos, consulta de movimientos económicos y cierre diario de caja por sucursal.

Garantizar el cumplimiento de RN-17, diferenciando los movimientos en efectivo y QR, calculando el efectivo esperado y registrando las diferencias de caja sin bloquear las operaciones comerciales.

## 2. Historia de usuario

HU-61 — Gestión y cierre de caja.

Antes de comenzar, recuperar la historia mediante GitHub CLI y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Consultar RN-17 en REGLAS.md.

Contrastar la especificación con la historia vigente e informar cualquier contradicción.

## 3. Backend responsable

Esta funcionalidad deberá implementarse en Django utilizando Django REST Framework y Django ORM.

Django será responsable de:

- Registro de egresos.
- Consulta de movimientos económicos.
- Cálculo de efectivo esperado.
- Cálculo de diferencias de caja.
- Registro de cierres diarios.
- Consulta del historial de cierres.

Flask conservará la responsabilidad sobre pedidos, pagos y reembolsos.

Django consultará directamente las tablas compartidas de PostgreSQL.

No realizar solicitudes HTTP entre Flask y Django para consultar información que ya se encuentra disponible en la base de datos.

No trasladar a Django las operaciones de registro de pagos o reembolsos.

## 4. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-005: Inventario y sucursales.
- SPEC-007: Pedidos.
- SPEC-008: Pagos.
- SPEC-009: Reembolsos.

Reutilizar los modelos Django existentes de users, branches, orders y payments.

No duplicar modelos que ya representan las tablas compartidas.

## 5. Modelo de datos

Crear las siguientes tablas mediante migraciones de Django dentro del esquema content.

### cash_expenses

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| branch_id | BIGINT | FK → branches |
| amount | DECIMAL(12,2) | Mayor a cero |
| description | TEXT | NOT NULL |
| created_by_id | BIGINT | FK → users |
| created_at | TIMESTAMPTZ | NOT NULL |

### cash_closings

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| branch_id | BIGINT | FK → branches |
| closing_date | DATE | NOT NULL |
| opening_amount | DECIMAL(12,2) | No negativo |
| cash_income | DECIMAL(12,2) | No negativo |
| cash_expenses | DECIMAL(12,2) | No negativo |
| cash_refunds | DECIMAL(12,2) | No negativo |
| qr_income | DECIMAL(12,2) | No negativo |
| qr_refunds | DECIMAL(12,2) | No negativo |
| counted_amount | DECIMAL(12,2) | No negativo |
| observations | TEXT | NULL |
| closed_by_id | BIGINT | FK → users |
| created_at | TIMESTAMPTZ | NOT NULL |

Establecer una restricción UNIQUE sobre branch_id y closing_date.

No añadir campos de efectivo esperado, diferencia de caja o ingreso neto QR.

Estos importes deberán calcularse utilizando los campos existentes.

No crear tablas adicionales.

## 6. Principios de funcionamiento

Cada sucursal tendrá un cierre independiente por día.

Los movimientos económicos se obtendrán desde:

- payments para pagos y reembolsos.
- cash_expenses para egresos.

La sucursal de cada pago o reembolso se obtendrá mediante su relación con orders.branch_id.

No duplicar pagos o reembolsos en una tabla de movimientos de caja.

Los egresos registrados en cash_expenses representarán salidas de efectivo de la caja de una sucursal.

No implementar múltiples cajas físicas por sucursal.

No implementar turnos de caja ni apertura formal de caja.

El efectivo inicial se proporcionará durante la operación de cierre.

## 7. Fechas y zona horaria

Utilizar America/La_Paz como zona horaria comercial de la aplicación.

Mantener los timestamps almacenados de forma consistente en PostgreSQL.

Para consultar los movimientos de una fecha:

- Determinar el inicio del día en la zona horaria comercial.
- Determinar el inicio del siguiente día.
- Convertir ambos límites según la configuración de almacenamiento.
- Consultar los movimientos dentro de dicho intervalo.

Utilizar un intervalo con inicio inclusivo y final exclusivo.

No determinar los movimientos de caja utilizando únicamente la fecha de creación del pedido.

Utilizar la fecha de registro de cada transacción económica.

Un pedido registrado ayer cuyo pago se recibió hoy deberá contribuir a los ingresos de hoy.

## 8. Registro de egresos

Permitir registrar salidas de efectivo indicando:

- Sucursal.
- Importe.
- Descripción del egreso.

Validar:

- Existencia de la sucursal.
- Importe positivo.
- Importe válido y finito.
- Descripción obligatoria y no vacía.

Obtener created_by_id desde el contexto autenticado.

Obtener created_at desde el backend.

No permitir que el usuario establezca arbitrariamente el responsable o la fecha de registro.

No implementar actualización o eliminación de egresos.

No tratar los reembolsos como egresos adicionales porque estos ya se encuentran registrados en payments.

No registrar automáticamente como egreso el costo de los productos vendidos o los costos de fabricación.

Un costo económico no representa necesariamente una salida de efectivo de la caja en ese momento.

## 9. Consulta de movimientos económicos

Permitir consultar los movimientos económicos de una sucursal durante un período determinado.

Distinguir los siguientes tipos:

- Pago en efectivo.
- Pago mediante QR.
- Reembolso en efectivo.
- Reembolso mediante QR.
- Egreso de caja.

Estos tipos representan información de consulta y no necesitan una nueva tabla.

Mostrar:

- Fecha y hora.
- Tipo de movimiento.
- Importe.
- Sucursal.
- Referencia al pedido cuando corresponda.
- Descripción del egreso cuando corresponda.

Realizar búsqueda, filtros, paginación y ordenamiento desde PostgreSQL.

Utilizar consultas del ORM apropiadas para combinar o consultar los movimientos sin cargar todas las tablas en memoria.

No devolver información clínica ni costos internos innecesarios.

## 10. RN-17 — Ingresos diarios

Calcular los ingresos en efectivo mediante la suma de transacciones que cumplan:

- transaction_type = PAYMENT.
- payment_method = CASH.
- Sucursal correspondiente.
- Fecha comercial correspondiente.

Calcular los ingresos QR de manera equivalente utilizando payment_method = QR.

No excluir un pago únicamente porque el pedido posteriormente haya sido cancelado.

Los ingresos y devoluciones deberán reflejar las transacciones efectivamente registradas en cada fecha.

No utilizar el total de los pedidos como equivalente al dinero recibido.

## 11. RN-17 — Reembolsos diarios

Calcular los reembolsos en efectivo mediante la suma de transacciones que cumplan:

- transaction_type = REFUND.
- payment_method = CASH.
- Sucursal correspondiente.
- Fecha comercial correspondiente.

Calcular los reembolsos QR de manera equivalente utilizando payment_method = QR.

No contabilizar los reembolsos nuevamente como cash_expenses.

No modificar las transacciones originales.

## 12. RN-17 — Egresos diarios

Calcular los egresos mediante la suma de cash_expenses.amount para la sucursal y fecha correspondiente.

Los egresos reducirán el efectivo esperado.

No reducir automáticamente el efectivo esperado mediante:

- Costos históricos de los productos.
- Costos de materiales consumidos.
- Pérdidas de inventario.
- Costos de fabricación.

Estos conceptos se considerarán en el reporte de utilidades según corresponda.

## 13. RN-17 — Cálculo del cierre

Calcular:

expected_cash = opening_amount + cash_income - cash_expenses - cash_refunds

difference = counted_amount - expected_cash

net_qr = qr_income - qr_refunds

Utilizar Decimal y el criterio de redondeo monetario establecido en los módulos anteriores.

No utilizar float.

Interpretar la diferencia:

- Diferencia igual a cero: caja cuadrada.
- Diferencia negativa: faltante.
- Diferencia positiva: sobrante.

No convertir automáticamente una diferencia negativa en cero.

No ocultar un efectivo esperado negativo cuando los movimientos registrados produzcan ese resultado.

Mostrar la inconsistencia para su revisión.

No almacenar campos calculados adicionales.

## 14. Consulta previa al cierre

Implementar una operación que permita consultar el resumen económico antes de confirmar el cierre.

Permitir seleccionar:

- Sucursal.
- Fecha de cierre.
- Efectivo inicial.
- Efectivo contado, cuando esté disponible.

Obtener desde PostgreSQL:

- Ingresos en efectivo.
- Ingresos QR.
- Reembolsos en efectivo.
- Reembolsos QR.
- Egresos.
- Efectivo esperado.
- Diferencia, cuando se proporcione efectivo contado.

La consulta no deberá crear registros en cash_closings.

No permitir que el frontend establezca los importes agregados de ingresos, egresos o reembolsos.

## 15. Registro del cierre

Permitir registrar un cierre diario indicando:

- Sucursal.
- Fecha.
- Efectivo inicial.
- Efectivo físicamente contado.
- Observaciones opcionales.

Validar:

- Existencia de la sucursal.
- Fecha comercial válida.
- Fecha no futura.
- Importes iniciales y contados no negativos.
- Ausencia de un cierre previo para la misma sucursal y fecha.

Calcular nuevamente todos los importes económicos desde el backend.

Guardar los resultados agregados en cash_closings.

Obtener closed_by_id desde el contexto autenticado.

Obtener created_at desde el backend.

No aceptar ingresos, egresos, reembolsos o diferencias calculados arbitrariamente por el navegador.

Permitir registrar cierres con diferencias positivas o negativas.

No impedir un cierre únicamente porque existan diferencias.

## 16. Conservación histórica

Cada cierre deberá conservar los importes obtenidos al momento de su registro.

Los cierres serán registros históricos.

No recalcular automáticamente los campos persistidos de cash_closings cada vez que se consulten.

No implementar edición, eliminación o reapertura de cierres.

No impedir nuevas operaciones comerciales de Flask únicamente porque exista un cierre para esa fecha.

Si posteriormente se registran movimientos correspondientes a una fecha ya cerrada, conservar el cierre original y permitir identificar la diferencia entre el resumen histórico y los movimientos actuales.

Mostrar una advertencia informativa cuando corresponda.

No crear automáticamente un segundo cierre para la misma sucursal y fecha.

No introducir sistemas de reapertura, conciliación o ajustes contables fuera del alcance aprobado.

## 17. Diferencias de caja

Mostrar claramente si existe:

- Faltante.
- Sobrante.
- Caja cuadrada.

Permitir registrar observaciones sobre la diferencia.

Las diferencias no deberán generar automáticamente:

- Egresos.
- Pagos.
- Reembolsos.
- Deudas.
- Sanciones.
- Cambios de inventario.

No implementar un flujo de aprobación de diferencias.

La revisión y resolución de las diferencias será responsabilidad del personal autorizado.

El administrador podrá consultar los cierres y sus observaciones.

## 18. Consistencia transaccional

Utilizar transaction.atomic de Django cuando corresponda.

Garantizar que el cálculo y registro de un cierre utilicen una lectura consistente de los movimientos económicos.

Utilizar un mecanismo apropiado de PostgreSQL para obtener agregaciones consistentes.

No asumir que transaction.atomic por sí solo garantiza una única instantánea para múltiples consultas bajo cualquier nivel de aislamiento.

Evitar cierres duplicados mediante la restricción única de sucursal y fecha.

Gestionar correctamente los conflictos de integridad producidos por solicitudes concurrentes.

No modificar los registros de pagos y reembolsos durante el cierre.

No implementar bloqueos que impidan indefinidamente las operaciones comerciales.

## 19. Endpoints

Implementar los siguientes endpoints en Django, adaptándolos a las convenciones existentes.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/cash/movements | read:cash |
| GET | /api/cash/expenses | read:cash |
| POST | /api/cash/expenses | create:cash-expenses |
| GET | /api/cash/summary | read:cash |
| GET | /api/cash/closings | read:cash |
| GET | /api/cash/closings/{id} | read:cash |
| POST | /api/cash/closings | create:cash-closings |

Reutilizar el decorador requires_auth implementado en Django durante SPEC-001.

No implementar estos endpoints en Flask.

No crear permisos adicionales en Auth0.

## 20. Contrato de registro de egresos

POST /api/cash/expenses

Ejemplo orientativo:

```json
{
  "branch_id": 1,
  "amount": "100.00",
  "description": "Compra de material de limpieza"
}
```

Responder HTTP 201 cuando el registro sea exitoso.

Adaptar las respuestas y errores al contrato existente.

## 21. Contrato de consulta previa al cierre

GET /api/cash/summary

Parámetros orientativos:

- branch_id
- date
- opening_amount
- counted_amount, opcional

Ejemplo de respuesta:

```json
{
  "branch_id": 1,
  "date": "2026-12-15",
  "opening_amount": "200.00",
  "cash_income": "1500.00",
  "cash_expenses": "100.00",
  "cash_refunds": "150.00",
  "qr_income": "800.00",
  "qr_refunds": "50.00",
  "expected_cash": "1450.00",
  "counted_amount": "1430.00",
  "difference": "-20.00",
  "net_qr": "750.00"
}
```

Los importes del ejemplo son únicamente ilustrativos.

No persistir información durante la consulta.

## 22. Contrato de registro de cierre

POST /api/cash/closings

Ejemplo:

```json
{
  "branch_id": 1,
  "closing_date": "2026-12-15",
  "opening_amount": "200.00",
  "counted_amount": "1430.00",
  "observations": "Se identificó un faltante de Bs 20."
}
```

El backend deberá calcular y persistir los importes agregados.

No confiar en valores previamente calculados durante la consulta del resumen.

Responder HTTP 201 cuando el cierre se registre correctamente.

Responder con un error de conflicto cuando ya exista un cierre para la sucursal y fecha seleccionadas.

## 23. Consulta del historial de cierres

Permitir consultar los cierres realizados.

Mostrar:

- Sucursal.
- Fecha.
- Responsable.
- Efectivo inicial.
- Ingresos y reembolsos en efectivo.
- Egresos.
- Efectivo esperado.
- Efectivo contado.
- Diferencia.
- Ingresos y reembolsos QR.
- Observaciones.

Permitir filtros por:

- Sucursal.
- Período.
- Existencia de diferencias.

Permitir ordenamiento por fecha y otros campos justificados.

Reutilizar el contrato general de paginación.

Realizar consultas y filtros directamente desde PostgreSQL.

## 24. Arquitectura por capas en Django

Mantener la arquitectura establecida en SPEC-000.

### Presentación

- Vistas y endpoints.
- Decoradores de autorización.
- Lectura de parámetros.
- Invocación de servicios.
- Respuestas HTTP.

No realizar consultas directas al ORM desde las vistas.

### Servicios

- Registro de egresos.
- Cálculo de resúmenes diarios.
- Cálculo de efectivo esperado.
- Cálculo de diferencias.
- Registro de cierres.
- Validaciones de negocio.
- Coordinación transaccional.

Los servicios no deberán depender de request ni Response.

### Repositorios

- Consulta de pagos.
- Consulta de reembolsos.
- Consulta y persistencia de egresos.
- Consulta y persistencia de cierres.
- Agregaciones mediante Django ORM.
- Búsqueda, filtros y paginación.

No implementar reglas comerciales dentro de los repositorios.

### Modelos

- CashExpense.
- CashClosing.
- Reutilización de Order, Payment, Branch y User.

No introducir repositorios genéricos, interfaces abstractas ni patrones adicionales innecesarios.

## 25. Autorización

Utilizar los siguientes permisos existentes:

- read:cash.
- create:cash-expenses.
- create:cash-closings.

Los permisos deberán verificarse mediante requires_auth de Django.

No confiar en roles o permisos enviados desde el frontend.

La autenticación utilizará el mismo Access Token de Auth0 empleado por Flask.

ADMIN podrá consultar los movimientos y cierres según los permisos asignados.

RECEPTIONIST podrá registrar egresos y cierres según los permisos asignados.

No conceder permisos adicionales automáticamente.

No permitir acceso a usuarios con permisos exclusivos de CUSTOMER u OPTOMETRIST.

## 26. Frontend — Gestión de caja

Crear una página de caja integrada en la navegación existente.

Utilizar el cliente HTTP configurado para Django.

No utilizar el cliente de Flask para consumir los nuevos endpoints.

Permitir seleccionar:

- Sucursal.
- Fecha de consulta.

Mostrar un resumen de:

- Ingresos en efectivo.
- Ingresos QR.
- Egresos.
- Reembolsos en efectivo.
- Reembolsos QR.
- Total neto por método.

Incorporar acciones autorizadas para registrar egresos y realizar cierres.

No implementar un dashboard administrativo completo en esta etapa.

## 27. Frontend — Registro de egresos

Implementar un formulario sencillo con:

- Sucursal.
- Importe.
- Descripción.

Mostrar errores de validación.

Actualizar el resumen de caja después de registrar un egreso.

No crear formularios de proveedores, compras o facturas.

## 28. Frontend — Cierre de caja

Integrar el cierre dentro del módulo de caja.

Mostrar los importes calculados por Django.

Permitir introducir:

- Efectivo inicial.
- Efectivo contado.
- Observaciones.

Consultar el cálculo de efectivo esperado y diferencia desde el backend.

Mostrar claramente si existe un faltante o sobrante.

Permitir confirmar el cierre aunque exista una diferencia.

Solicitar confirmación antes de registrar definitivamente el cierre.

Si ya existe un cierre para la fecha y sucursal:

- Mostrar el cierre registrado.
- Impedir registrar un cierre duplicado.
- Permitir consultar sus datos históricos.

## 29. Frontend — Historial de movimientos y cierres

Permitir consultar movimientos económicos y cierres mediante listados paginados.

Reutilizar componentes de tablas, filtros y formularios existentes.

Diferenciar visualmente ingresos, egresos y reembolsos.

No introducir gráficos sin utilidad concreta.

Los reportes administrativos completos se implementarán en SPEC-011.

## 30. Experiencia de usuario

Mantener los requisitos transversales:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas fallidas.
- Conservación de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización de información después de operaciones.
- Protección contra respuestas antiguas.
- Adaptación a pantallas pequeñas.
- Navegación mediante teclado.
- Limpieza de información privada al cerrar sesión.

No repetir automáticamente un registro de egreso o cierre cuando el resultado de la solicitud sea desconocido.

Consultar el estado actualizado antes de recomendar repetir una operación económica.

## 31. Pruebas de egresos

Verificar:

- Registro exitoso.
- Asociación correcta con la sucursal.
- Registro del responsable autenticado.
- Rechazo de importes negativos.
- Rechazo de importes iguales a cero.
- Rechazo de importes inválidos.
- Rechazo de descripciones vacías.
- Rechazo de sucursales inexistentes.
- Imposibilidad de establecer arbitrariamente created_by_id.
- Actualización correcta del resumen diario.

## 32. Pruebas de agregaciones

Verificar:

- Suma correcta de pagos en efectivo.
- Suma correcta de pagos QR.
- Suma correcta de reembolsos en efectivo.
- Suma correcta de reembolsos QR.
- Suma correcta de egresos.
- Independencia entre sucursales.
- Independencia entre fechas.
- Inclusión de pagos correspondientes a pedidos registrados en fechas anteriores.
- Inclusión de pagos históricos de pedidos cancelados.
- Ausencia de contabilización duplicada de reembolsos.
- Exclusión de costos de inventario que no representen egresos de caja.
- Consultas sobre días sin movimientos.
- Comportamiento correcto en los límites de medianoche de America/La_Paz.

## 33. Pruebas de RN-17

Verificar los siguientes escenarios.

| Inicial | Ingresos efectivo | Egresos | Reembolsos | Contado | Diferencia esperada |
|---:|---:|---:|---:|---:|---:|
| 200 | 1500 | 100 | 150 | 1450 | 0 |
| 200 | 1500 | 100 | 150 | 1430 | -20 |
| 200 | 1500 | 100 | 150 | 1470 | 20 |
| 100 | 0 | 0 | 0 | 100 | 0 |
| 0 | 500 | 100 | 50 | 350 | 0 |

Verificar adicionalmente:

- Los movimientos QR no afectan el efectivo esperado.
- Los ingresos QR netos se calculan correctamente.
- Se conservan los valores negativos de diferencias.
- Se permiten cierres con faltantes.
- Se permiten cierres con sobrantes.
- Las diferencias no generan movimientos automáticamente.

## 34. Pruebas de cierres

Verificar:

- Registro exitoso de cierre.
- Registro de cierre sin movimientos económicos.
- Registro de cierre con observaciones.
- Conservación histórica de los importes agregados.
- Rechazo de cierres duplicados.
- Independencia de cierres entre sucursales.
- Rechazo de fechas futuras.
- Rechazo de importes iniciales negativos.
- Rechazo de efectivo contado negativo.
- Imposibilidad de proporcionar importes agregados arbitrarios.
- Conservación del cierre original ante movimientos posteriores.
- Detección de diferencias entre el cierre histórico y los movimientos actuales.
- Prevención de cierres duplicados ante solicitudes concurrentes.

Utilizar PostgreSQL para las pruebas de concurrencia.

## 35. Pruebas de autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permiso requerido.
- Consulta mediante read:cash.
- Registro de egresos mediante create:cash-expenses.
- Registro de cierres mediante create:cash-closings.
- Rechazo de operaciones para usuarios sin permisos.
- Rechazo de cuentas con permisos exclusivos de CUSTOMER.
- Rechazo de cuentas con permisos exclusivos de OPTOMETRIST.
- Compatibilidad del mismo Access Token con Flask y Django.

Reutilizar el mecanismo de pruebas de autenticación existente en Django.

## 36. Pruebas de integración entre backends

Verificar el siguiente flujo:

1. Registrar un pedido mediante Flask.
2. Registrar pagos en efectivo y QR mediante Flask.
3. Consultar el resumen económico mediante Django.
4. Comprobar que los pagos aparezcan correctamente.
5. Registrar un egreso mediante Django.
6. Registrar un reembolso autorizado mediante Flask.
7. Consultar nuevamente el resumen mediante Django.
8. Registrar un cierre.
9. Verificar los importes persistidos.

No simular pagos que no se encuentren realmente registrados en PostgreSQL.

Verificar que Django pueda consultar las operaciones registradas por Flask sin requerir sincronización de tablas ni solicitudes HTTP entre backends.

## 37. Rendimiento

Preparar las consultas para soportar al menos:

- 100.000 pagos y reembolsos.
- 100.000 egresos.
- 100.000 cierres de caja.

Realizar agregaciones directamente desde PostgreSQL mediante Django ORM.

Evitar consultas N+1.

No recorrer todas las transacciones en Python para calcular los resúmenes.

Utilizar índices justificados para fechas, sucursales y claves foráneas.

No generar todavía los datos sintéticos definitivos.

La generación masiva deberá conservar posteriormente la coherencia entre sucursales, movimientos diarios y cierres.

## 38. Documentación y trazabilidad

Actualizar:

- Contrato API de Django.
- Modelo de datos.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Documentación de RN-17.
- Diagrama de arquitectura.
- Distribución de responsabilidades entre backends.

Documentar explícitamente que Django es responsable del dominio de caja.

Relacionar HU-61 y RN-17 con sus endpoints, servicios y pruebas.

Documentar las decisiones adoptadas para movimientos posteriores a un cierre.

No modificar el significado de las reglas de negocio aprobadas.

## 39. Fuera de alcance

- Apertura formal de caja.
- Múltiples cajas por sucursal.
- Gestión de turnos.
- Conciliación bancaria.
- Verificación de comprobantes QR.
- Reapertura de cierres.
- Edición o eliminación de cierres.
- Edición o eliminación de egresos.
- Resolución automática de diferencias.
- Reportes de utilidades.
- Dashboard administrativo completo.
- Contabilidad general.
- Facturación.
- Proveedores.
- Generación masiva definitiva de datos.
- Refactorizaciones generales de módulos anteriores.

## 40. Criterios de aceptación

- [ ] CA-01: Django crea cash_expenses y cash_closings mediante migraciones.
- [ ] CA-02: Las funcionalidades de caja se implementan en Django.
- [ ] CA-03: Se respeta la arquitectura por capas.
- [ ] CA-04: Se pueden registrar egresos de caja.
- [ ] CA-05: Django consulta correctamente los pagos registrados mediante Flask.
- [ ] CA-06: Django consulta correctamente los reembolsos.
- [ ] CA-07: Los movimientos se separan por sucursal y fecha.
- [ ] CA-08: Se distinguen efectivo y QR.
- [ ] CA-09: Se calcula correctamente el efectivo esperado.
- [ ] CA-10: Se calcula correctamente la diferencia de caja.
- [ ] CA-11: Se admiten cierres con faltantes y sobrantes.
- [ ] CA-12: Se conserva un único cierre por sucursal y fecha.
- [ ] CA-13: Se conservan los importes históricos del cierre.
- [ ] CA-14: No se duplican transacciones económicas.
- [ ] CA-15: Los endpoints utilizan requires_auth de Django.
- [ ] CA-16: React consume los nuevos endpoints mediante el cliente de Django.
- [ ] CA-17: Las consultas utilizan paginación y filtros desde el servidor.
- [ ] CA-18: RN-17 cuenta con pruebas automatizadas.
- [ ] CA-19: Se verifica la integración entre ambos backends.
- [ ] CA-20: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-21: Se actualiza la documentación y trazabilidad.
- [ ] CA-22: Se cumplen los criterios vigentes de HU-61.
- [ ] CA-23: No se implementan funcionalidades fuera del alcance.

## 41. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas hayan sido implementadas y verificadas, las migraciones funcionen correctamente y las pruebas automatizadas sean satisfactorias.

Verificar especialmente la responsabilidad funcional de Django y su integración con los datos registrados por Flask.

Priorizar código sencillo, legible, organizado y fácil de explicar durante la defensa académica.

Realizar commits pequeños, coherentes y descriptivos.

No realizar push, Pull Request ni merge de SPEC-010 hasta recibir autorización.