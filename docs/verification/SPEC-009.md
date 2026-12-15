# SPEC-009 — Cancelaciones y reembolsos

## Inspección y dependencias

Se revisaron AGENTS.md, SPEC-009 completa, REGLAS.md y las capas de pedidos,
pagos, fabricación e inventario. GitHub CLI recuperó HU-54 #54 y HU-59 #59
completas. HU-59 CA-08 depende de resultados económicos posteriores: se
conservarán REFUND y netos, sin implementar reportes ni completar RN-16/RN-17.

Se conservaron los nueve commits de SPEC-008 y se publicó exclusivamente
feature/payments-manufacturing-delivery. PR #86 en borrador hacia main:
https://github.com/agustinmend/AplicacionesWebFinal/pull/86. La descripción cita
las 803 pruebas ejecutadas en SPEC-008, sin presentarlas como una ejecución nueva,
y referencia #56/#46/#53/#42/#44 sin cerrar issues.

feature/cancellations-refunds parte de 65a198dc75d54241402271da7b7a4a10d07d2cd7,
último commit revisado de SPEC-008, cuyo PR continúa abierto. Orden de integración:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → SPEC-009.
Todos los PR tienen main como destino. No se autoriza push ni PR de SPEC-009,
aprobaciones o merges.

## Plan y decisiones

- No modificar el modelo: CANCELLED y REFUND ya existen. No crear migraciones,
  columnas de auditoría ni historial de estados.
- Reutilizar el bloqueo del pedido, los bloqueos ordenados de productos/inventario,
  los saldos propios por detalle y la validación monetaria de pagos.
- RN-06: máximo = max(0, PAYMENT − costo histórico EXIT propio − REFUND), con
  Decimal y ROUND_HALF_UP. No deducir manufacturing_cost ni usar el catálogo actual.
- Antes de cancelar, el estado determina si empezó la fabricación. Después de
  CANCELLED, los EXIT recuperan el costo sin inventar una fecha ni un estado previo.
  Sin EXIT no se puede distinguir fabricación externa sin materiales internos de
  ausencia de fabricación; ambos tienen costo material cero y el mismo límite.
- La cancelación no registra dinero devuelto. Un REFUND posterior no modifica
  PAYMENT, inventario ni el total histórico; el pedido cancelado no tiene deuda
  comercial pendiente.
- Los cuatro endpoints usan los decoradores existentes. read:costs controla solo
  la proyección de costos; cancel:orders y create:refunds autorizan las operaciones.
- Mantener React dentro de Pedidos, con confirmación explícita, historial protegido,
  estados de carga/error y consulta de estado ante una respuesta POST desconocida.
- Verificar rollback y concurrencia real PostgreSQL, suites de regresión, ausencia
  de migraciones nuevas y Docker Compose. Registrar resultados cuando se ejecuten.

## Implementación y decisiones finales

La API traduce HTTP y aplica requires_auth; los servicios validan estado, dinero,
materiales y reservas y coordinan la transacción. Los repositorios solo consultan,
agregan o añaden filas sin commit. La conversión a cadenas monetarias/JSON permanece
en api/serializers.py. No se introducen asignaciones por rol ni dependencias nuevas.

La validación de método/importe se extrae de payments.register_payments para usarla
también en refunds.register_refund; no se cambia su contrato anterior. Las fórmulas
y transiciones existentes de order_rules se amplían con CANCELLED y saldo exigible
cero. No se alteran precios, anticipo, costo externo ni transacciones originales.

La lectura bloqueada común distingue reservado, consumido e inutilizable por
detalle/producto/sucursal. El saldo descuenta RESERVE−RELEASE−EXIT−DEFECT/LOSS desde
reservas. La cancelación libera solo lo restante utilizable, sin retornar consumos,
defectos o pérdidas. Fabricación/entrega conservan el rechazo de reservas inutilizables.
Los ajustes reservados se interpretan si ya existen; no se añadió una operación
para registrarlos. Las inconsistencias de saldo/referencia y EXIT sin procedencia
reservada se rechazan sin mutaciones. Esto evita clasificar arbitrariamente una salida.

RN-06 usa los EXIT propios y sus costos históricos, incluso después de CANCELLED.
Los cambios de catálogo, otros pedidos, movimientos no consumidos y manufacturing_cost
no alteran la deducción. Los límites se calculan con Decimal/ROUND_HALF_UP; un costo
superior al dinero recibido deja máximo cero y no crea deuda.

Cada POST tiene su propio db.session.begin: pedido FOR UPDATE primero; la cancelación
bloquea después productos por id e inventarios por (producto,sucursal). No hay commits
internos. Las pruebas fuerzan errores después de flush para verificar rollback real.
Las carreras se ejecutan con conexiones PostgreSQL independientes, no con SQLite.

React agrega OrderReversals al detalle actual de Pedidos, reutiliza formularios,
botones, estilos y la API existente. Presenta consecuencias y confirmación definitiva;
devolver dinero requiere otra acción posterior. El historial con read:payments se
actualiza al cambiar refunded_amount y distingue ambos tipos con texto y estilos BEM.
Solo api.js ejecuta fetch. No hay cálculos comerciales definitivos en el navegador.

