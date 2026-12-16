# SPEC-003 — Productos, precios y políticas comerciales

## 1. Objetivo

Implementar la gestión de productos, la determinación flexible de precios de venta y la configuración centralizada de las políticas comerciales de Óptica Río.

La implementación deberá respetar la arquitectura por capas, los permisos de Auth0, el modelo de datos aprobado y las reglas de negocio documentadas.

## 2. Historias de usuario

- HU-05: Gestionar productos.
- HU-09: Determinar precios de venta.
- HU-10: Configurar políticas comerciales.

Antes de implementar, recuperar mediante GitHub CLI las tres historias de usuario y revisar sus criterios de aceptación, fuentes, dependencias y definición de terminado.

Contrastar las historias con REGLAS.md.

No modificar requisitos por iniciativa propia.

## 3. Dependencias

- SPEC-000: Infraestructura base.
- SPEC-001: Autenticación y autorización.
- SPEC-002: Gestión de clientes.
- Tabla users existente.
- Decorador requires_auth implementado.

## 4. Distribución de responsabilidades

Flask será responsable de todas las operaciones de este módulo.

Django será responsable exclusivamente de crear las tablas mediante migraciones.

React proporcionará las interfaces correspondientes.

Mantener las responsabilidades y convenciones de arquitectura establecidas en AGENTS.md.

## 5. Modelo de datos

Crear únicamente las siguientes tres tablas nuevas dentro del esquema content.

### product_categories

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(100) | UNIQUE, NOT NULL |
| description | TEXT | NULL |

### products

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| category_id | BIGINT | FK → product_categories |
| name | VARCHAR(150) | NOT NULL |
| description | TEXT | NULL |
| brand | VARCHAR(100) | NULL |
| material | VARCHAR(100) | NULL |
| color | VARCHAR(50) | NULL |
| size | VARCHAR(50) | NULL |
| cost | DECIMAL(12,2) | Mayor o igual a cero |
| sale_price | DECIMAL(12,2) | Mayor o igual a cero |
| image_url | VARCHAR(500) | NULL |
| tracks_stock | BOOLEAN | NOT NULL |
| requires_prescription | BOOLEAN | DEFAULT FALSE |
| requires_manufacturing | BOOLEAN | DEFAULT FALSE |
| is_active | BOOLEAN | DEFAULT TRUE |
| updated_at | TIMESTAMPTZ | NOT NULL |

### commercial_policies

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| default_markup_percentage | DECIMAL(8,2) | Mayor o igual a cero |
| receptionist_sale_limit | DECIMAL(12,2) | Mayor a cero |
| receptionist_max_discount | DECIMAL(12,2) | Mayor o igual a cero |
| minimum_deposit_percentage | DECIMAL(5,2) | Mayor a cero y menor o igual a 100 |
| updated_by_id | BIGINT | FK → users, NULL únicamente durante inicialización |
| updated_at | TIMESTAMPTZ | NOT NULL |

La tabla commercial_policies tendrá un único registro identificado mediante id = 1.

No añadir SKU, tablas de atributos dinámicos, historial de precios ni tablas de estrategias.

No utilizar JSONB para representar características de productos.

Django deberá crear las tablas y Flask deberá mapearlas mediante SQLAlchemy.

## 6. Datos iniciales

Crear una migración de datos reproducible para inicializar las categorías:

- Monturas.
- Lentes.
- Accesorios.
- Materiales.
- Tratamientos.
- Servicios.

Inicializar las políticas comerciales con los siguientes valores:

- Límite de venta para descuentos de recepción: Bs 1000.
- Descuento máximo de recepción: Bs 20.
- Anticipo mínimo: 50 %.

Utilizar un porcentaje de ganancia inicial de demostración, claramente documentado y modificable por el administrador. No presentarlo como una política confirmada por los propietarios.

La inicialización deberá ser reproducible y no generar registros duplicados.

No crear productos masivamente en esta etapa.

## 7. Gestión de productos — HU-05

Implementar:

- Registro de productos.
- Consulta individual de productos.
- Listado de productos.
- Actualización de productos.
- Desactivación y reactivación.
- Consulta de categorías.
- Búsqueda, filtrado, paginación y ordenamiento desde el servidor.

