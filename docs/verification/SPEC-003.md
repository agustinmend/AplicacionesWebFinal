# Verificación de SPEC-003 — 14/12/2026

Rama: `feature/spec-003-products-pricing-policies`, creada desde el trabajo de
clientes `6ef9bf9`. La especificación proporcionada se guardó primero en su propio
commit de planificación. Implementación local con commits descriptivos, sin push
ni PR de SPEC-003 y sin modificar/cerrar issues.

Por autorización explícita se publicó la rama previa de clientes y se creó el
[PR #80 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/80),
en borrador. Incorpora su dependencia de autenticación todavía ausente en main.
El [PR #79 de autenticación](https://github.com/agustinmend/AplicacionesWebFinal/pull/79)
continúa abierto: HU-71 conserva verificación real de los tres métodos y logout;
HU-73, integración de propiedad de recursos de módulos posteriores. No se cumple
la condición del usuario para fusionarlo como HU terminada. No se hicieron merges.

## Inspección previa

Se revisaron AGENTS.md, la especificación completa, REGLAS.md, el estado Git,
las migraciones/tablas y las implementaciones de autenticación, clientes,
paginación y errores. GitHub CLI permitió localizar las HU por título y leer
los issues #5/#9/#10 completos y sus comentarios, antes de modificar código.
Se consultaron los PR y las HU de autenticación para evaluar la condición de merge.
No se detectaron contradicciones: la especificación difiere expresamente las
partes de inventario/pedidos de las HU, documentadas en la matriz.

## Responsabilidades y decisiones

- Django crea tres tablas exactas en content mediante 0004; 0005 inicializa seis
  categorías y una política id=1, sin productos de demostración ni duplicados.
- Flask mapea esas tablas. API lee solicitudes, invoca servicios y serializa;
  los servicios validan, asignan atributos y calculan; repositorios solo realizan
  consultas, carga de categoría y persistencia mediante add/commit.
- Excepciones centralizadas conservan el contrato de clientes y permiten errores
  genéricos de otros recursos. Se usan nombres `error` en los manejadores.
- Strategy es un diccionario de tres funciones puras con Decimal. ROUND_HALF_UP
  unifica los importes a dos decimales. Se permite pérdida con aviso, sin límites
  de ganancia inventados. Calcular no escribe ni almacena la estrategia.
- Políticas centralizadas: nuevas sugerencias consultan el porcentaje vigente;
  editar parámetros no cambia precios de productos existentes. Auditoría mediante
  la identidad `sub` verificada y fecha del servidor.
- requires_auth existente protege todas las rutas. Crear/cambiar importes exige
  update:prices. Costos y ganancias exigen read:costs, también en cálculo.
- PostgreSQL resuelve filtros, búsqueda, conteo y paginación; índices B-tree/GIN,
  id de desempate y joinedload evitan cargar el catálogo completo y N+1.
- React comparte listado administrativo/recepción, formulario alta/edición y
  estilos/paginación con clientes. El cálculo se integra en ese formulario.
  Solo api.js usa fetch. Una única página administra los cuatro parámetros.
- No se añadieron dependencias, variables de entorno, contraseñas, tokens ni
  campos/tablas fuera del modelo. Se conservó .env local.

## Comandos ejecutados

GitHub CLI se invocó con su ruta instalada en Windows:

```powershell
& 'C:\Program Files\GitHub CLI\gh.exe' issue list --state open --limit 100
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 5 --json title,body,comments,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 9 --json title,body,comments,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 10 --json title,body,comments,url
```

También se consultaron PR/estado/revisiones y HU-71/HU-73, se publicó únicamente
la rama de clientes y se creó #80 con base main y descripción breve.
Se usaron git status/diff/log, rg y lecturas de archivos. Se creó la rama
feature/spec-003-products-pricing-policies y se guardaron commits por grupos.

Verificaciones reproducibles desde la raíz, con Docker Desktop iniciado:

```powershell
docker compose up --build -d --wait
docker compose ps
docker compose config --quiet
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose exec -T frontend npm audit
docker compose exec -T django python manage.py showmigrations core
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py check
```

Se generó 0004 usando `manage.py makemigrations core` en Docker. Django aplicó
0004 y 0005 al arrancar mediante el migrate existente del Dockerfile.
Durante desarrollo también se ejecutaron pytest/npm test en contenedores
temporales con las carpetas de pruebas/src montadas en modo lectura.

Prueba cruzada sobre una base aislada, sin enviar tokens a Auth0:

```powershell
$projectPath = (Get-Location).Path
docker compose run --rm --no-deps --volume "${projectPath}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
```

La instalación adicional ocurre solo en el contenedor temporal. Las claves RSA
de prueba se generan en memoria; se sustituye la descarga JWKS y se valida la
firma real. La integración verifica la misma identidad/token en ambas API,
sincronización concurrente, customers y escritura de productos/políticas con
SQLAlchemy seguida de lectura mediante Django ORM.

## Resultados observados en la implementación inicial

| Verificación | Resultado real |
|---|---|
| Flask completo | 199 passed, 5.72 s |
| Django completo | 62 passed, 1.53 s |
| React completo | 58 passed, 7 archivos de pruebas |
| Integración compartida | 1 passed, 3.19 s |
| Total | 320 pruebas aprobadas |
| Build Vite | Correcto, 74 módulos; bundle JS aproximadamente 540.5 kB, aviso mayor a 500 kB |
| npm audit | 0 vulnerabilidades |
| showmigrations | core 0001 a 0005 marcadas [X] |
| migrate --check | Código 0, sin migraciones pendientes |
| makemigrations --check --dry-run | No changes detected |
| manage.py check | 0 problemas |
| compose config --quiet | Código 0 |
| compose ps | postgres, django, flask y frontend healthy |
| GET Flask /api/health | HTTP 200, database ok |
| GET Django /api/health | HTTP 200, database ok |
| GET frontend /, /productos, /politicas-comerciales | HTTP 200, documento SPA servido; no implica sesión autenticada |
| GET Flask /api/products sin token | HTTP 401 con error JSON del decorador |
| Datos después de las pruebas | 6 categorías, 0 productos y 1 política: 30 %, 1000, 20, 50 |

No quedaron productos artificiales de pruebas en la base de desarrollo.
Las pruebas Flask de catálogo usan una transacción exterior y savepoints que
se revierten, conservando los datos existentes. Django y la prueba cruzada usan
una base aislada. No se borró el volumen PostgreSQL.

Problemas detectados y corregidos:

1. Dos pruebas de categoría inválida fallaron por un nombre repetido de argumento
   del ayudante product_data. Se corrigió el ayudante; el backend no era el causante.
   La siguiente ejecución aprobó 197 pruebas; se añadieron dos casos más de
   precio negativo y filtros combinados y la suite final aprobó 199.
2. El entorno restringido bloqueó Docker/HTTP local. Los comandos se repitieron
   con el permiso de ejecución correspondiente y las comprobaciones terminaron.
3. El chequeo de secretos inicial no contemplaba archivos vacíos. Se corrigió
   para tratarlos como texto vacío antes de repetirlo; no se imprimieron secretos.
4. Se corrigió un espacio final introducido en documentación mediante diff --check.

## Pendientes y límites

La [matriz por HU](../traceability/HU-05-HU-09-HU-10.md) revisa los 21 criterios
de SPEC-003 y los 26 criterios de las tres historias oficiales. Quedan pendientes
en las HU: existencias/reservas/defectos/pérdidas, validación al vender productos
inactivos, costos compuestos y precios históricos de pedidos, aplicación de
descuentos y anticipos. No se crearon módulos ficticios para completarlas.

Configurar manualmente los siete permisos del README en Auth0 y obtener nuevos
tokens. No se modificó el tenant ni se ensayó el CRUD con cuentas reales.
Revisión visual móvil/teclado completa y medición con 100.000 productos pendientes.
El aviso previo del bundle queda documentado; no bloquea build ni pruebas.
RN-03/RN-04 conservan su estado pendiente de aplicación.

Los archivos se enumeran a continuación. A: creado, M: modificado, R: movido.

## Archivos de este incremento

```text
A	backend-django/core/migrations/0004_products_and_commercial_policies.py
A	backend-django/core/migrations/0005_initial_categories_and_policies.py
A	backend-django/tests/test_products_policies.py
A	backend-flask/app/api/commercial_policies.py
A	backend-flask/app/api/product_categories.py
A	backend-flask/app/api/products.py
A	backend-flask/app/models/commercial_policy.py
A	backend-flask/app/models/product_category.py
A	backend-flask/app/models/product.py
A	backend-flask/app/repositories/commercial_policies.py
A	backend-flask/app/repositories/product_categories.py
A	backend-flask/app/repositories/products.py
A	backend-flask/app/services/commercial_policies.py
A	backend-flask/app/services/price_strategies.py
A	backend-flask/app/services/pricing.py
A	backend-flask/app/services/product_categories.py
A	backend-flask/app/services/products.py
A	backend-flask/app/services/validation.py
A	backend-flask/tests/test_pricing.py
A	backend-flask/tests/test_products_policies.py
A	docs/api/products-pricing-policies.md
A	docs/models/products-pricing-policies.md
A	docs/rules/RN-01.md
A	docs/specs/SPEC-003-products-pricing-policies.md
A	docs/traceability/HU-05-HU-09-HU-10.md
A	docs/verification/SPEC-003.md
A	frontend/src/components/Pagination.jsx
A	frontend/src/components/ProductForm.css
A	frontend/src/components/ProductForm.jsx
A	frontend/src/components/ProductImage.css
A	frontend/src/components/ProductImage.jsx
A	frontend/src/pages/CommercialPoliciesPage.jsx
A	frontend/src/pages/CommercialPoliciesPage.test.jsx
A	frontend/src/pages/ProductsPage.jsx
A	frontend/src/pages/ProductsPage.test.jsx
M	backend-django/core/models.py
M	backend-django/tests/test_database.py
M	backend-flask/app/__init__.py
M	backend-flask/app/api/error_handlers.py
M	backend-flask/app/api/serializers.py
M	backend-flask/app/repositories/users.py
M	backend-flask/app/services/customers.py
M	backend-flask/app/services/errors.py
M	backend-flask/app/services/identity.py
M	backend-flask/tests/test_database.py
M	frontend/src/api/flask.js
M	frontend/src/App.jsx
M	frontend/src/components/CustomerForm.jsx
M	frontend/src/components/SessionNavigation.jsx
M	frontend/src/pages/CustomersPage.jsx
M	README.md
M	REGLAS.md
M	tests/integration/test_shared_token.py
R064	frontend/src/pages/CustomersPage.css	frontend/src/styles/ManagementPage.css
R068	frontend/src/components/CustomerForm.css	frontend/src/styles/ManagementForm.css
```

## Revisión de autorización en productos

Se detectó que can_update_prices permitía al servicio comprobar autorización de
importes. Se eliminó ese parámetro: la API dirige las solicitudes que contienen
cost o sale_price a una función protegida por requires_auth("update:prices"),
además del requires_auth("update:products") del endpoint. No se cambió el
decorador ni su interfaz. Las solicitudes sin importes conservan la edición de
características y el servicio mantiene los importes omitidos.

can_manage se renombró a only_active para expresar su responsabilidad de filtro.
No concede operaciones: restringe las filas consultadas según el payload validado.
include_costs permanece en los serializadores para omitir información interna.
Se eliminaron PermissionDeniedError y su manejador al quedar sin uso; el 403 de
autorización procede de AuthError, emitido por el decorador existente.

Archivos: API products/error_handlers, servicios products/errors, pruebas de
productos, contrato API, README y este informe. Sin cambios de tablas,
migraciones, frontend o dependencias.

Se reconstruyó Flask mediante `docker compose up --build -d --wait flask` y se
ejecutó `docker compose exec -T flask pytest -q -p no:cacheprovider`:
**203 passed en 6.45 s**. Las cuatro pruebas adicionales verifican para cost y
sale_price que los permisos se comprueban mediante el decorador, tanto con
permiso como sin él, y que un rechazo conserva el importe almacenado.
Los resultados anteriores de Django, React e integración se conservan como
evidencia de la implementación inicial; no se repitieron en esta revisión.