Ante un POST de resultado desconocido, conserva valores, consulta estado/resumen
y bloquea el reenvío hasta revisión explícita. No promete idempotencia durable por
contenido, ausente en el modelo aprobado. Las solicitudes se abortan al cerrar el
detalle y se ignoran respuestas antiguas; abortar UI no implica rollback del servidor.

## Archivos creados

- backend-flask/app/services/cancellations.py
- backend-flask/app/services/refunds.py
- backend-flask/tests/test_cancellations_refunds.py
- tests/integration/test_cancellations_refunds_concurrency.py
- frontend/src/components/OrderReversals.jsx
- frontend/src/components/OrderReversals.css
- frontend/src/components/OrderReversals.test.jsx
- frontend/src/components/OrderPayments.css
- docs/api/cancellations-refunds.md
- docs/rules/cancellations-refunds.md
- docs/traceability/HU-54-HU-59.md
- docs/verification/SPEC-009.md
- docs/specs/SPEC-009-cancellations-refunds.md (archivo del usuario, conservado en
  el commit independiente de planificación)

## Archivos modificados

- backend-flask/app/api/orders.py
- backend-flask/app/api/payments.py
- backend-flask/app/api/serializers.py
- backend-flask/app/repositories/inventory_movements.py
- backend-flask/app/repositories/payments.py
- backend-flask/app/services/inventory.py
- backend-flask/app/services/order_rules.py
- backend-flask/app/services/payments.py
- tests/integration/test_shared_token.py
- frontend/src/api/flask.js
- frontend/src/components/OrderPayments.jsx
- frontend/src/components/OrderPayments.test.jsx
- frontend/src/components/OrderSummary.jsx
- frontend/src/pages/OrdersPage.jsx
- frontend/src/pages/OrdersPage.test.jsx
- docs/api/orders.md
- docs/api/payments-manufacturing-delivery.md
- docs/models/orders.md
- docs/models/payments.md
- docs/rules/payments-manufacturing-delivery.md
- docs/states/orders.md
- docs/traceability/HU-56-HU-46-HU-53.md
- README.md
- REGLAS.md

No se modificaron modelos, migraciones, credenciales, variables de entorno ni
dependencias. Los cambios anteriores de inventario/pagos son exclusivamente los
necesarios para esta integración; no se realizaron las refactorizaciones pendientes.

## Comandos ejecutados

Inspección: git status --short, git branch --show-current, git log, git diff,
gh issue list/issue view y gh pr list/pr view. GitHub CLI se invocó desde
C:/Program Files/GitHub CLI/gh.exe.

```powershell
git push -u origin feature/payments-manufacturing-delivery
gh pr create --base main --head feature/payments-manufacturing-delivery --draft --title "feat: HU-56, HU-46, HU-53 - Pagos, fabricación y entrega" --body-file <archivo temporal>
git switch -c feature/cancellations-refunds 65a198d
docker compose run --rm --no-deps -v "${PWD}/backend-flask/tests:/app/tests:ro" -v "${PWD}/backend-flask/app:/app/app:ro" flask pytest -q tests/test_cancellations_refunds.py tests/test_payments.py tests/test_manufacturing_delivery.py tests/test_orders.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/frontend/src:/app/src:ro" frontend npm test -- src/components/OrderReversals.test.jsx src/components/OrderPayments.test.jsx src/pages/OrdersPage.test.jsx
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/backend-flask/tests:/app/tests:ro" flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations core
docker compose config --quiet
docker compose ps
git diff --check 65a198d
```

Las integraciones también se ejecutaron enfocadas: concurrencia nueva y token
compartido. Se utilizaron Invoke-WebRequest para salud/401/CORS y manage.py shell
para consultar information_schema y cantidades, sin imprimir .env ni secretos.

## Resultados reales de pruebas y ejecución

| Verificación | Resultado |
|---|---|
| Primera ejecución Flask enfocada | 104 aprobadas y dos fallidas por expectativa incorrecta de propagación de excepciones |
| Flask enfocada corregida | 109 aprobadas en 12.24 s |
| Flask enfocada con pedidos y clasificación de reservas | 166 aprobadas en 18.64 s |
| Concurrencia nueva PostgreSQL | Cuatro aprobadas en 3.33 s |
| Token compartido más concurrencia nueva | Cinco aprobadas en 4.07 s |
| React enfocadas finales | 41 aprobadas en tres archivos, 2.92 s |
| Flask completa antes del último caso adicional | 586 aprobadas en 34.29 s |
| Flask completa final, incluyendo fabricación sin materiales internos | 587 aprobadas en 33.47 s |
| Django completa final | 114 aprobadas en 2.68 s |
| React completa final | 159 aprobadas en 16 archivos, 4.26 s |
| Integración completa final | 16 aprobadas en 6.89 s |
| Total suites completas | 876 aprobadas, 73 más que SPEC-008 |
| Build React | Correcto, 97 módulos; JS 627.45 kB / gzip 178.04 kB |
| Compose | Configuración válida y cuatro servicios healthy |
| Salud Flask/Django | HTTP 200, database=ok en ambos |
| Frontend /pedidos | HTTP 200 |
| refund-summary sin token | HTTP 401 |
| Preflight CORS de refunds | HTTP 200, origen http://localhost:5173 |
| Django check | Sin problemas |
| makemigrations --check --dry-run | No changes detected |
| migrate --check / showmigrations | Exit 0, core 0001..0011 aplicadas |
| Esquema compartido | orders 16, order_items 7, payments 6, inventory_movements 10 columnas; sin campos nuevos |
| Datos de ejecución tras pruebas | Cero pedidos y transacciones de prueba persistidos |

