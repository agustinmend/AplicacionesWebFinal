# SPEC-006 — Prescripciones — 15/12/2026

## Base, PR y orden de integración

Rama local feature/prescription-management, creada desde 84783ad, último commit
revisado de inventario. [PR #83 de SPEC-005](https://github.com/agustinmend/AplicacionesWebFinal/pull/83)
con destino main, en borrador y sin aprobación ni merge. El archivo proporcionado
SPEC-006 quedó fuera de su push y PR. No se creó otro commit de inventario porque
la implementación ya estaba guardada y validada.

Antes de publicarlo se recuperaron #24/#28/#30 y se repitieron 73 pruebas Flask,
11 Django y 24 React: 108 aprobadas. La descripción referencia también HU-05 #5 y
la evidencia completa de 536 pruebas registrada para SPEC-005.

Esta rama conserva las dependencias no integradas. Orden de integración previsto:
SPEC-001 (#79), SPEC-002 (#80), SPEC-003 (#81), SPEC-004 (#82), SPEC-005 (#83) y
después SPEC-006. Todos los PR tienen o tendrán main como destino. No se publica
esta rama ni se crea su PR antes de la revisión del usuario.

## Inspección previa y decisiones de alcance

Se revisaron AGENTS.md, SPEC-006 completa, REGLAS.md/RN-12 y las implementaciones
de clientes, sucursales, autenticación, serialización y paginación. GitHub CLI
recuperó completas HU-32 #32, HU-33 #33 y HU-37 #37, sin comentarios. No se editaron
ni cerraron issues. HU-37 conserva su dependencia HU-13 consignada en GitHub;
no se infirió una funcionalidad de promociones para las prescripciones.

Se implementaron solo los 17 campos aprobados y los tres endpoints previstos.
Las mediciones son opcionales individualmente, pero debe existir al menos una
medición no nula; cero cuenta como medición. No se presume que ambos ojos deban
tener un campo clínico concreto obligatorio no especificado. Ejes 0..180 y
distancia pupilar positiva son las condiciones expresas. Los límites de
DECIMAL(5,2) son de almacenamiento, no una certificación de adecuación clínica.

Los catálogos existentes se reutilizan mediante read:customers y read:inventory;
las operaciones clínicas usan únicamente read:prescriptions/create:prescriptions.
Estos permisos se asignan manualmente en Auth0, sin concesiones por nombres de rol.
No se crearon tablas de consultas, diagnósticos, expiración ni pedidos.

## Implementación

Una sola tabla content.prescriptions, una migración 0009, un modelo por ORM,
un servicio, un repositorio y tres endpoints. No se cambiaron promociones ni las
reglas de los módulos anteriores. Solo se ajustó el aislamiento de pruebas de
clientes para limpiar primero las prescripciones dentro de su transacción de
prueba, por la nueva FK; no se cambió la implementación de clientes.

Las rutas leen solicitudes, verifican permisos y serializan modelos. El servicio
centraliza validaciones y la comprobación reutilizable de pertenencia. El
repositorio realiza consultas/persistencia y un único commit al insertar la
prescripción. La serialización se mantiene en api/serializers.py. No se añadieron
flags de autorización en servicios, roles locales ni dependencias nuevas.

Se conserva la precisión con Decimal: si un número requiere redondeo para entrar
en dos posiciones decimales, se rechaza (1.005); ceros adicionales no modifican
el valor (1.500 → 1.50). NULL y cero son diferentes. Los ejes son enteros 0..180;
las distancias pupilares positivas. El límite 999.99 es del tipo NUMERIC(5,2).
No se establecieron restricciones clínicas ni de antigüedad adicionales.

React ofrece /graduaciones con listado, filtros, detalle y un solo formulario
para ambos orígenes. CustomerPicker reutiliza búsqueda/paginación de clientes y
se usa en historial y formulario. Se reutilizan Button, Pagination, manejo de
sesión, cliente API y CSS BEM de gestión; el CSS propio solo organiza ambos ojos.
Los componentes llaman flaskApi; fetch permanece exclusivamente en api/api.js.
Las fechas DATE se muestran directamente sin conversión de zona horaria.

## Archivos creados

- backend-django/core/migrations/0009_create_prescriptions.py
- backend-django/tests/test_prescriptions.py
- backend-flask/app/api/prescriptions.py
- backend-flask/app/models/prescription.py
- backend-flask/app/repositories/prescriptions.py
- backend-flask/app/services/prescriptions.py
- backend-flask/tests/test_prescriptions.py
- frontend/src/components/CustomerPicker.jsx
- frontend/src/components/PrescriptionForm.jsx
- frontend/src/components/PrescriptionForm.css
- frontend/src/pages/PrescriptionsPage.jsx
- frontend/src/pages/PrescriptionsPage.test.jsx
- docs/api/prescriptions.md
- docs/models/prescriptions.md
- docs/rules/RN-12.md
- docs/traceability/HU-32-HU-33-HU-37.md
- docs/verification/SPEC-006.md
- docs/specs/SPEC-006-prescription-management.md (especificación del usuario,
  guardada en el commit de planificación independiente)

## Archivos modificados

- backend-django/core/models.py
- backend-django/tests/test_database.py
- backend-flask/app/__init__.py
- backend-flask/app/api/serializers.py
- backend-flask/tests/test_database.py
- backend-flask/tests/test_customers.py (aislamiento de pruebas, por FK nueva)
- frontend/src/App.jsx
- frontend/src/api/flask.js
- frontend/src/components/SessionNavigation.jsx
- tests/integration/test_shared_token.py
- README.md
- REGLAS.md (avance de RN-12, sin cambiar su significado)

## Comandos ejecutados y resultados reales

Inspección y GitHub: git status --short, git branch --show-current, git log,
git diff, git remote, git fetch origin; gh issue list y gh issue view para
HU-24/#24, HU-28/#28, HU-30/#30 y HU-32/#32, HU-33/#33, HU-37/#37; gh pr list/view.
Se usó el ejecutable C:/Program Files/GitHub CLI/gh.exe.
El push de feature/inventory-management y gh pr create --base main --draft
se realizaron exclusivamente para SPEC-005, con el título solicitado y descripción
que referencia también HU-05/#5. No se publicó feature/prescription-management.

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_prescriptions
docker compose up --build -d --wait django flask
docker compose exec -T flask pytest -q tests/test_prescriptions.py tests/test_database.py tests/test_customers.py -p no:cacheprovider
docker compose exec -T django pytest -q tests/test_prescriptions.py tests/test_database.py -p no:cacheprovider
docker compose run --rm --no-deps -v "${PWD}/frontend/src:/app/src:ro" frontend npm test -- src/pages/PrescriptionsPage.test.jsx
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T frontend npm run build
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations core
docker compose config --quiet
docker compose ps
docker compose up --build --no-deps -d --wait frontend
git diff --check
```

| Verificación | Resultado real |
|---|---|
| Flask enfocadas | 123 aprobadas en 4.35 s |
| Django enfocadas | 17 aprobadas en 0.97 s |
| React prescripciones | 13 aprobadas en 1.185 s de casos |
| Flask completa | 420 aprobadas en 14.12 s |
| Django completa | 97 aprobadas en 3.10 s |
| React completa | 96 aprobadas en 11 archivos |
| Integración completa | 4 aprobadas en 4.47 s |
| Total suites completas | 617 aprobadas; 81 más que la base SPEC-005 |
| Build React | Correcto; revisión final de detalle: 86 módulos, JS 585.28 kB / gzip 168.95 kB |
| Django check | Sin problemas |
| makemigrations --check | No changes detected |
| migrate --check | Salida exitosa, sin migraciones pendientes |
| showmigrations | 0001..0009 aplicadas |
| Compose config/servicios | Configuración válida y cuatro healthy |

Las pruebas verifican ambos orígenes, referencias, actor autenticado, decimales,
NULL/cero, ejes, PD, fecha, rechazo de campos arbitrarios, historial sin edición,
búsqueda/filtros/orden, SQL paginado sin N+1, permisos/roles múltiples, pertenencia
y ausencia de caducidad. React verifica errores, reintentos, preservación de
datos, doble envío, respuestas antiguas, filtros del servidor, detalle y logout.
La integración usa claves/JWKS locales de prueba; comprueba el mismo Access Token
y usuario en ambos backends y lee con Django las prescripciones creadas por Flask.
No equivale a una comprobación con cuentas reales del tenant Auth0.

Comprobaciones HTTP reales con Invoke-WebRequest: /api/health de Flask y Django
200 y database=ok; /graduaciones 200; /api/prescriptions sin token 401; preflight
CORS POST con Authorization/Content-Type 200 y origen http://localhost:5173.
La inspección mediante manage.py shell e information_schema confirmó 17 columnas,
cero prescripciones de prueba persistidas y una sucursal existente, sin nuevas
semillas ni datos clínicos reales. No se eliminó el volumen PostgreSQL.

Después de mostrar también el identificador en el encabezado del detalle se
repitieron las 13 pruebas React enfocadas (aprobadas, 1.232 s de casos) y el build,
usando el montaje de src del comando anterior. La búsqueda de los valores secretos
de .env en archivos del incremento no encontró coincidencias; no se imprimieron
sus valores. git diff --check no detectó errores de espacios.

## Problemas encontrados y pendientes

- Docker requiere acceso fuera del sandbox de herramientas; se ejecutó mediante
  la autorización correspondiente, con Docker Desktop iniciado.
- La primera ejecución React tuvo seis fallos de pruebas por selectores ambiguos:
  el nombre aparecía tanto en la tabla como en el selector de clientes. Se
  corrigieron los selectores de tests para distinguir celdas/opciones y se
  repitieron con éxito las 13 pruebas y la suite completa.
- Se corrigió durante la revisión la lectura del catálogo de sucursales: su
  contrato existente es una lista, no un objeto items. No se modificó ese API.
- Persiste el aviso previo de Vite por bundle mayor a 500 kB; el build no falla.
- Configuración manual Auth0: asignar read:prescriptions/create:prescriptions a
  quienes tengan autorización clínica; read:customers/read:inventory para los
  selectores reutilizados. Renovar Access Token para reflejar permisos. No se
  modificó la configuración externa ni .env ni se inventaron credenciales.
- No se verificó el flujo con cuentas reales, ni se completó una revisión visual
  manual móvil/teclado. CSS adaptable, controles nativos y pruebas UI disponibles.
- No se ejecutó benchmark con 100.000 filas ni se generaron datos definitivos.
- HU-32 cubre sus criterios del incremento; HU-33 CA-7 y HU-37 CA-7/CA-8 requieren
  pedidos. RN-12 parcial y portal propio pendiente. Ver matriz criterio por criterio.
- No hay orders, order_items, fabricación, consultas completas, diagnósticos,
  antecedentes, impresión, archivos externos, modificación/borrado ni caducidad.

## Commits y publicación

La planificación quedó en b1354e9. Cambios separados en d71add9 (modelo/migración),
c4979a7 (API/servicio/repositorio/pruebas), 3990329 (selector), be26241 (React) y
48fc5bf (integración) y ac59300 (identificador visible del detalle y limpieza de
una importación de prueba). La documentación se guarda en un commit posterior.
El PR #83 permanece OPEN, draft, base main y head 84783ad. La consulta
git ls-remote --heads origin feature/prescription-management no devolvió rama;
main local conserva 0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd. No se hicieron merges,
aprobaciones ni cambios de issues. No se hizo push ni PR de SPEC-006.
