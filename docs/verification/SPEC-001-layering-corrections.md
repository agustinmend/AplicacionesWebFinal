# SPEC-001 — Revisión de capas, modelo y frontend

Fecha: 14/12/2026. Rama: `feature/spec-001-authentication-authorization`.
Trazabilidad: HU-71 y HU-73. Esta revisión complementa los informes anteriores.

## Correcciones y decisiones

La implementación anterior preparaba diccionarios de respuesta en los servicios
de identidad y salud. Eso mezclaba coordinación y presentación. También había
archivos `auth/tokens.py` y `auth/handlers.py` en cada backend que solo delegaban
llamadas. Se eliminaron esas capas de paso y los comentarios explicativos de
código de aplicación; las explicaciones quedan en la documentación.

- Los servicios devuelven el usuario o comprueban la salud; no producen JSON.
- `common/serializers.py` contiene `user_to_dict`, `profile_to_dict`,
  `health_to_dict`, `error_to_dict` y `auth_error_to_dict`. Es el único lugar
  que construye los contratos de respuesta. `jsonify` y `Response` convierten
  esos diccionarios a HTTP en la capa API.
- `save_user` reemplaza el nombre `upsert_user`. Su comportamiento sigue siendo
  crear o actualizar por `auth0_sub`. Flask usa `INSERT ... ON CONFLICT ...
  DO UPDATE ... RETURNING`, dentro de la transacción del servicio; Django usa
  `update_or_create`. La unicidad de `auth0_sub` evita duplicados concurrentes.
  No se usa correo para relacionar identidades. El repositorio Flask devuelve
  una fila con atributos; Django devuelve un objeto User. El serializador
  funciona con ambos sin depender de ninguno de sus ORM.
- `shared_auth` se reemplaza por `common/auth`. Las funciones compartidas
  siguen el estilo del docente y evitan duplicar JWT, Bearer, permisos y UserInfo.
  No hay dependencia de Flask, Django, servicios ni repositorios en ese paquete.
  Se conserva un decorador por framework para acceder a `g` o `request`.
- Los errores se traducen en los `api/errors.py` existentes. En Django el
  parámetro del handler ahora se llama `error`. Se conservan los estados HTTP,
  el contrato de errores y `WWW-Authenticate: Bearer` en respuestas 401.
- `requires_auth()` obtiene Bearer, verifica RS256/JWKS, emisor, audiencia,
  expiración y sub; `requires_auth("read:orders", "update:orders")` exige
  todos esos permisos en el payload validado. El payload se verifica una sola
  vez por solicitud y se pasa a la vista. No hay autorización por nombre de rol.
- El cliente JWKS se reutiliza por dominio con `lru_cache`; PyJWT conserva el
  conjunto de claves durante 300 segundos. No se crean clientes en módulos
  adaptadores de cada backend.
- El modelo Django declara BigAutoField, el esquema explícito
  `db_table = 'content"."users'`, verbose_name, verbose_name_plural y `__str__`.
  Se conserva BIGINT por la especificación. Solo hay un modelo de dominio:
  no se introduce una clase base abstracta sin campos compartidos que reutilizar.
- `management/commands/ensure_schema.py` ya pertenecía a SPEC-000 y se conserva:
  registra `manage.py ensure_schema` para crear `content` antes de `migrate`,
  incluida la creación del registro `django_migrations`. No es lógica comercial.
- En React los componentes llaman a `flaskApi` o `djangoApi`; solo
  `src/api/http.js` usa fetch. `ApiError` conserva message, status y code,
  diferencia errores de red y respuestas inválidas, y preserva AbortError.
  El proveedor de sesión muestra el mensaje de ApiError cuando corresponde.
- El CSS base se limita a fuente, colores y reglas globales. Las páginas y
  componentes importan sus estilos separados, con BEM. Button comparte los
  estilos de los botones. Se extrae NotFoundPage sin cambiar su finalidad.

No se añadieron dependencias, variables de entorno ni funcionalidades comerciales.
No se modificaron `.env`, credenciales ni configuración externa de Auth0.

## Archivos creados, eliminados y modificados

| Grupo | Archivos |
|---|---|
| Común | Se mueve `shared_auth/{__init__,errors,decorators,tokens,profile}.py` a `common/auth/`; nuevos `common/__init__.py` y `common/serializers.py` |
| Flask | `Dockerfile`, `app/__init__.py`, `app/extensions.py`, `app/models/__init__.py`, `app/api/{auth,errors,health}.py`, `app/auth/{__init__,decorators}.py`, `app/services/{identity,health}.py`, `app/repositories/users.py`, `tests/test_auth.py` |
| Django | `Dockerfile`, `core/models.py`, `core/migrations/0002_explicit_user_schema.py`, `core/api/{auth,errors,health}.py`, `core/auth/{__init__,decorators}.py`, `core/services/{identity,health}.py`, `core/repositories/users.py`, `tests/{test_auth,test_database}.py` |
| Eliminados | `app/auth/{tokens,handlers}.py`, `core/auth/{tokens,handlers}.py`, `frontend/src/styles.css` |
| React API | Nuevo `src/api/ApiError.js`; modificados `src/api/{http.js,http.test.js}` y `src/auth/SessionProvider.jsx` |
| React estilos | Nuevos `src/styles/base.css`, `src/auth/AuthState.css`, `src/components/{Button.jsx,Button.css,ConnectionStatus.css,SessionNavigation.css}`, `src/pages/{HomePage.css,RolePage.css,NotFoundPage.jsx,NotFoundPage.css}` |
| React imports/uso | `src/{App,main}.jsx`, `src/auth/{AuthProvider,RequireRole}.jsx`, `src/auth/roles.js`, `src/components/{ConnectionStatus,SessionNavigation}.jsx`, `src/pages/{HomePage,RolePage}.jsx` |
| Pruebas comunes | `test_support/auth.py`, `tests/integration/test_shared_token.py` |
| Documentación | README, ADR-001 y este informe |