Las suites cubren los cuatro estados cancelables, terminales, no pagos, fabricación
interna consumida y externa sin materiales, costos históricos propios, consumos
parciales, reservas ajenas, unidades inutilizables, privacidad y 401/403. Verifican
reembolsos CASH/QR, parciales/adicionales/exactos, importes no finitos/negativos,
topes, conservación de PAYMENT y rollback después de insertar movimientos/transacciones.

La concurrencia prueba cancelación doble, devoluciones que juntas excederían el máximo,
cancelar contra entregar y pago concurrente con cancelación. El recorrido compartido
con el mismo Access Token recorre ambos backends, consume parcialmente, cancela,
libera lo utilizable y devuelve efectivo/QR hasta el máximo; Django comprueba las
filas que Flask creó. También cancela y devuelve antes de fabricar. Usa claves/JWKS
locales de prueba; no supone una prueba manual del tenant Auth0 real.

React verifica confirmación explícita, formularios conservados, reintentos de consultas,
prevención de envíos simultáneos, resultados desconocidos sin reenvío automático,
abortado/ignorancia de respuestas antiguas, costos protegidos, historial actualizado
y actualización del listado tras cancelar. Las regresiones completas anteriores
de pedidos, pagos, fabricación, entrega, inventario e identidad permanecen aprobadas.

## Problemas encontrados y pendientes

- Dos pruebas iniciales de rollback esperaban RuntimeError propagado, pero el
  manejador central devuelve HTTP 500. Se corrigió la expectativa y se verificaron
  estado, contadores y filas tras el rollback. No se alteró el manejo de errores.
- El flujo existente de ajustes solo escribe DEFECT/LOSS disponibles. La lectura
  de cancelación se completó para excluir también ajustes reservados identificables
  en el historial, sin implementar su registro ni restituir unidades inutilizables.
- Los EXIT ambiguos se rechazan. No se inventaron campos para inferir su finalidad.
- La primera comprobación HTTP desde el aislamiento agotó el tiempo de conexión;
  repetida con acceso autorizado fuera del aislamiento, salud/401/CORS fueron correctos.
- Se conserva el aviso previo de Vite por bundle mayor a 500 kB; build aprobado.
- Sin clave durable aprobada, no se garantiza identificar un POST de reembolso
  repetido frente a otra devolución legítima idéntica; el tope acumulado y la
  cancelación duplicada sí están protegidos por transacciones/bloqueos.
- HU-54 cubre CA-01..07. HU-59 cubre CA-01..07; CA-08 sigue parcial hasta reportes
  RN-16/RN-17. SPEC-009 CA-20 refleja ese pendiente explícito. No se cierran issues.
- Pendientes manuales: cuentas/roles/permisos reales de Auth0, revisión completa
  móvil/teclado. No se implementan reportes, caja, reclamos, garantías o reactivación.

## Commits locales

- 37fb806: planificación y especificación del usuario, independientes.
- 8be396a: cancelación, reembolsos y límites históricos en backend.
- 2e6efae: pruebas de reglas, rollback y concurrencia PostgreSQL.
- 2720cdf: exclusión de reservas perdidas/defectuosas y pruebas.
- 47fb927: integración de interfaz dentro de Pedidos.
- 4b0689a: confirmaciones, formularios y errores de red en React.
- c5a5c48: recorrido con el mismo token y las mismas tablas en ambos backends.
- de2d802: devolución completa tras fabricación externa sin materiales internos.
- 2eb97e7: contrato API, modelo reutilizado y diagrama de estados.
- 28dc1f9: reglas de negocio y trazabilidad actualizada.
- Documentación y cierre de evidencia se registran en commits posteriores.

SPEC-009 no se publica ni tiene PR. Main y los PR anteriores no se aprueban ni integran.

Comprobación final de control de versiones: PR #86 OPEN/draft, base main, head
65a198dc75d54241402271da7b7a4a10d07d2cd7, mergedAt null. git ls-remote --heads origin
feature/cancellations-refunds no devuelve rama. Main local conserva
0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd. Los 37 archivos del incremento se revisaron
contra los valores secretos de .env: cero coincidencias, sin imprimirlos.
git diff --check 65a198d no detecta errores de espacios. Sin cambios en modelos o
migraciones Django, common, .env.example ni docker-compose.yml.
