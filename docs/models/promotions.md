# Modelo de promociones — HU-11

Una sola tabla nueva: `content.promotions`, creada por Django mediante
`0006_create_promotions`, dependiente de 0005. SQLAlchemy mapea la misma tabla;
no ejecuta create_all ni migraciones propias.

| Columna | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK autogenerada |
| name | VARCHAR(150) | NOT NULL; no único |
| description | TEXT | NULL; incorporada únicamente por SPEC-012/0013 |
| discount_type | VARCHAR(20) | PERCENTAGE o FIXED |
| discount_value | DECIMAL(12,2) | Positivo; hasta 100 para PERCENTAGE |
| starts_at | TIMESTAMPTZ | NOT NULL |
| ends_at | TIMESTAMPTZ | Posterior a starts_at |
| is_active | BOOLEAN | NOT NULL, true al registrar por defecto |
| created_by_id | BIGINT | FK obligatoria a content.users |

SPEC-004 aprobó los ocho campos originales; SPEC-012 añade únicamente description
mediante 0013_promotion_description, nullable para conservar filas anteriores.
El modelo actual tiene nueve campos. No se añaden timestamps de auditoría
ajenos al modelo, tablas intermedias, asociaciones a productos ni estados calculados.
El creador original no se modifica desde la API. Django utiliza PROTECT para
esa referencia. El esquema está declarado explícitamente en ambos mapeos.

La integridad se complementa con CHECK para tipo permitido, importe positivo,
porcentaje máximo y orden de fechas. Los servicios validan también nombres,
finitud monetaria, fechas con zona, identidad existente y campos editables.
La migración no inserta promociones de ejemplo ni toca tablas existentes.

## Índices y consultas

| Índice | Uso previsto |
|---|---|
| promotions_name_order (name,id) | Orden estable por nombre |
| promotions_start_order (starts_at,id) | Orden por inicio |
| promotions_end_order (ends_at,id) | Orden por fin |
| promotions_validity (is_active,starts_at,ends_at) | Filtro por habilitación y período |
| promotions_name_search GIN gin_trgm_ops | Búsqueda parcial por nombre |
| Índice de FK created_by_id | Referencia al creador, generado por Django |

Se reutiliza pg_trgm de SPEC-002. El listado ejecuta dos SELECT, conteo y página,
sin carga de relaciones para cada fila ni vigencia calculada sobre todo el catálogo.
is_current=true combina habilitación, inicio inclusivo y fin exclusivo en SQL;
false aplica la negación de esa condición. No se almacena su resultado.

Esta estructura prepara consultas con grandes volúmenes; no se generaron los
100.000 registros definitivos ni se ejecutó un benchmark de ese tamaño. El plan
y rendimiento efectivos dependen de datos, selectividad y profundidad de página.

## Fechas

API y base trabajan con instantes con zona, normalizados a UTC. React presenta
y captura fechas en America/La_Paz, con offset -04:00 en los nuevos valores,
conservando el instante original si no se edita. La vigencia se determina al
consultar y al llamar al servicio de descuento; no existen tareas programadas.

Pruebas Django verifican columnas exactas, esquema, restricciones, índices y
superposición permitida. La prueba de integración registra/edita desde Flask
y verifica las filas mediante el modelo Promotion de Django en una base aislada.