## Migración

Django generó `0002_explicit_user_schema` con AlterModelOptions, AlterField y
AlterModelTable. La tabla ya existía físicamente en `content` y el id ya era
BIGINT. Se agruparon las operaciones dentro de SeparateDatabaseAndState, solo
en state_operations, para actualizar los metadatos sin renombrar la tabla
a su mismo nombre ni modificar datos. Se conserva `0001_initial` sin cambios.

La nueva migración se aplicó al levantar Compose. `sqlmigrate core 0002` muestra
una operación no-op; `makemigrations --check --dry-run` no detecta diferencias.
La prueba nueva cambia search_path a public dentro de una transacción y crea/
consulta User correctamente: el mapeo depende explícitamente de content.users.

## Comandos y resultados reales

Ejecutados desde la raíz del repositorio. Los comandos con `${PWD}` son PowerShell.

```powershell
docker compose build django flask
docker compose run --rm --no-deps --volume "${PWD}/backend-django/core/migrations:/app/core/migrations" django python manage.py makemigrations core --name explicit_user_schema
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose run --rm --no-deps --volume "${PWD}/frontend/src:/app/src:ro" frontend npm test -- --run
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose run --rm --no-deps --volume "${PWD}/frontend/src:/app/src:ro" frontend npm run build
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py sqlmigrate core 0002
docker compose exec -T django python manage.py showmigrations core
docker compose ps
git diff --check
```

| Verificación | Resultado |
|---|---|
| Flask | 44 aprobadas |
| Django | 46 aprobadas |
| React | 26 aprobadas; incluye 9 del cliente HTTP |
| Integración cruzada | 1 aprobada: mismo token, identidad compartida y concurrencia |
| Total | 117 pruebas aprobadas; ninguna fallida |
| Compilación Vite | Correcta; aviso de bundle de 515,26 kB sin comprimir |
| Django check | Sin incidencias |
| Migraciones | 0001 y 0002 aplicadas; sin diferencias de modelos |
| Compose | PostgreSQL, Django, Flask y React healthy |
| Navegador | Página pública con estilos correctos; Flask y Django muestran conexión exitosa y PostgreSQL disponible |
| Revisión Git | `git diff --check` sin errores de formato |
| Secretos locales | Cero coincidencias de contraseñas, secretos y tokens del .env en archivos candidatos a Git |

Las suites usan PostgreSQL y claves RSA de prueba. No necesitan cuentas reales
de Auth0. La instalación de requisitos de integración ocurre en un contenedor
temporal; no agrega dependencias al proyecto. Las ejecuciones no tuvieron fallos
de pruebas. El primer acceso a Docker sin elevación fue rechazado por permisos
de la tubería de Docker Desktop; se repitió con la autorización correspondiente.

## Criterios y pendientes

Se verificaron las correcciones solicitadas: nombre error, serialización
centralizada, servicios sin JSON, persistencia concurrente, esquema explícito,
menos adaptadores, código de aplicación sin comentarios dispersos, API React
con ApiError y CSS separado con BEM. No hay tablas ni campos adicionales.

Se conservan CA-05 a CA-13, CA-18 a CA-20 de SPEC-001 verificados automáticamente.
CA-14 a CA-17 están cubiertos por pruebas React y siguen pendientes de su
comprobación con cuentas reales. CA-01 a CA-04 mantienen pendiente la prueba
real de los tres métodos de login y logout. La propiedad de pedidos y
prescripciones corresponde a especificaciones futuras.

El bloqueo observado anteriormente fue de Auth0 antes de entregar un token a
las API: `Client … is not authorized to access resource server …`. En el dashboard
se debe comprobar tenant, Client ID de la SPA e Identifier de la API/audience,
y autorizar el acceso delegado de esa SPA a la API según las instrucciones de
README. También revisar RBAC, inclusión de permissions, Action de roles,
conexiones y URLs de callback/logout/origen. Esta revisión no volvió a intentar
un login real ni modificó el dashboard: no demuestra que el bloqueo haya cambiado.

Los cambios se conservan en commits locales pequeños para revisión, sin push,
PR nuevo ni cambios en main.

Commits de implementación:

- `2afea4c`: modelo User, migración y prueba del esquema explícito.
- `fbc65d2`: serializadores, servicios y simplificación de autenticación.
- `18a07f6`: ApiError, cliente HTTP y pruebas.
- `de3ec29`: CSS BEM por componente y página.

README, ADR y este informe se guardan en un commit documental independiente.
