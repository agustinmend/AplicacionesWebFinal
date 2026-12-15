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
Se implementó unicidad producto/sucursal y una sola aplicación por transacción;
no se confundirá esto con reconocer un reintento HTTP idéntico. Dos entradas
iguales pueden ser operaciones legítimas. La idempotencia durable de reintentos
queda pendiente de una decisión de modelo/contrato, sin inventar campos ni tablas.

Las sucursales se inicializan como demostración explícita: no se localizaron
direcciones reales confirmadas en las fuentes disponibles. No se generará stock
ni movimientos artificiales como datos iniciales.

## Cierre de SPEC-004

Se comprobó el commit 38badd8 y sus ocho commits previos de promociones. El archivo
pendiente de SPEC-005 quedó fuera del push y del PR. No fue necesario crear otro
commit de implementación de promociones.

Tras el inicio manual de Docker se ejecutaron nuevamente 89 pruebas específicas
Flask, 11 Django y 12 React: 112 aprobadas. El PR #82 tiene el título exacto
`feat: HU-11 - Gestión de promociones`, base main, referencia al issue #11 y los
resultados reales. Se actualizó su descripción y se adjuntó al chat. No se aprobó
ni se fusionó y no se creó un duplicado.

## Implementación y decisiones

- Django crea solo branches, inventory e inventory_movements; SQLAlchemy las mapea.
  No hay order_items ni referencias anticipadas a él, tablas de alertas o tipos.
- 0008 crea una sucursal explícitamente de demostración, sin dirección real
  inventada ni teléfono ficticio. No hay CRUD de sucursales ni stock precargado.
- Rutas leen la solicitud y serializan. requires_auth comprueba todos los permisos
  operativos. Los servicios validan y controlan BEGIN/COMMIT/ROLLBACK; repositorios
  hacen acceso a datos, sin commits parciales de inventario.
- ENTRY de 20 con 3 defectuosas genera ENTRY/DEFECT y deja 17 disponibles/3
  defectuosas. Ambas usan costo recibido; los ajustes independientes copian costo
  vigente del producto. Nunca se modifica el costo/precio comercial por una entrada.
- FOR SHARE mantiene estable el producto durante la operación, y FOR UPDATE
  serializa el stock. UNIQUE + INSERT ON CONFLICT DO NOTHING resuelven la primera
  creación concurrente. Cantidad insuficiente produce 409. Fallos revierten también
  movimientos ya enviados mediante flush.
- RN-10 compara disponible <= mínimo y no guarda alertas. Cambiar mínimo no cambia
  contadores ni genera movimientos. Cero sin fila y null/no aplica sin control de
  stock se resuelven centralmente para HU-05.
- Filtros, búsquedas, conteo, orden estable y paginación se ejecutan en PostgreSQL.
  Relaciones precargadas evitan N+1; disponibilidad comercial consulta la página
  en conjunto. Los costos de respuestas de movimientos se omiten sin read:costs.
- React reutiliza estilos BEM, Button, Pagination, fechas y API. ProductPicker es
  compartido por operaciones/historial y busca/pagina sin descargar todo el catálogo.
  Un formulario de ajustes admite solo DEFECT/LOSS. Productos conserva su página y
  añade selección de sucursal. Datos privados se retiran con RequireAccess al logout.
- No se refactorizó la implementación de promociones. No se añadieron dependencias,
  variables de entorno, permisos, credenciales o configuración externa de Auth0.

## Comandos ejecutados

Se usaron git status/branch/log/diff, rg y lecturas de archivos. GitHub CLI local
se invocó mediante C:\Program Files\GitHub CLI\gh.exe: issue list y issue view para
#11/#24/#28/#30/#5; pr list/create/edit para publicar SPEC-004. El único push fue
feature/spec-004-promotion-management; inventario no se publicó.

