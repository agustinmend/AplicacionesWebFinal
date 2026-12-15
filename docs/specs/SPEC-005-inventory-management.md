# SPEC-005 — Gestión de inventario

## 1. Objetivo

Implementar la gestión de existencias de productos por sucursal, permitiendo registrar entradas de mercadería, defectos, pérdidas y configurar cantidades mínimas de stock.

Preparar el módulo de inventario para su posterior integración con ventas, pedidos y fabricación.

## 2. Historias de usuario

- HU-24: Registrar entradas de inventario.
- HU-28: Registrar defectos y pérdidas.
- HU-30: Configurar stock mínimo.

Completar también los criterios pendientes de HU-05 relacionados con la consulta de existencias.

Antes de comenzar, recuperar las historias de usuario mediante GitHub CLI y revisar sus criterios de aceptación, dependencias y definición de terminado.

Consultar RN-08, RN-09 y RN-10 en REGLAS.md.

## 3. Dependencias

- SPEC-000: Infraestructura base.
- SPEC-001: Autenticación y autorización.
- SPEC-003: Productos y políticas comerciales.
- Tablas users, products y product_categories.
- Decorador requires_auth.

## 4. Modelo de datos

Crear las siguientes tablas en el esquema content mediante migraciones de Django.

### branches

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(100) | NOT NULL |
| address | VARCHAR(255) | NOT NULL |
| phone | VARCHAR(20) | NULL |

Las sucursales serán un catálogo fijo.

No implementar CRUD de sucursales.

### inventory

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| product_id | BIGINT | FK → products |
| branch_id | BIGINT | FK → branches |
| available_quantity | INTEGER | DEFAULT 0, no negativo |
| reserved_quantity | INTEGER | DEFAULT 0, no negativo |
| defective_quantity | INTEGER | DEFAULT 0, no negativo |
| minimum_stock | INTEGER | DEFAULT 0, no negativo |

Establecer una restricción UNIQUE sobre product_id y branch_id.

Cada producto podrá tener existencias independientes en diferentes sucursales.

### inventory_movements

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| inventory_id | BIGINT | FK → inventory |
| movement_type | VARCHAR(20) | NOT NULL |
| from_reserved | BOOLEAN | DEFAULT FALSE |
| quantity | INTEGER | Mayor a cero |
| unit_cost | DECIMAL(12,2) | No negativo |
| reason | TEXT | NULL |
| performed_by_id | BIGINT | FK → users |
| created_at | TIMESTAMPTZ | NOT NULL |

La relación order_item_id se incorporará posteriormente mediante una migración, cuando exista la tabla order_items.

No crear modelos de pedidos anticipadamente.

Mapear las tablas existentes mediante SQLAlchemy.

No añadir campos, tablas de tipos de movimientos ni tablas de alertas.

## 5. Inicialización de sucursales

Preparar un mecanismo reproducible para cargar las sucursales iniciales.

Utilizar datos reales únicamente cuando estén disponibles y hayan sido confirmados. Identificar claramente los datos de demostración.

No inventar direcciones y teléfonos presentándolos como información real de la óptica.

Las sucursales sintéticas adicionales se generarán durante la etapa de datos masivos.

## 6. Gestión de existencias

Los productos tendrán existencias independientes por sucursal.

Diferenciar:

- Disponible: unidades que pueden venderse o reservarse.
- Reservado: unidades comprometidas con pedidos.
- Defectuoso: unidades que no pueden comercializarse debido a su condición.

La cantidad disponible no deberá incluir unidades reservadas, defectuosas ni perdidas.

No crear registros de inventario para productos que no requieran control de stock.

Utilizar tracks_stock de products para determinar si corresponde gestionar existencias.

Crear el registro de inventario cuando se configure el stock mínimo o se registre la primera entrada de un producto en una sucursal.

Evitar duplicar registros de inventario.

## 7. Tipos de movimientos

Definir los siguientes tipos en el backend:

- ENTRY: entrada de mercadería.
- DEFECT: traslado de unidades a existencias defectuosas.
- LOSS: pérdida de unidades.
- RESERVE: reserva de unidades.
- RELEASE: liberación de reservas.
- EXIT: salida definitiva por venta o fabricación.

Durante esta especificación solamente se implementarán las operaciones ENTRY, DEFECT y LOSS.

Los movimientos RESERVE, RELEASE y EXIT quedan pendientes de las especificaciones de pedidos y fabricación.