No implementar eliminación física de productos.

### Características

Permitir registrar las características correspondientes al tipo de producto.

Los atributos brand, material, color y size serán opcionales.

No exigir características que no correspondan a la naturaleza del producto.

Utilizar los campos booleanos tracks_stock, requires_prescription y requires_manufacturing para representar el comportamiento comercial del producto.

No implementar todavía los movimientos de inventario ni los procesos de fabricación o prescripción.

## 8. Validaciones de productos

Centralizar las validaciones en los servicios de Flask.

Validar:

- Nombre obligatorio y longitud máxima.
- Existencia de la categoría.
- Costo mayor o igual a cero.
- Precio de venta mayor o igual a cero.
- Longitudes máximas de las características.
- Valores booleanos válidos.
- Formato válido de image_url cuando se proporcione.

No exigir unicidad del nombre del producto.

No permitir que usuarios sin autorización modifiquen costos o precios.

No almacenar imágenes como datos binarios.

## 9. Imágenes

Permitir registrar una URL de imagen opcional para los productos.

No implementar subida de archivos, almacenamiento de imágenes, servicios externos de almacenamiento ni procesamiento de imágenes.

Mostrar una representación sencilla cuando el producto no tenga imagen o esta no esté disponible.

## 10. Regla de negocio RN-01 — Determinación flexible del precio

El administrador podrá determinar el precio de venta mediante tres modalidades.

### Porcentaje de ganancia

precio = costo × (1 + porcentaje / 100)

### Ganancia monetaria fija

precio = costo + ganancia deseada

### Precio manual

precio = precio introducido por el administrador

El porcentaje predeterminado se obtendrá desde commercial_policies.

El sistema deberá mostrar el costo, precio sugerido, precio calculado y ganancia estimada.

Cuando el precio calculado sea inferior al costo:

- Advertir sobre la pérdida.
- Permitir continuar con la operación.
- No bloquear el registro únicamente por generar una pérdida.

No introducir límites de ganancia que no estén respaldados por las reglas aprobadas.

Todos los cálculos monetarios deberán utilizar Decimal y redondearse a dos decimales de manera consistente.

El frontend no será la fuente de verdad del cálculo.

## 11. Patrón Strategy

Implementar las tres modalidades mediante el patrón Strategy.

Priorizar una implementación sencilla utilizando funciones y un diccionario de estrategias.

Ejemplo conceptual:

```python
PRICE_STRATEGIES = {
    "percentage": percentage_price,
    "fixed_profit": fixed_profit_price,
    "manual": manual_price,
}
```

Las estrategias deberán ser funciones independientes de HTTP y del ORM.

El servicio seleccionará la estrategia, realizará las validaciones y devolverá el resultado.

Evitar grandes cadenas de condicionales para seleccionar la modalidad.

No introducir jerarquías de clases, interfaces abstractas o fábricas innecesarias.

## 12. Consulta del precio calculado

Implementar una operación que permita calcular el precio sin persistir modificaciones.

Ejemplo de solicitud:

```json
{
  "cost": "200.00",
  "mode": "percentage",
  "value": "30"
}
```

Ejemplo de respuesta:

```json
{
  "cost": "200.00",
  "suggested_price": "260.00",
  "sale_price": "260.00",
  "estimated_profit": "60.00",
  "below_cost": false
}
```

En este ejemplo se supone un porcentaje predeterminado de 30 % únicamente para ilustrar el contrato.

Si la modalidad percentage no proporciona un valor, utilizar el porcentaje definido en commercial_policies.

El precio calculado podrá utilizarse posteriormente para registrar o actualizar un producto.

No persistir el nombre de la estrategia, porcentaje aplicado ni ganancia deseada en products.

Persistir únicamente el costo y el precio de venta definitivo.

## 13. Configuración comercial — HU-10

Implementar una interfaz administrativa que permita consultar y actualizar las políticas comerciales.

Parámetros modificables:

- Porcentaje predeterminado de ganancia.
- Límite de venta para descuentos de recepción.
- Descuento máximo permitido para recepción.
- Porcentaje mínimo de anticipo.

Los cambios deberán persistir en PostgreSQL.

Registrar fecha y usuario responsable de la actualización.

