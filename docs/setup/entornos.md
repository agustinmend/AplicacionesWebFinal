# Entornos, configuración y despliegue

Comandos desde la raíz del repositorio. Esta guía reúne el detalle que antes estaba en el README principal.

## Desarrollo y producción con Nginx

Se trabaja en `feature/nginx-certbot`; los cambios revisados se integrarán en `main`,
que será la rama desplegada. Los dos Compose son independientes y tienen volúmenes
de PostgreSQL diferentes. No combinarlos con `-f` como archivos de override.

Desarrollo conserva Flask/Vite y `runserver`, recarga automática y código montado.
El acceso habitual es **http://localhost**. `nginx/nginx.conf` reenvía `/` a Vite,
`/flask/api/...` a Flask, `/django/api/...` a Django y `/admin/`/`/static/` a Django.
El WebSocket de Vite también atraviesa Nginx. Para una instalación nueva:

```bash
cp .env.example .env
# Completar secretos y los datos públicos Auth0 existentes.
docker compose config --quiet
docker compose up --build -d --wait
docker compose ps
```

Para una instalación existente, conservar `.env`. Se recomiendan
`VITE_FLASK_API_URL=/flask/api` y `VITE_DJANGO_API_URL=/django/api` al entrar por Nginx.
Flask, Django, Vite y PostgreSQL no publican puertos en el anfitrión; únicamente
Nginx publica el puerto 80. Sustituir las antiguas URLs directas por esas rutas. Añadir
`http://localhost` y `http://127.0.0.1` a Callback URLs, Logout URLs y Web Origins de la SPA Auth0
si todavía no está autorizado. No cambiar roles, client ID o audiencia.

### Datos en el entorno local

Los servicios locales de esta instalación mantienen `POSTGRES_DB=optica_rio`.
Se ejecutó en esa base el comando existente `seed_data`, preservando los nueve
usuarios previos y sin cambiar de base. La carga terminó en 257,14 s y validó su
coherencia antes de confirmar. Flask y Django comprobaron 110000 productos,
100000 clientes y 100000 pedidos; el catálogo público devuelve 104736 productos
activos paginados desde **http://127.0.0.1/catalogo**.

Para poblar una instalación local vacía, revisar primero la base de `.env` y el
archivo privado de identidades; usar el comando documentado en
[la guía de generación](data-seeding.md). La carga no se ejecuta al
arrancar Docker y no borra datos existentes. No se versionan credenciales.

Producción conserva seis servicios: PostgreSQL, `migrate`, Django, Flask, `frontend`
y Nginx. `frontend` contiene React compilado y un Nginx interno que solo sirve sus
archivos; el proxy principal utiliza `nginx/nginx.prod.conf`. Solo el proxy publica
80/443. Cada backend ejecuta Gunicorn 27.0.1 con **2 workers, 2 threads y timeout 120**.
Los logs salen por stdout/stderr y rotan en Docker. El código se incorpora a imágenes,
sin bind mounts de código en producción. Django sigue siendo el único que migra.

### Preparar Ubuntu y las variables

