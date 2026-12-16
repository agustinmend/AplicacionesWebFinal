# Modelo de productos y políticas — SPEC-003

Las tres tablas nuevas pertenecen exclusivamente al esquema `content`.
Django crea el esquema físico y SQLAlchemy lo reutiliza. No hay migraciones
Flask ni tablas de estrategias, inventario o precios históricos.
El detalle aprobado de columnas y longitudes está en
[SPEC-003, sección 5](../specs/SPEC-003-products-pricing-policies.md).

| Tabla | Columnas exactas |
|---|---|
| product_categories | id, name, description |
| products | id, category_id, name, description, brand, material, color, size, cost, sale_price, image_url, tracks_stock, requires_prescription, requires_manufacturing, is_active, updated_at |
| commercial_policies | id, default_markup_percentage, receptionist_sale_limit, receptionist_max_discount, minimum_deposit_percentage, updated_by_id, updated_at |

Los identificadores son BIGINT. Los importes de productos y límites comerciales
son DECIMAL(12,2); markup DECIMAL(8,2); anticipo DECIMAL(5,2). Las fechas usan zona
horaria. Los modelos Django declaran explícitamente `content"."nombre_tabla`;
SQLAlchemy hereda `schema="content"` del metadata existente.

FK de producto a categoría, y de políticas a users; Django protege esas
referencias frente a eliminación. No se vinculan clientes comerciales con Auth0.
`name` de categoría es único; el de producto no. Costo y precio no negativos
tienen restricciones CHECK. Las políticas tienen CHECK de id=1 y de sus rangos;
PK más CHECK impiden una segunda configuración. Los servicios exponen solo
consulta/actualización, nunca creación o eliminación de políticas.

`updated_by_id` admite NULL para la inicialización. Toda actualización de la API
lo establece con la identidad autenticada. No se guardan roles, permisos o tokens.
`updated_at` tiene valor inicial de base y el servicio lo actualiza al modificar.

## Migraciones

1. `0004_products_and_commercial_policies`: crea tablas, FK, restricciones e índices.
2. `0005_initial_categories_and_policies`: migración de datos idempotente mediante
   get_or_create. Crea Monturas, Lentes, Accesorios, Materiales, Tratamientos y
   Servicios, y la política id=1: 30 %, Bs 1000, Bs 20 y 50 %.

El **30 % es un valor de demostración editable**, no una política confirmada por
los propietarios. La migración no crea productos ni sobrescribe una política
editada. La reversión de datos es noop para conservar configuraciones existentes;
la reversión del esquema sí elimina las tablas si se solicita expresamente.
Las migraciones nuevas no alteran users ni customers.

## Consultas e índices

PostgreSQL aplica búsqueda ILIKE con escape de comodines, filtro por FK/estado,
conteo y paginación LIMIT/OFFSET. El listado usa dos SELECT y carga la categoría
con joinedload para evitar N+1. `id` desempata el orden de forma estable.

| Índice | Propósito |
|---|---|
| products_name_order (name,id) | Orden por nombre |
| products_price_order (sale_price,id) | Orden por precio |
| products_date_order (updated_at,id) | Orden por actualización |
| products_active_name (is_active,name,id) | Consulta restringida a activos |
| products_text_search GIN (name,brand,material) | Búsqueda parcial usando gin_trgm_ops |
| FK category_id | Filtro por categoría, generado por Django |

Se reutiliza pg_trgm, incorporado por la migración de clientes. Los índices y
consultas preparan el listado para crecer; **no se ejecutó un benchmark con
100.000 productos** ni se generaron datos masivos definitivos. Búsquedas muy
cortas y páginas muy profundas aún dependen del plan y volumen reales.

Pruebas Django verifican las columnas exactas, restricciones, datos iniciales,
idempotencia, esquema explícito y FK de auditoría. La integración escribe desde
Flask y consulta esas mismas filas mediante Django ORM en una base aislada.
