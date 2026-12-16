# SPEC-001 — Autenticación y autorización mediante Auth0

## 1. Objetivo

Implementar autenticación centralizada mediante Auth0 y autorización mediante permisos RBAC utilizando decoradores personalizados en Flask y Django.

Ambos backends deberán aceptar el mismo Access Token.

La implementación deberá ser sencilla, reutilizable y fácil de explicar durante una defensa académica.

## 2. Historias de usuario

- HU-71: Iniciar y cerrar sesión.
- HU-73: Autorizar funcionalidades según el rol.

## 3. Dependencias

- SPEC-000 completada.
- Infraestructura base funcional.
- PostgreSQL configurado.
- Aplicación React operativa.
- Auth0 configurado con una aplicación SPA y una API compartida.

Respetar la estructura y las decisiones técnicas existentes en el repositorio.

## 4. Autenticación

Utilizar Auth0 Universal Login.

Admitir los siguientes métodos:

- Usuario y contraseña.
- Google.
- GitHub.

Utilizar el SDK oficial de Auth0 para React.

No implementar formularios propios de contraseñas, emisión propia de JWT ni almacenamiento local de credenciales.

Flask y Django deberán utilizar el mismo emisor y audiencia.

Las solicitudes privadas incluirán:

```http
Authorization: Bearer ACCESS_TOKEN
```

## 5. Autorización mediante RBAC

Auth0 será responsable de administrar roles y permisos.

Roles:

- ADMIN
- RECEPTIONIST
- OPTOMETRIST
- CUSTOMER

Un usuario podrá tener múltiples roles.

Los permisos tendrán el formato accion:recurso.

Ejemplos:

- read:products
- create:products
- update:products
- read:orders
- create:orders
- read:own-orders
- read:profits

La autorización de los endpoints deberá utilizar los permisos del claim permissions del Access Token validado.

No implementar diccionarios locales que relacionen roles con permisos.

No utilizar el nombre del rol como mecanismo principal de autorización de endpoints.

Los roles se utilizarán principalmente para determinar las interfaces y navegación de React.

No conceder automáticamente permisos de otros roles al administrador.

## 6. Decorador requires_auth

Implementar un único decorador personalizado denominado requires_auth en ambos backends.

Uso para un endpoint que únicamente requiere autenticación:

```python
@requires_auth()
def endpoint():
    ...
```

Uso para un endpoint que requiere un permiso:

```python
@requires_auth("create:products")
def endpoint():
    ...
```

Uso para un endpoint que requiere múltiples permisos simultáneamente:

```python
@requires_auth("read:products", "read:costs")
def endpoint():
    ...
```

Cuando se indiquen múltiples permisos, todos deberán estar presentes en el token.

El decorador deberá:

1. Obtener el Access Token de la cabecera Authorization.
2. Invocar el mecanismo centralizado de validación JWT.
3. Obtener los permisos del token validado.
4. Comprobar los permisos requeridos.
5. Preparar el contexto del usuario autenticado.
6. Ejecutar el endpoint únicamente si cumple los requisitos.

Utilizar functools.wraps.

No consultar directamente el ORM desde el decorador.

No ejecutar reglas de negocio dentro del decorador.

No validar varias veces el token dentro de una misma solicitud.

Los endpoints públicos no utilizarán este decorador.

No implementar decoradores adicionales de autorización por rol si no son necesarios.

## 7. Validación JWT

Utilizar una biblioteca JWT mantenida, como PyJWT con soporte criptográfico.

Verificar:

- Formato de la cabecera Bearer.
- Firma criptográfica.
- Algoritmo RS256.
- Emisor.
- Audiencia.
- Expiración.
- Identificador sub.

Obtener las claves públicas mediante JWKS de Auth0.

Utilizar un mecanismo de caché para las claves.

No realizar consultas innecesarias a Auth0 durante cada solicitud.

No utilizar información de tokens sin verificar su firma.

No aceptar ID Tokens como credenciales de las API.

No confiar en permisos o roles enviados mediante el cuerpo de la solicitud.

El claim permissions deberá ser una colección válida de permisos. Si no existe, considerar que el usuario no posee permisos.

## 8. Manejo de errores

Utilizar el manejo centralizado de errores establecido en SPEC-000.

- HTTP 401: Token ausente, inválido o expirado.
- HTTP 403: Token válido sin los permisos requeridos.
- HTTP 403: Acceso no autorizado a recursos de otro cliente.

Las respuestas 401 deberán incluir WWW-Authenticate con esquema Bearer.

No exponer información sensible ni trazas internas.

## 9. Integración con Flask

El decorador deberá poder utilizarse directamente sobre endpoints registrados mediante Blueprints.

Ejemplo de uso futuro:

```python
@products_bp.post("/")
@requires_auth("create:products")
def create_product():
    return product_service.create(...)
```

