# SPEC-002 — Implementación de gestión de clientes

> Informe de la implementación inicial. La reorganización posterior al estilo
> del examen del usuario está en el [informe de corrección de capas](SPEC-002-layer-style.md).
> Ese informe documenta las rutas de archivos y el uso del ORM vigentes.

Fecha: 14/12/2026. Rama: feature/spec-002-customer-management.
HU-01: [issue oficial #1](https://github.com/agustinmend/AplicacionesWebFinal/issues/1).
Base de trabajo: autenticación en a34f036; PR previo de autenticación
[#79, borrador hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/79).

## Revisión previa

Se inspeccionó el repositorio antes de editar. Solo estaban pendientes las
modificaciones del usuario a AGENTS.md y SPEC-002, guardadas después en un commit
de planificación independiente. Se leyó la especificación completa, la nueva
sección de GitHub en AGENTS.md, la arquitectura y autenticación existentes y
las reglas de REGLAS.md. No se modificó ninguna regla de negocio.

Se localizó HU-01 con gh issue list, sin suponer su número, y se recuperaron
descripción, fuentes, ocho criterios, consideraciones, definición de terminado,
etiquetas y comentarios con gh issue view 1. El issue estaba abierto y sin
comentarios. No se encontraron contradicciones entre las fuentes de requisitos.
No se modificó, cerró ni creó ningún issue.

## Funcionalidad implementada

- Registro, consulta individual, listado, búsqueda y actualización de clientes.
- Nombre y teléfono obligatorios; correo opcional. Validación y normalización
  en servicios, errores por campo y rechazo de campos no editables.
- user_id NULL al registrar; sin asociación por correo, nombre, teléfono o sub.
  Las actualizaciones conservan cualquier relación previa y la fecha original.
- Filtro parcial de nombre/apellido/teléfono, paginación, conteo y ordenamiento
  en PostgreSQL; límite máximo de 100 y desempate por id.
- Los cuatro endpoints reutilizan requires_auth con read:customers,
  create:customers y update:customers. No hay decoradores por nombre de rol.
- Página React /clientes, navegación por permiso y un formulario compartido
  para alta/edición. Estados de carga, error, reintento y ausencia de resultados.
- Debounce de 300 ms, reinicio de página al buscar, cancelación y descarte de
  respuestas anteriores. Formulario conservado ante errores, bloqueo de envíos
  simultáneos y refresco de la consulta después de guardar, sin recarga global.

El módulo no incorpora eliminación, creación de usuarios Auth0, vinculación de
cuentas, prescripciones, historial, pedidos ni operaciones de otros dominios.

## Endpoints

| Método | Ruta Flask | Permiso | Éxito |
|---|---|---|---|
| GET | /api/customers | read:customers | 200 |
| GET | /api/customers/{id} | read:customers | 200 |
| POST | /api/customers | create:customers | 201 |
| PUT | /api/customers/{id} | update:customers | 200 |

Contrato detallado: [API de clientes](../api/customers.md). Las rutas llaman al
servicio y al serializador, sin acceder al ORM. Las excepciones se traducen en
app/api/errors.py, conservando el contrato anterior y agregando error.fields
cuando corresponda. Los servicios no importan request, jsonify ni objetos HTTP.

## Modelo y migración

core/0003_create_customers fue generada con makemigrations y aplicada por Django.
Se añadió TrigramExtension antes de CreateModel para habilitar los índices GIN.
La tabla content.customers tiene exactamente id, user_id, full_name, phone,
email y created_at. user_id es FK a content.users, única y opcional. No se alteran
las columnas de users ni se crean otras tablas de dominio.

PostgreSQL genera el BIGINT y la fecha TIMESTAMPTZ mediante su valor por defecto.
Flask mapea la tabla existente y usa RETURNING con las columnas de respuesta.
Así el servicio puede devolver la fila después de confirmar la transacción sin
construir JSON ni provocar una consulta adicional por expiración del modelo.
app/serializers/customers.py realiza la conversión a diccionarios y UTC con Z.

Se añadieron B-tree (full_name, id) y (created_at, id), más GIN/trigramas para
full_name y phone. El id secundario sigue la dirección principal, compatible con
el recorrido inverso de B-tree. La consulta no carga relaciones User ni produce
N+1: cada listado realiza dos SELECT, conteo y selección paginada.

El EXPLAIN real de la base local vacía eligió un recorrido secuencial y orden,
con ejecución observada de 0,176 ms para esa consulta vacía. La prueba de índices
desactiva temporalmente el recorrido secuencial en su transacción para comprobar
que PostgreSQL puede usar ambos índices GIN. Esto verifica la compatibilidad de
los índices con ILIKE; no constituye una medición de rendimiento con 100.000 filas.
No se generaron datos masivos definitivos. La inspección posterior confirmó cero
clientes de prueba restantes en la base de desarrollo.

## Archivos creados y modificados

| Área | Archivos |
|---|---|
| Planificación aportada por el usuario | AGENTS.md, docs/specs/SPEC-002-customer-management.md |
| Django | Modificados core/models.py y tests/test_database.py; nuevos core/migrations/0003_create_customers.py y tests/test_customers.py |
| Flask presentación | Nuevo app/api/customers.py; modificados app/__init__.py y app/api/errors.py |
| Flask dominio/persistencia | Nuevos app/errors.py, app/models/customer.py, app/services/customers.py y app/repositories/customers.py |
| Serializadores | Nuevos app/serializers/__init__.py y app/serializers/customers.py; ampliado common/serializers.py con fields opcional en errores |
| Pruebas backend/integración | Nuevo backend-flask/tests/test_customers.py; modificados backend-flask/tests/test_database.py y tests/integration/test_shared_token.py |
| API React | Modificados src/api/ApiError.js, api.js, api.test.js y flask.js |
| Sesión/protección React | Modificados src/auth/SessionProvider.jsx y su prueba; RequireRole.jsx y su prueba se renombran a RequireAccess.jsx y RequireAccess.test.jsx, admitiendo permiso o rol |
| Interfaz React | Nuevos src/pages/CustomersPage.jsx, CustomersPage.css y CustomersPage.test.jsx; src/components/CustomerForm.jsx y CustomerForm.css |
| Componentes compartidos | Modificados src/App.jsx, src/components/SessionNavigation.jsx, Button.jsx y Button.css |
| Documentación | README, docs/api/customers.md, docs/models/customers.md, docs/traceability/HU-01.md y este informe |

Los paths src corresponden a frontend/src y los paths app de las filas Flask a
backend-flask/app. No se modificaron .env, credenciales, configuración externa de
Auth0, Dockerfiles ni archivos ajenos al módulo. No se añadieron bibliotecas
Python/JavaScript. pg_trgm es una extensión PostgreSQL instalada por migración.

## Comandos ejecutados

GitHub CLI estaba instalado fuera de PATH y se utilizó su ruta completa:

```powershell
& 'C:\Program Files\GitHub CLI\gh.exe' pr list --state all --limit 20 --json number,title,headRefName,baseRefName,state,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue list --state all --search 'HU-01 in:title' --limit 20 --json number,title,state,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 1 --json number,title,body,comments,labels,state,url
git fetch origin main
git push -u origin feature/spec-001-authentication-authorization
& 'C:\Program Files\GitHub CLI\gh.exe' pr create --draft --base main --head feature/spec-001-authentication-authorization --title 'SPEC-001: autenticación compartida y autorización con Auth0' --body-file RUTA_TEMPORAL_DEL_TEXTO
git switch -c feature/spec-002-customer-management
docker compose build django
docker compose run --rm --no-deps --volume "${PWD}/backend-django/core/migrations:/app/core/migrations" django python manage.py makemigrations core --name create_customers
docker compose up --build -d --wait django flask
docker compose up --build -d --wait
docker compose run --rm --no-deps --volume "${PWD}/backend-flask/app:/app/app:ro" --volume "${PWD}/backend-flask/tests:/app/tests:ro" flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose run --rm --no-deps --volume "${PWD}/frontend/src:/app/src:ro" frontend npm test -- --run
docker compose run --rm --no-deps --volume "${PWD}/frontend/src:/app/src:ro" frontend npm run build
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --quiet --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations core
docker compose exec -T django python manage.py sqlmigrate core 0003
docker compose ps
git diff --check
```

También se inspeccionaron extensión, conteo local y EXPLAIN mediante entrada
estándar a manage.py shell, sin imprimir datos personales ni variables de entorno.
La instalación de requisitos de integración ocurrió en contenedores temporales.
Los comandos reproducibles habituales, sin montajes del código, están en README.

## Resultados reales

| Comprobación | Resultado |
|---|---|
| Flask | 110 aprobadas: incluye 66 casos nuevos de clientes |
| Django | 49 aprobadas: incluye 3 pruebas de tabla, restricciones, esquema e índices |
| React | 43 aprobadas: listado/formulario, API, permisos y regresión de sesión |
| Integración | 1 aprobada: mismo token e identidad, concurrencia y customers compartida |
| Total | 203 pruebas aprobadas, ninguna fallida |
| Django check | Sin incidencias |
| makemigrations --check | No changes detected |
| migrate --check y showmigrations | Sin pendientes; core/0003 aplicada |
| Compilación Vite | Correcta; bundle de 522,94 kB sin comprimir, aviso superior a 500 kB |
| Docker Compose | Los cuatro servicios healthy |
| Navegador real | /clientes sin sesión solicita login; inicio público muestra ambas API y PostgreSQL disponibles |
| Formato Git | Sin errores de espacios |
| Revisión de secretos | Cero coincidencias de contraseñas, secretos o tokens del .env en archivos candidatos a Git |

Las primeras suites ejecutaron 109 Flask, 49 Django y 42 React sin fallos. Se
amplió la cobertura para desempates descendentes y procedencia de los permisos,
y las ejecuciones finales produjeron los totales anteriores. No se corrigió
ninguna prueba fallida porque no hubo fallos. Las pruebas Flask usan transacciones
externas con savepoints y rollback final; Django e integración utilizan una base
aislada. No se borran permanentemente clientes preexistentes para probar.

La primera consulta a GitHub falló por resolución DNS dentro del sandbox. Se
repitió con la autorización de red y fue satisfactoria; las credenciales de gh
eran válidas. No se consideró ese mensaje inicial un problema de Auth0.

## Criterios y pendientes

La [matriz HU-01](../traceability/HU-01.md) relaciona los ocho criterios oficiales,
la definición de terminado y los 18 criterios de SPEC-002 con endpoints y pruebas.
La implementación y cobertura automatizada están completas dentro del alcance.

Pendiente externo: confirmar en Auth0 los permisos read:customers,
create:customers y update:customers de la API compartida y las asignaciones del
rol autorizado; obtener tokens nuevos y probar el CRUD desde una cuenta real.
No se modifica el dashboard automáticamente. La prueba manual completa de teclado
y móvil autenticado queda documentada para revisión; no se presenta como ejecutada.
La medición con 100.000 clientes corresponde a la etapa posterior de datos.

No se implementó la vinculación de cuentas con clientes comerciales. REGLAS.md
conserva sus reglas y conteos: HU-01 no introduce nuevas reglas de negocio.

El único push y PR de esta tarea fueron los de autenticación, expresamente
autorizados. Los commits de HU-01 son locales; no hay push, PR ni merge de esta
rama. El PR #79 queda como dependencia pendiente de revisión/merge. main local
no se modificó y el issue #1 permanece abierto.