Generación y ejecución:

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_inventory
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose exec -T django python manage.py showmigrations core
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py check
docker compose config --quiet
docker compose ps
```

También se ejecutaron suites durante desarrollo mediante contenedores temporales
con app/tests/src montados en lectura. No se instalaron bibliotecas en el anfitrión.

Integración y concurrencia sobre una base PostgreSQL aislada:

```powershell
$projectPath = (Get-Location).Path
docker compose run --rm --no-deps --volume "${projectPath}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
```

Las dependencias de ambos backends solo se instalan en ese contenedor temporal.
JWT RSA de prueba y JWKS sustituido permiten probar permisos sin llamar al tenant.
La misma fila escrita por Flask se comprueba con Django ORM.

## Resultados reales

| Verificación | Resultado |
|---|---|
| Flask completo | 365 passed, 10.13 s |
| Django completo | 84 passed, 1.50 s |
| React completo | 83 passed en 10 archivos, 2.83 s |
| Integración PostgreSQL | 4 passed, 3.04 s; incluye tres pruebas concurrentes |
| Total | 536 aprobadas |
| Build Vite | Correcto, 82 módulos, JS 571.29 kB/gzip 166.62 kB |
| Migraciones | core 0001 a 0008 marcadas [X] |
| migrate --check | Código 0, sin pendientes |
| makemigrations --check --dry-run | No changes detected |
| Django check | 0 problemas |
| Compose config | Código 0 |
| Compose ps | Cuatro servicios healthy |
| GET Flask/Django health | HTTP 200, database ok |
| GET React /inventario | HTTP 200, documento SPA servido |
| GET /api/inventory sin token | HTTP 401 con JSON de requires_auth |
| Datos después de pruebas | 1 sucursal de demostración, 0 inventory, 0 movimientos |

No se afirma una sesión real Auth0 por recibir el documento React. Los flujos
privados tienen cobertura de componentes/API/integración. Las pruebas API usan
transacción exterior/savepoints revertidos; Django y concurrencia usan base de
pruebas aislada. No se borró el volumen ni se dejaron existencias artificiales.

Pruebas concurrentes PostgreSQL:

1. Primeras entradas 5 y 7 simultáneas: una fila, disponible 12 y dos movimientos.
2. DEFECT y LOSS simultáneos de 4 sobre disponible 5: un 201, un 409, disponible 1
   y un solo movimiento exitoso.
3. Primera entrada y configuración de mínimo simultáneas: una fila que conserva
   cantidad y mínimo, y únicamente el movimiento de entrada.

Pruebas de fallo: una excepción después de flush de ENTRY y antes de DEFECT
revierte la fila inicial, o restaura el saldo previo si ya existía, sin historia
parcial. El fallo es deliberado en pruebas; no es un error pendiente del sistema.

## Criterios y límites

La [matriz de HU](../traceability/HU-24-HU-28-HU-30.md) revisa 25 criterios de las
tres historias, la consulta de HU-05 y los 18 de SPEC-005. Idempotencia HTTP sigue
parcial por el modelo aprobado; no se presenta como resuelta por un bloqueo.
RN-08, movimientos de unidades reservadas y consumo desde HU-69 esperan módulos
posteriores. Las HU no se cerraron ni se modificaron sus textos.

Pendientes manuales: permisos read:inventory/create:inventory-movements/update:inventory
en los roles Auth0 pertinentes, ensayo con cuentas reales y revisión completa
móvil/teclado. No se ejecutó benchmark de 100.000 filas. Persiste el aviso previo
de Vite por bundle superior a 500 kB, sin fallo de compilación.

## Archivos creados y modificados

Respecto de la base 38badd8. A: creado; M: modificado.
```text
A	backend-django/core/migrations/0007_create_inventory.py
A	backend-django/core/migrations/0008_demo_branch.py
A	backend-django/tests/test_inventory.py
A	backend-flask/app/api/inventory.py
A	backend-flask/app/models/branch.py
A	backend-flask/app/models/inventory_movement.py
A	backend-flask/app/models/inventory.py
A	backend-flask/app/repositories/branches.py
A	backend-flask/app/repositories/inventory_movements.py
A	backend-flask/app/repositories/inventory.py
A	backend-flask/app/services/inventory_rules.py
A	backend-flask/app/services/inventory.py
A	backend-flask/tests/test_inventory_rules.py
A	backend-flask/tests/test_inventory.py
A	docs/api/inventory.md
A	docs/models/inventory.md
A	docs/rules/RN-09-RN-10.md
A	docs/specs/SPEC-005-inventory-management.md
A	docs/traceability/HU-24-HU-28-HU-30.md
A	docs/verification/SPEC-005.md
A	frontend/src/components/InventoryForm.jsx
A	frontend/src/components/InventoryMovements.jsx
A	frontend/src/components/ProductPicker.jsx
A	frontend/src/pages/InventoryPage.css
A	frontend/src/pages/InventoryPage.jsx
A	frontend/src/pages/InventoryPage.test.jsx
A	tests/integration/test_inventory_concurrency.py
M	backend-django/core/models.py
M	backend-django/tests/test_database.py
M	backend-flask/app/__init__.py
M	backend-flask/app/api/error_handlers.py
M	backend-flask/app/api/products.py
M	backend-flask/app/api/serializers.py
M	backend-flask/app/repositories/products.py
M	backend-flask/app/services/errors.py
M	backend-flask/app/services/products.py
M	backend-flask/tests/test_database.py
M	backend-flask/tests/test_products_policies.py
M	docs/traceability/HU-05-HU-09-HU-10.md
M	frontend/src/api/flask.js
M	frontend/src/App.jsx
M	frontend/src/components/SessionNavigation.jsx
M	frontend/src/pages/ProductsPage.jsx
M	frontend/src/pages/ProductsPage.test.jsx
M	README.md
M	REGLAS.md
M	tests/integration/test_shared_token.py
```