No permitir que el consumidor registre libremente movimientos todavía no implementados.

El campo from_reserved se utilizará posteriormente para distinguir movimientos que afectan unidades reservadas.

Durante esta etapa tendrá valor falso.

## 8. HU-24 — Registrar entradas de inventario

Permitir al administrador registrar entradas directas de mercadería.

Información requerida:

- Producto.
- Sucursal.
- Cantidad recibida.
- Costo unitario.
- Cantidad defectuosa, cuando corresponda.

Comportamiento:

1. Validar que el producto exista y requiera control de stock.
2. Validar la sucursal.
3. Validar las cantidades y el costo.
4. Obtener o crear el registro de inventario.
5. Incrementar las existencias mediante un movimiento ENTRY.
6. Cuando existan unidades defectuosas, trasladarlas mediante un movimiento DEFECT.
7. Registrar los movimientos y confirmar la transacción.

La cantidad defectuosa deberá ser mayor o igual a cero y no podrá superar la cantidad recibida.

Ambos movimientos deberán ejecutarse dentro de una misma transacción.

Ejemplo:

- Cantidad recibida: 20.
- Cantidad defectuosa: 3.
- Incremento disponible: 17.
- Incremento defectuoso: 3.

No implementar órdenes de compra, proveedores ni conciliaciones de mercadería pendiente.

No modificar automáticamente el costo comercial ni el precio de venta del producto al registrar una entrada.

El costo del movimiento representa información histórica de la operación.

## 9. HU-28 y RN-09 — Defectos y pérdidas

Permitir registrar productos defectuosos o perdidos.

### Defectos

- Descontar las unidades afectadas del stock disponible.
- Incrementar la cantidad defectuosa.
- Registrar el costo histórico correspondiente.
- Registrar el motivo del movimiento.

### Pérdidas

- Descontar las unidades afectadas del stock disponible.
- No incrementar el stock defectuoso.
- Registrar el costo histórico correspondiente.
- Registrar el motivo del movimiento.

Validar que la cantidad afectada sea positiva y no supere el stock disponible.

Utilizar el costo vigente del producto como referencia para registrar el costo del defecto o pérdida.

Conservar el costo unitario en el movimiento para evitar que cambios posteriores de precios alteren el importe histórico.

El costo económico del movimiento podrá calcularse multiplicando quantity por unit_cost.

No almacenar una columna adicional para el costo total.

No trasladar las pérdidas a un contador de existencias.

No implementar todavía defectos o pérdidas de unidades reservadas.

## 10. HU-30 y RN-10 — Stock mínimo

Permitir configurar una cantidad mínima de stock para cada combinación de producto y sucursal.

Validar que sea un entero mayor o igual a cero.

Un producto requerirá atención cuando:

available_quantity <= minimum_stock

La condición deberá determinarse dinámicamente.

No almacenar un campo is_low_stock.

No crear tablas de alertas.

No implementar tareas programadas ni notificaciones automáticas.

Mostrar visualmente qué productos presentan existencias iguales o inferiores al mínimo configurado.

Centralizar esta lógica para reutilizarla posteriormente en HU-69.

## 11. Consistencia transaccional

Las operaciones de inventario deberán ser atómicas.

La modificación de existencias y la creación de movimientos deberán ejecutarse dentro de una misma transacción.

Utilizar bloqueos de filas mediante SQLAlchemy y PostgreSQL cuando sea necesario para evitar inconsistencias ante operaciones simultáneas.

No permitir:

- Existencias negativas.
- Descuentos duplicados.
- Movimientos registrados sin actualizar inventario.
- Actualizaciones de inventario sin su movimiento correspondiente, salvo inicialización o modificación de stock mínimo.
- Registros duplicados por producto y sucursal.

Ante una excepción, realizar rollback de toda la operación.

Centralizar esta lógica en los servicios existentes.

No introducir sistemas adicionales de mensajería, bloqueos distribuidos ni arquitecturas innecesarias.

## 12. Endpoints

Implementar las siguientes operaciones respetando las convenciones actuales del proyecto.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/branches | read:inventory |
| GET | /api/inventory | read:inventory |
| GET | /api/inventory/{id} | read:inventory |
| GET | /api/inventory/movements | create:inventory-movements |
| POST | /api/inventory/entries | create:inventory-movements |
| POST | /api/inventory/adjustments | create:inventory-movements |
| PUT | /api/inventory/minimum-stock | update:inventory |

