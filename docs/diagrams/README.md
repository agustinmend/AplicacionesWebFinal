# Diagramas de Óptica Río

Diagramas basados en el código y configuración del repositorio. Cada uno incluye
su fuente **Mermaid**, una imagen vectorial **SVG** para ampliar o imprimir y una
imagen **PNG** para incorporar al informe o la presentación.

| Diagrama | Fuente editable | Imagen SVG | Imagen PNG |
|---|---|---|---|
| Componentes del sistema | [Mermaid](componentes.mmd) | [SVG](componentes.svg) | [PNG](componentes.png) |
| Despliegue de producción | [Mermaid](despliegue-produccion.mmd) | [SVG](despliegue-produccion.svg) | [PNG](despliegue-produccion.png) |
| Despliegue de desarrollo | [Mermaid](despliegue-desarrollo.mmd) | [SVG](despliegue-desarrollo.svg) | [PNG](despliegue-desarrollo.png) |
| Autenticación con Google | [Mermaid](autenticacion-google.mmd) | [SVG](autenticacion-google.svg) | [PNG](autenticacion-google.png) |
| Autenticación con GitHub | [Mermaid](autenticacion-github.mmd) | [SVG](autenticacion-github.svg) | [PNG](autenticacion-github.png) |
| Autenticación con usuario y contraseña | [Mermaid](autenticacion-usuario-contrasena.mmd) | [SVG](autenticacion-usuario-contrasena.svg) | [PNG](autenticacion-usuario-contrasena.png) |
| Autorización compartida y pertenencia | [Mermaid](autorizacion-compartida.mmd) | [SVG](autorizacion-compartida.svg) | [PNG](autorizacion-compartida.png) |
| Relaciones de la BD, vista resumida | [Mermaid](modelo-relaciones.mmd) | [SVG](modelo-relaciones.svg) | [PNG](modelo-relaciones.png) |
| Modelo completo de la base de datos | [Mermaid](modelo-datos.mmd) | [SVG](modelo-datos.svg) | [PNG](modelo-datos.png) |

## 1. Componentes del sistema

![Componentes del sistema](componentes.svg)

React organiza las pantallas y llama a `flaskApi` y `djangoApi`; `api.js` realiza
las solicitudes. Nginx las dirige al backend correspondiente. Ambos mantienen
API/serialización → servicios → repositorios/modelos y comparten PostgreSQL.
Flask implementa la operación y el portal; Django, caja y reportes. Las migraciones
de todas las tablas pertenecen exclusivamente a Django.

Fuente: [AGENTS.md](../../AGENTS.md), [Flask](../../backend-flask/app),
[Django](../../backend-django/core) y [clientes React](../../frontend/src/api).

## 2. Despliegue de producción

![Despliegue de producción](despliegue-produccion.svg)

Representa la configuración del repositorio para EC2 Ubuntu. Los tres dominios
configurados apuntan al mismo reverse proxy. Solo Nginx publica 80/443; los
servidores WSGI/Gunicorn y PostgreSQL se comunican en la red de Docker. El frontend
compilado lo sirve otro Nginx interno. Se muestran los volúmenes de datos y
estáticos y el job de migraciones previo al arranque de las API.

**Certbot corre en Ubuntu mediante Snap, fuera de Docker.** Su temporizador
renueva certificados; los hooks liberan el puerto 80 para standalone y reanudan
el proxy. Nginx monta `/etc/letsencrypt` en modo de solo lectura. No se dibuja un
contenedor Certbot porque el Compose actual no lo define.

Los nombres se tomaron de la configuración, sin inventar una IPv4 estable ni
afirmar que el despliegue público esté activo. El diagrama describe cómo se
despliega; por sí solo no acredita DNS, certificados o servicios operativos en EC2.

Fuente: [Compose de producción](../../docker-compose.prod.yml),
[Nginx de producción](../../nginx/nginx.prod.conf),
[frontend de producción](../../frontend/Dockerfile.prod) y procedimiento del README.

## 3. Despliegue de desarrollo

![Despliegue de desarrollo](despliegue-desarrollo.svg)

La entrada es `http://localhost` o `http://127.0.0.1`, por Nginx en el puerto 80.
Las rutas `/flask/api` y `/django/api` se traducen a `/api` en cada backend.
Vite, Flask y Django usan sus servidores de desarrollo; sus puertos no están
publicados al anfitrión. Este Compose conserva un volumen de datos independiente
del de producción.

Fuente: [Compose local](../../docker-compose.yml) y
[Nginx local](../../nginx/nginx.conf).

## 4. Autenticación con Google

![Autenticación con Google](autenticacion-google.svg)

Auth0 delega el acceso en Google. React recibe el código en el callback autorizado
y el SDK lo intercambia con PKCE. El Access Token obtenido se utiliza en ambas
API; los resultados de `/api/auth/me` deben identificar al mismo usuario local.

## 5. Autenticación con GitHub

![Autenticación con GitHub](autenticacion-github.svg)

El flujo es equivalente, utilizando la conexión de GitHub. El correo puede no
estar disponible: la identidad se reconoce por `sub`. Una coincidencia de correo
entre conexiones no provoca una vinculación automática de cuentas.

## 6. Autenticación con usuario y contraseña

![Autenticación con usuario y contraseña](autenticacion-usuario-contrasena.svg)

