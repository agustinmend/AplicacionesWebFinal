# SPEC-013 — Resultados reales de generación

## Ramas y dependencias

PR de despliegue: https://github.com/agustinmend/AplicacionesWebFinal/pull/91,
borrador hacia main, sin merge ni cierre de issues. Incluye los seis commits
de feature/nginx-certbot y solo la configuración de despliegue.

feature/mass-data-seeding parte de f813937 porque #91 no estaba integrado.
Conserva los predecesores del portal. Orden pendiente: integrar los PR anteriores,
incluido #90, después #91 y finalmente el futuro PR de SPEC-013, siempre hacia main.
No se realizó push ni PR de esta rama. main no se modificó.

## Archivos

- docs/specs/SPEC-013-data-seeding.md: especificación aportada, en commit independiente.
- backend-django/core/management/commands/seed_data.py: argumentos, salida y mediciones.
- backend-django/core/services/seed_data.py: planificación de escenarios, lotes y transacción.
- backend-django/core/services/seed_validation.py: comprobaciones de coherencia.
- backend-django/core/repositories/seed_data.py: acceso a datos, bulk_create/bulk_update y lock.
- backend-django/core/repositories/seed_checks.py: lecturas agregadas y cursores de comprobación.
- backend-django/tests/test_seed_data.py: 14 pruebas reducidas.
- tests/integration/test_seed_data.py: uso de módulos y pertenencia entre dos clientes.
- .seed-identities.example.json: formato sin identidades reales ni credenciales.
- .gitignore/.dockerignore: exclusión del archivo real de identidades.
- README.md, docs/setup/data-seeding.md, este informe y matriz de trazabilidad.

El archivo local ignorado .seed-identities.json contiene únicamente las seis
identidades facilitadas por el usuario. El email de GitHub se dejó null. No se
almacenaron contraseñas, tokens, permisos o roles ni se modificó Auth0.
No se añadieron tablas, columnas, migraciones o dependencias.

## Entorno y alcance de las mediciones

Ejecución local con Docker Desktop/Linux: 20 CPU disponibles y 8126840832 bytes
de RAM (aproximadamente 7,57 GiB). Había más de 900 GB libres en el volumen Docker.
No son los recursos de EC2. No se abrió SSH ni se ejecutó generación en AWS.

Se crearon bases locales nuevas con las migraciones existentes, dentro del servidor
PostgreSQL local. Se conservaron la base habitual y todos los ensayos anteriores:

| Base | Finalidad |
|---|---|
| optica_seed_small | Primera carga reducida, 64 filas base, 4 sucursales sintéticas |
| optica_seed_full | Primera carga completa, antes de corregir las promociones informativas actuales |
| optica_seed_full_v2 | Carga completa final y validación independiente |
| optica_seed_prodcheck | Carga reducida usando Compose/imagen de producción, sin código montado |

No se borraron ni sobreescribieron bases existentes. La consulta de la base habitual
mantuvo 9 usuarios y 0 asociaciones, como antes de este incremento. Las asociaciones
de los seis usuarios confirmados se prepararon únicamente en las bases de ensayo.

## Comandos ejecutados

Se utilizó CREATE DATABASE para cada nombre nuevo; ensure_schema y migrate se
ejecutaron con POSTGRES_DB apuntando exclusivamente a esa base.

```bash
docker compose run --rm --no-deps --env POSTGRES_DB=optica_seed_small --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 64 --seed 42 --batch-size 17 --branches 4 --start-date 2023-01-01 --end-date 2026-12-01
docker compose run --rm --no-deps --env POSTGRES_DB=optica_seed_full_v2 --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000 --start-date 2023-01-01 --end-date 2026-12-01
docker compose run --rm --no-deps --env POSTGRES_DB=optica_seed_full_v2 --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000 --start-date 2023-01-01 --end-date 2026-12-01 --validate-only
```

Para probar la imagen de producción se construyó con el Compose de producción.
Se reutilizó únicamente la red local con --project-name optica-rio y .env local,
POSTGRES_DB=optica_seed_prodcheck, --no-deps y --user 0. No se inició su proxy HTTPS
ni se trató esa ejecución como un despliegue de EC2. La guía documenta la ejecución
normal futura con .env.prod.

## Cantidades finales confirmadas mediante SQL

| Tabla | Total real en optica_seed_full_v2 |
|---|---:|
| customers | 100000 |
| products | 110000 |
| promotions | 100000 |
| inventory | 100000 |
| inventory_movements | 374481 |
| prescriptions | 100000 |
| orders | 100000 |
| order_items | 200000 |
| payments | 187500 |
| cash_expenses | 100000 |
| cash_closings | 100000 |
| branches | 101: 100 sintéticas + 1 de la migración inicial |
| users | 6 proyecciones de las cuentas confirmadas |
| product_categories | 6 existentes |
| commercial_policies | 1 existente |