El contexto autenticado podrá almacenarse mediante flask.g.

La validación JWT deberá mantenerse separada del decorador.

## 10. Integración con Django

El decorador deberá poder utilizarse sobre vistas basadas en funciones compatibles con Django REST Framework.

Ejemplo de uso futuro:

```python
@api_view(["GET"])
@requires_auth("read:profits")
def get_profits(request):
    return Response(profit_service.calculate(...))
```

Preparar el contexto autenticado asociado a la solicitud.

Evitar conflictos entre la autenticación predeterminada de Django REST Framework y los decoradores personalizados.

No deshabilitar la seguridad de Django Admin.

No utilizar sesiones de Django Admin como mecanismo alternativo de acceso a las API comerciales.

## 11. Modelo de persistencia

Crear únicamente la tabla users del dominio.

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| auth0_sub | VARCHAR(255) | UNIQUE, NOT NULL |
| full_name | VARCHAR(150) | NOT NULL |
| email | VARCHAR(255) | NULL |

El correo será opcional porque algunos proveedores sociales podrían no proporcionarlo.

Django deberá crear la tabla mediante una migración en el esquema content.

Flask deberá mapear la tabla existente utilizando SQLAlchemy.

No utilizar db.create_all(), Alembic ni Flask-Migrate.

No almacenar contraseñas, roles, permisos, tokens ni refresh tokens.

No crear tablas adicionales de autenticación propias del dominio.

## 12. Sincronización de identidad

Implementar un servicio que registre o actualice la identidad local utilizando el sub del usuario autenticado.

Obtener los datos personales desde claims confiables o desde UserInfo de Auth0, verificando que el sub coincida con el Access Token validado.

No realizar llamadas a UserInfo en cada endpoint privado. Limitar la sincronización al flujo de identificación local o cuando resulte necesaria.

Utilizar una operación idempotente.

Evitar registros duplicados ante solicitudes simultáneas.

No vincular identidades automáticamente por correo electrónico.

No implementar todavía la relación entre usuarios y clientes comerciales.

No inventar correos electrónicos si el proveedor no proporciona uno.

## 13. Endpoints

Implementar o conservar en ambos backends:

| Método | Endpoint | Autorización |
|---|---|---|
| GET | /api/health | Pública |
| GET | /api/auth/me | requires_auth() |

El endpoint de perfil sincronizará la identidad local cuando corresponda.

Respuesta esperada:

```json
{
  "id": 1,
  "full_name": "Usuario de ejemplo",
  "email": "usuario@example.com",
  "roles": ["ADMIN"],
  "permissions": [
    "read:products",
    "create:products"
  ]
}
```

Obtener roles y permisos de información autenticada.

No crear endpoints comerciales ficticios para demostrar permisos.

Los endpoints de prueba podrán registrarse exclusivamente en el entorno de pruebas.

## 14. Autorización por propiedad

Los permisos read:own-orders y read:own-prescriptions no autorizan acceder a recursos de cualquier cliente.

Cuando se implementen pedidos y prescripciones, los servicios deberán comprobar la relación entre el usuario autenticado y el cliente propietario del recurso.

No implementar todavía estas consultas ni crear sus modelos.

Mantener disponible el identificador autenticado para futuras verificaciones de propiedad.

## 15. Frontend React

Integrar el SDK oficial de Auth0.

Implementar:

- Inicio de sesión.
- Cierre de sesión.
- Recuperación de sesión.
- Obtención del Access Token.
- Consulta del perfil local.
- Inclusión del mismo Access Token en los clientes HTTP de Flask y Django.
- Protección de rutas privadas.
- Navegación diferenciada según roles.

Utilizar Authorization Code Flow con PKCE mediante el SDK.

No almacenar manualmente tokens en localStorage.

Utilizar la configuración de callback correspondiente al origen del frontend.

Mantener los clientes HTTP existentes y evitar duplicar su implementación.

## 16. Interfaces por rol

Crear cuatro páginas iniciales sencillas:

- Administrador.
- Recepcionista.
- Optometrista.
- Cliente.

Crear un componente reutilizable de protección de rutas.

La protección de React deberá contemplar carga de sesión, usuario no autenticado, acceso denegado y acceso permitido.

Los usuarios con múltiples roles podrán acceder a las interfaces correspondientes.

Los usuarios sin roles no tendrán acceso a interfaces comerciales protegidas.

Mantener accesible la página pública.

No implementar dashboards ni formularios de negocio todavía.

## 17. Cierre de sesión

Cerrar la sesión mediante el SDK de Auth0.

Limpiar el estado privado del frontend.

Eliminar información del usuario anterior.

Evitar que solicitudes pendientes de una sesión anterior vuelvan a introducir datos privados.

Redirigir a una página pública.

No almacenar manualmente tokens o datos de sesiones anteriores.

## 18. Variables de entorno

Backends:

```env
AUTH0_DOMAIN=
AUTH0_AUDIENCE=
AUTH0_ROLES_CLAIM=https://api.optica-rio.com/roles
```

Frontend:

```env
VITE_AUTH0_DOMAIN=
VITE_AUTH0_CLIENT_ID=
VITE_AUTH0_AUDIENCE=
VITE_AUTH0_ROLES_CLAIM=https://api.optica-rio.com/roles
```

Actualizar .env.example sin introducir credenciales reales.

Integrar estas variables con Docker Compose.

No modificar innecesariamente las variables existentes.

No requerir Client Secret para el frontend.

## 19. Arquitectura por capas

Mantener separadas las siguientes responsabilidades:

- Decorador HTTP.
- Validación JWT.
- Servicio de identidad local.
- Repositorio de usuarios.
- Modelo de persistencia.

Los decoradores pertenecen a la infraestructura de seguridad de la capa de presentación.

Los servicios y repositorios deberán conservar las responsabilidades establecidas en SPEC-000.

Evitar abstracciones adicionales que dificulten la comprensión.

## 20. Pruebas automatizadas

Implementar pruebas en Flask y Django para verificar:

- Acceso público sin token.
- Rechazo de solicitudes privadas sin token.
- Rechazo de tokens malformados.
- Rechazo de tokens expirados.
- Rechazo de firmas incorrectas.
- Rechazo de emisor incorrecto.
- Rechazo de audiencia incorrecta.
- Acceso con token válido.
- Acceso con el permiso requerido.
- Rechazo cuando falta el permiso requerido.
- Rechazo cuando falta uno de varios permisos requeridos.
- Acceso cuando están presentes todos los permisos requeridos.
- Imposibilidad de obtener permisos enviándolos desde el navegador.
- Acceso con permisos procedentes de múltiples roles.
- Sincronización de identidad sin duplicaciones.
- Compatibilidad del mismo token con ambos backends.

Utilizar claves RSA y tokens de prueba.

No depender de cuentas reales de Google o GitHub para ejecutar las pruebas automatizadas.

Documentar pruebas manuales para los tres métodos de inicio de sesión y cierre de sesión.

## 21. Documentación

Actualizar README con:

- Configuración de Auth0.
- Variables de entorno.
- Roles y permisos.
- Uso del decorador requires_auth.
- Procedimiento para ejecutar pruebas.
- Configuración de usuarios de demostración.

Crear un ADR que documente:

- Auth0 como proveedor compartido.
- Una audiencia para ambos backends.
- Autorización mediante permisos RBAC.
- Uso de decoradores personalizados.

Conservar la trazabilidad con HU-71 y HU-73.

## 22. Fuera de alcance

- CRUD de usuarios, roles o permisos.
- Asignación automática de roles.
- Management API de Auth0.
- Vinculación automática de identidades.
- Emisión propia de JWT.
- Formularios propios de contraseñas.
- Modelos de clientes, productos, pedidos o prescripciones.
- Reglas de negocio comerciales.
- Datos sintéticos masivos.
- Despliegue definitivo en producción.

## 23. Criterios de aceptación

- [ ] CA-01: Inicio de sesión mediante usuario y contraseña.
- [ ] CA-02: Inicio de sesión mediante Google.
- [ ] CA-03: Inicio de sesión mediante GitHub.
- [ ] CA-04: Cierre de sesión funcional.
- [ ] CA-05: El mismo Access Token funciona en Flask y Django.
- [ ] CA-06: Flask implementa requires_auth.
- [ ] CA-07: Django implementa requires_auth.
- [ ] CA-08: Los decoradores permiten exigir permisos específicos.
- [ ] CA-09: Los permisos provienen del Access Token validado.
- [ ] CA-10: Se responde HTTP 401 ante tokens inválidos.
- [ ] CA-11: Se responde HTTP 403 cuando faltan permisos.
- [ ] CA-12: Django crea la tabla users y Flask reutiliza dicha tabla.
- [ ] CA-13: La identidad local se sincroniza sin duplicaciones.
- [ ] CA-14: React protege las rutas privadas.
- [ ] CA-15: Existen interfaces diferenciadas para los cuatro roles.
- [ ] CA-16: Se admiten usuarios con múltiples roles.
- [ ] CA-17: El cierre de sesión elimina la información privada anterior.
- [ ] CA-18: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-19: La configuración de Auth0 está documentada.
- [ ] CA-20: No se implementan funcionalidades fuera del alcance.

## 24. Definición de terminado

La especificación se considera terminada cuando se verifican sus criterios de aceptación y las pruebas automatizadas y manuales correspondientes.

Los criterios de HU-73 relacionados con la propiedad de pedidos y prescripciones permanecerán pendientes hasta que se implementen dichos recursos.

No afirmar que una funcionalidad está terminada si todavía no fue verificada.