No permitir crear múltiples configuraciones comerciales ni eliminar la configuración existente.

## 14. Validación de políticas

Validar desde los servicios:

- Porcentaje de ganancia no negativo.
- Límite de venta mayor a cero.
- Descuento máximo no negativo.
- Porcentaje de anticipo mayor a cero y menor o igual a 100.

No permitir valores monetarios inválidos ni números no finitos.

Las políticas deberán consultarse desde un servicio centralizado y reutilizable.

No definir estos valores nuevamente en los futuros servicios de pedidos, descuentos o pagos.

Modificar las políticas no deberá actualizar automáticamente los precios existentes del catálogo.

El porcentaje predeterminado se utilizará para sugerir nuevos precios.

## 15. Preparación de RN-03 y RN-04

Esta especificación deberá dejar disponibles las configuraciones necesarias para:

- RN-03: Límites de descuentos de recepción.
- RN-04: Anticipo mínimo.

No implementar todavía las validaciones de descuentos sobre pedidos ni la confirmación mediante anticipos.

Estas reglas se implementarán y probarán completamente cuando existan los módulos correspondientes.

No marcar RN-03 ni RN-04 como completadas únicamente por haber creado sus parámetros configurables.

## 16. Endpoints

Implementar los siguientes endpoints en Flask.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/product-categories | read:products |
| GET | /api/products | read:products |
| GET | /api/products/{id} | read:products |
| POST | /api/products | create:products |
| PUT | /api/products/{id} | update:products |
| PATCH | /api/products/{id}/status | update:products |
| POST | /api/products/calculate-price | update:prices |
| GET | /api/commercial-policies | read:policies |
| PUT | /api/commercial-policies | update:policies |

Reutilizar el decorador requires_auth existente.

Para establecer o modificar precios, exigir adicionalmente el permiso update:prices cuando corresponda.

Un usuario sin este permiso no deberá poder modificar precios enviándolos directamente mediante POST o PUT.

El servicio deberá preservar los valores que el usuario no esté autorizado a modificar.

Adaptar la estructura de respuestas a los contratos existentes.

## 17. Protección de costos

Los usuarios con read:products podrán consultar los productos.

Únicamente los usuarios con read:costs podrán recibir información sobre costos internos.

La protección deberá realizarse en el backend.

Los costos no deberán incluirse en las respuestas destinadas a usuarios sin dicho permiso.

No limitarse a ocultar las columnas de costos en React.

La información de ganancia y cálculos internos también deberá restringirse a usuarios autorizados.

No crear endpoints diferentes únicamente para duplicar el listado administrativo y el listado de recepción.

## 18. Listado de productos

Reutilizar el contrato de paginación establecido en SPEC-002.

Admitir:

- search
- page
- limit
- sort_by
- sort_order
- category_id
- is_active

Permitir búsquedas por nombre, marca y material.

Realizar todas las operaciones de consulta desde PostgreSQL.

Permitir ordenar por nombre, precio de venta y fecha de actualización.

No permitir filtros u ordenamiento que expongan indirectamente costos internos a usuarios sin autorización.

Los usuarios de recepción deberán recibir únicamente productos activos.

Los usuarios con permisos de gestión podrán consultar productos activos e inactivos.

No cargar todos los registros en memoria para realizar operaciones de búsqueda o filtrado.

## 19. Arquitectura

Organizar los componentes siguiendo la estructura existente.

### API

- Endpoints de productos.
- Endpoints de categorías.
- Endpoints de políticas comerciales.
- Decoradores de autorización.

### Servicios

- Gestión de productos.
- Determinación de precios.
- Estrategias de cálculo.
- Gestión de políticas comerciales.

### Repositorios

- Repositorio de productos.
- Repositorio de categorías.
- Repositorio de políticas comerciales.

### Modelos

- Product.
- ProductCategory.
- CommercialPolicy.

Mantener responsabilidades separadas.

Los repositorios no deberán realizar cálculos comerciales.

Los servicios no deberán depender de objetos HTTP.

## 20. Frontend — Gestión de productos

Crear una página administrativa de productos.

Mostrar:

- Nombre.
- Categoría.
- Características principales.
- Costo, cuando exista autorización.
- Precio de venta.
- Estado activo o inactivo.
- Acciones autorizadas.

