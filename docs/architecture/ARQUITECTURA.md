# Arquitectura, comunicación y despliegue

## Componentes y capas

```mermaid
flowchart LR
    Persona[Usuario] --> React[React y Vite]
    React --> API[Clientes API y api.js]
    API --> Nginx[Nginx]
    Nginx --> Flask[API Flask]
    Nginx --> Django[API Django y DRF]
    Flask --> SF[Servicios operativos]
    SF --> RF[Repositorios SQLAlchemy]
    Django --> SD[Servicios de caja y reportes]
    SD --> RD[Repositorios ORM Django]
    RF --> DB[(PostgreSQL / content)]
    RD --> DB
    MIG[Migraciones Django] --> DB
    React --> Auth0[Auth0]
    Auth0 -. Access Token .-> React
```

Los componentes React hablan con `flaskApi` o `djangoApi`; solo `src/api/api.js`
realiza `fetch`. Se envía Bearer al backend correspondiente. Las API validan JWT
y permisos; las reglas de pertenencia se ejecutan en servicios. Los serializadores
definen el JSON. Búsqueda, filtros, orden y paginación se realizan en PostgreSQL.

## Despliegue

```mermaid
flowchart TB
    Internet[Internet / navegador] --> DNS[DNS de los dominios]
    DNS --> EC2[EC2 Ubuntu]
    subgraph Docker[Docker Compose de producción]
      N[Nginx 80 y 443] --> SPA[Frontend compilado]
      N --> F[Gunicorn / Flask 8001 interno]
      N --> D[Gunicorn / Django 8000 interno]
      F --> P[(PostgreSQL 5432 interno)]
      D --> P
      C[Certbot / renovación] --> V[Volumen de certificados]
      V --> N
      M[Job de migraciones Django] --> P
    end
    EC2 --> N
```

Configuración: `docker-compose.prod.yml`, Dockerfiles `.prod`, Nginx y scripts
de certificados. Solo Nginx publica puertos. Producción usa WSGI/Gunicorn en ambos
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

```mermaid
sequenceDiagram
    actor U as Usuario
    participant R as React / SDK Auth0
    participant A as Auth0 Universal Login
    participant S as Google o GitHub
    participant F as Flask
    participant D as Django
    U->>R: Iniciar sesión
    R->>A: authorize con audience, redirect_uri y PKCE
    alt Google
        A->>S: Autenticación Google
        S-->>A: Identidad Google
    else GitHub
        A->>S: Autenticación GitHub
        S-->>A: Identidad GitHub
    else Usuario y contraseña
        U->>A: Credenciales en la página de Auth0
        A->>A: Valida la conexión de base de datos
    end
    A-->>R: Código de autorización en callback autorizado
    R->>A: Intercambio con code_verifier
    A-->>R: ID Token y Access Token
    R->>F: Bearer Access Token / auth/me
    R->>D: El mismo Bearer Access Token / auth/me
    F->>A: Claves públicas JWKS cuando no están en caché
    D->>A: Claves públicas JWKS cuando no están en caché
    F->>F: Firma, emisor, audiencia, expiración y permissions
    D->>D: Firma, emisor, audiencia, expiración y permissions
    F-->>R: Identidad compartida y resultado autorizado
    D-->>R: Misma identidad compartida
```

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
