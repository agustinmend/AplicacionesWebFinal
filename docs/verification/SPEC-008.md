# SPEC-008 — Pagos, fabricación y entrega

## Inspección y control de versiones

Se revisaron AGENTS.md, SPEC-008 completa, REGLAS.md y las implementaciones de
pedidos, reservas, prescripciones, identidad, permisos y políticas comerciales.
GitHub CLI localizó las historias y recuperó completas HU-56 #56, HU-46 #46,
HU-53 #53 y las integraciones HU-42 #42/HU-44 #44. También se revisaron #17/#41
para publicar el incremento anterior.

SPEC-007 no tenía cambios pendientes; sus siete commits se conservaron y
publicaron sin incluir el archivo SPEC-008, que estaba sin seguimiento.
PR #85: https://github.com/agustinmend/AplicacionesWebFinal/pull/85, en borrador
hacia main, sin aprobación ni merge. Usa Refs #17/#41/#42/#44 y la evidencia
ejecutada del incremento anterior: 703 pruebas, no una ejecución nueva atribuida
a este incremento.

La rama feature/payments-manufacturing-delivery parte de 6d95d4a, último commit
revisado de SPEC-007 sin integrar. Orden: SPEC-001 #79 → SPEC-002 #80 → SPEC-003
#81 → SPEC-004 #82 → SPEC-005 #83 → SPEC-006 #84 → SPEC-007 #85 → SPEC-008.
Todos los PR a main. No se autoriza push, PR ni merge de SPEC-008.

## Decisiones de alcance y contrato

Se respeta la tabla payments de seis campos. No se guarda actor, comprobante,
verificación QR ni datos bancarios. Los textos previos de REGLAS.md sobre QR
pendientes/verificadores contradicen la HU-56 vigente y la instrucción expresa
del usuario: se registra únicamente dinero ya recibido, con comprobación externa.
Se informó esta diferencia antes de implementar el comportamiento afectado.

HU-46 no identifica por sí sola cuáles detalles son materiales. SPEC-008, §14/25,
permite identificar detalles y cantidades en el caso de uso. Por ello el inicio
recibe consumptions explícito: una lista de order_item_id/quantity validada contra
las reservas propias. Puede estar vacía para elaboración sin materiales internos.
No se infiere consumo de requires_manufacturing ni se consumen accesorios de forma
automática. El usuario con manufacture:orders selecciona y confirma lo utilizado;
lo restante reservado se descuenta al entregar, sin repetir los EXIT previos.

Los cálculos de pagos se agrupan en SQL, incluidos REFUND para el futuro, aunque
este incremento solo registra PAYMENT. El porcentaje de anticipo es el histórico
del pedido. Un total cero se confirma sin crear pagos positivos ficticios.

El modelo no tiene una clave de idempotencia: se impide contabilizar dos veces
una misma fila, se controla sobrepago concurrente y no se reenvían pagos de forma
automática. No se afirma deduplicación completa de POST ante reintentos de red.
Esta limitación se mantendrá visible al revisar HU-56 CA-08.

Los nuevos commits conservan prefijos convencionales y descripciones en español,
separados por modelo, pagos, integración, fabricación, entrega, interfaces y pruebas.

## Implementación y responsabilidades

0011_create_payments crea únicamente content.payments con seis columnas. No se
modifica el modelo de orders ni se añade manufacturing_started_at. El modelo
SQLAlchemy coincide con la tabla creada por Django. Se conservan las capas:
rutas/decoradores, servicios, repositorios y serializadores. Los repositorios no
confirman operaciones comerciales por separado.

order_rules reúne fórmulas y transiciones para evitar ciclos y duplicación entre
pedidos, pagos y fabricación. La función amounts existente sigue accesible desde
orders. financial_amounts usa Decimal; las sumas de transacciones se agrupan en SQL.
El listado obtiene una agregación para toda la página (cuatro SELECT en total,
sin consultar pagos por cada pedido).

