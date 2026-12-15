# Modelo de inventario — SPEC-005

Migraciones Django: 0007_create_inventory y 0008_demo_branch. SQLAlchemy mapea las
tres tablas del esquema content; no crea tablas ni migraciones independientes.

| Tabla | Columnas exactas |
|---|---|
| branches | id BIGINT, name VARCHAR(100), address VARCHAR(255), phone VARCHAR(20) nullable |
| inventory | id BIGINT, product_id FK, branch_id FK, available_quantity INTEGER, reserved_quantity INTEGER, defective_quantity INTEGER, minimum_stock INTEGER |
| inventory_movements | id BIGINT, inventory_id FK, movement_type VARCHAR(20), from_reserved BOOLEAN, quantity INTEGER, unit_cost DECIMAL(12,2), reason TEXT nullable, performed_by_id FK, created_at TIMESTAMPTZ |

Inventario tiene UNIQUE(product_id,branch_id) y CHECK no negativo para los cuatro
contadores/configuración. Los contadores inician en cero. Movimientos tiene CHECK
de cantidad positiva, costo no negativo y tipo permitido. Django usa PROTECT en
las relaciones para conservar historial. Los timestamps y actores los fija el
servidor. No hay order_items ni order_item_id anticipados.

Los seis tipos están definidos: ENTRY, DEFECT, LOSS, RESERVE, RELEASE y EXIT.
Solo los tres primeros se generan en SPEC-005 y from_reserved es false.
Las reservas futuras no se consideran implementadas por existir su contador/tipo.

0008 inicializa mediante get_or_create una **Sucursal de demostración**, dirección
`Dato de demostración: dirección no confirmada` y teléfono NULL. No presenta datos
inventados como reales. La inicialización es reproducible y no sobrescribe una
sucursal ya existente con ese nombre. No hay CRUD de sucursales ni stock inicial.
La reversión de los datos es noop para conservar el catálogo si fue utilizado.

## Índices

- UNIQUE(product_id,branch_id): identidad del stock y creación concurrente segura.
- inventory_branch_product: filtro por sucursal y producto.
- Índices FK generados por Django para productos, sucursales, inventario y actor.
- movements_date_order, movements_inventory_date y movements_type_date: fecha/id
  y filtros frecuentes del historial.
- La búsqueda por producto aprovecha los índices de productos de SPEC-003.

Filtros, conteo, orden y paginación se ejecutan en PostgreSQL. Las consultas de
inventario e historial cargan sus relaciones en la consulta para evitar N+1.
La disponibilidad comercial usa una consulta agrupada para los productos de la
página. No se generaron 100.000 registros ni se afirma un benchmark de ese tamaño.

## Historia y disponibilidad

available_quantity representa únicamente unidades disponibles. reserved_quantity
y defective_quantity son contadores separados; las pérdidas no tienen contador.
is_low_stock se calcula comparando disponible <= mínimo y no se persiste.
Sin fila y con tracks_stock=true, productos devuelve disponibilidad cero; con
tracks_stock=false, null/no aplica. Las filas se crean al configurar mínimo o
registrar la primera entrada, nunca para productos sin control de stock.

Cada movimiento guarda quantity y unit_cost histórico. total_cost se calcula en
serialización autorizada y no es una columna. Entradas no cambian el costo/precio
del producto; ajustes independientes copian el costo vigente bajo bloqueo compartido.
Actualizar posteriormente el producto no altera esos valores históricos.

Las pruebas verifican columnas exactas, restricciones, catálogo idempotente,
rollback y concurrencia PostgreSQL. [Evidencias](../verification/SPEC-005.md).
