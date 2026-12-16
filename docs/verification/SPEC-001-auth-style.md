# Ajuste de autenticación al ejemplo del docente

Fecha: 14/12/2026. Rama: `feature/spec-001-authentication-authorization`.

## Cambios y responsabilidades

Se revisó `AGENTS.md` y la autenticación existente antes de modificar archivos.
La versión anterior agrupaba JWT, UserInfo y datos personales en `Auth0Validator`
y pasaba ese objeto al servicio de identidad. Era funcional en pruebas, pero
menos directa para explicar que la secuencia de funciones del docente.

Se sustituyó por:

- `AuthError(error, status_code)`, con code y description.
- `get_token_auth_header`, que obtiene el Bearer enviado por React.
- `verify_decode_jwt`, que verifica RS256, claves JWKS, exp, iss, aud y sub.
- `check_permissions`, que comprueba un permiso del payload validado.
- `requires_auth(*permissions)`, que encadena esas funciones y exige todos los
  permisos. Las vistas reciben explícitamente el argumento nombrado `payload`;
  Django conserva `request` primero. El contexto evita verificar dos veces el
  token en una solicitud, incluso con decoradores anidados.
- `handle_auth_error`, que usa el estado del error y conserva JSON y
  `WWW-Authenticate: Bearer` para 401.

Las carpetas de autenticación son `backend-flask/app/auth/` y
`backend-django/core/auth/`, con `__init__.py`, `decorators.py`, `tokens.py` y
`handlers.py`. El módulo compartido se separa en `errors.py`, `decorators.py`,
`tokens.py` y `profile.py`. Se eliminó `shared_auth/auth0.py` y su clase validadora.

UserInfo permanece en autenticación y se invoca únicamente desde el flujo de
perfil. Los servicios reciben `sync_user(auth0_sub, full_name, email)` y coordinan
la persistencia local. Los repositorios reciben esos mismos datos explícitos y
solo ejecutan acceso a datos. El upsert SQLAlchemy y `update_or_create` se
conservan por la idempotencia y concurrencia exigidas; no contienen lógica JWT.

## Adaptaciones necesarias a este proyecto

El ejemplo docente usa Flask con plantillas y sesión. Aquí el frontend es una
SPA React: se conserva el SDK oficial con PKCE y los tokens llegan por cabecera.
No se añadieron OAuth/Authlib ni callbacks/sesiones Flask ni Client Secret.
No se necesitan `current_user` de plantillas ni redirects HTTP desde las API.

La ausencia de permissions equivale a una lista vacía según SPEC-001. Por ello
un token válido sin el permiso recibe 403, en lugar del 400 del ejemplo.
`AuthError` mantiene el formato del docente internamente y el handler conserva
el contrato externo `error.code` y `error.message` del proyecto.

No se cambiaron modelos, migraciones, variables de entorno, frontend ni
dependencias. La configuración por componentes y BEM se conservan.

## Archivos afectados

- Nuevos: `shared_auth/{errors,decorators,tokens,profile}.py` y los cuatro archivos
  de cada una de las dos carpetas auth; este informe.
- Eliminado: `shared_auth/auth0.py`.
- Modificados en Flask: `app/__init__.py`, `app/api/{auth,errors}.py`,
  `app/services/identity.py`, `app/repositories/users.py`, `tests/test_auth.py`.
- Modificados en Django: `core/api/{auth,errors}.py`, `core/services/identity.py`,
  `core/repositories/users.py`, `tests/test_auth.py`.
- Modificados comunes: `shared_auth/__init__.py`, `test_support/auth.py`,
  `tests/integration/test_shared_token.py`, README, ADR-001 e informe SPEC-001.

## Pruebas y comandos

Se ejecutaron inspecciones con `git status`, `git diff`, `rg` y lecturas de código;
`docker compose config --quiet` y `docker compose up --build -d --wait`.

Las suites se ejecutaron con `docker compose run --rm --no-deps --volume
<tests-del-backend>:/app/tests:ro <flask|django> pytest -q`, utilizando las imágenes
reconstruidas y los tests del checkout:

| Verificación | Resultado |
|---|---|
| Flask | **44 passed** |
| Django | **45 passed** |
| Mismo JWT RSA en ambas API y una identidad, con concurrencia | **1 passed** |

La prueba cruzada se ejecutó con el comando reproducible del README, que monta
el checkout de solo lectura y combina las dependencias en un contenedor temporal.
Las pruebas conservan firma RSA real, permisos y caché JWKS. Se añadieron casos
para distinguir claves no disponibles (503) de clave desconocida (401), sin
exponer el error interno. No fallaron las suites ejecutadas.

No se repitieron las pruebas React porque su código no cambió en esta corrección;
su última ejecución documentada tiene 22 pruebas aprobadas. No se generaron
migraciones ni se alteró la configuración externa de Auth0.

## Error anterior y ajuste manual de Auth0

El navegador devolvió `invalid_request` y `Client … is not authorized to access
resource server …` al iniciar sesión. Auth0 rechazó la petición antes de emitir
el Access Token; Flask y Django aún no estaban validando una solicitud privada.
Las pruebas con claves RSA temporales comprueban el código y no la autorización
de la SPA en el tenant real, por lo que pudieron aprobar mientras ese login fallaba.

El error no prueba cuál es el valor actual de cada ajuste del dashboard: no se
inspeccionó ni modificó su configuración. Se documentó en README verificar
Client ID, tenant y API Identifier y conceder **User-Delegated Access** a esa SPA,
usando **Per-app authorization** y su grant de API. Revisar además RBAC, el claim
permissions, los orígenes y la Action de roles antes de repetir el login.

Las pruebas reales de usuario/contraseña, Google, GitHub, recuperación y logout
siguen pendientes hasta que se configure y verifique ese acceso. El cambio de
organización del código no se presenta como solución a una política externa.

Referencia: [políticas de acceso de aplicaciones a API, Auth0](https://auth0.com/blog/developers-guide-api-access-policies-auth0/).