Pagos, edición, inicio/fin de fabricación y entrega bloquean el pedido. Consumos
adquieren productos por id e inventarios por (producto,sucursal), en orden estable.
Se valida el historial propio de cada detalle, no solo el saldo global. EXIT
disminuye reservado, conserva disponible y registra costo histórico/actor/detalle.
La entrega consume exclusivamente lo que falta y conserva las reservas ajenas.

Se completan las integraciones de HU-42/HU-44: importes e historial con permiso,
saldo y anticipo tras editar, confirmación/regreso a REGISTERED, rechazo de total
menor al neto y conservación de pagos/reservas ante errores. El costo de fabricación
se sustituye por su total real, separado de unit_cost y sin recalcular precios.

React reutiliza Pedidos y agrega dos componentes coherentes: OrderPayments
(registro/historial) y OrderWorkflow (confirmación de fabricación/entrega), con
estilos existentes y CSS BEM propio mínimo. Solo api.js hace fetch; los componentes
utilizan flaskApi y ApiError. La vista previa de efectivo/QR utiliza centavos BigInt
sin float; la validación definitiva sigue en el backend.

Un fallo de red durante el pago conserva los valores, consulta el estado, bloquea
el reenvío y exige revisión explícita. No hay reenvío automático ni promesa de
idempotencia inexistente. La limpieza de contexto aborta solicitudes de UI, sin
afirmar que abortar el navegador deshace una operación ya recibida por el servidor.

## Archivos creados

- backend-django/core/migrations/0011_create_payments.py
- backend-django/tests/test_payments.py
- backend-flask/app/models/payment.py
- backend-flask/app/repositories/payments.py
- backend-flask/app/services/order_rules.py
- backend-flask/app/services/payments.py
- backend-flask/app/services/manufacturing.py
- backend-flask/app/services/deliveries.py
- backend-flask/app/api/payments.py
- backend-flask/tests/test_payments.py
- backend-flask/tests/test_manufacturing_delivery.py
- tests/integration/test_payments_fulfillment_concurrency.py
- frontend/src/components/OrderPayments.jsx
- frontend/src/components/OrderPayments.test.jsx
- frontend/src/components/OrderWorkflow.jsx
- frontend/src/components/OrderWorkflow.test.jsx
- frontend/src/components/OrderWorkflow.css
- frontend/src/utils/money.js
- frontend/src/utils/money.test.js
- docs/api/payments-manufacturing-delivery.md
- docs/models/payments.md
- docs/rules/payments-manufacturing-delivery.md
- docs/traceability/HU-56-HU-46-HU-53.md
- docs/verification/SPEC-008.md
- docs/specs/SPEC-008-payments-manufacturing-delivery.md (especificación del usuario,
  conservada en el commit independiente de planificación)

## Archivos modificados

- backend-django/core/models.py
- backend-django/tests/test_database.py
- backend-flask/app/__init__.py
- backend-flask/app/api/orders.py
- backend-flask/app/api/serializers.py
- backend-flask/app/repositories/inventory_movements.py
- backend-flask/app/services/inventory.py
- backend-flask/app/services/orders.py
- backend-flask/tests/test_database.py
- backend-flask/tests/test_orders.py (expectativas de la integración con pagos)
- tests/integration/test_shared_token.py
- frontend/src/api/flask.js
- frontend/src/components/OrderSummary.jsx
- frontend/src/pages/OrdersPage.jsx
- docs/api/orders.md
- docs/states/orders.md
- docs/traceability/HU-17-HU-41-HU-42-HU-44.md
- README.md
- REGLAS.md

No se hicieron refactorizaciones pendientes de módulos anteriores: los cambios
en pedidos/inventario/serialización son los necesarios para el ciclo solicitado.
No se modificaron autenticación, promociones, prescripciones, credenciales ni
dependencias. Las variables de entorno existentes se conservaron.

## Comandos ejecutados