Reutilizar el decorador requires_auth.

El endpoint de adjustments admitirá únicamente DEFECT y LOSS durante esta etapa.

El endpoint de consulta de movimientos estará destinado al personal autorizado a gestionar inventario. No exponer costos internos a usuarios que carezcan de read:costs.

Revisar el uso de permisos existentes antes de modificar Auth0. No introducir permisos adicionales sin una necesidad concreta.

## 13. Contrato de entrada de inventario

POST /api/inventory/entries

Ejemplo de solicitud:

```json
{
  "product_id": 15,
  "branch_id": 1,
  "quantity": 20,
  "defective_quantity": 3,
  "unit_cost": "45.00"
}
```

Obtener el responsable desde el contexto autenticado.

No permitir que el consumidor establezca performed_by_id o created_at arbitrariamente.

## 14. Contrato de defectos y pérdidas

POST /api/inventory/adjustments

Ejemplo:

```json
{
  "product_id": 15,
  "branch_id": 1,
  "movement_type": "DEFECT",
  "quantity": 2,
  "reason": "Monturas dañadas"
}
```

El servicio obtendrá el costo unitario correspondiente al producto.

No permitir modificar directamente las cantidades de inventario mediante un CRUD genérico.

Todas las modificaciones de existencias deberán pasar por los servicios de movimientos.

## 15. Configuración de stock mínimo

PUT /api/inventory/minimum-stock

Ejemplo:

```json
{
  "product_id": 15,
  "branch_id": 1,
  "minimum_stock": 10
}
```

La configuración no deberá modificar las cantidades disponibles, reservadas ni defectuosas.

No registrar un movimiento de entrada o salida al modificar únicamente el stock mínimo.

## 16. Consultas de inventario

Reutilizar el contrato de paginación existente.

Admitir:

- search
- page
- limit
- sort_by
- sort_order
- branch_id
- category_id
- low_stock

Permitir consultar existencias por producto y sucursal.

Realizar búsqueda, filtrado, paginación y ordenamiento directamente desde PostgreSQL.

No cargar todos los registros para aplicar posteriormente los filtros en Python.

Permitir consultar los movimientos mediante filtros por producto, sucursal, tipo y período.

Mantener un orden estable de los resultados.

Evitar consultas N+1.

## 17. Integración con HU-05

Actualizar la consulta de productos existente para permitir conocer las existencias disponibles por sucursal.

Recepción podrá consultar:

- Productos activos.
- Precios de venta.
- Características comerciales.
- Existencias disponibles.

No exponer costos internos ni permitir modificaciones de inventario a recepción.

Para productos que controlan stock pero todavía no poseen inventario en una sucursal, considerar la disponibilidad igual a cero.

Para productos que no controlan stock, indicar que la disponibilidad no aplica.

Evitar duplicar la lógica de cálculo de existencias.

No crear nuevas páginas independientes si las interfaces existentes pueden reutilizarse.

## 18. Frontend — Gestión de inventario

Implementar una página administrativa sencilla de inventario.

Mostrar:

- Producto.
- Categoría.
- Sucursal.
- Cantidad disponible.
- Cantidad reservada.
- Cantidad defectuosa.
- Stock mínimo.

Incluir:

- Búsqueda.
- Filtro por sucursal.
- Filtro por categoría.
- Filtro de stock mínimo.
- Paginación.
- Ordenamiento.

Proporcionar acciones para:

- Registrar entrada.
- Registrar defecto o pérdida.
- Configurar stock mínimo.
- Consultar movimientos.

Reutilizar un formulario de ajustes para los movimientos DEFECT y LOSS.

No crear una página independiente para cada tipo de movimiento.

## 19. Experiencia de usuario

Respetar los requisitos transversales existentes:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas.
- Conservación de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización de información después de movimientos.
- Protección contra respuestas antiguas de búsquedas.
- Adaptación a pantallas pequeñas.
- Navegación mediante teclado.
- Limpieza de datos privados al cerrar sesión.

No introducir librerías adicionales sin justificación.

## 20. Pruebas de entradas

Verificar:

- Primera entrada de un producto en una sucursal.
- Entrada sobre inventario existente.
- Entrada con unidades defectuosas.
- Entrada de todas las unidades como defectuosas.
- Rechazo de cantidades inválidas.
- Rechazo de costos negativos.
- Rechazo de productos que no controlan stock.
- Rechazo de productos o sucursales inexistentes.
- Conservación de existencias de otras sucursales.
- Registro correcto de movimientos y costos históricos.
- Rollback ante un fallo durante la operación.

