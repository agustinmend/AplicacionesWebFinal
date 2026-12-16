# SPEC-010 — Gestión y cierre de caja

## Inspección y dependencias

Se revisaron AGENTS.md, SPEC-010 completa, RN-17 y la estructura de Django,
autenticación, modelos compartidos y cliente React. GitHub CLI localizó y recuperó
HU-61 #61 completa: absorbe HU-60, depende de HU-56/HU-59 y tiene 15 criterios.
No se encontraron contradicciones de alcance con RN-17.

Se conservaron los 11 commits de SPEC-009 y se publicó exclusivamente
feature/cancellations-refunds. PR #87 hacia main, en borrador, sin aprobación,
merge ni cierre de issues: https://github.com/agustinmend/AplicacionesWebFinal/pull/87.
Refs #54/#59; cita los resultados anteriores reales de 876 pruebas, sin atribuir
una ejecución nueva a la preparación de ese PR. No incluye SPEC-010.

feature/cash-management parte de f2213d888b3f0b27fe19beb9826085595871bd4d,
último commit revisado de SPEC-009, todavía sin integrar. Orden:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → SPEC-010.
Todos los PR hacia main. SPEC-010 solo tendrá commits locales, sin push ni PR.

## Decisiones de implementación

- Caja se implementa exclusivamente en Django/DRF/ORM, con API → servicios →
  repositorios → modelos. No se crean rutas de caja ni modelos SQLAlchemy en Flask.
- Crear solo cash_expenses (seis campos) y cash_closings (13 campos), con UNIQUE
  sucursal/fecha e índices justificados. No persistir esperado, diferencia ni neto QR.
- Consultar Payment compartido directamente, sin HTTP entre backends ni copias.
- Resumen: una sentencia ORM con subconsultas agregadas evita multiplicar pagos
  por egresos y obtiene los cinco totales desde una misma instantánea PostgreSQL.
  transaction.atomic coordina el registro; no se supone que por sí solo unifique
  instantáneas de varias consultas bajo READ COMMITTED.
- Movimientos: UNION ALL de pagos/reembolsos y egresos con filtros/paginación SQL.
- Intervalos diarios America/La_Paz, inicio inclusivo y siguiente día exclusivo.
- Efectivo esperado = inicial + ingresos CASH − egresos − reembolsos CASH.
  Diferencia = contado − esperado; neto QR = ingresos QR − reembolsos QR.
- Conservar diferencias y esperado negativos. No bloquear cierres por diferencias
  ni bloquear Flask por una jornada cerrada. Advertir al comparar el cierre histórico
  con totales actuales, sin reescribir el cierre ni permitir reapertura.
- Reutilizar requires_auth, read:cash, create:cash-expenses y create:cash-closings.
  Los responsables y fechas provienen del contexto/backend. React usa djangoApi.
- Verificar reglas, límites de fechas, privacidad, concurrencia, historial y el
  recorrido real Flask → PostgreSQL → Django. Registrar resultados al ejecutarlos.

## Implementación realizada

Django crea CashExpense y CashClosing en content, con seis y 13 columnas exactas,
FK PROTECT, importes válidos y UNIQUE sucursal/fecha. 0012 también añade el índice
Payment(created_at,id), sin cambiar sus seis campos. No hay modelo/ruta nueva en Flask.

Las vistas DRF usan requires_auth y delegan a servicios; no consultan ORM ni calculan
reglas. Los despachadores GET/POST invocan funciones con el decorador del permiso
concreto para no exigir accidentalmente permisos de lectura y escritura a la vez.
Los nuevos errores de negocio se traducen en el manejador HTTP central. Serialización
de modelos, Decimal y fechas concentrada en core/api/serializers.py.

register_expense valida sucursal, importe y descripción, toma el actor autenticado y
fecha del servidor y escribe dentro de atomic. register_closing valida fecha no futura,
inicial/contado no negativos, observaciones y unicidad; consulta nuevamente los cinco
totales y los guarda en una sola transacción, sin confiar en agregados del navegador.

