# SPEC-012 — Catálogo y portal del cliente

## Inspección y ramas

Se revisaron AGENTS.md, SPEC-012 completa, REGLAS.md, arquitectura por capas,
identidad Auth0, clientes, productos/promociones, prescripciones, pedidos,
reservas, importes y componentes React existentes.

GitHub CLI recuperó completas HU-75 #74, HU-76 #75, HU-77 #76, HU-78 #77 y
HU-73 #73. Los números de las primeras cuatro no coinciden con el identificador HU.
SPEC-012 concreta la revisión comercial que las entrevistas dejaban pendiente;
la validación operativa con responsables seguirá documentada como manual.

SPEC-011 conservó sus 13 commits, sin modificaciones pendientes. Se publicó como
[PR #89](https://github.com/agustinmend/AplicacionesWebFinal/pull/89), en borrador
hacia main, con Refs #68/#69/#70 y las 1012 pruebas reales previas. No incluye este
incremento, no se aprobó/integró ni se cerraron issues.

feature/customer-portal parte de b158e31, último commit revisado de SPEC-011 aún
sin integrar. Orden #79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88
→ #89 → SPEC-012. Todos los PR a main. Esta rama solo tendrá commits locales.

## Decisiones de alcance

- Flask opera catálogo/portal/revisión e inicialización explícita de asociaciones;
  Django añade solo promotions.description TEXT nullable. Sin tablas ni otras columnas nuevas.
- Catálogo público con precios normales; promociones informativas, sin elegibilidad
  automática ni descuentos seleccionables por clientes.
- Cliente resuelto por JWT sub → users.auth0_sub → customers.user_id, nunca por
  correo o identidad enviada desde el navegador. Recursos ajenos responden 404.
- Solicitud ONLINE/PENDING_REVIEW sin reservas/pagos/descuentos. Aceptar/rechazar
  requiere review:orders; aplicar descuentos conserva sus decoradores específicos.
- Reutilizar preparación comercial, RN-12, RN-02/03, importes y reservas existentes.
  Aceptación con bloqueo de pedido y una transacción; error revierte todo.
- Inicializador reproducible con asociaciones explícitas de identidades confirmadas;
  sin inventar sub reales, crear cuentas Auth0, roles o vinculación automática.
- No afirmar fecha de entrega o características históricas que el modelo no guarda.
- Registrar pruebas ejecutadas, fallos corregidos y pendientes manuales al cierre.

## Implementación

Trece endpoints Flask, incluidos los doce previstos y review-quote, necesario para
reutilizar el formulario de cotización con review:orders sin conceder update:orders.
[Contrato](../api/customer-portal.md). Cuatro rutas React: /catalogo pública,
/mis-graduaciones, /mis-pedidos y /solicitar-pedido protegidas por sus permisos propios.
La revisión se integra en /pedidos, sin crear un módulo administrativo separado.

La única migración es **0013_promotion_description**, dependiente de 0012: añade
promotions.description TEXT nullable. Se actualizaron el mapeo SQLAlchemy, validación,
serializador y formulario de promociones; no se cambia su cálculo de descuentos.
No hay tablas, índices, otros campos, dependencias o variables de entorno nuevas.

API → servicios → repositorios → modelos. El servicio portal resuelve el cliente
exacto y filtra en SQL por pertenencia; los serializadores públicos/propios incluyen
solo campos autorizados, incluso ante tokens con permisos adicionales.
La solicitud reutiliza orders._prepare para RN-12, precios/costos y tipo, pero omite
el servicio de reservas. El cliente solo puede enviar branch_id e items con
producto/cantidad/prescripción; no identidades, descuentos, precios o estados.

Aceptar usa el mismo preparador comercial y _apply_draft de edición, reconsulta
precios/costos y políticas, exige permisos independientes de descuentos y reserva
dentro de una transacción. Bloqueo de pedido y saldos de inventario impide duplicados.
Rechazar conserva detalles, cambia únicamente el estado permitido y deja saldo
exigible cero. Tras aceptar se reutilizan pagos/fabricación/entrega/cancelaciones.

Inicialización: associate-demo-customer es un adaptador Flask CLI por capas. Usa usuarios
y clientes existentes, transacción y bloqueos; es idempotente para la misma asociación
y rechaza sustituciones. No crea cuentas ni usa coincidencias de correo.
[Procedimiento reproducible](../setup/customer-demo.md). No se ejecutó sobre la base
principal por falta de dos sub e IDs confirmados; sí con dos identidades controladas
en pruebas. No se implementó interfaz de vinculación ni Management API.

React reutiliza autenticación, API/fetch centralizado, Button/Pagination/ProductImage,
ProductPicker/OrderForm/OrderSummary y estilos. usePortalList comparte lecturas propias;
se abortan/descartan respuestas antiguas y se desmontan datos privados al cerrar sesión.
Los formularios conservan datos cuando falla el backend. El preliminar visual usa
centavos enteros y precios normales consultados; nunca se envían como importes fiables.

## Archivos creados y modificados

El inventario siguiente describe el estado inicial de los 16 commits contra b158e31
(54 archivos). El traslado posterior a Flask y su inventario de corrección se
registran en [distribución de backends](SPEC-012-backend-distribution.md).
La especificación aportada por el usuario se conserva en un commit independiente
de planificación con esta evidencia inicial.

Backend Django, creados inicialmente:

- core/migrations/0013_promotion_description.py.
- core/management/commands/associate_demo_customer.py.
- core/repositories/customer_associations.py.
- core/services/customer_associations.py.
- tests/test_customer_associations.py.

Los cuatro archivos de asociaciones anteriores se retiraron de Django durante la
corrección: comando/servicio/repositorio/pruebas ahora pertenecen a backend-flask.
La prueba de columna nullable se conserva en backend-django/tests/test_promotions.py.

Backend Django, modificados: core/models.py y tests/test_promotions.py. Esta última
adapta la comprobación de columnas exactas a la única columna aprobada para SPEC-012.

Backend Flask, creados:

- app/api/catalog.py, portal.py y portal_serializers.py.
- app/repositories/catalog.py y portal.py.
- app/services/catalog.py y portal.py.
- tests/test_customer_portal.py.

Backend Flask, modificados:

- app/__init__.py: registro de los dos blueprints.
- app/models/promotion.py, app/services/promotions.py y app/api/serializers.py:
  descripción nullable e informativa.
- app/api/orders.py, app/services/orders.py y app/services/order_rules.py:
  revisión, preparación/transacción compartidas y saldo cero de REJECTED.
- tests/test_promotions.py: nueva columna en el DTO existente, sin modificar reglas.

Frontend, creados:

- src/components/PrescriptionMeasures.jsx y src/hooks/usePortalList.js.
- src/pages/CatalogPage.jsx y CatalogPage.css.
- src/pages/MyPrescriptionsPage.jsx, MyOrdersPage.jsx y OrderRequestPage.jsx.
- src/pages/CustomerPortal.test.jsx.

Frontend, modificados:

- src/App.jsx, src/api/flask.js, src/components/SessionNavigation.jsx y
  src/pages/HomePage.jsx: consultas, rutas y navegación.
- src/components/PromotionForm.jsx: descripción informativa.
- src/components/ProductPicker.jsx: consulta pública sin permiso operativo.
- src/components/OrderSummary.jsx: distingue REJECTED sin deuda.
- src/components/OrderForm.jsx y src/pages/OrdersPage.jsx: revisión sobre el
  formulario existente, descuentos autorizados, aceptación/rechazo y cotización.

Integración, creado: tests/integration/test_customer_portal_integration.py.

Documentación creada: docs/specs/SPEC-012-customer-portal.md,
docs/verification/SPEC-012.md, docs/api/customer-portal.md,
docs/architecture/customer-portal.md, docs/setup/customer-demo.md y
docs/traceability/HU-75-HU-76-HU-77-HU-78-HU-73.md.

Documentación modificada: README.md, REGLAS.md, docs/models/customers.md,
docs/models/orders.md, docs/models/promotions.md y docs/states/orders.md.
docs/traceability/HU-68-HU-69-HU-70.md únicamente registra la publicación posterior
de su PR #89, conservando la evidencia anterior. Sin refactorizar reportes/caja.

## Comandos ejecutados

Se usaron git status/branch/log/diff, gh issue list y gh issue view completos para
#68/#69/#70 (PR anterior), #74/#75/#76/#77/#73 (portal), y gh pr list/view para evitar
duplicados y confirmar destino/estado. GitHub CLI se invocó desde
C:\Program Files\GitHub CLI\gh.exe; la consulta inicial restringida no tuvo acceso
a api.github.com y se repitió correctamente con acceso autorizado.

Publicación exclusiva de SPEC-011: git push -u origin feature/administrative-reports;
gh pr create --draft --base main --head feature/administrative-reports --title
"feat: HU-68, HU-69, HU-70 - Reportes y vistas administrativas" --body-file.
Cuerpo con Refs #68, #69, #70 y resultados previos reales; preservó sus 13 commits.
Nueva rama: git switch -c feature/customer-portal, desde b158e31 sin merge.

Las pruebas dirigidas utilizaron contenedores temporales con montajes de código/tests
en solo lectura; tras construir las imágenes se ejecutaron las suites completas:

```powershell
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test -- --maxWorkers=1
docker compose exec -T frontend npm run build
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations core
docker compose config --quiet
docker compose ps
git diff --check b158e31
git ls-remote --heads origin feature/customer-portal
```

Tras el último ajuste del formulario: docker compose up --build --no-deps -d --wait
frontend, seguido de la suite React completa y npm run build. Se verificaron también
con Invoke-WebRequest salud/API/rutas React y preflight CORS. manage.py shell consultó
information_schema y recuentos, sin mostrar secretos o identidades privadas.

## Verificaciones de Docker, HTTP y datos

- Los cuatro servicios quedaron running/healthy.
- /api/health de Flask (:8001) y Django (:8000): 200 y database ok.
- Catálogos productos/categorías/promociones/sucursales: HTTP 200 sin token.
- /api/me/orders y /api/me/prescriptions: HTTP 401 sin token.
- Las cuatro rutas React responden HTTP 200 como shell SPA; sus protecciones se
  verificaron en componentes y API, no se confunde 200 de Vite con autorización.
- Preflight POST /api/me/orders: 200, Access-Control-Allow-Origin localhost:5173.
- check sin problemas, makemigrations No changes detected, migrate --check correcto;
  migraciones 0001–0013 aplicadas. description consta como text/YES en PostgreSQL.
- Tablas de content sin nuevas tablas de dominio. Recuentos finales en la base
  principal: Customer=0, Order=0, Payment=0, InventoryMovement=0, Promotion=0 y
  asociaciones=0. Las pruebas no dejaron datos comerciales ni cuentas definitivas.
- PR #89 OPEN/draft, base main, head b158e31; conserva sus 13 commits y Refs.
  main local sigue en 0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd.
  ls-remote no devuelve feature/customer-portal. Sin push/PR de SPEC-012,
  merges, aprobaciones o cierres de issues.

La autorización posterior del usuario permite publicar SPEC-012 y crear su PR hacia
main. Las restricciones y resultados de la implementación inicial anteriores son
históricos; la [evidencia de corrección/publicación](SPEC-012-backend-distribution.md)
registra el estado actualizado sin reemplazar los 16 commits originales.
- Se revisaron los 54 archivos cambiados contra los valores PASSWORD/SECRET
  existentes de .env: cero coincidencias. diff --check sin errores; fetch solo
  permanece en frontend/src/api/api.js.

## Resultados reales de pruebas

| Ejecución | Resultado |
|---|---|
| Flask portal inicial | 26 aprobadas, 2,35 s |
| Django inicializador/columna | 3 aprobadas, 1,17 s |
| Flask portal + pedidos/promociones | 139 aprobadas, 9,87 s |
| Django inicializador + promociones | 14 aprobadas, 1,34 s |
| React portal inicial + pedidos/promociones | 47 aprobadas, 6,22 s |
| Seis integraciones nuevas | 6 aprobadas, 8,18 s |
| Flask portal con casos adicionales | 34 aprobadas, 3,30 s |
| React portal con graduación seleccionada | 22 aprobadas, 3,20 s |
| Flask completo | **621 aprobadas, 39,56 s** |
| Django completo | **209 aprobadas, 4,94 s** |
| Primera suite React completa | 217 aprobadas, 31,43 s |
| Integración completa | **30 aprobadas, 15,27 s** |
| Flask portal con dos JWT CUSTOMER explícitos | 34 aprobadas, 2,86 s |
| Integraciones nuevas con dos JWT CUSTOMER explícitos | 6 aprobadas, 4,99 s |
| React portal tras corregir formato de cantidades | 25 aprobadas, 2,78 s |
| React completo final | **220 aprobadas en 19 archivos, 31,54 s** |
| Build Vite final | Correcto, 116 módulos, 1,61 s |

Total final: **621 + 209 + 220 + 30 = 1080 pruebas aprobadas**. Los subconjuntos
dirigidos y ejecuciones anteriores no se suman nuevamente. Este incremento añade
68 pruebas: 34 Flask, 3 Django, 25 React y 6 integración, frente a 1012 previas.
El último cambio de cantidades solo afectó React; se reconstruyó su imagen y se
repitieron toda su suite y build. El último ajuste de claims solo afectó fixtures;
se repitieron los 34 casos Flask y seis de integración correspondientes.

No falló ninguna prueba ejecutada de SPEC-012. Se adaptaron de forma explícita los
dos contratos previos de columnas/DTO de promociones a description antes de correr
las regresiones. Durante la revisión se detectó que Number("1e3") es entero, pero
BigInt("1e3") no acepta ese texto: el preliminar ahora exige formato entero canónico
y conserva el formulario ante exponentes, fracciones o negativos. Se añadieron
tres casos y se verificó el arreglo; no se presenta como un fallo observado en una
ejecución anterior que no se hizo.

React completo se ejecutó con --maxWorkers=1 por la intermitencia previa documentada
en SPEC-010/011; no se modificaron aquellas pruebas ni se afirma resolverla.
El build conserva el aviso previo >500 kB: JS 695,63 kB (gzip 191,87), CSS 6,23 kB
(gzip 1,69). No se añadieron bibliotecas ni se refactorizó la carga general del sitio.

Las integraciones nuevas usan datos registrados por Flask sobre PostgreSQL y dos
sub distintos con permisos propios/rol CUSTOMER de pruebas. Verifican misma identidad
local desde ambos backends, graduaciones propias/ajenas, solicitud sin reserva,
aceptación seguida de pago CASH/QR y entrega, doble aceptación, competencia por
última unidad, aceptación contra rechazo y rollback después de reservar.
Los JWT/JWKS locales no son cuentas ni credenciales ficticias instaladas en Auth0.

## Commits locales

Conservados de forma independiente sobre feature/customer-portal:

1. 3fdfb54 docs: registrar alcance e historias del portal del cliente.
2. 15df9f1 feat: añadir descripción informativa a las promociones.
3. 61ea5bb feat: asociar explícitamente clientes de demostración con identidades existentes.
4. e6df569 feat: consultar catálogo público con precios normales y promociones informativas.
5. 1c74700 feat: gestionar solicitudes y recursos propios con revisión transaccional.
6. 0e7534a test: verificar catálogo pertenencia y revisión de solicitudes.
7. ba4f2fa feat: reutilizar consultas selectores y medidas en el portal.
8. 7a1fb31 feat: mostrar catálogo público y promociones informativas.
9. ddd3921 feat: integrar historiales propios y solicitudes del cliente.
10. 9c89f5a feat: revisar aceptar y rechazar solicitudes desde pedidos.
11. aef8273 test: cubrir portal revisión comercial y concurrencia entre identidades.
12. 5dfd683 test: validar pertenencia con dos identidades de cliente explícitas.
13. 9d06008 fix: conservar el formulario ante cantidades con formato inválido.
14. 7946723 docs: describir contrato arquitectura y estados del portal.
15. d74e479 docs: registrar asociaciones y trazabilidad del portal del cliente.
16. docs: registrar resultados y cierre de evidencia del portal (este cierre).

Los tres commits finales de documentación separan contrato/arquitectura/modelos/estados,
asociaciones/trazabilidad/reglas y README/evidencias. No reemplazan los anteriores
ni mezclan otras funcionalidades; no se publica esta rama.

## Criterios y limitaciones

[Matriz completa](../traceability/HU-75-HU-76-HU-77-HU-78-HU-73.md): HU-75 tiene
9 criterios funcionales, HU-76 8, HU-77 10 y HU-78 11; implementados y cubiertos
técnicamente. HU-73 completa propiedad (CA-06/14) y conserva los controles previos.
No se atribuyen a pruebas locales la configuración/validación real de Auth0.

Pendiente recibir los dos auth0_sub e IDs confirmados, registrar/identificar clientes
comerciales y ejecutar el inicializador sobre la base principal. Después, recorrido
con cuentas reales Google/GitHub/usuario-contraseña, aceptación/rechazo con responsables,
revisión visual completa móvil/teclado y benchmark masivo. No se generó un volumen
masivo definitivo ni se afirma rendimiento medido con 100.000 filas.

Límites del modelo: textos/características de productos actuales, sin snapshots
históricos; ninguna fecha/motivo de revisión inventada. Descuentos solo del personal,
sin motor de elegibilidad automática. Sin pagos en línea, carrito persistente,
registro de usuarios, asignación automática de roles o cambios externos de Auth0.
Crear una solicitud no ofrece idempotencia HTTP durable; la interfaz previene doble
envío simultáneo, sin inventar tablas o campos. Persiste el aviso previo de bundle
mayor a 500 kB. Las verificaciones manuales pendientes no se presentan como aprobadas.