Los adicionales son intencionales: 10000 servicios sin stock, dos detalles por
pedido, pagos/reembolsos y todos los movimientos necesarios para reconciliar las
existencias. Las sucursales sintéticas aíslan la caja ficticia de sucursales reales.
SQL también confirmó 2 promociones vigentes, 3 futuras, 99994 vencidas y 14286
deshabilitadas; estas categorías pueden solaparse, no se suman como partición.

## Tiempo, recursos y pruebas

| Ejecución | Resultado real |
|---|---|
| Carga reducida de desarrollo | 0,31 s; RSS máximo 74,8 MiB; validaciones completas OK |
| Carga reducida de producción local | 0,32 s; RSS máximo 74,6 MiB; validaciones completas OK |
| Revalidación con imagen final de producción | 0,10 s; RSS máximo 73,6 MiB; sin inserciones |
| Primera carga completa | 230,38 s; RSS 242,1 MiB; se corrigió después la referencia temporal de promociones informativas |
| Carga completa final | 239,11 s; RSS máximo 240,2 MiB; validaciones completas OK |
| Revalidación independiente completa | 14,66 s; RSS máximo 78,6 MiB; sin insertar ni modificar filas |
| Tamaño SQL de la base final | 534 MB, medido con pg_database_size; no incluye WAL ni imágenes Docker |
| PostgreSQL, instantánea Docker | 354,6 MiB; no representa un máximo de consumo |
| Suite completa Django final | 221 passed, 8,50 s, en una base temporal nueva |
| Suite completa de integración | 31 passed, 13,93 s, sin advertencias en la ejecución final |

Total de pruebas distintas: **252**, incluidas 14 nuevas de generación y una nueva
integración. No se presentan las suites Flask/React como ejecutadas en este incremento.
La integración ejercita catálogo, clientes, inventario, prescripciones, pedidos,
pagos, recursos propios, caja y los tres reportes mediante sus API. Otra identidad
de cliente recibe 404 al consultar el pedido ajeno. No se probó login real de Auth0
ni un recorrido manual de React con cuentas reales.

Las comprobaciones de integridad abarcan mínimos, FK inmediatas, saldo histórico
no negativo, inventario reconciliado, reservas propias sin duplicados, prescripciones
del cliente, anticipos históricos, entregas pagadas, límites de reembolso, solicitudes
sin pagos/reservas/descuentos, importes históricos, fechas y cierres conciliados.

## Problemas corregidos y límites

- Un alias SQL reservado para fecha produjo fallos iniciales; se reemplazó por
  business_day y se repitieron las pruebas.
- Las pruebas transaccionales y --reuse-db podían conservar filas de otras
  integraciones en tablas calificadas con content. Una repetición general produjo
  47 fallos por esos residuos. La suite final se ejecutó en una base temporal nueva
  y pasó sin borrar datos de bases anteriores. No se refactorizó la infraestructura
  general de pruebas fuera de alcance.
- La primera integración del generador dejó una conexión SQLAlchemy abierta y emitió
  una advertencia al cerrar la base temporal. Se cerró su sesión/engine; la suite
  final de 31 integraciones terminó sin esa advertencia.
- Al fijar un período pasado, las promociones informativas también quedaban pasadas.
  Se separó su referencia al día actual de la vigencia de descuentos históricos.
  Se generó y verificó nuevamente el volumen completo en otra base, conservando la primera.
- La reproducibilidad considera semilla, período, política, categorías, identidades,
  datos iniciales y día de ejecución para promociones informativas. No promete IDs
  contiguos después de un rollback ni reanuda una carga manualmente alterada.
- No se midió el rendimiento en EC2 de 2 vCPU/4 GB. El tiempo local, RSS del comando
  y tamaño de base no sustituyen una medición de CPU/WAL/recursos totales allí.
- No se generaron cuentas externas, ni se alteraron categorías, política, cuentas
  o asociaciones preexistentes. No existe un modo destructivo de reinicialización.

Todos los mínimos solicitados se ejecutaron y verificaron localmente. Quedan la
revisión del código, integración de ramas y posterior ejecución autorizada en EC2;
no se realizó ninguna de esas operaciones automáticamente.

## Commits locales

- 0e7e185 — especificación de planificación independiente.
- 60617c4 — acceso por lotes y consultas de integridad.
- 2ff3c4e — comando y generación coherente.
- 32cf8ca — pruebas reducidas y reproducibilidad.
- c616b38 — promociones actuales y validación temporal.
- 3cc598b — integración de módulos y pertenencia.
- Commit final de documentación: README, guía, evidencia y trazabilidad.
