# SPEC-007 — Pedidos y descuentos

## Control de versiones y revisión previa

Se inspeccionaron estado, rama, historial y diff de SPEC-006. Sus ocho commits
se conservaron y publicaron sin incorporar SPEC-007. PR de prescripciones:
https://github.com/agustinmend/AplicacionesWebFinal/pull/84, en borrador hacia main,
sin aprobación ni merge. Closes #32; referencias #33 y #37 con sus pendientes.
La evidencia previa es de 617 pruebas ejecutadas, detallada en SPEC-006.

La rama feature/orders-and-discounts parte de 5c21408, último commit revisado de
SPEC-006 todavía no integrada. Orden: SPEC-001 #79 → SPEC-002 #80 → SPEC-003 #81 →
SPEC-004 #82 → SPEC-005 #83 → SPEC-006 #84 → SPEC-007. Todos los PR a main.
No se autoriza push ni PR de SPEC-007.

Se revisaron AGENTS.md, SPEC-007 completa, REGLAS.md y clientes, productos,
políticas, promociones, inventario, prescripciones, autenticación y paginación.
GitHub CLI localizó y recuperó completas HU-17 #17, HU-41 #41, HU-42 #42 y HU-44
#44. Los criterios relacionados con pagos, fabricación y entrega se conservan
pendientes, como establece la especificación; no se simulan.

## Decisiones de contrato

PUT representa el formulario comercial completo: cliente, sucursal, detalles y
modalidad de descuento explícita. Cada detalle existente se identifica por id;
su producto y precios históricos se conservan. Para cambiar producto se retira
el detalle anterior y se agrega uno nuevo. Los omitidos se conservan en cero.
Los detalles nuevos deben tener cantidad positiva; cero solo retira existentes.

La cotización de edición recibe order_id y usa el mismo cálculo y precios
históricos. El selector operativo de prescripciones devuelve solo id, fecha y
origen y usa permisos de creación o edición, sin abrir el historial clínico.
requires_auth conserva la semántica AND; auxiliares eligen un helper decorado
con create:orders o update:orders según los permisos autenticados.

Los descuentos se autorizan mediante helpers decorados. El servicio recibe el
alcance comercial ya autorizado (STANDARD/SPECIAL), nunca roles o permisos del
navegador. Los límites configurables permanecen en el servicio de descuentos.
Los descuentos promocionales siempre requieren apply:discounts.

El pedido conserva porcentaje de anticipo, precios, costos y descuento histórico.
Las lecturas no recalculan descuentos de promociones modificadas; las ediciones
sí revalidan vigencia y condiciones usando la intención explícita del formulario.

Los bloqueos siguen un orden estable: pedido existente, productos por id e
inventarios por (producto, sucursal). Los movimientos netos por detalle se
conservan; las liberaciones preceden a nuevas reservas dentro de la transacción.
No hay commits de repositorios internos ni cotizaciones persistidas.

## Archivos creados

- backend-django/core/migrations/0010_create_orders_and_items.py
- backend-django/tests/test_orders.py
- backend-flask/app/models/order.py
- backend-flask/app/api/orders.py
- backend-flask/app/repositories/orders.py
- backend-flask/app/services/orders.py
- backend-flask/app/services/order_discounts.py
- backend-flask/tests/test_orders.py
- tests/integration/test_orders_concurrency.py
- frontend/src/components/OrderForm.jsx
- frontend/src/components/OrderForm.css
- frontend/src/components/OrderSummary.jsx
- frontend/src/pages/OrdersPage.jsx
- frontend/src/pages/OrdersPage.test.jsx
- docs/api/orders.md
- docs/models/orders.md
- docs/rules/orders-and-discounts.md
- docs/states/orders.md
- docs/traceability/HU-17-HU-41-HU-42-HU-44.md
- docs/verification/SPEC-007.md
- docs/specs/SPEC-007-orders-and-discounts.md (archivo proporcionado por el usuario,
  conservado en el commit de planificación independiente)

## Archivos modificados

- backend-django/core/models.py
- backend-django/tests/test_database.py
- backend-django/tests/test_inventory.py (expectativa de la FK nueva aprobada)
- backend-flask/app/__init__.py
- backend-flask/app/api/serializers.py
- backend-flask/app/models/inventory_movement.py
- backend-flask/app/repositories/inventory_movements.py
- backend-flask/app/repositories/prescriptions.py (proyección operativa limitada)
- backend-flask/app/services/inventory.py (integración de reservas, sin cambiar entradas/ajustes)
- backend-flask/tests/test_database.py
- tests/integration/test_shared_token.py
- frontend/src/App.jsx
- frontend/src/api/flask.js
- frontend/src/components/ProductPicker.jsx (opciones compatibles para pedidos)
- frontend/src/components/SessionNavigation.jsx
- README.md
- REGLAS.md

