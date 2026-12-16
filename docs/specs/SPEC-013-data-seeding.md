# SPEC-013 — Generación masiva de datos

## 1. Objetivo

Implementar un mecanismo eficiente y reproducible de generación masiva de datos sintéticos para cumplir los requisitos de volumen establecidos en la rúbrica.

Los datos deberán respetar el modelo vigente, la integridad referencial y las reglas de negocio de Óptica Río.

## 2. Implementación

Implementar un comando personalizado de Django:

python manage.py seed_data --count 100000 --seed 42

El comando deberá funcionar tanto en desarrollo como en producción mediante Docker Compose.

Revisar los modelos, migraciones, servicios y REGLAS.md antes de implementar el generador.

No modificar el modelo de datos ni las reglas de negocio para facilitar la generación.

## 3. Volumen de datos

| Tabla | Cantidad mínima |
|---|---:|
| customers | 100.000 |
| products | 100.000 |
| promotions | 100.000 |
| inventory | 100.000 |
| inventory_movements | 100.000 |
| prescriptions | 100.000 |
| orders | 100.000 |
| order_items | 100.000 |
| payments | 100.000 |
| cash_expenses | 100.000 |
| cash_closings | 100.000 |
| branches | 100 |
| users | Cuentas de demostración necesarias |
| product_categories | Categorías existentes |
| commercial_policies | 1 |

Generar cantidades superiores cuando sean necesarias para mantener la coherencia de las operaciones.

Documentar las excepciones al volumen mínimo.

## 4. Reproducibilidad y rendimiento

Utilizar una semilla aleatoria configurable.

Generar datos sintéticos mediante Faker u otras herramientas sencillas.

Utilizar nombres, productos y características coherentes con el dominio de una óptica.

Realizar inserciones por lotes mediante bulk_create o mecanismos equivalentes.

Utilizar tamaños de lote configurables, inicialmente entre 1.000 y 5.000 registros.

Evitar cargar todos los registros simultáneamente en memoria.

Considerar los recursos disponibles en producción:

- 2 vCPU.
- 4 GB de RAM.
- 30 GB de almacenamiento.
- 2 GB de swap.

Mostrar el progreso por etapa, cantidad de registros generados y tiempo de ejecución.

Permitir ejecutar una generación reducida para pruebas antes de generar el volumen completo.

## 5. Usuarios y clientes

Generar clientes con nombres, teléfonos y correos sintéticos.

Utilizar únicamente las cuentas de Auth0 previamente configuradas para la demostración.

No crear cuentas masivamente en Auth0.

No generar contraseñas ni almacenar credenciales reales.

Preparar las asociaciones entre las cuentas de demostración y sus respectivos clientes mediante auth0_sub y customers.user_id.

Conservar las asociaciones existentes.

La mayoría de los clientes sintéticos no necesitarán una cuenta autenticada.

## 6. Sucursales

Conservar las sucursales reales existentes.

Generar sucursales adicionales claramente identificadas como sintéticas hasta alcanzar el volumen definido.

Distribuir las operaciones entre sucursales de manera coherente.

Utilizar estas sucursales para permitir la generación de cierres de caja únicos por sucursal y fecha.

## 7. Productos

Generar productos correspondientes a las categorías existentes.

Utilizar combinaciones coherentes de:

- Nombres.
- Marcas.
- Materiales.
- Colores.
- Tamaños.
- Descripciones.
- Costos.
- Precios de venta.

Respetar las características de control de inventario, necesidad de prescripción y fabricación.

Generar productos activos e inactivos.

Mantener precios coherentes con RN-01 y las políticas comerciales.

No depender de la descarga masiva de imágenes externas.

## 8. Promociones

Generar promociones con nombres, descripciones, valores y fechas coherentes.

Incluir promociones vigentes, futuras, expiradas y deshabilitadas.

Respetar RN-02 y las restricciones existentes.

Distribuirlas históricamente y evitar que existan decenas de miles de promociones vigentes simultáneamente.

Las promociones de pedidos deberán haber sido válidas en el momento de su aplicación.

No aplicar promociones automáticamente a solicitudes pendientes de revisión.

## 9. Prescripciones

Generar prescripciones internas y externas.

Asociarlas con clientes, sucursales y responsables válidos.

Generar mediciones clínicas sintéticas dentro de rangos razonables y respetando las validaciones existentes.

Permitir que algunos clientes tengan varias prescripciones históricas y otros ninguna.

Las prescripciones utilizadas en pedidos deberán pertenecer al cliente correspondiente y existir antes de su utilización.

## 10. Pedidos y detalles

Generar pedidos DIRECT y CUSTOM, con origen IN_STORE y ONLINE.

Distribuirlos entre los estados existentes:

- PENDING_REVIEW.
- REGISTERED.
- CONFIRMED.
- IN_MANUFACTURING.
- READY.
- DELIVERED.
- CANCELLED.
- REJECTED.

Incluir pedidos con múltiples detalles y cantidades diferentes.

Mantener precios y costos históricos en order_items.

Calcular los importes utilizando Decimal y las reglas comerciales existentes.

Respetar las restricciones de descuentos, prescripciones, anticipos, fabricación y entrega.

No generar fechas futuras para operaciones ya realizadas.

## 11. Pagos y reembolsos

Generar transacciones CASH y QR.

