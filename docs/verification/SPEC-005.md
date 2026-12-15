# SPEC-005 — Inventario — 15/12/2026

## Base y dependencia

Rama: feature/inventory-management, creada desde 38badd8, último commit validado
de SPEC-004. El [PR #82 de promociones](https://github.com/agustinmend/AplicacionesWebFinal/pull/82)
apunta a main y permanece sin merge. Esta rama depende de ese trabajo y de sus
dependencias previas. No se ha publicado la rama de inventario.

La única modificación pendiente antes de crear esta rama era la especificación
SPEC-005 proporcionada por el usuario; se excluyó del PR de promociones.
HU-11 se recuperó como issue #11. El PR anterior referencia sus 436 pruebas
registradas y la evidencia de SPEC-004; no se inventó una nueva ejecución.

## Condiciones iniciales

Se leyeron AGENTS.md, SPEC-005 completa, RN-08/09/10 y los issues oficiales
#24, #28, #30 y #5 mediante GitHub CLI. Se inspeccionaron productos, autenticación,
paginación, manejo de errores, serialización y capas existentes.

Docker Desktop estaba apagado. El intento de iniciarlo fue rechazado y no se
repitió. Después el usuario lo inició manualmente y se retomó la verificación.
No se creó un entorno Python alternativo ni se cambió el entorno local.

El esquema aprobado no contiene una clave de idempotencia de solicitudes.
Se implementará unicidad producto/sucursal y una sola aplicación por transacción;
no se confundirá esto con reconocer un reintento HTTP idéntico. Dos entradas
iguales pueden ser operaciones legítimas. La idempotencia durable de reintentos
queda pendiente de una decisión de modelo/contrato, sin inventar campos ni tablas.

Las sucursales se inicializarán como demostración explícita: no se localizaron
direcciones reales confirmadas en las fuentes disponibles. No se generará stock
ni movimientos artificiales como datos iniciales.