La persona escribe sus credenciales en Universal Login. Auth0 valida la cuenta
existente y devuelve un código al SDK. El proyecto no valida contraseñas en sus
API, no las guarda en `content` ni implementa registro o asignación local de roles.

Los tres diagramas representan el camino exitoso del login. Auth0 rechaza un
callback no autorizado o credenciales inválidas antes de completar ese camino.
React usa el ID Token para su interfaz y envía exclusivamente el Access Token
para autorizar las API. Las conexiones, roles y permisos se configuran en Auth0.

Fuente de los tres flujos: [AuthProvider](../../frontend/src/auth/AuthProvider.jsx),
[SessionProvider](../../frontend/src/auth/SessionProvider.jsx) y
[decisión de autenticación](../adr/ADR-001-auth0-rbac.md).

## 7. Autorización compartida y pertenencia

![Autorización de las API](autorizacion-compartida.svg)

Este diagrama amplía el tramo común a los tres métodos. `requires_auth` valida
el JWT y los permisos de `permissions`. Los servicios comprueban las reglas de
negocio y la pertenencia de los recursos. Sin token válido se responde 401; sin
permiso, 403. El portal responde 403 si no hay cliente asociado y 404 para un
recurso ajeno. Una indisponibilidad persistente de JWKS responde 503.

JWKS se consulta cuando hace falta renovar la caché. El dibujo representa ese
caso; no supone una consulta a Auth0 en cada petición. `/api/auth/me` puede
consultar también UserInfo para obtener datos de perfil cuando faltan en el token.
El catálogo público utiliza rutas sin `requires_auth` y no sigue el recorrido
privado de este diagrama.

Fuente: [validación común](../../common/auth/tokens.py),
[decorador Flask](../../backend-flask/app/auth/decorators.py),
[decorador Django](../../backend-django/core/auth/decorators.py) y
[servicio del portal](../../backend-flask/app/services/portal.py).

## 8. Modelo de datos

### Vista resumida para la exposición

![Relaciones entre las tablas](modelo-relaciones.svg)

Muestra las mismas 15 tablas y 25 relaciones sin desplegar sus campos. Sirve
para explicar cómo se conectan identidad, clientes, prescripciones, pedidos,
inventario y caja antes de entrar al detalle.

### Vista completa con atributos

![Modelo completo de la base de datos](modelo-datos.svg)

Contiene las **15 tablas**, sus **131 campos** y las **25 relaciones** declaradas
en los modelos Django. Todas pertenecen al esquema `content`. Se representan
tipos PostgreSQL, longitudes o precisión cuando corresponde, claves y nulabilidad.
No incluye las tablas internas de Django Admin.

- `PK`: clave primaria; `FK`: clave foránea; `UK`: valor único.
- `NULL`: campo opcional; el resto de los campos es obligatorio.
- Las notas de `VARCHAR` indican longitud máxima; las de `NUMERIC`, precisión y escala.
- `||`: exactamente uno; `o|` o `|o`: cero o uno; `o{`: cero o muchos.
- `customers.user_id` es una relación opcional uno a uno con `users`.
- `commercial_policies` aparece aunque su relación con el usuario modificador
  sea opcional. Su restricción `CHECK id=1` permite una sola fila global; por eso
  se representa como máximo una política vinculada al usuario. Los parámetros
  se consultan desde servicios, sin una FK en cada pedido.
- Las reservas/salidas se relacionan con el detalle mediante
  `inventory_movements.order_item_id`, que puede ser nulo en movimientos generales.

Las líneas representan FK reales. No se dibujan relaciones almacenadas por
conveniencia visual: el vínculo comercial de una prescripción con pedidos se
obtiene mediante `order_items`. Las restricciones compuestas y validaciones
adicionales se consultan en los modelos y el diccionario.

Fuente: [modelos Django](../../backend-django/core/models.py) y
[diccionario de datos](../models/MODELO-DATOS.md). Para leer los campos con mayor
detalle, abrir el SVG completo y ampliar, o utilizar la fuente Mermaid.
Al modificar el modelo, actualizar ambas vistas conservando las mismas relaciones.

## Edición y exportación

Editar el archivo `.mmd` correspondiente y volver a generar SVG/PNG. Las imágenes
se generaron con Mermaid CLI 11.12.0, Chrome y [esta configuración](mermaid-config.json).
La herramienta se utiliza fuera de las dependencias de la aplicación.

Ejemplo desde la raíz, con un archivo de configuración Puppeteer que apunte al
Chrome instalado en el equipo:

```powershell
$env:PUPPETEER_SKIP_DOWNLOAD = 'true'
npm.cmd exec --yes --package=@mermaid-js/mermaid-cli@11.12.0 -- mmdc -i docs/diagrams/componentes.mmd -o docs/diagrams/componentes.svg -c docs/diagrams/mermaid-config.json -p RUTA_A_CONFIG_PUPPETEER.json -b white
npm.cmd exec --yes --package=@mermaid-js/mermaid-cli@11.12.0 -- mmdc -i docs/diagrams/componentes.mmd -o docs/diagrams/componentes.png -c docs/diagrams/mermaid-config.json -p RUTA_A_CONFIG_PUPPETEER.json -b white -w 2200 -s 1.5
```

El JSON de Puppeteer debe contener `executablePath` con la ruta local de Chrome
y `headless: true`. Se mantiene fuera del repositorio para no imponer una ruta
de Windows a otros equipos. Las imágenes no contienen credenciales, tokens ni
valores privados de `.env`.
