# ADR-001 — Auth0 compartido y autorización mediante permisos

Fecha: 14/12/2026. Estado: decisión implementada; pruebas de login real pendientes.
Trazabilidad: SPEC-001, HU-71 y HU-73.

## Contexto

Flask y Django comparten PostgreSQL y el frontend React. La identidad y los
permisos deben ser consistentes sin almacenar credenciales ni mantener tablas
locales de roles/permisos. La interfaz exigida es `@requires_auth(*permissions)`.

## Decisión

- Usar una aplicación SPA y una API Auth0, con el mismo dominio/emisor y audiencia
  en ambos backends. React usa el SDK oficial y Authorization Code con PKCE.
- Validar Access Tokens RS256 mediante PyJWT y las claves JWKS de Auth0. El
  módulo funcional `common/auth/tokens.py` centraliza esta validación para
  evitar dos implementaciones distintas de las comprobaciones criptográficas.
- Cada backend implementa su propio adaptador HTTP `requires_auth`, con
  `functools.wraps`. Sin argumentos exige autenticación; con argumentos exige
  todos los permisos del claim `permissions`. La ausencia del claim significa
  lista vacía; una colección malformada invalida el token.
- Mantener separado el decorador del servicio, repositorio y modelo de identidad.
  El decorador solo prepara contexto de solicitud y autoriza; no consulta ORM ni
  UserInfo. Un decorador anidado reutiliza el token ya validado en esa solicitud.
- Seguir el estilo del docente con `AuthError(error, status_code)`,
  `get_token_auth_header`, `verify_decode_jwt`, `check_permissions` y
  `requires_auth`. Las carpetas `app/auth` y `core/auth` contienen los decoradores;
  `common/auth` reúne JWT, permisos, Bearer y UserInfo. `app/api/error_handlers.py`
  en Flask y `core/api/errors.py` en Django conservan los handlers. Las vistas
  reciben el payload explícitamente; la adaptación
  Django conserva request como primer argumento. Las funciones compartidas evitan
  duplicar la criptografía y no requieren un objeto validador en los servicios.
- Mantener UserInfo en `common/auth/profile.py`. Los servicios solo sincronizan
  datos confiables ya obtenidos; los repositorios reciben sub, nombre y correo.
- Usar caché JWKS de 300 segundos por proceso y configuración. La biblioteca
  resuelve la clave por `kid` y renueva las claves cuando corresponde; la firma
  siempre se verifica con el algoritmo RS256 fijado por la aplicación.
- Diferenciar 401 con `WWW-Authenticate: Bearer`, 403 por permisos insuficientes
  y 503 por indisponibilidad del proveedor. Conservar el formato JSON centralizado.
- Mantener las sesiones de Django Admin y su protección predeterminada. DRF no
  usa esas sesiones para autorizar las API; estas exigen el Access Token.
- Django crea `content.users` mediante `core/0001_initial`. Flask solamente
  mapea la tabla. El `auth0_sub` único identifica al usuario; no se vincula por
  email. El upsert de PostgreSQL y `update_or_create` evitan duplicados concurrentes.
- `/api/auth/me` sincroniza la identidad desde claims firmados o UserInfo con
  coincidencia de `sub`; los roles/permisos retornados provienen del Access Token.
  Solo se persisten id, sub, nombre y correo opcional.
- Los roles del ID Token procesado por el SDK determinan las interfaces React.
  Los permisos de los endpoints siempre se verifican en el Access Token del
  backend. Una Action manual agrega el mismo claim de roles a ambos tokens.
- React envía un único Access Token a los dos clientes HTTP; conserva los tokens
  solo en la caché en memoria del SDK. Logout invalida las respuestas pendientes,
  aborta solicitudes y elimina el perfil antes de redirigir a la página pública.

## Consecuencias

No se requieren un servidor de identidad propio, sesiones API locales, tablas de
permisos, Management API ni Client Secret en React. Un rol ADMIN no concede
permisos automáticamente. Un usuario sin roles puede autenticarse y consultar
su identidad, pero no entra a las interfaces protegidas.

El módulo compartido requiere contexto Docker de la raíz para ambos backends;
el `.dockerignore` común excluye secretos y entornos virtuales. Los tests y las
claves efímeras se mantienen separados del módulo de seguridad.

La configuración externa de Auth0 es manual. La prueba real detectó que la SPA
no está autorizada para la API configurada; no se alteró esa política. Hasta
resolverla no se dan por verificados los tres login ni el logout real. Las reglas
de propiedad se incorporarán cuando existan pedidos y prescripciones.

## Referencias

Actualización del 16/12/2026: la propiedad de pedidos y prescripciones ya está
implementada en los servicios del portal; ver [contrato](../api/customer-portal.md)
y [pruebas](../../backend-flask/tests/test_customer_portal.py). La referencia
anterior a su incorporación futura corresponde al incremento original.
La descarga JWKS conserva caché de 300 segundos y reintenta una vez exclusivamente
un fallo de conexión, con timeout de tres segundos por intento. La indisponibilidad
persistente responde 503; no se omite la verificación criptográfica ni se autoriza
por roles locales. Esta corrección no acredita por sí sola los tres login reales.

- [Auth0 React Quickstart](https://auth0.com/docs/quickstart/spa/react).
- [Validación de Access Tokens](https://auth0.com/docs/secure/tokens/access-tokens/validate-access-tokens).
- [PyJWT y JWKS](https://pyjwt.readthedocs.io/en/stable/api.html).
- [Acceso de aplicaciones a API](https://auth0.com/blog/developers-guide-api-access-policies-auth0/).