No se refactorizaron las implementaciones de promociones ni prescripciones. Las
modificaciones de esos repositorios/serializadores se limitan a la integración
exigida por este incremento. No se agregaron dependencias ni variables de entorno.

## Migración, API y reglas

0010 depende de 0009 y crea solo orders (16 campos) y order_items (7 campos),
agregando order_item_id nullable a inventory_movements. Se verificaron columnas
en PostgreSQL, restricciones, FK y ausencia de payments. Los detalles retirados
permanecen en cero; no hay snapshots extra, tablas de estados ni campos calculados.

Se implementaron GET/POST /api/orders, GET/PUT /api/orders/{id}, POST
/api/orders/quote y GET /api/orders/customer-prescriptions. Los permisos están
detallados en docs/api/orders.md. Clinical read:prescriptions sigue separado de
las referencias operativas comerciales. read:costs controla la proyección de costos.

RN-02 reutiliza promoción vigente y permite una modalidad, con descuento histórico.
RN-03 lee límites centralizados y distingue alcances autorizados por decoradores.
RN-07 concentra estado editable y revalidaciones; RN-08 coordina delta y bloqueos
de inventario; RN-12 invoca la pertenencia existente por cada detalle activo.
El porcentaje de RN-04 se copia al crear y no cambia al editar la política.
Todas las fórmulas monetarias usan Decimal/ROUND_HALF_UP, no float.

La transacción comercial engloba pedido, detalles, descuento, stock y movimientos;
los repositorios internos no hacen commits independientes. Se comprobaron rollback
tras flush, demandas agregadas, varias sucursales, retiro y dos operaciones reales
concurrentes. Una cotización no persiste pedidos ni movimientos y se revalida stock
al guardar. Repetir una edición no duplica movimientos; el modelo no contiene una
clave de idempotencia para deduplicar POST tras pérdida de respuesta HTTP.

## Comandos ejecutados

