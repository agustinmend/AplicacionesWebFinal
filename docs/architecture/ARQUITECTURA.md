# Arquitectura, comunicación y despliegue

## Componentes y capas

![Componentes del sistema](../diagrams/componentes.svg)

[Fuente editable](../diagrams/componentes.mmd) · [PNG](../diagrams/componentes.png).

Los componentes React hablan con `flaskApi` o `djangoApi`; solo `src/api/api.js`
realiza `fetch`. Se envía Bearer al backend correspondiente. Las API validan JWT
y permisos; las reglas de pertenencia se ejecutan en servicios. Los serializadores
definen el JSON. Búsqueda, filtros, orden y paginación se realizan en PostgreSQL.

## Despliegue

![Despliegue de producción](../diagrams/despliegue-produccion.svg)

[Fuente editable](../diagrams/despliegue-produccion.mmd) · [PNG](../diagrams/despliegue-produccion.png).

Certbot se ejecuta en Ubuntu mediante Snap, fuera de Docker; Nginx monta sus certificados en modo de solo lectura. El [despliegue de desarrollo](../diagrams/despliegue-desarrollo.svg) representa la configuración local por separado.

Configuración: `docker-compose.prod.yml`, Dockerfiles `.prod`, Nginx y el procedimiento de certificados del README. Solo Nginx publica puertos. Producción usa WSGI/Gunicorn en ambos
backends y frontend compilado; desarrollo usa recarga de Flask, Django y Vite.
Son archivos Compose independientes, no overrides que deban mezclarse.

| Dirección | Función | Evidencia actual |
|---|---|---|
| http://localhost y http://127.0.0.1 | Entrada local por Nginx | Verificada |
| /flask/api y /django/api | API locales detrás del proxy | Salud 200 verificada |
| https://appopticario.duckdns.org | Frontend configurado en producción | Activación pública no verificada en esta revisión |
| https://flaskopticario.duckdns.org | Flask configurado en producción | Activación pública no verificada en esta revisión |
| https://djangoopticario.duckdns.org | Django configurado en producción | Activación pública no verificada en esta revisión |

Esos nombres proceden de `nginx/nginx.prod.conf`; no prueban que DNS, certificados
o EC2 estén activos. La IPv4 de una EC2 puede cambiar. No se reutiliza una IP
histórica como evidencia de despliegue actual. El procedimiento está en el README.

## Autenticación con los tres métodos

Cada método dispone de su propio diagrama:

- [Google](../diagrams/autenticacion-google.svg).
- [GitHub](../diagrams/autenticacion-github.svg).
- [Usuario y contraseña](../diagrams/autenticacion-usuario-contrasena.svg).

La validación del token, los permisos y la pertenencia se detalla en el
[diagrama de autorización compartida](../diagrams/autorizacion-compartida.svg).

Google, GitHub y usuario/contraseña son identidades de las conexiones de Auth0;
compartir correo no las fusiona. Se asocian clientes mediante `auth0_sub`, nunca
por correo. Las credenciales no pasan por Flask/Django y no se guardan en PostgreSQL.
El Access Token autoriza las API; el ID Token del SDK sirve para la interfaz.
No hay registro propio, asignación local de roles ni interfaz de vinculación.

JWKS conserva caché de 300 segundos y reintenta una vez un fallo de conexión,
con timeout de tres segundos por intento. Si el proveedor no responde, devuelve
503 y no ejecuta la operación. No reutiliza claves indefinidamente ni omite firma.
Comportamiento de la biblioteca: [referencia de PyJWKClient](https://pyjwt.readthedocs.io/en/latest/api.html).

El [diagrama completo del modelo](../models/MODELO-DATOS.md) contiene campos y FK.