daily_totals es una única sentencia ORM con subconsultas SUM independientes para
cuatro tipos de Payment y CashExpense. PostgreSQL proporciona una instantánea para
esa sentencia. Se evita el producto de filas que produciría unir ambos hechos para
sumarlos. No se ejecuta SQL de agregación manual ni se cambia el aislamiento global.
atomic asegura el registro completo; no se atribuye a varias consultas una instantánea
que READ COMMITTED no garantiza. El conflicto de UNIQUE se traduce después del rollback.

Se agregan por Payment.created_at y Order.branch_id, incluyendo pagos de pedidos
antiguos/cancelados y reembolsos de su propia jornada. Los intervalos de Bolivia se
convierten a UTC con inicio inclusivo y fin exclusivo. Efectivo esperado y diferencia
pueden ser negativos; QR se mantiene separado y no se crean ajustes automáticos.

El cierre permanece histórico e inmutable. Resumen/detalle comparan los cinco agregados
actuales con los guardados y exponen movements_changed/current_summary según contrato.
Los movimientos posteriores no se rechazan ni actualizan el cierre. No hay reapertura.

Movimientos combina Payment y CashExpense con UNION ALL, filtros, búsqueda, orden e
intervalos SQL. Los listados paginan en PostgreSQL y usan select_related para sus
referencias, sin N+1. La metadata de sucursales en movements evita nuevas rutas o
permisos de inventario para acceder a la página mediante djangoApi.

React incorpora /caja y la navegación por read:cash. CashPage reúne resumen/egresos/
confirmación de cierre; CashHistory agrupa sus listados y CashSummary se reutiliza
para importes actuales e históricos. Solo api.js ejecuta fetch. Se conserva BEM y
los estilos/formularios/tablas existentes. No hay cálculo monetario definitivo en React.

Los formularios conservan valores tras errores, bloquean envíos simultáneos y abortan
consultas al desmontar. Respuestas antiguas se ignoran. Ante un resultado desconocido
se consultan cierre/egresos, se bloquea POST y se exige revisión; no hay reenvío automático.
Se distingue el día seleccionado de consulta del timestamp actual de un egreso nuevo.

## Archivos creados

- backend-django/core/migrations/0012_create_cash_expenses_and_closings.py
- backend-django/core/repositories/branches.py
- backend-django/core/repositories/cash.py
- backend-django/core/services/cash.py
- backend-django/core/services/errors.py
- backend-django/core/services/validation.py
- backend-django/core/api/cash.py
- backend-django/core/api/serializers.py
- backend-django/tests/test_cash.py
- tests/integration/test_cash_integration.py
- frontend/src/pages/CashPage.jsx
- frontend/src/pages/CashPage.css
- frontend/src/pages/CashPage.test.jsx
- frontend/src/components/CashHistory.jsx
- frontend/src/components/CashSummary.jsx
- frontend/src/components/CashSummary.css
- docs/api/cash-management.md
- docs/models/cash-management.md
- docs/architecture/cash-management.md
- docs/rules/RN-17.md
- docs/traceability/HU-61.md
- docs/verification/SPEC-010.md
- docs/specs/SPEC-010-cash-management.md (archivo del usuario conservado en el commit
  independiente de planificación)

## Archivos modificados

- backend-django/core/models.py
- backend-django/core/repositories/users.py
- backend-django/core/services/identity.py
- backend-django/core/api/errors.py
- backend-django/config/urls.py
- backend-django/tests/test_database.py
- frontend/src/api/django.js
- frontend/src/App.jsx
- frontend/src/components/SessionNavigation.jsx
- docs/traceability/HU-54-HU-59.md (lectura económica REFUND en caja, utilidades pendientes)
- README.md
- REGLAS.md