Inspección: git status --short, git branch --show-current, git log, git diff,
git fetch origin y gh issue list/view. Se localizaron las HU por su título antes
de recuperar los números reales. GitHub CLI se ejecutó desde su ruta instalada.
Se consultaron también #32/#33/#37 para publicar SPEC-006 y gh pr list para
descartar duplicados. git push -u origin feature/prescription-management y
gh pr create --base main --head feature/prescription-management --draft se
ejecutaron solo para SPEC-006. git switch -c feature/orders-and-discounts 5c21408
creó la rama nueva. No se sustituyeron sus ocho commits anteriores por un squash.

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_orders_and_items
docker compose up --build -d --wait django flask
docker compose run --rm --no-deps -v "${PWD}/backend-flask/tests:/app/tests:ro" -v "${PWD}/backend-flask/app:/app/app:ro" flask pytest -q tests/test_orders.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/backend-django/tests:/app/tests:ro" django pytest -q tests/test_orders.py tests/test_inventory.py tests/test_database.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/frontend/src:/app/src:ro" frontend npm test -- src/pages/OrdersPage.test.jsx src/pages/InventoryPage.test.jsx
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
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
git diff --check
```

También se usaron Invoke-WebRequest para salud, /pedidos, API sin token y CORS,
y manage.py shell para comprobar el esquema y cantidades sin imprimir secretos.

## Resultados reales

| Verificación | Resultado |
|---|---|
| Flask completa | 477 aprobadas en 21.70 s |
| Django completa | 108 aprobadas en 2.33 s |
| React completa | 111 aprobadas en 12 archivos, 4.35 s totales |
| Integración final | 7 aprobadas en 4.86 s |
| Total suites completas | 703 aprobadas; 86 más que SPEC-006 |
| React enfocadas pedidos/inventario | 27 aprobadas |
| Django enfocadas modelos/inventario/base | 26 aprobadas |
| Build | Correcto, 90 módulos, JS 606.64 kB / gzip 173.05 kB |
| Django check | Sin problemas |
| makemigrations --check | No changes detected |
| migrate --check / showmigrations | Exit 0; 0001..0010 aplicadas |
| Compose config / ps | Configuración válida y cuatro servicios healthy |
| HTTP salud Flask/Django | 200 y database=ok |
| HTTP /pedidos | 200 |
| HTTP /api/orders sin token | 401 |
| Preflight CORS POST | 200, origen http://localhost:5173 |
| Esquema inspeccionado | 16 campos orders, 7 order_items, order_item_id en movimientos |
| Base de ejecución tras pruebas | Cero orders/order_items; payments inexistente |

Las pruebas comprueban registro DIRECT/CUSTOM, independencia fabricación/receta,
cliente/sucursal, precios/costos de catálogo e históricos, porcentaje histórico,
estado inicial inalterable, contratos inválidos, cantidades, stock agregado,
promociones y límites modificables, autorización condicional, privacidad clínica,
costos ocultos, pertenencia, edición, retiros, revalidación y rollback.

Las tres pruebas PostgreSQL nuevas demuestran: dos pedidos no reservan el mismo
stock insuficiente; dos PUT simultáneos sobre el mismo pedido no duplican reservas;
el orden inverso de productos no genera interbloqueo en el escenario probado.
La integración compartida registra un pedido con prescripción y descuento,
lo lee con Django, modifica el catálogo, edita sin alterar precio histórico y
comprueba liberación vinculada al detalle. El token/usuario son los mismos de
ambos backends. Las claves/JWKS son locales de prueba, no el tenant Auth0 real.

## Problemas encontrados y correcciones

- Una prueba de promoción futura colocaba inicio y fin iguales, violando el CHECK
  previo. Se corrigieron los datos de prueba; no se alteró la regla de vigencia.
- La expectativa exacta de columnas de inventario debía incorporar order_item_id;
  se actualizó y se repitieron las pruebas de esquema.
- Dos aserciones iniciales de integración contaban movimientos de otras pruebas.
  Se aislaron por pedido/sucursal de cada caso. Las verificaciones de stock y
  respuestas concurrentes ya eran correctas; la suite se repitió aprobada.
- El build mantiene el aviso previo de bundle mayor a 500 kB; no falla. No se
  cambió la arquitectura frontend fuera del incremento para suprimir ese aviso.
- Docker y GitHub requieren permisos de herramientas fuera del sandbox. Se
  ejecutaron con la autorización correspondiente; no se mostraron credenciales.

## Criterios y pendientes

HU-17 y HU-41 cubren los criterios funcionales del incremento. HU-42 sigue parcial
por CA-06 (pagos), CA-07 (abonado/saldo), CA-08 (producción real de estados futuros)
y CA-11 (cambios de pagos/estados). HU-44 sigue parcial por CA-04 (saldo) y CA-05
(suficiencia del anticipo y vuelta a REGISTERED). Ver matriz completa de criterios.

RN-02/RN-03 se verifican en el alcance comercial actual. RN-04/RN-07/RN-08/RN-12
permanecen parciales: faltan escenarios de pagos, fabricación, entrega, salidas,
cancelación y módulos posteriores. No se implementan pagos, fabricación, entregas,
cancelación, reembolsos, solicitudes online ni portal. No se cierran sus issues.

La configuración manual Auth0 debe incluir read/create/update:orders según la
operación y los permisos de descuento autorizados, además de los catálogos
read:customers/read:products/read:inventory/read:promotions. read:costs es separado.
Obtener un nuevo Access Token tras cambios. No se modificó el tenant ni .env.
Quedan pendientes cuentas reales Auth0, revisión manual completa móvil/teclado y
benchmark con 100.000 pedidos/detalles; no se generaron datos definitivos.

## Commits locales de SPEC-007

- a7cc132: especificación y dependencias, planificación independiente.
- 3d963c9: modelos, migración y restricciones de tablas comerciales.
- 6e2a71a: servicios, repositorios, API, reservas/descuentos y pruebas.
- 486cfbd: formulario/listado/cotización React y compatibilidad de selectores.
- 0f52aad: pruebas de históricos y flujo compartido, referencia del movimiento.
- 677b298: contrato, modelo, reglas, estados, trazabilidad y evidencia final.
- Revisión de formato y cierre de esta evidencia en un commit posterior.

No se hizo push ni PR de feature/orders-and-discounts. No se aprobaron PR, se
realizaron merges ni se cambiaron issues. main permanece sin cambios locales.

La comprobación final de GitHub confirmó PR #84 OPEN, draft, base main y head
5c214086e2a4f01853d5deb5f1487160f20a42f0. git ls-remote --heads origin
feature/orders-and-discounts no devolvió rama. main local conserva
0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd. La búsqueda de los valores secretos
de .env en los archivos del incremento no encontró coincidencias, sin imprimir
sus valores. git diff --check no detectó errores de espacios.