Incluir búsqueda, filtro por categoría, filtro por estado, paginación y ordenamiento.

Reutilizar los componentes generales desarrollados previamente cuando tengan una responsabilidad común.

Implementar un formulario reutilizable para registrar y editar productos.

No crear formularios independientes para cada categoría.

## 21. Frontend — Determinación de precios

Integrar el cálculo de precios dentro del formulario de productos.

Permitir seleccionar:

- Porcentaje de ganancia.
- Ganancia fija.
- Precio manual.

Mostrar el precio sugerido según la política vigente.

Consultar el endpoint de cálculo de precios.

Mostrar la ganancia estimada y advertir si el precio resulta inferior al costo.

Permitir guardar el producto cuando el precio inferior al costo haya sido seleccionado conscientemente por el administrador.

No crear una página independiente para cada estrategia.

## 22. Frontend — Políticas comerciales

Crear una página administrativa sencilla con un formulario que muestre los cuatro parámetros configurables.

Permitir consultar y modificar sus valores según los permisos existentes.

Mostrar mensajes de confirmación y validación.

No implementar una tabla de configuraciones ni botones para crear o eliminar políticas.

## 23. Frontend — Consulta de recepción

Permitir a recepción consultar:

- Productos activos.
- Características comerciales.
- Categorías.
- Precios de venta.

No mostrar:

- Costos internos.
- Ganancias.
- Acciones de modificación.
- Configuración comercial restringida.

Reutilizar el listado de productos y adaptar las acciones y columnas según los permisos.

## 24. Comportamiento de la interfaz

Respetar los requisitos transversales de la rúbrica.

- Mostrar estados de carga, error y ausencia de resultados.
- Permitir reintentar consultas fallidas.
- Conservar datos de formularios ante errores.
- Evitar envíos simultáneos.
- Actualizar los datos después de modificaciones.
- Evitar respuestas antiguas que sobrescriban búsquedas recientes.
- Realizar paginación y filtrado desde el servidor.
- Mantener navegación mediante teclado y adaptación a dispositivos móviles.
- Limpiar los datos privados al cerrar sesión.

No introducir dependencias adicionales sin una justificación concreta.

## 25. Alcance diferido de HU-05 y HU-09

La consulta de existencias dependerá del módulo de inventario.

No implementar inventory ni inventory_movements en esta especificación.

No mostrar existencias ficticias ni representar inventario todavía inexistente como cero.

La protección de precios históricos se verificará cuando existan pedidos y sus detalles.

El cálculo de precios de pedidos completos se integrará cuando se implemente el módulo comercial.

Documentar estos criterios como pendientes de integración.

No cerrar una HU si todavía tiene criterios obligatorios pendientes.

## 26. Pruebas automatizadas de productos

Verificar como mínimo:

- Registro exitoso.
- Registro con características opcionales.
- Rechazo de categoría inexistente.
- Rechazo de costos negativos.
- Rechazo de precios negativos.
- Actualización exitosa.
- Consulta de producto inexistente.
- Desactivación y reactivación.
- Paginación.
- Búsqueda.
- Filtrado por categoría.
- Filtrado por estado.
- Ordenamiento.
- Exclusión de productos inactivos en recepción.
- Exclusión de costos en respuestas sin read:costs.

## 27. Pruebas automatizadas de RN-01

Implementar pruebas independientes para las estrategias y el servicio.

Casos mínimos:

| Costo | Modalidad | Valor | Precio esperado |
|---:|---|---:|---:|
| 200 | percentage | 30 | 260 |
| 200 | percentage | 0 | 200 |
| 200 | fixed_profit | 50 | 250 |
| 200 | manual | 300 | 300 |
| 200 | manual | 150 | 150 |

Verificar adicionalmente:

- Selección correcta de la estrategia.
- Uso del porcentaje predeterminado.
- Ganancia estimada correcta.
- Advertencia cuando el precio es inferior al costo.
- Permitir precios inferiores al costo.
- Rechazo de estrategias desconocidas.
- Rechazo de valores inválidos.
- Redondeo monetario consistente.
- Ausencia de modificaciones persistentes durante una consulta de cálculo.