La EC2 prevista tiene Ubuntu 26.04, 2 vCPU, 4 GB RAM, 30 GB de disco y 2 GB swap.
Instalar Docker Engine/Compose con el [repositorio oficial](https://docs.docker.com/engine/install/ubuntu/).
Abrir 22 solo desde la IP del estudiante y 80/443 públicamente en su Security Group.
Los tres registros DuckDNS deben apuntar a la IPv4 pública actual de la EC2.
No instalar Nginx en Ubuntu. Trabajar desde `/opt/optica-rio`, clonando `main` cuando
los cambios estén revisados e integrados:

```bash
sudo install -d -o ubuntu -g ubuntu /opt/optica-rio
git clone --branch main --single-branch https://github.com/agustinmend/AplicacionesWebFinal.git /opt/optica-rio
cd /opt/optica-rio
cp .env.prod.example .env.prod
chmod 600 .env.prod
nano .env.prod
```

Completar `POSTGRES_PASSWORD`, `DATABASE_URL`, `FLASK_SECRET_KEY`, `DJANGO_SECRET_KEY`,
`AUTH0_DOMAIN`, `AUTH0_AUDIENCE` y `VITE_AUTH0_CLIENT_ID`. Conservar los valores reales
de Auth0 usados en desarrollo. La contraseña en `DATABASE_URL` debe codificarse si
contiene caracteres reservados. Las referencias `${...}` las expande Compose.
No utilizar `docker run --env-file` como sustituto de esa interpolación.

La plantilla configura DEBUG desactivado, `DJANGO_ALLOWED_HOSTS`,
`CSRF_TRUSTED_ORIGINS`, CORS desde `https://appopticario.duckdns.org` y URLs React
`https://flaskopticario.duckdns.org/api` y `https://djangoopticario.duckdns.org/api`.
`settings_prod.py` configura `SECURE_PROXY_SSL_HEADER` y cookies seguras. Flask
confía en un salto de proxy únicamente en producción. No hay secretos en `VITE_`.

Comprobar los 2 GB de swap con `swapon --show` y `free -h`. Si no existe swap ni
`/swapfile`, prepararlo una vez:

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### Certificado inicial en Ubuntu, antes de iniciar Nginx

Certbot se instala en el anfitrión mediante Snap; no existe un servicio Certbot en
ningún Compose. Seguir las [instrucciones oficiales](https://certbot.eff.org/instructions?ws=other&os=snap):

```bash
sudo apt update
sudo apt install -y snapd
sudo snap install --classic certbot
sudo ln -sf /snap/bin/certbot /usr/local/bin/certbot
sudo certbot certonly --standalone --preferred-challenges http \
  --cert-name appopticario.duckdns.org \
  -d appopticario.duckdns.org \
  -d flaskopticario.duckdns.org \
  -d djangoopticario.duckdns.org
```

Responder con un email propio y aceptar los términos. El puerto 80 debe estar libre
y accesible desde internet. Si el proxy de producción ya estaba iniciado, detenerlo
primero con `docker compose --env-file .env.prod -f docker-compose.prod.yml stop nginx`.
No arrancar Nginx de producción antes de que existan estos archivos:

```bash
sudo test -s /etc/letsencrypt/live/appopticario.duckdns.org/fullchain.pem
sudo test -s /etc/letsencrypt/live/appopticario.duckdns.org/privkey.pem
```

### Construcción, migraciones y arranque de producción

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml config --quiet
docker compose --env-file .env.prod -f docker-compose.prod.yml build
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --wait
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T nginx nginx -t
```

`migrate` termina con `ensure_schema`, `migrate` y `collectstatic` antes de que inicien
las API (`service_completed_successfully`). Para volver a ejecutar ese paso:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm migrate
```

| Dominio | Servicio |
|---|---|
| https://appopticario.duckdns.org | React, catálogo y panel propio |
| https://flaskopticario.duckdns.org/api/health | Flask/PostgreSQL |
| https://djangoopticario.duckdns.org/api/health | Django/PostgreSQL |
| https://djangoopticario.duckdns.org/admin/ | Django Admin complementario |

El puerto 80 redirige a HTTPS, excepto la salud interna del proxy. El montaje
`/etc/letsencrypt:/etc/letsencrypt:ro` conserva los enlaces `live` → `archive`.
Añadir `https://appopticario.duckdns.org` a Allowed Callback URLs, Allowed Logout
URLs y Allowed Web Origins de la SPA Auth0. Ambos backends aceptan el mismo Access
Token para la audiencia existente. No se cambian roles/permisos ni se crean usuarios.

### Renovación standalone y recarga

Standalone necesita liberar temporalmente el puerto 80. Después del primer arranque,
instalar estos dos hooks en Ubuntu; detienen/reanudan únicamente el proxy:

```bash
sudo install -d /etc/letsencrypt/renewal-hooks/pre /etc/letsencrypt/renewal-hooks/post
sudo tee /etc/letsencrypt/renewal-hooks/pre/optica-rio > /dev/null <<'EOF'
#!/bin/sh
set -eu
cd /opt/optica-rio
docker compose --env-file .env.prod -f docker-compose.prod.yml stop nginx
EOF
sudo tee /etc/letsencrypt/renewal-hooks/post/optica-rio > /dev/null <<'EOF'
#!/bin/sh
set -eu
cd /opt/optica-rio
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --no-deps --wait nginx
EOF
sudo chmod 755 /etc/letsencrypt/renewal-hooks/pre/optica-rio /etc/letsencrypt/renewal-hooks/post/optica-rio
sudo certbot renew --cert-name appopticario.duckdns.org --dry-run
systemctl list-timers --all '*certbot*'
```

El temporizador de Snap ejecuta la renovación. Los hooks actúan cuando corresponde
renovar y el post-hook vuelve a levantar el proxy incluso si falla la renovación.
Habrá una interrupción breve de HTTP/HTTPS; las API y PostgreSQL siguen encendidos.
La instancia debe estar encendida y su DNS actualizado. Para renovar manualmente y
para recargar una configuración/certificado ya actualizado:

```bash
sudo certbot renew --cert-name appopticario.duckdns.org
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T nginx nginx -t
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T nginx nginx -s reload
```

### Actualizar desde main, logs y datos

```bash
cd /opt/optica-rio
git pull --ff-only origin main
docker compose --env-file .env.prod -f docker-compose.prod.yml up --build -d --wait
docker compose --env-file .env.prod -f docker-compose.prod.yml restart nginx
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=100 -f nginx flask django
docker compose --env-file .env.prod -f docker-compose.prod.yml logs migrate
```

No usar `down -v`: elimina la persistencia. No se generan datos masivos al arrancar.
SPEC-013 incorpora el comando Django `seed_data`. Su ejecución es manual y agrega
datos identificados como sintéticos, sin borrar datos ni modificar asociaciones
existentes. Preparar primero `.seed-identities.json` con las seis identidades
confirmadas, siguiendo la [guía de generación](data-seeding.md).

Generación de desarrollo, sobre la base seleccionada en `.env`:

```bash
docker compose run --rm migrate
docker compose run --rm --no-deps --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000
```

Generación de producción, únicamente después de la revisión y autorización:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml build django
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm migrate
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps --user 0 --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000
```

El usuario root del contenedor efímero permite leer el archivo local de identidades
si tiene permisos 600; las API siguen utilizando su usuario habitual. No se monta
código ni se instala una herramienta adicional en el servidor. La carga de EC2
**no se ha ejecutado**. Primero se realizaron cargas locales aisladas, incluida la
[carga completa verificada](../verification/SPEC-013.md).

Para una carga pequeña usar `--count 64 --branches 4`; para comprobar una carga
existente sin escribir, añadir `--validate-only` con su semilla, cantidad y sucursales.
`--start-date` y `--end-date` permiten fijar el período histórico. Repetir una carga
detectada solo ejecuta las verificaciones; no la duplica. No hay opción de borrado.
La guía explica las cantidades adicionales y las condiciones de reproducibilidad.

Se conserva también la asociación explícita de clientes ya registrados, tras
confirmar ID y sub según [su guía](customer-demo.md):

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T flask flask --app wsgi:app associate-demo-customer --customer-id ID_CONFIRMADO --auth0-sub 'SUB_CONFIRMADO'
```

La emisión del certificado, la renovación y el funcionamiento HTTPS real todavía
deben comprobarse en EC2.

## Requisitos y configuración

- Git, Docker Engine y Docker Compose v2; en Windows, Docker Desktop con
  contenedores Linux iniciado.
- Puerto local 80 disponible para Nginx.
- Acceso a Internet para descargar imágenes y dependencias en la primera ejecución.
- No es necesario instalar Python, Node o PostgreSQL en el anfitrión.

Desde la raíz, copiar la plantilla:

```powershell
Copy-Item .env.example .env
```

En Linux/macOS: `cp .env.example .env`.
Editar `.env` y completar `POSTGRES_PASSWORD`, `FLASK_SECRET_KEY` y
`DJANGO_SECRET_KEY` con valores locales propios, distintos y aleatorios. Por
ejemplo, generar cada valor con un gestor de contraseñas. Compose rechaza secretos
vacíos. `.env` está ignorado por Git; no se deben versionar sus valores.

| Variable | Uso |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Base y credenciales locales compartidas |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Desde los contenedores: `postgres`, `5432` |
| `DATABASE_URL` | Conexión SQLAlchemy de Flask; la plantilla reutiliza las variables PostgreSQL |
| `FLASK_SECRET_KEY`, `DJANGO_SECRET_KEY` | Claves locales de los frameworks |
| `FLASK_DEBUG` | Modo de desarrollo Flask: `true` o `false` |
| `DEBUG` | Modo de desarrollo Django: solo el texto exacto `True` lo activa |
| `DJANGO_ALLOWED_HOSTS` | Hosts aceptados, separados por comas |
| `CORS_ALLOWED_ORIGINS` | Orígenes del navegador autorizados, separados por comas |
| `VITE_FLASK_API_URL` | `/flask/api`, mediante Nginx |
| `VITE_DJANGO_API_URL` | `/django/api`, mediante Nginx |
| `AUTH0_DOMAIN` | Dominio del tenant Auth0 |
| `AUTH0_AUDIENCE` | Identifier de una sola API compartida |
| `AUTH0_ROLES_CLAIM` | Claim de roles del Access Token; por defecto `https://api.optica-rio.com/roles` |
| `VITE_AUTH0_DOMAIN`, `VITE_AUTH0_AUDIENCE` | Deben coincidir con los valores de ambos backends |
| `VITE_AUTH0_CLIENT_ID` | Client ID público de la aplicación SPA; no Client Secret |
| `VITE_AUTH0_ROLES_CLAIM` | Claim de roles del ID Token para navegación; mismo nombre que en los backends |

Los contenedores se comunican por nombres de servicio. El navegador utiliza
`localhost`, porque no puede resolver los nombres internos `flask` y `django`.
Las URL de Vite son públicas y nunca deben contener secretos. CORS permite por
defecto los orígenes locales de Vite; Compose añade los dos orígenes del proxy en el puerto 80.

En `DATABASE_URL`, `${POSTGRES_USER}` y las otras referencias se sustituyen con
las variables anteriores de `.env`. Si el usuario o la contraseña incluyen
caracteres reservados como `@`, `:` o `/`, escribir en esa URL sus valores con
codificación porcentual, conservando los valores originales en las variables
`POSTGRES_*`. Para una instalación existente, añadir `DATABASE_URL` según la
plantilla y reemplazar `DJANGO_DEBUG=true` por `DEBUG=True`.

Django evalúa `DEBUG = os.environ.get('DEBUG', False) == 'True'`; si la variable
no existe o tiene otro valor, desactiva el modo de desarrollo. En Docker, Compose
inyecta las variables. Fuera de Docker, `python-dotenv` las lee desde `.env` sin
sobrescribir las que ya estén definidas en el entorno.

## Inicialización

```bash
docker compose up --build
```

Para ejecutar en segundo plano y esperar la salud de los servicios persistentes:

```bash
docker compose up --build -d --wait
docker compose ps
```

Orden: PostgreSQL saludable → job `migrate` crea `content` y aplica migraciones →
ambas API → frontend → Nginx. El comando de creación del esquema es idempotente y
pertenece a Django. El job termina antes de arrancar los servidores de desarrollo.
Los backends usan el contexto Docker de la raíz para copiar `common`, las
funciones comunes de seguridad y serialización. El `.dockerignore` de la raíz excluye `.env`, Git y
entornos virtuales. El frontend conserva su contexto independiente.

| Acceso | URL |
|---|---|
| React mediante Nginx | http://localhost |
| Flask mediante Nginx | http://localhost/flask/api/health |
| Django mediante Nginx | http://localhost/django/api/health |
| Perfil Flask | http://localhost/flask/api/auth/me |
| Perfil Django | http://localhost/django/api/auth/me |
| Django Admin | http://localhost/admin/ |

La portada presenta información para el cliente; el diagnóstico de servicios se
consulta mediante Docker Compose y los endpoints de salud. Las solicitudes de
la interfaz tienen un tiempo límite de ocho segundos y sus clases CSS siguen BEM.
Django Admin está configurado con los componentes propios de Django; no se crea
un superusuario. Sus sesiones no autorizan las API: estas requieren Access Token.

Los componentes consultan `flaskApi` o `djangoApi`. Solo `src/api/api.js` usa
`fetch`; convierte errores de red, HTTP y respuestas inválidas a `ApiError`, con
`message`, `status` y `code`. La cancelación conserva `AbortError`. El CSS base
está en `src/styles/base.css`; cada página y componente importa su propio CSS.
`Button` comparte el estilo y comportamiento de los botones existentes.

Los servicios usan servidores de desarrollo. PostgreSQL no publica su puerto al
anfitrión y los otros puertos se vinculan a `127.0.0.1`. Esta configuración es local.

## Migraciones y persistencia

**Django es el único responsable de crear o modificar tablas**, incluidas las
futuras tablas que utilice Flask. Flask no ejecuta `create_all()`, Alembic ni
Flask-Migrate. Los dos motores usan exclusivamente `search_path=content`.

Las migraciones de SPEC-000 crean las tablas propias de Django. SPEC-001 añade
`core/0001_initial`, que crea `content.users`: `id` BIGINT, `auth0_sub` único
VARCHAR(255), `full_name` VARCHAR(150) y `email` opcional VARCHAR(255). No confundir
la tabla `auth_user` de Django Admin con `users`, compartida por ambas API.

Flask declara el mapeo SQLAlchemy de esa tabla; no la crea. La identidad se
sincroniza por `sub`, mediante upsert de PostgreSQL en Flask y `update_or_create`
en Django. La restricción UNIQUE evita duplicados incluso ante concurrencia.
No se guardan contraseñas, tokens, roles ni permisos. No se vincula por correo.

`save_user` es el nombre del repositorio para crear o actualizar por `auth0_sub`.
Antes se llamaba `upsert_user`: upsert significa insertar o actualizar. Esta
operación permite la sincronización idempotente exigida por SPEC-001.
El servicio devuelve el usuario, sin preparar una respuesta HTTP. En Flask el
repositorio devuelve una fila con los valores confirmados por PostgreSQL; en
Django devuelve el modelo. `common/serializers.py` convierte ambos mediante sus
atributos y agrega los roles/permisos del payload validado. Las vistas entregan
ese resultado a `jsonify` o `Response`.

El modelo Django declara `id = models.BigAutoField(primary_key=True)`,
`db_table = 'content"."users'`, nombres legibles y `__str__`. Se mantiene BIGINT
porque lo exige la especificación. `0002_explicit_user_schema` actualiza el
estado de Django con `SeparateDatabaseAndState`: la tabla ya estaba en `content`
por el `search_path`, por lo que no corresponde moverla ni recrearla. No se agrega
una clase abstracta solo para el identificador: los campos y responsabilidades
de estos modelos se mantienen explícitos y sencillos.

`core/management/commands/ensure_schema.py` registra el comando Django
`python manage.py ensure_schema`. Crea el esquema antes de `migrate`, incluso
antes de la tabla interna `django_migrations`. Es una operación de infraestructura
de SPEC-000; no es un endpoint ni un servicio de negocio.

SPEC-002 añade `core/0003_create_customers`: crea `content.customers` y la extensión
PostgreSQL `pg_trgm` para sus índices de búsqueda. Los seis campos aprobados y los
índices se detallan en el [modelo de clientes](../models/customers.md). La FK
opcional a users es única; la API crea clientes con user_id NULL y no permite
establecer ni cambiar esa relación. No se modifican columnas de users.

```bash
docker compose exec django python manage.py showmigrations
docker compose exec django python manage.py migrate --check
docker compose exec django python manage.py makemigrations --check --dry-run
```

Los datos están en el volumen `optica-rio_postgres_data`. `docker compose down`
detiene y elimina los contenedores conservando el volumen; `docker compose up -d
--wait` los vuelve a crear y Django aplica únicamente migraciones pendientes.
Cambiar las credenciales en `.env` no modifica las de una base ya inicializada.

