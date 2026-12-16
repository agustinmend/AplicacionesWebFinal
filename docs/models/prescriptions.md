# Modelo de prescripciones — SPEC-006

Única tabla nueva: `content.prescriptions`. Django es responsable de
`0009_create_prescriptions`, dependiente de `0008_demo_branch`. Flask mapea la
misma tabla con SQLAlchemy; no crea tablas. No hay nuevas dependencias ni variables.

| Campo | Tipo PostgreSQL | Condición |
|---|---|---|
| id | BIGINT | PK autogenerada |
| customer_id | BIGINT | FK customers, obligatorio |
| registered_by_id | BIGINT | FK users, actor autenticado, obligatorio |
| branch_id | BIGINT | FK branches, obligatorio |
| origin | VARCHAR(20) | INTERNAL o EXTERNAL |
| external_professional | VARCHAR(150) | NULL permitido; INTERNAL exige NULL |
| prescribed_at | DATE | Obligatorio |
| right_sphere | NUMERIC(5,2) | NULL permitido |
| right_cylinder | NUMERIC(5,2) | NULL permitido |
| right_axis | SMALLINT | NULL o 0..180 |
| right_addition | NUMERIC(5,2) | NULL permitido |
| right_pupillary_distance | NUMERIC(5,2) | NULL o positivo |
| left_sphere | NUMERIC(5,2) | NULL permitido |
| left_cylinder | NUMERIC(5,2) | NULL permitido |
| left_axis | SMALLINT | NULL o 0..180 |
| left_addition | NUMERIC(5,2) | NULL permitido |
| left_pupillary_distance | NUMERIC(5,2) | NULL o positivo |

Son exactamente 17 columnas. Las FK usan PROTECT en Django. Las restricciones
CHECK complementan las validaciones del servicio: origen, profesional externo
nulo para INTERNAL, ambos ejes, ambas distancias positivas y al menos una medida
no nula. No hay campos de creación, caducidad, diagnóstico, consulta ni JSONB.

Índices compuestos: (customer_id, prescribed_at, id), (prescribed_at, id),
(branch_id, prescribed_at, id), (origin, prescribed_at, id). Las FK mantienen los
índices convencionales de Django. Las consultas devuelven una página y un total;
no cargan todo el historial. Se verificaron LIMIT/OFFSET y dos SELECT en listado.
No se ejecutó un benchmark ni se generaron 100.000 prescripciones definitivas.

Ambos orígenes comparten modelo, repositorio, servicio y formulario. El actor del
registro externo no se confunde con el profesional que emitió las medidas.
La API agrega registros; no permite actualizar o borrar. Esto conserva historial
dentro del módulo, sin afirmar que existen ya snapshots o relaciones con pedidos.
El único INSERT se confirma mediante el repositorio; un fallo no confirma la
transacción y Flask-SQLAlchemy retira la sesión al finalizar el contexto de la
petición. La traducción del error SQL a HTTP sigue en el manejador central.
No hay transacciones parciales entre tablas de prescripciones.
