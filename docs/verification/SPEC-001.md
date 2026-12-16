# Verificación SPEC-001 — HU-71 y HU-73

Fecha local: 14/12/2026. Rama: `feature/spec-001-authentication-authorization`.
Estado: implementación y pruebas automatizadas completadas; verificación del
login/logout real bloqueada por configuración externa de Auth0.

Este informe registra la implementación inicial. La reorganización posterior
según el ejemplo del docente se documenta en
[SPEC-001-auth-style.md](SPEC-001-auth-style.md).

## Control de versiones e inspección previa

Se revisaron `AGENTS.md`, ambas especificaciones, los informes de SPEC-000,
la configuración por componentes, los dos backends, Docker y los clientes React.
La infraestructura y sus correcciones ya estaban en doce commits publicados.
Se creó el [PR borrador #78 de SPEC-000 a main](https://github.com/agustinmend/AplicacionesWebFinal/pull/78)
con una explicación breve, sin push ni merge.

Después se creó esta rama desde la infraestructura existente, conservando los
cambios pendientes del usuario: `.gitignore`, reglas nuevas de `AGENTS.md`,
traslado de SPEC-000 a `docs/specs/` y SPEC-001. Se registraron en el commit
independiente `495e878`. El `.env` real no se modificó ni se versionó. Se comprobó
sin imprimir valores que emisor, audiencia y claim de roles coinciden entre los
tres servicios. No se modificaron reglas comerciales ni la configuración de Auth0.

## Archivos creados y modificados

| Área | Creados |
|---|---|
| Seguridad común | `shared_auth/__init__.py`, `shared_auth/auth0.py`, `.dockerignore` |
| Flask | `app/api/auth.py`, `app/models/user.py`, `app/repositories/users.py`, `app/services/identity.py`, `tests/test_auth.py` |
| Django | `core/api/auth.py`, `core/repositories/users.py`, `core/services/identity.py`, `core/migrations/0001_initial.py`, `tests/test_auth.py` |
| React | `src/auth/{AuthProvider,SessionProvider,RequireRole}.jsx`, `src/auth/roles.js`, `src/auth/{SessionProvider,RequireRole}.test.jsx`, `src/components/SessionNavigation.jsx`, `src/pages/RolePage.jsx` |
| Pruebas comunes | `test_support/{__init__,auth}.py`, `tests/integration/{conftest,test_shared_token}.py`, `tests/integration/requirements.txt` |
| Documentación | `docs/adr/ADR-001-auth0-rbac.md`, este informe |

En las filas Flask, Django y React las rutas son relativas a sus respectivos
directorios `backend-flask/`, `backend-django/` y `frontend/`.

| Área | Modificados |
|---|---|
| Flask | `Dockerfile`, `requirements.txt`, `pytest.ini`, `app/{__init__,config}.py`, `app/api/errors.py`, `tests/{conftest,test_database}.py` |
| Django | `Dockerfile`, `requirements.txt`, `pytest.ini`, `config/{settings,urls}.py`, `core/models.py`, `core/api/errors.py`, `tests/{conftest,test_database}.py` |
| React | `package.json`, `package-lock.json`, `src/{App,main}.jsx`, `src/api/{http,flask,django,http.test}.js`, `src/styles.css` |
| Integración y documentación | `.env.example`, `docker-compose.yml`, `README.md` |

Se eliminaron los `.dockerignore` internos de los backends al trasladar su
contexto de construcción a la raíz. El frontend conserva su propio contexto.

## Decorador y flujo de seguridad

Cada backend ofrece `requires_auth(*permissions)` con `functools.wraps`:

- Sin argumentos exige un Access Token válido; no exige roles ni permisos.
- Con un permiso exige que exista en `permissions` del token validado.
- Con varios exige todos. ADMIN no recibe accesos implícitos.
- La cabecera debe ser `Authorization: Bearer ...`. No se usan datos del cuerpo
  para obtener permisos, roles o identidad.
- La firma, RS256, `iss`, `aud`, `exp` y `sub` se validan en el módulo común.
  Las claves se descargan desde JWKS y se mantienen en caché durante 300 segundos.
- El contexto se guarda en `g.auth0` o `request.auth0`. Si se aplican decoradores
  anidados, la misma solicitud no vuelve a validar el token.
- Los decoradores no consultan ORM ni UserInfo. Los errores se traducen mediante
  los manejadores centralizados: 401 con `WWW-Authenticate: Bearer`, 403 por
  falta de permisos y 503 si el proveedor no está disponible.
- Los ID Tokens con audiencia de la SPA se rechazan en las API. React usa los
  roles del ID Token procesado por el SDK únicamente para navegación.

El SDK oficial realiza Universal Login con Authorization Code y PKCE. Al iniciar
o recuperar sesión obtiene una vez el Access Token y lo entrega a ambos clientes
HTTP para consultar `/api/auth/me`. Cada API sincroniza el mismo `sub` y devuelve
el perfil local con roles/permisos del Access Token. Si faltan datos personales,
se consulta UserInfo únicamente en ese flujo y se exige la coincidencia de `sub`.
El correo ausente permanece NULL. No se vinculan cuentas por correo.

React ofrece cuatro rutas mediante una página y protección reutilizables. El
usuario con varios roles accede a esas interfaces; el usuario sin roles conserva
la página pública. Logout limpia inmediatamente el perfil, aborta solicitudes e
invalida su generación, evitando que una respuesta o token tardío restaure datos.
No hay almacenamiento manual de tokens ni modificación de roles/permisos locales.

## Migración y dependencias

`core/0001_initial.py`, generada con `manage.py makemigrations core`, crea solo
`content.users`. Tiene PK BIGINT, `auth0_sub` VARCHAR(255) UNIQUE NOT NULL,
`full_name` VARCHAR(150) NOT NULL y `email` VARCHAR(255) nullable. Django aplica la
migración al arrancar; `showmigrations core` la muestra aplicada y no hay cambios
ni migraciones pendientes. SQLAlchemy únicamente mapea la tabla.

Flask usa `INSERT ... ON CONFLICT ... DO UPDATE` dentro de una transacción.
Django usa `update_or_create` con la unicidad del sub. Las pruebas concurrentes
comprueban que ambos conservan una sola identidad. No se crean tablas de roles,
permisos ni clientes, ni se almacenan tokens o contraseñas.

| Dependencia nueva | Justificación |
|---|---|
| `PyJWT[crypto]==2.15.1` | Validación JWT/JWKS RS256 mantenida |
| `cryptography==51.0.1` | Operaciones RSA requeridas por PyJWT; claves efímeras de prueba |
| `cffi==2.1.1`, `pycparser==3.12` | Dependencias transitivas de cryptography, fijadas para reproducibilidad |
| `@auth0/auth0-react==2.31.0` | SDK oficial para Universal Login, PKCE y sesión en memoria |

No se añadieron bibliotecas de autorización por rol, requests, SDK de Management
API ni dependencias distintas de Flask/Django en los contenedores permanentes.
El test cruzado instala las dependencias de ambos solo en un contenedor temporal.

## Comandos ejecutados y resultados reales

Inspección: `git status --short`, `git branch --show-current`, `git log`,
`git branch -avv`, `git remote -v`, `rg --files`, búsquedas con `rg`, lecturas
de instrucciones/código/especificaciones y `git diff`. Se consultó la versión del
SDK mediante `npm view @auth0/auth0-react version peerDependencies --json` y se
generó el lockfile con `npm install --package-lock-only --ignore-scripts`.

Preparación: creación del PR por la API GitHub con el gestor Git de credenciales
existente, sin mostrar credenciales; `git switch -c
feature/spec-001-authentication-authorization`, commits pequeños y construcción
inicial `docker compose build django flask`. No hubo push de esta rama.

La migración se generó con `docker compose run --rm --no-deps --volume
<backend-django/core/migrations>:/app/core/migrations django python manage.py
makemigrations core`. La ruta de montaje corresponde al checkout local y no
forma parte de la configuración de Compose.

| Comando o comprobación | Resultado |
|---|---|
| `docker compose up --build -d --wait` | Cuatro servicios saludables; migración aplicada |
| `docker compose exec -T flask pytest -q` | **42 passed** |
| `docker compose exec -T django pytest -q` | **43 passed** |
| `npm test` en contenedor frontend con el `src` actual montado | **22 passed**, cuatro archivos |
| Prueba cruzada con los requisitos de `tests/integration/requirements.txt` | **1 passed** |
| `docker compose exec -T frontend npm run build` | Compilación correcta, 53 módulos |
| `docker compose exec -T frontend npm audit` | 0 vulnerabilidades |
| `docker compose exec -T django python manage.py check` | Sin errores |
| `docker compose exec -T django python manage.py makemigrations --check --dry-run` | No changes detected |
| `docker compose exec -T django python manage.py migrate --check` | Sin pendientes |
| `docker compose exec -T django python manage.py showmigrations core` | `[X] 0001_initial` |
| `pip check` en ambos backends | Sin dependencias incompatibles |
| `docker compose ps` | Los cuatro servicios healthy |
| HTTP desde el anfitrión | Health 200; perfil sin token o con JWT malformado 401 en ambas API, CORS y WWW-Authenticate correctos |
| Inspección de PostgreSQL | Cuatro columnas esperadas; cero identidades de prueba restantes |
| Revisión de variables Compose, sin imprimir valores | Dominio, audiencia y claim de roles coinciden entre los tres servicios |

Las claves RSA se generan en memoria. Se sustituye la descarga JWKS por una
respuesta de prueba, conservando la selección de claves, caché y verificación
criptográfica real. Se prueban token ausente/malformado/expirado, firma/algoritmo/
emisor/audiencia incorrectos, claims obligatorios, permisos malformados o ausentes,
todos los permisos, cuerpo no confiable, varias funciones/roles, validación una
vez por solicitud, UserInfo/sub, idempotencia y concurrencia. Django además
verifica que una sesión Admin no dé acceso a la API y siga autorizando al Admin.

La prueba cruzada usa un único token y ambos adaptadores HTTP sobre una base
aislada. Sus ocho solicitudes concurrentes alternadas conservan el mismo id.
El comando reproducible completo está en README. Las pruebas de React cubren
roles, carga, errores, reintentos, token compartido y respuestas anteriores al logout.

## Incidencias y verificación manual

La primera ejecución React tuvo **1 fallo y 20 aprobadas**: la tabla parametrizada
expandía la lista de roles vacía como ningún argumento. Se corrigió para pasar
objetos y se añadió el caso de token pendiente al cerrar sesión. La ejecución
posterior terminó con **22 aprobadas**. No fallaron las suites backend ni la
prueba cruzada. Una inspección SQL desde shell falló por escape de comillas;
se repitió correctamente mediante entrada estándar, sin cambios de código.

Vite emite un aviso porque el bundle con el SDK supera 500 kB sin comprimir. La
compilación termina correctamente; no se añadieron optimizaciones de producción
ajenas al alcance académico de esta especificación.

En el navegador se verificaron la página pública, ambas conexiones y la ruta
privada `/administrador` solicitando login. Al pulsar Iniciar sesión, Auth0 devolvió
**invalid_request: Client … is not authorized to access resource server …**.
Por ello no se completaron login, callback autenticado ni logout real. El frontend
mostró un mensaje de error y mantuvo accesible la página pública. Se restauró
la página pública al terminar y no se modificó Auth0.

## Criterios de aceptación

| Criterio | Estado y evidencia |
|---|---|
| CA-01: usuario/contraseña | Implementado con Universal Login; pendiente de desbloquear configuración y verificar con cuenta real |
| CA-02: Google | Implementado mediante las conexiones de Universal Login; pendiente de verificación manual |
| CA-03: GitHub | Implementado mediante las conexiones de Universal Login; pendiente de verificación manual |
| CA-04: cierre de sesión | Limpieza/SDK verificados automáticamente; logout real pendiente del login |
| CA-05: mismo token | Verificado con exactamente el mismo JWT RSA en la prueba cruzada y las variables reales consistentes |
| CA-06: decorador Flask | Verificado en pruebas de su adaptador HTTP |
| CA-07: decorador Django | Verificado en pruebas DRF |
| CA-08: permisos específicos | Un permiso y varios simultáneos verificados |
| CA-09: permisos del token | Firma real y rechazo de permisos enviados en el cuerpo |
| CA-10: 401 | Token ausente, inválido y expirado; cabecera Bearer verificada |
| CA-11: 403 | Token válido sin uno o todos los permisos exigidos |
| CA-12: users compartida | Migración aplicada y mismo registro desde ambos ORMs |
| CA-13: sincronización | Idempotencia y concurrencia individual/cruzada verificadas |
| CA-14: rutas privadas | Pruebas de estados y navegador sin sesión; flujo autenticado real pendiente |
| CA-15: cuatro interfaces | Cuatro rutas implementadas con página y protección comunes; prueba con roles reales pendiente |
| CA-16: múltiples roles | Verificado en tokens de prueba y componentes React; cuentas reales pendientes |
| CA-17: limpieza al salir | Perfil, solicitudes y token tardío cubiertos en pruebas; comprobación real pendiente |
| CA-18: pruebas | 108 pruebas aprobadas en total |
| CA-19: documentación Auth0 | README y ADR con configuración, usuarios de demo y pruebas manuales |
| CA-20: alcance | Solo identidad users, sin CRUD comercial, roles locales ni Management API |

## Configuración manual y aspectos pendientes

Revisar Client ID, tenant y audiencia y **autorizar el acceso delegado de la SPA a
la API** en Auth0 (Application Access). Revisar RBAC, permissions en Access Token,
las tres conexiones y los orígenes. Añadir los roles al Access Token y al ID Token
con la Action manual documentada en README. No se requiere un Client Secret en
el frontend ni un acceso Machine-to-Machine para este flujo.

Crear manualmente las cuentas de demostración, asignar roles/permisos y ejecutar
la lista del README para los tres métodos, recuperación de sesión, varias cuentas
y logout. No se afirma terminada la definición de SPEC-001 hasta esas verificaciones.
Las comprobaciones de propiedad de pedidos/prescripciones de HU-73 permanecen
pendientes de futuras especificaciones, como exige SPEC-001.

El PR #78 corresponde exclusivamente a SPEC-000. Esta rama conserva los commits
de infraestructura como base mientras ese PR esté pendiente; sus cambios de
SPEC-001 se guardan en commits locales. No se hizo push ni PR de SPEC-001.