Son 35 archivos, 23 creados y 12 modificados. Sin cambios en backend-flask, common,
dependencias, configuración Auth0, archivos de entorno ni Docker Compose. Los cambios
de identidad se limitan a recuperar el id existente para registrar responsables.

## Comandos ejecutados

Inspección: git status --short, git branch --show-current, git log, git diff;
gh issue list/issue view para #54/#59/#61; gh pr list/pr view. Se invocó GitHub CLI
desde C:/Program Files/GitHub CLI/gh.exe. PR #87 creado con body-file y Refs, no Closes.

```powershell
git push -u origin feature/cancellations-refunds
gh pr create --base main --head feature/cancellations-refunds --draft --title "feat: HU-54, HU-59 - Cancelaciones y reembolsos" --body-file <archivo temporal>
git switch -c feature/cash-management f2213d8
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_cash_expenses_and_closings
docker compose up --build -d --wait django
docker compose run --rm --no-deps -v "${PWD}/backend-django/tests:/app/tests:ro" django pytest -q tests/test_cash.py tests/test_database.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/backend-django/tests:/app/tests:ro" -v "${PWD}/backend-django/core:/app/core:ro" django pytest -q tests/test_cash.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/frontend/src:/app/src:ro" frontend npm test -- src/pages/CashPage.test.jsx
docker compose up --build -d --wait
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose exec -T frontend npm test -- --maxWorkers=1
docker compose exec -T frontend npm run build
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations core
docker compose config --quiet
docker compose ps
git diff --check f2213d8
```

La integración se ejecutó también enfocada al archivo nuevo. Se usaron
Invoke-WebRequest para salud HTTP/401/CORS y manage.py shell para introspectar
columnas/índices y cantidades, sin imprimir valores de entorno ni credenciales.

## Resultados reales

| Verificación | Resultado |
|---|---|
| Django enfocadas caja/base | 60 aprobadas en 2.71 s |
| Django enfocada tras net_cash | 56 aprobadas en 3.50 s |
| Integración nueva | Tres aprobadas en 4.49 s |
| React nueva enfocada | 18 aprobadas en 10.96 s totales |
| Django completa final | 170 aprobadas en 3.63 s |
| Flask completa final | 587 aprobadas en 40.66 s |
| React completa, primera ejecución paralela | 176 aprobadas y una fallida en PrescriptionsPage.test.jsx anterior, 14.34 s |
| React completa final con --maxWorkers=1 | 177 aprobadas en 17 archivos, 29.14 s |
| Integración completa final | 19 aprobadas en 9.60 s |
| Total verificaciones finales | 953 aprobadas, 77 más que SPEC-009; sin ocultar la intermitencia anterior |
| Build React | Correcto, 102 módulos; JS 645.87 kB / gzip 181.82 kB |
| Compose | Configuración válida, cuatro servicios healthy |
| Salud Flask y Django | HTTP 200, database=ok en ambos |
| Frontend /caja | HTTP 200 |
| cash/summary sin token | HTTP 401 |
| Preflight CORS de cash/closings | HTTP 200, origen http://localhost:5173 |
| Django check | Sin problemas |
| makemigrations --check --dry-run | No changes detected |
| migrate --check / showmigrations | Exit 0, 0001..0012 aplicadas |
| Columnas reales PostgreSQL | cash_expenses seis, cash_closings 13; sin campos calculados extra |
| Índices y restricción única | Presentes en pg_indexes, incluido payments_date_order |
| Datos de ejecución después de pruebas | Cero orders/payments/cash_expenses/cash_closings persistidos |

Las pruebas de Django cubren los cinco escenarios RN-17, ausencia de movimientos,
negativos, QR separado, sucursales y límites de medianoche. Incluyen pagos de pedidos
anteriores/cancelados, fechas propias de transacciones, agregación de una sentencia,
ausencia de doble contabilización, filtros/UNION ALL, consulta sin N+1, responsables
auténticos, cuerpos manipulados, restricciones, históricos y rollback tras inserción.