## 28. Pruebas de políticas comerciales

Verificar:

- Existencia de la configuración inicial.
- Consulta exitosa.
- Actualización exitosa.
- Rechazo de porcentajes inválidos.
- Rechazo de importes inválidos.
- Persistencia de los cambios.
- Registro del responsable de la modificación.
- Uso de la nueva política al sugerir precios.
- Conservación de los precios existentes cuando cambie la política predeterminada.

## 29. Pruebas de autorización

Verificar:

- HTTP 401 cuando falta un token válido.
- HTTP 403 cuando falta el permiso requerido.
- Acceso de consulta mediante read:products.
- Registro mediante create:products.
- Actualización mediante update:products.
- Protección de modificaciones de precio mediante update:prices.
- Protección de costos mediante read:costs.
- Consulta de políticas mediante read:policies.
- Actualización de políticas mediante update:policies.
- Imposibilidad de modificar políticas desde cuentas sin autorización.

Reutilizar el sistema de pruebas de autenticación existente.

## 30. Rendimiento

Preparar las consultas para soportar al menos 100.000 productos.

Realizar las consultas, filtros y ordenamiento directamente en PostgreSQL.

Evitar consultas N+1.

Utilizar índices cuando sean necesarios y estén justificados.

No generar todavía los datos masivos definitivos.

Las categorías y la configuración comercial serán catálogos y configuraciones fijas.

## 31. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Matriz de trazabilidad.
- Documentación de RN-01.
- Evidencias de pruebas.
- Instrucciones de ejecución cuando corresponda.

Relacionar los endpoints y pruebas con las HU correspondientes.

No modificar el significado de las reglas de negocio aprobadas.

Documentar los criterios pendientes de integración con inventario y pedidos.

## 32. Fuera de alcance

- Gestión de promociones.
- Gestión de inventario.
- Gestión de sucursales.
- Pedidos y ventas.
- Prescripciones.
- Aplicación de descuentos.
- Confirmación de anticipos.
- Subida de archivos.
- Historial independiente de precios.
- CRUD de categorías.
- Generación masiva definitiva de datos.
- Catálogo público del cliente.

## 33. Criterios de aceptación

- [ ] CA-01: Django crea las tres tablas mediante migraciones.
- [ ] CA-02: Flask reutiliza las tablas mediante SQLAlchemy.
- [ ] CA-03: Las categorías se encuentran disponibles.
- [ ] CA-04: Existe una configuración comercial inicial.
- [ ] CA-05: Se pueden registrar, consultar y actualizar productos.
- [ ] CA-06: Se pueden desactivar y reactivar productos.
- [ ] CA-07: La búsqueda, filtrado, paginación y ordenamiento se realizan desde el servidor.
- [ ] CA-08: Se implementan las tres estrategias de precio.
- [ ] CA-09: Los cálculos utilizan Decimal.
- [ ] CA-10: Se obtiene el porcentaje predeterminado desde la configuración comercial.
- [ ] CA-11: Se advierte cuando el precio genera pérdidas sin bloquear la operación.
- [ ] CA-12: El administrador puede modificar las cuatro políticas comerciales.
- [ ] CA-13: Las políticas modificadas persisten en PostgreSQL.
- [ ] CA-14: Los costos internos se protegen desde el backend.
- [ ] CA-15: Los endpoints utilizan los decoradores requires_auth.
- [ ] CA-16: Recepción dispone de una interfaz de consulta restringida.
- [ ] CA-17: Se respeta la arquitectura por capas.
- [ ] CA-18: Las pruebas automatizadas se ejecutan satisfactoriamente.
- [ ] CA-19: RN-01 cuenta con pruebas automatizadas.
- [ ] CA-20: Se documentan los criterios pendientes de integración.
- [ ] CA-21: No se implementan funcionalidades fuera de alcance.

## 34. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas en su alcance hayan sido implementadas y verificadas, las migraciones se ejecuten correctamente y las pruebas automatizadas sean satisfactorias.

Diferenciar los criterios completados de aquellos que requieran módulos posteriores.

No cerrar historias de usuario con criterios de aceptación pendientes.

No realizar commits, push, Pull Requests ni modificaciones de issues sin autorización.