## 21. Pruebas de RN-09

Verificar:

- Registro correcto de defectos.
- Registro correcto de pérdidas.
- Exclusión de unidades afectadas del stock disponible.
- Incremento del stock defectuoso únicamente cuando corresponda.
- Rechazo de cantidades superiores al stock disponible.
- Rechazo de cantidades negativas o iguales a cero.
- Registro del costo económico correspondiente.
- Conservación del costo histórico al modificar posteriormente el producto.
- Ausencia de existencias negativas ante operaciones concurrentes.

Las pruebas de concurrencia deberán comprobarse utilizando PostgreSQL.

## 22. Pruebas de RN-10

Verificar:

- Configuración inicial de stock mínimo.
- Modificación exitosa.
- Rechazo de valores negativos.
- Detección de stock inferior al mínimo.
- Detección de stock igual al mínimo.
- Ausencia de alerta cuando el stock supera el mínimo.
- Actualización de la condición después de una entrada.
- Actualización de la condición después de un defecto o pérdida.
- Independencia del stock mínimo entre sucursales.

## 23. Pruebas de autorización y consultas

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permiso correspondiente.
- Consulta mediante read:inventory.
- Registro mediante create:inventory-movements.
- Configuración mediante update:inventory.
- Restricción de operaciones de escritura para recepción.
- Protección de costos internos.
- Búsqueda, filtros, paginación y ordenamiento.
- Consulta de existencias desde productos.

Reutilizar los mecanismos de pruebas de autenticación existentes.

## 24. Rendimiento

Preparar las consultas para soportar al menos 100.000 registros de inventario y movimientos.

Utilizar índices apropiados para las claves foráneas y filtros frecuentes cuando estén justificados.

No generar todavía los datos sintéticos definitivos.

No materializar todos los registros en memoria.

## 25. Trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Matriz de trazabilidad.
- Evidencias de pruebas.
- Referencias a RN-09 y RN-10.
- Criterios de HU-05 relacionados con existencias.

Registrar que RN-08 todavía requiere la implementación de reservas asociadas a pedidos.

No marcar como implementadas las reglas que solamente tengan estructuras preparadas.

## 26. Fuera de alcance

- Órdenes de compra.
- Proveedores.
- Transferencias entre sucursales.
- CRUD de sucursales.
- Reservas de pedidos.
- Salidas por ventas.
- Consumo durante fabricación.
- Defectos y pérdidas de unidades reservadas.
- Reporte administrativo HU-69.
- Notificaciones automáticas.
- Datos sintéticos masivos.

## 27. Criterios de aceptación

- [ ] CA-01: Las tablas se crean mediante migraciones de Django.
- [ ] CA-02: Las existencias se mantienen independientemente por sucursal.
- [ ] CA-03: Se pueden registrar entradas de inventario.
- [ ] CA-04: Se pueden registrar defectos y pérdidas.
- [ ] CA-05: Se conservan los movimientos y costos históricos.
- [ ] CA-06: No se permiten existencias negativas.
- [ ] CA-07: Las operaciones son transaccionales.
- [ ] CA-08: Se puede configurar el stock mínimo.
- [ ] CA-09: Se detectan correctamente las existencias iguales o inferiores al mínimo.
- [ ] CA-10: Los endpoints utilizan requires_auth.
- [ ] CA-11: Recepción puede consultar existencias sin acceder a costos internos.
- [ ] CA-12: La búsqueda, paginación, filtros y ordenamiento se ejecutan desde el servidor.
- [ ] CA-13: Las interfaces respetan los requisitos transversales.
- [ ] CA-14: RN-09 y RN-10 cuentan con pruebas automatizadas para el alcance implementado.
- [ ] CA-15: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-16: Se actualiza la documentación y trazabilidad.
- [ ] CA-17: Se cumplen los criterios vigentes de las HU correspondientes.
- [ ] CA-18: No se implementan funcionalidades fuera de alcance.

## 28. Definición de terminado

La especificación estará terminada cuando se hayan implementado y verificado las funcionalidades incluidas, las migraciones funcionen correctamente y las pruebas automatizadas sean satisfactorias.

Documentar los criterios pendientes de integración con pedidos.

Priorizar código sencillo, organizado y fácil de explicar durante la defensa académica.