La integración usa el mismo JWT en ambos backends y filas reales de PostgreSQL:
Flask registra pedido/pagos, Django lee y registra egreso, Flask cancela/reembolsa,
Django recalcula y cierra. Verifica importes CASH/QR persistidos y operaciones posteriores
sin alterar el cierre. Dos solicitudes simultáneas crean un solo cierre (201/409).
Un pago mixto registrado después de leer agregados y antes de insertar el cierre no
queda bloqueado; el cierre conserva ambos totales anteriores y la consulta advierte
ambos nuevos, sin mezclarlos. No usa HTTP entre backends ni pagos ficticios en ese flujo.

React verifica lectura mediante djangoApi, selección, confirmación con faltante,
ocultación por permisos, egresos, formularios conservados, fechas/orden/paginación,
advertencia histórica, respuestas antiguas, cierre de sesión, doble envío y resultados
desconocidos sin reenvío automático. El build y regresiones anteriores se ejecutaron.

## Problemas y aspectos pendientes

- Primera ejecución completa paralela de React: falló la prueba previa de
  PrescriptionsPage.test.jsx:114 que consulta mocks.list.mock.calls.length justo
  después del aviso de guardado, sin esperar el efecto de recarga. Inspección confirmó
  esa comprobación asíncrona sin espera. La suite completa pasó con un trabajador;
  no se modificó el archivo ni se presenta su intermitencia como corregida. Queda
  para la revisión posterior de módulos anteriores solicitada por el usuario.
- Se conserva el aviso previo de Vite por bundle mayor a 500 kB; build aprobado.
- No se promete idempotencia durable de egresos sin identificador aprobado. Ante
  respuesta desconocida la UI consulta registros y exige revisión, sin repetir POST.
  Un cierre repetido sí está protegido por la restricción única.
- Un cierre representa la instantánea del cálculo, no una barrera para movimientos
  posteriores. Se conserva y se advierte la diferencia. No hay reapertura o ajustes.
- HU-61 cubre sus 15 criterios funcionales. No se cierran issues ni se marca HU-70
  o RN-16 completa. HU-59 CA-08 incorpora caja, conserva pendientes de utilidades.
- Pendientes manuales: asignaciones existentes read:cash/create:cash-expenses/
  create:cash-closings en Auth0 y renovación de token; recorrido con cuentas reales,
  revisión móvil/teclado completa y benchmark de 100.000 filas. No se modificó el tenant.

## Commits locales de SPEC-010

- 576704c: planificación y especificación, independientes.
- 2a3d874: dos tablas aprobadas y restricciones.
- 16428e2: consultas ORM, movimientos y totales consistentes.
- 66ed2d5: servicios y validaciones RN-17.
- ebf68f6: API DRF, serialización y errores centrales.
- c319888: pruebas de caja, fechas, permisos e histórico.
- 49fe860: integración entre backends y concurrencia PostgreSQL.
- e737db0: neto de efectivo calculado, sin campos adicionales.
- 393d2a4: interfaz de caja integrada y navegación.
- 91de50e: pruebas de formularios, permisos e historial React.
- 8c51b2a: contrato, modelo y arquitectura de caja en Django.
- 7b4a82e: RN-17, criterios y trazabilidad.
- Documentación de contrato/modelo/arquitectura y trazabilidad/evidencia en commits
  posteriores, sin mezclar funcionalidades ajenas al alcance.

SPEC-010 queda local, sin push ni PR. No se aprueban ni integran PR anteriores.

Comprobación final: PR #87 OPEN/draft, base main, head
f2213d888b3f0b27fe19beb9826085595871bd4d y mergedAt null. git ls-remote --heads
origin feature/cash-management no devuelve rama. Main local conserva
0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd. Los 35 archivos se revisaron contra
los valores secretos de .env: cero coincidencias, sin imprimirlos.
git diff --check f2213d8 no detecta errores de espacios. No hay modificaciones
de backend-flask, common, entorno, dependencias ni docker-compose.yml.
