# Configuración de Auth0 y usuarios de demostración

Comandos desde la raíz del repositorio. Esta guía reúne el detalle que antes estaba en el README principal.

## Auth0: configuración manual

Configurar una aplicación de tipo **Single Page Application** y una API con
algoritmo **RS256**. El Identifier de esa API será la audiencia usada por Flask,
Django y React. Completar las siete variables `AUTH0_*` y `VITE_AUTH0_*` de la
plantilla y reconstruir los servicios. Se conservaron los valores reales locales.

En la SPA, registrar `http://localhost` y `http://127.0.0.1` en
**Allowed Callback URLs**, **Allowed Logout URLs** y **Allowed Web Origins**,
y guardar los cambios. El callback y el retorno del logout usan
`window.location.origin`: el navegador omite el puerto HTTP predeterminado 80.
Los dos nombres son orígenes diferentes y deben autorizarse por separado si se
usan ambos. Verificar que se edite la aplicación cuyo Client ID coincide con
`VITE_AUTH0_CLIENT_ID`. Un `Callback URL mismatch` se corrige autorizando el
`redirect_uri` exacto, sin cambiar el proveedor ni los permisos.

Verificación local del 16/12/2026: desde ambos orígenes, Chrome envió el callback
esperado a la aplicación configurada y alcanzó el formulario de Auth0 sin error
de callback. No se introdujeron credenciales; esta comprobación no acredita un
inicio de sesión completo ni una autorización de API con una cuenta real.

En la API, habilitar **RBAC** y **Add Permissions in the Access Token**. Si se usa
autorización por aplicación, autorizar expresamente la SPA en **Application
Access → User-Delegated Access**, revisando los permisos permitidos para ella.
Este acceso de la aplicación no sustituye los permisos asignados al usuario.
No se requiere un flujo Client Credentials ni un Client Secret en React.