Incluir pedidos sin pagos, con anticipos, pagos completos y reembolsos cuando corresponda.

Los pedidos confirmados y en fabricación deberán cumplir el anticipo mínimo correspondiente.

Los pedidos entregados deberán estar completamente pagados.

Los pedidos pendientes de revisión o rechazados no deberán tener pagos.

Los pedidos cancelados podrán tener reembolsos respetando RN-06.

No generar pagos superiores al total comercial ni reembolsos superiores al máximo permitido.

No registrar transacciones anteriores a la creación del pedido.

## 12. Inventario y movimientos

Generar inventario por producto y sucursal.

Mantener la unicidad de product_id y branch_id.

Generar movimientos:

- ENTRY.
- RESERVE.
- RELEASE.
- EXIT.
- DEFECT.
- LOSS.

Los movimientos deberán corresponder a operaciones válidas y mantener coherencia cronológica.

Las existencias disponibles, reservadas y defectuosas deberán coincidir con los movimientos registrados.

No generar cantidades negativas.

Respetar las reservas de pedidos activos, las salidas de pedidos entregados, el consumo de fabricación y la liberación de productos recuperables en cancelaciones.

Las solicitudes pendientes y rechazadas no deberán generar reservas.

Incluir productos con stock bajo, stock agotado y existencias suficientes.

## 13. Egresos y cierres de caja

Generar egresos coherentes con las sucursales y períodos de operación.

Generar cierres únicos por sucursal y fecha.

Calcular los valores de los cierres utilizando las transacciones reales generadas para cada sucursal y fecha.

Respetar RN-17 y la zona horaria America/La_Paz.

Incluir cierres cuadrados, con faltantes y con sobrantes.

No generar importes de cierre aleatorios que contradigan los pagos, reembolsos y egresos existentes.

No generar cierres en fechas futuras.

Distribuir las operaciones en períodos y sucursales suficientes para alcanzar el volumen requerido.

## 14. Coherencia temporal

Utilizar un período histórico configurable.

Garantizar que las fechas de clientes, prescripciones, pedidos, pagos, entregas y movimientos sean coherentes.

No inferir fechas históricas mediante campos que no representen dichos eventos.

Generar escenarios suficientes para probar los filtros por fecha y los reportes administrativos.

## 15. Seguridad de ejecución

La generación no deberá ejecutarse automáticamente al iniciar los contenedores.

No eliminar ni sobrescribir datos existentes sin autorización explícita.

No duplicar asociaciones, políticas comerciales ni categorías existentes.

Si se vuelve a ejecutar el comando, detectar los datos previamente generados y evitar duplicaciones accidentales.

Si se incorpora una opción de reinicialización, deberá ser explícita, documentada y proteger las cuentas y configuraciones necesarias.

No utilizar datos personales reales de las entrevistas.

## 16. Validación de datos

Implementar verificaciones automatizadas para comprobar:

- Cantidades mínimas por tabla.
- Integridad referencial.
- Ausencia de existencias negativas.
- Coherencia entre inventario y movimientos.
- Pertenencia de las prescripciones.
- Cumplimiento de anticipos.
- Pedidos entregados completamente pagados.
- Reembolsos dentro del límite permitido.
- Solicitudes pendientes sin reservas ni pagos.
- Coherencia de precios históricos.
- Ausencia de cierres duplicados.
- Coherencia entre cierres y movimientos financieros.
- Coherencia temporal.

Reutilizar las reglas de negocio y validaciones existentes cuando sea posible.

Mostrar los resultados de las verificaciones al finalizar.

## 17. Pruebas

Ejecutar primero una generación reducida en una base de datos de prueba.

Verificar la reproducibilidad utilizando la misma semilla y condiciones iniciales.

Comprobar que los datos generados permiten utilizar:

- Catálogo público.
- Gestión de clientes.
- Inventario.
- Prescripciones.
- Pedidos.
- Pagos.
- Portal del cliente.
- Caja.
- Reportes administrativos.

Verificar que la generación no afecte las cuentas de demostración.

No afirmar que el volumen completo funciona si solamente se ejecutó una generación reducida.

## 18. Documentación

Actualizar README.md con los comandos exactos de generación para desarrollo y producción.

Documentar:

- Parámetros del comando.
- Orden de generación.
- Cantidades por tabla.
- Excepciones justificadas.
- Estrategia de reproducibilidad.
- Validaciones de coherencia.
- Tiempo de ejecución obtenido.
- Limitaciones encontradas.

## 19. Fuera de alcance

- Nuevas funcionalidades de negocio.
- Nuevas tablas o campos.
- Creación masiva de usuarios Auth0.
- Modificación de reglas de negocio.
- Refactorizaciones generales.
- Pruebas avanzadas de rendimiento de la aplicación.

## 20. Definición de terminado

- [ ] Generación ejecutable mediante un comando.
- [ ] Volumen configurable.
- [ ] Semilla configurable.
- [ ] Inserciones eficientes por lotes.
- [ ] Datos coherentes con las reglas de negocio.
- [ ] Validaciones automatizadas.
- [ ] Compatibilidad con ambos Docker Compose.
- [ ] Documentación actualizada.
- [ ] Resultados reales de generación registrados.

Realizar commits pequeños y descriptivos.

No realizar push, Pull Request ni merge de esta especificación hasta recibir autorización.