Inspección: git status --short, git branch --show-current, git log, git diff,
git fetch origin; gh issue list y gh issue view para localizar/recuperar las HU.
GitHub CLI se ejecutó desde C:/Program Files/GitHub CLI/gh.exe. gh pr list descartó
un PR duplicado; git push -u origin feature/orders-and-discounts y gh pr create
--base main --head feature/orders-and-discounts --draft publicaron solo SPEC-007.
git switch -c feature/payments-manufacturing-delivery 6d95d4a creó la rama nueva.

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_payments
docker compose up --build -d --wait django flask
docker compose exec -T django pytest -q tests/test_payments.py tests/test_database.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/backend-flask/tests:/app/tests:ro" -v "${PWD}/backend-flask/app:/app/app:ro" flask pytest -q tests/test_manufacturing_delivery.py tests/test_payments.py tests/test_orders.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/frontend/src:/app/src:ro" frontend npm test -- src/components/OrderPayments.test.jsx src/components/OrderWorkflow.test.jsx src/utils/money.test.js src/pages/OrdersPage.test.jsx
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
git diff --check 6d95d4a
```

Se usaron Invoke-WebRequest para HTTP/CORS y manage.py shell para consultar
information_schema y cantidades. No se imprimieron variables ni secretos de .env.

## Resultados reales

| Verificación | Resultado |
|---|---|
| Django enfocadas esquema/base | 10 aprobadas en 1.05 s |
| Flask pagos/pedidos iniciales | 94 aprobadas en 8.27 s |
| Flask enfocadas fabricación/pagos/pedidos | 114 aprobadas en 11.28 s, antes de añadir caso final de total cero |
| React enfocadas | 46 aprobadas en cuatro archivos |
| Flask completa final | 535 aprobadas en 29.67 s |
| Django completa final | 114 aprobadas en 2.16 s |
| React completa final | 142 aprobadas en 15 archivos, 4.07 s totales |
| Integración completa final | 12 aprobadas en 5.45 s |
| Total suites completas | 803 aprobadas, 100 más que SPEC-007 |
| Build React | Correcto, 94 módulos; JS 618.99 kB / gzip 176.14 kB |
| Django check | Sin problemas |
| makemigrations --check | No changes detected |
| migrate --check / showmigrations | Exit 0, 0001..0011 aplicadas |
| Compose | Configuración válida y cuatro servicios healthy |
| HTTP salud Flask/Django | 200, database=ok |
| HTTP /pedidos | 200 |
| HTTP /api/orders/1/payments sin token | 401 |
| Preflight CORS de pagos | 200, origen http://localhost:5173 |
| Esquema PostgreSQL | payments: seis columnas; orders conserva 16 |
| Campos extra | manufacturing_started_at ausente |
| Datos de ejecución tras pruebas | Cero orders/payments de prueba persistidos |

Las suites cubren pagos efectivos CASH/QR/mixtos, importes inválidos/no finitos,
estados, sobrepagos, filas históricas, porcentaje histórico, total cero, ediciones
con pagos, saldos y agregaciones sin N+1. Fabricación verifica anticipo,
prescripciones, reservas propias, selección/consumo parcial, costo externo total,
READY sin liquidación, bloqueo comercial y fallos después de EXIT. La entrega
verifica CUSTOM y DIRECT, saldo, fecha, consumos previos y reservas de otros pedidos.

La integración nueva prueba sobrepago concurrente simple/mixto, inicio repetido,
entrega repetida y pago concurrente con edición. El recorrido compartido usa el
mismo Access Token en Flask y Django: registra pedido/pagos, fabrica, marca READY,
rechaza entrega con saldo, completa el pago y entrega; Django lee las mismas filas
y confirma un solo EXIT del material ya consumido. Las claves/JWKS son locales
de pruebas, sin verificar el tenant real Auth0.

Los componentes React prueban historial protegido/paginado, centavos exactos,
conservación de formularios, condiciones de acciones, confirmación explícita,
prevención de doble envío, abortado al desmontar y consulta tras errores de red
sin reenvío automático. Las pruebas anteriores de sesión/privacidad siguen aprobadas.

## Problemas encontrados y límites

- REGLAS.md conservaba propuestas antiguas de comprobantes y verificación QR.
  Se contrastaron con HU-56 actual/SPEC-008 y la instrucción expresa del usuario;
  se informó y actualizó documentación al registro exclusivo de dinero recibido.
- HU-46 no determina una clasificación de todos los materiales. Se documentó y
  usó selección explícita permitida por SPEC-008 §14/25, sin campos ni reglas nuevas
  por categoría y sin consumir accesorios automáticamente.
- La primera prueba de entrega esperaba UTC con Z y recibió +00:00. Se normalizó
  delivered_at al mismo formato UTC del contrato y se repitieron los casos con éxito.
- Las expectativas anteriores de anticipo DIRECT, edición CONFIRMED sin pagos y
  número de consultas se actualizaron a los comportamientos exigidos por SPEC-008.
- Persiste el aviso previo de Vite por bundle mayor a 500 kB; el build es correcto.
- No hay idempotencia durable de POST ante reintentos HTTP. HU-56 CA-08 permanece
  parcial en ese alcance; no se inventó una columna o deduplicación por contenido.
- RN-08 sigue parcial por cancelaciones/liberaciones y pérdidas reservadas;
  RN-12 conserva el portal/solicitudes pendientes. RN-16 requiere reporte económico;
  guardar manufacturing_cost no completa ese reporte.
- Pendientes manuales: cuentas Auth0 reales, revisión completa móvil/teclado y
  benchmark de 100.000 transacciones. No se generaron datos masivos definitivos.
- No se implementaron reembolsos, cancelaciones, caja/cierres, créditos, comprobantes,
  verificación bancaria, laboratorios, notificaciones o reportes de utilidades.

## Criterios y configuración manual

HU-46 y HU-53 tienen cubiertos sus criterios funcionales. HU-42/HU-44 completan las
integraciones de pagos, saldo, estados y anticipo. HU-56 cubre sus criterios de
pagos recibidos salvo la garantía durable de reintentos de CA-08 descrita arriba.
No se cierran issues. La matriz revisa cada criterio de HU y SPEC.

Verificar asignaciones manuales Auth0 de read:payments/create:payments,
manufacture:orders y deliver:orders al personal autorizado, junto a read:orders y
los catálogos existentes. read:costs es independiente y las rutas clínicas conservan
read:prescriptions. Obtener un nuevo token tras cambios; no se modificó el tenant.

## Commits locales de SPEC-008

- adc8a4d: planificación y especificación del usuario, independiente.
- bbd9d57: modelo compartido y migración de seis campos.
- fbe44f4: pagos efectivo/QR, anticipo, saldos e integración de edición.
- c3b0cc6: fabricación/entrega y consumo propio por detalle.
- a8530dc: concurrencia PostgreSQL de operaciones críticas.
- 050c351: interfaces y pruebas de pagos/fabricación/entrega.
- 828b192: recorrido compartido y total cero sin pagos ficticios.
- b6feb8f: contrato, modelo, estados, reglas, README y trazabilidad final.
- Cierre de evidencia y aclaración del estado de RN-04 en un commit posterior.

No se publica feature/payments-manufacturing-delivery ni se crea su PR. No se
realizan merges ni aprobaciones de PR anteriores. Se conserva el orden de
dependencias y main como destino del futuro PR.

Comprobación final: PR #85 OPEN/draft, base main y head
6d95d4aa0c57aee3cb0699cd8c0a2e32afae3364. git ls-remote --heads origin
feature/payments-manufacturing-delivery no devolvió rama. main local conserva
0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd. El chequeo de los valores secretos de
.env en los archivos del incremento no encontró coincidencias, sin imprimirlos.
git diff --check 6d95d4a no detectó errores de espacios. Hay 44 archivos creados
o modificados, listados arriba; las credenciales no forman parte del incremento.