**Bloqueo observado en la verificación:** Auth0 devuelve `invalid_request` con
el mensaje `Client … is not authorized to access resource server …`. Revisar que
Client ID y API Identifier correspondan al mismo tenant y conceder manualmente
el acceso delegado de esa SPA a esa API. No se modificó la configuración externa.
Referencia: [políticas de acceso de aplicaciones a API](https://auth0.com/blog/developers-guide-api-access-policies-auth0/).

Para corregir ese error en el dashboard:

1. En **Applications → Applications**, seleccionar la SPA. Su Client ID debe
   coincidir con `VITE_AUTH0_CLIENT_ID`, y su tipo debe ser Single Page Application.
2. En **Applications → APIs**, seleccionar la API. Su **Identifier** debe coincidir
   exactamente con `AUTH0_AUDIENCE` y `VITE_AUTH0_AUDIENCE`. La audiencia es el
   Identifier de la API; los callback y logout utilizan el origen del frontend.
3. En **Settings → Application Access Policy**, revisar **User-Delegated Access**.
   Para conceder acceso explícito a la SPA, utilizar **Per-app authorization**.
4. En **Application Access**, localizar esa SPA y usar **Edit** para conceder
   **User-Delegated Access**, seleccionando los permisos de API que necesite la
   aplicación. Guardar la configuración.
5. Verificar **Enable RBAC** y **Add Permissions in the Access Token**, los roles
   del usuario y la Action que se muestra debajo. Volver a pulsar Iniciar sesión.

No pude inspeccionar los valores internos de ese dashboard; el error observado
confirma el rechazo de la combinación SPA/API, pero no identifica por sí solo
cuál de sus ajustes está pendiente. Las pruebas RSA locales validan el código y
no sustituyen esta autorización del tenant. No se cambió ningún ajuste externo.

Habilitar para la SPA las conexiones de usuario/contraseña, Google y GitHub.
Las credenciales de proveedores sociales se configuran manualmente en Auth0.
No se incluyen en este repositorio ni se solicitan desde formularios propios.

Crear en Auth0 los roles `ADMIN`, `RECEPTIONIST`, `OPTOMETRIST` y `CUSTOMER`.
Configurar allí los permisos `accion:recurso` que correspondan a cada rol; no hay
un diccionario local de asignaciones ni acceso implícito para ADMIN.

Crear y desplegar manualmente una Action Post Login y añadirla al flujo Login
para incluir los roles en Access Token e ID Token. Ajustar el claim si se cambia
`AUTH0_ROLES_CLAIM`; debe coincidir con `VITE_AUTH0_ROLES_CLAIM`:

```javascript
exports.onExecutePostLogin = async (event, api) => {
  const claim = 'https://api.optica-rio.com/roles';
  const roles = event.authorization?.roles || [];
  api.accessToken.setCustomClaim(claim, roles);
  api.idToken.setCustomClaim(claim, roles);
};
```

El SDK oficial `@auth0/auth0-react==2.31.0` usa Authorization Code con PKCE,
Universal Login y caché de tokens en memoria. Al recuperar la sesión, obtiene un
Access Token y consulta `/api/auth/me` en ambas API con ese mismo valor. No se
guardan manualmente tokens en localStorage ni se envía el ID Token a las API.
Los roles del usuario autenticado del SDK controlan la navegación; cada backend
autoriza las solicitudes mediante `permissions` del Access Token validado.

Si faltan datos personales en el Access Token, `/auth/me` consulta UserInfo,
comprueba que su `sub` coincida y sincroniza nombre/correo. Se solicitan los scopes
`openid profile email`; un correo ausente se guarda como NULL. Un perfil que no
proporcione nombre ni nickname no se inventa y devuelve error de identidad.
Los demás endpoints privados no consultan UserInfo ni el ORM desde el decorador.

## Uso de requires_auth y rutas por rol

En Flask, importar `requires_auth` desde `app.auth`; colocar el decorador
debajo del registro de la ruta en el Blueprint. En Django, importarlo desde
`core.auth` y colocarlo debajo de `@api_view([...])`:

```python
@requires_auth()                           # Solo autenticación
@requires_auth("read:orders")              # Un permiso
@requires_auth("read:orders", "update:orders")  # Todos los permisos
```

Los ejemplos son alternativas de uso; normalmente se aplica un decorador por
endpoint. Flask prepara `g.auth0` y Django `request.auth0`, con el token y el
payload verificado. `payload["sub"]` queda disponible para futuras reglas de
propiedad. La validación compartida comprueba Bearer, RS256, JWKS, emisor,
audiencia, expiración y `sub`, con caché JWKS de cinco minutos por proceso.
No confía en roles o permisos enviados desde el navegador. Un permiso ausente
produce 403; un token ausente/inválido produce 401 con `WWW-Authenticate: Bearer`.
Si Auth0/JWKS/UserInfo no está disponible se devuelve 503 sin detalles internos.

La organización sigue el ejemplo del docente:

```text
app/auth/ (Flask) o core/auth/ (Django)
  __init__.py     exporta AuthError y las funciones de autenticación
  decorators.py  get_token_auth_header → verify_decode_jwt → check_permissions
app/api/error_handlers.py o core/api/errors.py
                 traduce excepciones a estado HTTP y cabeceras
common/auth/
  errors.py      AuthError(error, status_code)
  decorators.py  extracción Bearer y comprobación de un permiso
  tokens.py      verificación JWT/JWKS común
  profile.py     datos confiables de claims o UserInfo
common/serializers.py
                 usuario, perfil, salud y errores a diccionarios de respuesta
```

En las vistas el payload se recibe explícitamente:

```python
# Flask: debajo del decorador de ruta del Blueprint
@requires_auth("read:orders")
def example(payload):
    ...

# Django: debajo de @api_view([...])
@requires_auth("read:orders")
def example(request, payload):
    ...
```

Se pasa como argumento nombrado para conservar los argumentos de ruta y admitir
decoradores anidados sin duplicarlo. `AuthError` conserva `error` (code y
description) y `status_code`; el handler mantiene el contrato externo `error.code`
y `error.message`. Una lista de permisos ausente se trata como vacía según SPEC-001,
en lugar de devolver el 400 del ejemplo monolítico del docente.

Los servicios `sync_user(auth0_sub, full_name, email)` solo coordinan la identidad
local y su transacción. Los repositorios solo hacen persistencia. UserInfo y la
validación JWT permanecen en autenticación. Se conserva React/PKCE y la cabecera
Bearer porque el frontend está separado; no se incorporan Authlib, callbacks
Flask, cookies con tokens ni un Client Secret de aplicación web regular.

`common/auth` reemplaza `shared_auth` y conserva una sola implementación de
validación JWT, lectura Bearer, permisos y UserInfo. No depende de Flask, Django
ni los ORM. Se eliminaron los adaptadores `auth/tokens.py` y `auth/handlers.py`
que solo reenviaban llamadas; los decoradores conservan las diferencias entre
`flask.g` y la solicitud Django. El cliente JWKS se reutiliza por dominio, y
PyJWT conserva las claves durante 300 segundos.

Las cuatro interfaces iniciales están en `/administrador`, `/recepcionista`,
`/optometrista` y `/cliente`. Un componente común contempla carga, inicio de
sesión, error de perfil, acceso denegado y permitido. Los usuarios con varios
roles ven sus interfaces; sin roles no tienen acceso a ellas. La página `/`
permanece pública. Son páginas iniciales sin dashboards ni operaciones comerciales.

Logout usa el SDK, elimina inmediatamente el perfil de React, aborta solicitudes
y descarta respuestas de una sesión anterior antes de regresar al origen público.
Las reglas de propiedad de pedidos y prescripciones quedan para sus futuras HU.

## Usuarios de demostración y pruebas manuales

Crear manualmente usuarios de demostración en Auth0, sin guardar sus contraseñas
en Git: uno por rol, uno con varios roles y uno sin roles. Asignar explícitamente
los permisos necesarios desde Auth0. No se generan usuarios ni permisos masivos.

Después de resolver el bloqueo externo, ejecutar esta comprobación para cada
método: usuario/contraseña, Google y GitHub:

1. Abrir la página pública y pulsar Iniciar sesión. Completar Universal Login.
2. Comprobar ambos `/api/auth/me` en la pestaña Network: 200 y la misma identidad.
   No copiar tokens a archivos ni incluirlos en capturas de la defensa.
3. Recargar y confirmar recuperación de sesión y perfil. Navegar solo a las
   interfaces de los roles asignados; probar también una ruta sin rol y varios roles.
4. Cerrar sesión, confirmar la página pública sin datos anteriores y probar el
   botón Atrás. Cerrar sesión mientras se retrasa una respuesta de perfil para
   comprobar que no reaparezca información del usuario anterior.
5. Iniciar sesión con otra cuenta y comprobar que no se conservan nombre, roles
   o información de la cuenta anterior. Verificar correo opcional en GitHub.

Resultado automatizado de SPEC-001: **44 pruebas Flask, 46 Django, 26 React y
1 prueba cruzada aprobadas**. Compilación y Compose correctos. Vite informa un
aviso de tamaño del bundle tras incorporar el SDK; no impide compilar. Los flujos
reales anteriores están **pendientes** por la autorización externa de la SPA.
Ver [ADR-001](../adr/ADR-001-auth0-rbac.md) e
[informe SPEC-001](../verification/SPEC-001.md).
La adaptación al estilo del docente y sus pruebas se detallan en el
[informe de correcciones de autenticación](../verification/SPEC-001-auth-style.md).
La revisión posterior de capas, modelos y frontend se detalla en el
[informe de separación de responsabilidades](../verification/SPEC-001-layering-corrections.md).

