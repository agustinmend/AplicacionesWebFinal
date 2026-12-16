# Óptica Río

Documentación de entrega: [índice y evidencias](docs/README.md).
Para preparar la defensa: [casos de uso por rol](docs/defense/CASOS-DE-USO.md),
[informe de entrega](docs/report/INFORME-FINAL.md) e
[informe de problemas](docs/report/INFORME-PROBLEMAS.md).

Proyecto académico de Aplicaciones Web I. Incluye la infraestructura de
[SPEC-000](docs/specs/SPEC-000-project-bootstrap.md), la autenticación de
[SPEC-001, HU-71 y HU-73](docs/specs/SPEC-001-authentication-authorization.md) y
la gestión de clientes de [SPEC-002, HU-01](docs/specs/SPEC-002-customer-management.md)
y productos, precios y políticas de
[SPEC-003, HU-05/09/10](docs/specs/SPEC-003-products-pricing-policies.md), además de
promociones de [SPEC-004, HU-11](docs/specs/SPEC-004-promotion-management.md) e
inventario de [SPEC-005, HU-24/28/30](docs/specs/SPEC-005-inventory-management.md) y
graduaciones de [SPEC-006, HU-32/33/37](docs/specs/SPEC-006-prescription-management.md)
y pedidos/descuentos de [SPEC-007, HU-17/41/42/44](docs/specs/SPEC-007-orders-and-discounts.md),
con pagos, fabricación y entrega de [SPEC-008, HU-56/46/53](docs/specs/SPEC-008-payments-manufacturing-delivery.md)
y cancelaciones/reembolsos de [SPEC-009, HU-54/59](docs/specs/SPEC-009-cancellations-refunds.md),
además de caja en Django de [SPEC-010, HU-61](docs/specs/SPEC-010-cash-management.md)
y las tres vistas administrativas de [SPEC-011, HU-68/69/70](docs/specs/SPEC-011-administrative-reports.md).
Incluye el [catálogo y portal de SPEC-012](docs/specs/SPEC-012-customer-portal.md),
con pertenencia y revisión comercial de solicitudes.

El entorno contiene React, dos API y PostgreSQL compartido. Las tablas de dominio
implementadas son `users`, `customers`, `product_categories`, `products`,
`commercial_policies`, `promotions`, `branches`, `inventory`,
`inventory_movements`, `prescriptions`, `orders`, `order_items`, `payments`,
`cash_expenses` y `cash_closings`. La gestión de clientes permite registrar,
consultar, buscar y actualizar; no incluye eliminación ni vinculación con Auth0.
La configuración externa de roles/permisos y las comprobaciones con cuentas
reales de Auth0 siguen siendo manuales.

## Stack y arquitectura

| Componente | Versiones principales | Responsabilidad prevista |
|---|---|---|
| Frontend | React 19.3.1, Vite 7.3.8, React Router 7.18.7, JavaScript | Presentación y clientes HTTP independientes |
| Flask | Python 3.12.12, Flask 3.1.3, SQLAlchemy 2.0.48 | Dominio operativo: clientes, productos, inventario, pedidos y pagos |
| Django | Python 3.12.12, Django 5.2.20 LTS, DRF 3.16.1 | Caja y tres reportes administrativos: utilidades, inventario y finanzas; todas las migraciones |
| PostgreSQL | 16.11 | Base compartida, esquema `content`, volumen persistente |
| Pruebas | Pytest 9.0.2, pytest-django 4.12.0, Vitest 5.1.2 | Comprobaciones iniciales e integración |

```text
Navegador / React
  ├── cliente Flask  → API → servicios → repositorios → SQLAlchemy ─┐
  └── cliente Django → API → servicios → repositorios → Django ORM ─┤
                                                                  ↓
                                                    PostgreSQL / content
```

Las rutas no consultan directamente la base. Cada endpoint de salud invoca un
servicio y un repositorio que ejecuta `SELECT 1, current_schema()`. Ambos responden
con `200` y `{"status":"ok","service":"flask|django","database":"ok"}` si
PostgreSQL y el esquema están disponibles; devuelven `503` si falla la conexión.
Los errores usan `{"error":{"code":"...","message":"..."}}`, sin trazas
ni detalles internos en las respuestas.

Flask usa Application Factory, Blueprints y Flask-SQLAlchemy. Django conserva el
proyecto `config`, creado con `django-admin startproject config .`, y la app `core`.
El modelo `users` representa únicamente la identidad local de Auth0.

La clase `Config` de Flask lee las variables con `os.getenv`, incluida
`DATABASE_URL`. Django usa `os.environ.get` y carga el `.env` de la raíz con
`python-dotenv==1.2.4`. Su `settings.py` reúne cuatro archivos de
`config/components/` mediante `include()` de `django-split-settings==1.3.2`:
base de datos, plantillas, middleware y aplicaciones instaladas.

## Estructura

```text
backend-flask/
  app/{api,services,repositories,models}/
  app/api/{customers,serializers,error_handlers}.py
  app/services/errors.py
  app/{__init__,config,extensions}.py
  tests/  requirements.txt  pytest.ini  Dockerfile  wsgi.py
backend-django/
  config/components/{database,templates,middleware,installed_apps}.py
  config/{settings,urls,wsgi,asgi}.py
  core/{api,services,repositories,migrations}/
  core/management/commands/ensure_schema.py
  core/{models,apps}.py
  tests/  requirements.txt  pytest.ini  Dockerfile  manage.py
frontend/
  src/{api,auth,components,pages}/
  src/{App,main}.jsx  src/styles/base.css
  package.json  package-lock.json  vite.config.js  Dockerfile
docs/
  specs/
  adr/ADR-001-auth0-rbac.md
  interviews/
  verification/
  api/customers.md  models/customers.md  traceability/HU-01.md
  api/products-pricing-policies.md  models/products-pricing-policies.md
  rules/RN-01.md  traceability/HU-05-HU-09-HU-10.md
common/auth/{errors,decorators,tokens,profile}.py
common/serializers.py
test_support/auth.py
tests/integration/
docker-compose.yml  .env.example  .gitignore
AGENTS.md  REGLAS.md  README.md
```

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
[la guía de generación](docs/setup/data-seeding.md). La carga no se ejecuta al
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
confirmadas, siguiendo la [guía de generación](docs/setup/data-seeding.md).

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
[carga completa verificada](docs/verification/SPEC-013.md).

Para una carga pequeña usar `--count 64 --branches 4`; para comprobar una carga
existente sin escribir, añadir `--validate-only` con su semilla, cantidad y sucursales.
`--start-date` y `--end-date` permiten fijar el período histórico. Repetir una carga
detectada solo ejecuta las verificaciones; no la duplica. No hay opción de borrado.
La guía explica las cantidades adicionales y las condiciones de reproducibilidad.

Se conserva también la asociación explícita de clientes ya registrados, tras
confirmar ID y sub según [su guía](docs/setup/customer-demo.md):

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
índices se detallan en el [modelo de clientes](docs/models/customers.md). La FK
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

## Pruebas reproducibles

Con los servicios de desarrollo iniciados:

```bash
docker compose exec -T flask pytest -q
docker compose exec -T django pytest -q
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose exec -T frontend npm audit
docker compose exec -T django python manage.py check
```

Las pruebas verifican salud, errores, CORS, PostgreSQL, `content`, tokens RSA,
permisos, UserInfo y sincronización idempotente/concurrente. Flask utiliza la base
local y elimina las identidades de prueba por su `sub` aleatorio. Las de Django
crean y eliminan automáticamente la base
aislada `test_optica_rio`, preparan su esquema antes de las migraciones y comprueban
salud, errores, CORS, PostgreSQL y las tablas/migraciones propias de Django. El
usuario local inicial de PostgreSQL tiene permiso para crear esa base de pruebas.
Las pruebas de React verifican carga, errores, rutas por rol, token compartido,
reintento y limpieza de datos tras logout o cambio de usuario, incluso cuando
quedan solicitudes o una obtención de token pendientes.

La prueba cruzada ejecuta los dos clientes HTTP de prueba en un contenedor
temporal, sobre una misma base aislada. Envía exactamente el mismo token RSA y
comprueba la misma identidad local, con solicitudes simultáneas de ambos backends.
Desde la raíz en PowerShell:

```powershell
$projectPath = (Get-Location).Path
docker compose run --rm --no-deps --volume "${projectPath}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
```

En Linux/macOS, sustituir la opción `--volume` por `--volume "$PWD:/workspace:ro"`.
La instalación adicional de Flask sucede solo en ese contenedor temporal. Las
claves RSA se generan en memoria y las pruebas no llaman al tenant real de Auth0.

Las dependencias Python directas y transitivas están fijadas en `requirements.txt`;
las de JavaScript usan versiones exactas y `package-lock.json`. Las imágenes usan
versiones explícitas. Docker instala con `pip install -r requirements.txt` y
`npm ci`. Tras modificar código o dependencias, reconstruir con `docker compose
up --build -d --wait`. Para desarrollo sin Docker del frontend se requiere Node
22.12 o superior compatible, `npm ci` y definir las variables `VITE_*`.

## Diagnóstico y verificación de la entrega

```bash
docker compose config --quiet
docker compose ps
docker compose logs --tail=100 django flask frontend postgres
```

Si un backend devuelve `503`, comprobar PostgreSQL y el esquema `content`. Si la
API responde fuera del navegador pero React falla, revisar las URL `VITE_*` y el
origen permitido por CORS. El detalle técnico queda en los logs del backend.

Comprobaciones locales del 16/12/2026 tras retirar los puertos directos:
`docker compose config --quiet` y `nginx -t` sin errores; los cinco servicios
saludables; ambas rutas de salud mediante Nginx devuelven 200, y los puertos
8000/8001/5173 no aceptan conexiones. Flask: **624 pruebas aprobadas en 41,53 s**,
incluida la regresión de filtrado antes del conteo y paginación, ejecutadas en
`optica_audit_flask_20261216`, separada de la base utilizada por los servicios.
En Chrome, el selector de sucursal del catálogo cambió tanto las tarjetas como
el total: 10.789 y 10.948 para dos sucursales de demostración. Los productos sin
control de stock siguen visibles en todas las sucursales.

La evidencia histórica de infraestructura está en el
[informe de verificación](docs/verification/SPEC-000.md).
La adaptación al estilo solicitado y sus comprobaciones están en el
[informe de correcciones](docs/verification/SPEC-000-corrections.md).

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
Ver [ADR-001](docs/adr/ADR-001-auth0-rbac.md) e
[informe SPEC-001](docs/verification/SPEC-001.md).
La adaptación al estilo del docente y sus pruebas se detallan en el
[informe de correcciones de autenticación](docs/verification/SPEC-001-auth-style.md).
La revisión posterior de capas, modelos y frontend se detalla en el
[informe de separación de responsabilidades](docs/verification/SPEC-001-layering-corrections.md).

## Gestión de clientes — HU-01

Historia oficial: [issue #1](https://github.com/agustinmend/AplicacionesWebFinal/issues/1).
Se consultó con GitHub CLI antes de implementar y se contrastaron sus ocho
criterios con AGENTS.md, SPEC-002 y REGLAS.md. No se modificó ni cerró el issue.

| Método Flask | Endpoint | Permiso |
|---|---|---|
| GET | /api/customers | read:customers |
| GET | /api/customers/{id} | read:customers |
| POST | /api/customers | create:customers |
| PUT | /api/customers/{id} | update:customers |

La página [Clientes](http://localhost/clientes) aparece en la navegación con
read:customers. Configurar manualmente en Auth0 esos tres permisos en la API
compartida y asignarlos al rol de recepción según las operaciones autorizadas;
para otros roles, asignarlos explícitamente cuando corresponda. No hay permisos
implícitos para ADMIN. CUSTOMER no debe tener permisos generales de clientes.
Obtener un token nuevo después de cambiar las asignaciones.

El backend usa el requires_auth existente. Los servicios validan nombre, teléfono,
correo y parámetros; los repositorios ejecutan las consultas; los serializadores
preparan las respuestas. No hay acceso ORM en las rutas. Los campos de validación
viajan en error.fields y ApiError.fields para identificarlos en el formulario.

El código de clientes sigue el estilo del examen aportado: api/customers.py lee
los parámetros e invoca customer_service; services/customers.py valida, calcula
el desplazamiento de página y asigna los atributos al modificar. El repositorio
usa Customer.query, db.session.get, add y commit, y devuelve objetos Customer.
El conteo, filtro y orden SQL permanecen en el repositorio. Teléfono y correo se
validan con funciones de cadenas y condiciones simples, sin expresiones regulares.

api/serializers.py reúne customer_to_dict, customers_to_list y la respuesta
paginada. services/errors.py define BusinessRuleError, ValidationError y
NotFoundError; api/error_handlers.py conserva su traducción al contrato HTTP.
Cada operación de escritura actual de clientes guarda un solo objeto, con commit
en el repositorio, como en el examen. El frontend utiliza las mismas respuestas.

La búsqueda parcial por nombre/apellido o teléfono, el orden y la paginación se
resuelven en PostgreSQL. El tamaño máximo es 100. Se usa id como desempate estable,
dos consultas por listado e índices B-tree/GIN. No se descargan todos los clientes
para filtrarlos en React ni se generan 100.000 registros definitivos en esta etapa.

CustomersPage y CustomerForm comparten alta y edición. RequireAccess reemplaza
el nombre RequireRole para reutilizar la misma protección por rol o permiso.
La sesión expone los permisos del perfil validado por las API; no los deduce de
roles locales. La interfaz incluye debounce de 300 ms, cancelación de solicitudes,
carga, error, reintento, lista vacía y búsqueda sin resultados. Conserva el formulario
ante errores y evita envíos simultáneos; después de guardar vuelve a consultar
el listado sin recargar la aplicación. Los estilos permanecen separados y usan BEM.

Pruebas, con los servicios levantados mediante Docker Compose:

```powershell
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test -- --run
docker compose exec -T frontend npm run build
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
```

La prueba cruzada se ejecuta con el comando de la sección Pruebas reproducibles.
Ahora también registra y actualiza customers desde Flask y comprueba la misma
fila mediante el modelo Django sobre la base de pruebas aislada.

Resultado real de la implementación inicial: **110 pruebas Flask, 49 Django, 43 React y
1 de integración: 203 aprobadas**. Los cuatro servicios están healthy, la migración
0003 está aplicada y la compilación termina correctamente. Vite mantiene el aviso
del bundle superior a 500 kB. No se añadieron dependencias Python o JavaScript.

En el navegador se comprobó la protección de /clientes sin sesión y la conexión
pública con ambas API. El CRUD con una cuenta real, la revisión visual móvil y la
navegación por teclado completas siguen pendientes de comprobación manual; los
flujos de listado y formulario están cubiertos por pruebas automatizadas.

- [Contrato API](docs/api/customers.md).
- [Modelo y justificación de índices](docs/models/customers.md).
- [Matriz de HU-01 y criterios de SPEC-002](docs/traceability/HU-01.md).
- [Archivos, comandos, resultados y pendientes](docs/verification/SPEC-002.md).
- [Corrección de capas al estilo del examen](docs/verification/SPEC-002-layer-style.md):
  110 pruebas Flask, 43 React y 1 de integración aprobadas en esta revisión.

El [PR #79](https://github.com/agustinmend/AplicacionesWebFinal/pull/79) contiene
la autenticación previa. Por autorización del usuario, se creó el
[PR #80 de clientes hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/80).
Incluye su dependencia de autenticación porque todavía no está integrada en main.
No se fusionó #79: HU-71/HU-73 conservan comprobaciones manuales y criterios
de propiedad ligados a módulos posteriores. main no se modificó en esta tarea.

## Productos, precios y políticas — HU-05, HU-09 y HU-10

La implementación de SPEC-003 está en el
[PR #81 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/81),
creado por autorización del usuario, en borrador, sin aprobación ni merge.
Incluye las dependencias de autenticación y clientes aún pendientes de integración.
No se añadieron dependencias ni variables de entorno. Se conservan los valores
locales de .env y la autenticación compartida existente.

Django aplica `0004_products_and_commercial_policies` y
`0005_initial_categories_and_policies`. Inicializa seis categorías y una única
configuración: Bs 1000 de límite exclusivo de venta para descuentos de recepción,
Bs 20 de descuento máximo y 50 % de anticipo. El **markup inicial de 30 % es de
demostración**, editable; no representa una política confirmada por los dueños.
La migración es idempotente, conserva ediciones y no crea productos de ejemplo.

React incorpora [Productos](http://localhost/productos) y
[Políticas comerciales](http://localhost/politicas-comerciales).
Un formulario de productos sirve para alta/edición y reúne las tres modalidades
de precio. Consulta el cálculo en Flask, muestra sugerencia/ganancia y permite
guardar por debajo del costo tras confirmar el aviso. La página de políticas
permite editar los cuatro parámetros y muestra responsable/fecha de actualización.
Clientes y productos reutilizan Pagination y los estilos BEM ManagementPage y
ManagementForm; se conserva el componente Button y el acceso mediante flaskApi.

Configurar **manualmente en la API compartida de Auth0** estos permisos:

| Rol previsto para este módulo | Permisos que deben asignarse |
|---|---|
| ADMIN | read:products, create:products, update:products, update:prices, read:costs, read:policies, update:policies |
| RECEPTIONIST | read:products |

Mantener RBAC y Add Permissions in the Access Token activados; si el tenant
restringe permisos por aplicación, autorizarlos también para la SPA. Obtener un
token nuevo tras cambiar asignaciones. No hay concesiones implícitas por rol ni
configuración externa modificada por el código. Otros roles no reciben estos
permisos automáticamente.

Flask reutiliza requires_auth. Crear productos exige además update:prices;
editar importes también. El cálculo exige read:costs porque devuelve información
interna. Sin read:costs se omite cost de todas las respuestas de producto.
Los lectores sin permisos de gestión reciben solo activos. React adapta el mismo
listado y no muestra acciones, costos o ganancias a recepción.

RN-01 usa tres funciones Decimal en un diccionario Strategy. El porcentaje
predeterminado se obtiene de commercial_policies.get_policy(), disponible para
los futuros servicios de descuentos/anticipos. El cálculo no persiste cambios;
editar una política tampoco cambia los precios ya guardados.

Verificación inicial ejecutada mediante los comandos de Pruebas reproducibles:
**199 Flask + 62 Django + 58 React + 1 integración = 320 pruebas aprobadas**.
Docker Compose dejó sus cuatro servicios healthy, ambas migraciones están
aplicadas, check/migrate --check/makemigrations --check --dry-run pasan y Vite
compila. Persiste el aviso de bundle mayor a 500 kB.

La revisión de autorización de productos mantiene los permisos en requires_auth:
update:products para editar y update:prices adicional cuando se envían importes.
El servicio no recibe can_update_prices ni comprueba permisos. El filtro
only_active reemplaza el nombre ambiguo can_manage y únicamente restringe las
filas consultadas; include_costs decide qué campos serializar.

Las HU permanecen abiertas: inventario/disponibilidad, uso de activos en nuevas
ventas, costos compuestos e históricos de pedidos requieren módulos posteriores.
RN-03 y RN-04 tienen parámetros configurables, pero su aplicación está pendiente.
No se simulan existencias ni se crean tablas de esos módulos. La comprobación
con cuentas Auth0 reales y la revisión móvil/teclado completa son manuales y no
se presentan como realizadas. No se ejecutó un benchmark de 100.000 productos.

- [Contrato API y permisos](docs/api/products-pricing-policies.md).
- [Modelo, migraciones e índices](docs/models/products-pricing-policies.md).
- [Strategy y RN-01](docs/rules/RN-01.md).
- [Criterios por HU y por SPEC](docs/traceability/HU-05-HU-09-HU-10.md).
- [Archivos, comandos y resultados reales](docs/verification/SPEC-003.md).

## Promociones — HU-11

Implementación publicada por autorización del usuario en el
[PR #82 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/82),
en borrador y sin merge. No se añadieron dependencias ni
variables de entorno y no se modificó el tenant de Auth0 ni el .env local.

La migración Django `0006_create_promotions` crea únicamente content.promotions,
con los ocho campos aprobados y restricciones de descuento/fechas. Flask mapea
la misma tabla. No se generan promociones de ejemplo ni se eliminan físicamente.

La página [Promociones](http://localhost/promociones) reutiliza Button,
Pagination y los estilos BEM de gestión. Un formulario sirve para alta y edición
de descuentos porcentuales o fijos. Las fechas se muestran y capturan en
America/La_Paz, hora de Bolivia, y la API trabaja en UTC con zona explícita.
Se conservan formularios ante errores, se bloquean envíos simultáneos, se ignoran
respuestas antiguas y se retiran los datos privados al cerrar sesión.

| Método Flask | Ruta | Permiso |
|---|---|---|
| GET | /api/promotions | read:promotions |
| GET | /api/promotions/{id} | read:promotions |
| POST | /api/promotions | create:promotions |
| PUT | /api/promotions/{id} | update:promotions |
| PATCH | /api/promotions/{id}/status | update:promotions |

Asignar manualmente en Auth0 read/create/update de promociones al ADMIN y
solo read:promotions a RECEPTIONIST para este módulo. Obtener un token nuevo
después de cambiar asignaciones. Los decoradores existentes autorizan cada
operación; los servicios no reciben permisos ni los deducen de nombres de roles.
El creador se obtiene de la identidad autenticada y no puede modificarse por API.

La vigencia exige habilitación y `starts_at <= instante < ends_at`. No se guarda
como estado ni se cambia is_active al expirar. El lector comercial recibe solo
vigentes, aunque manipule filtros; el gestor puede consultar todos los períodos.
Búsqueda, filtros, orden y paginación se resuelven en PostgreSQL.

promotion_rules centraliza la vigencia y el cálculo reutilizable: porcentaje o
importe fijo, con Decimal y ROUND_HALF_UP. El descuento efectivo se limita al
subtotal; 150 fijo sobre subtotal 100 devuelve 100.00. La función que recibe una
promoción comprueba su vigencia antes de calcular. No hay endpoint de aplicación
a pedidos ni aplicación efectiva de descuentos en este incremento.

Verificación real: **292 Flask + 73 Django + 70 React + 1 integración = 436 pruebas
aprobadas**. Compose deja los cuatro servicios healthy; 0006 aplicada, migraciones
y modelos coherentes, build correcto. Persiste el aviso previo del bundle mayor
a 500 kB. La base queda con cero promociones de prueba.

HU-11 y RN-02 permanecen parciales: falta integrar la aplicación, no acumulación
y conservación de descuentos históricos cuando existan HU-17 y pedidos.
No se implementan descuentos negociados, catálogo público, relaciones con
productos ni tareas programadas. La comprobación con cuentas Auth0 reales,
revisión manual completa móvil/teclado y benchmark de 100.000 promociones siguen
pendientes; no se presentan como verificados.

- [Contrato API](docs/api/promotions.md).
- [Modelo e índices](docs/models/promotions.md).
- [Vigencia y cálculo RN-02](docs/rules/RN-02.md).
- [Matriz HU-11 y SPEC-004](docs/traceability/HU-11.md).
- [Archivos, comandos y resultados](docs/verification/SPEC-004.md).

## Inventario — HU-24, HU-28 y HU-30

Rama local `feature/inventory-management`, basada en el commit validado 38badd8
de SPEC-004 porque el PR #82 aún no está integrado. La dependencia está registrada
en el informe. Se publicó su [PR #83 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/83),
en borrador, sin aprobación ni merge automático. main permanece sin cambios.

Django aplica 0007_create_inventory y 0008_demo_branch. Se crean solo branches,
inventory e inventory_movements dentro de content. La sucursal inicial se llama
**Sucursal de demostración** y su dirección indica explícitamente que no está
confirmada; teléfono NULL. No se inventaron datos reales ni se precargó stock.

La página [Inventario](http://localhost/inventario) reúne consulta, entradas,
ajustes DEFECT/LOSS, configuración de mínimos e historial. El selector de productos
busca y pagina desde el servidor. Se reutilizan estilos BEM, formularios, botones,
fechas y paginación existentes. La página Productos añade sucursal y disponibilidad.
Para productos sin fila se muestra cero; sin control de stock, No aplica.

| Operación | Permiso |
|---|---|
| Sucursales e inventario | read:inventory |
| Entradas, ajustes e historial | create:inventory-movements |
| Configurar mínimo | update:inventory |
| Ver costos históricos | read:costs adicional |
| Catálogo de productos y categorías | read:products |

Asignar manualmente los permisos de gestión al administrador y read:inventory más
read:products a recepción. Los costos siguen restringidos. Obtener un nuevo token
tras editar asignaciones. No se añadieron permisos ni variables de entorno, y no
se modificaron Auth0, las credenciales o las dependencias del proyecto.

Una entrada de 20 con 3 defectuosas deja 17 disponibles y 3 defectuosas con ENTRY y
DEFECT en una sola transacción. Los ajustes toman el costo vigente del producto;
el movimiento conserva su costo histórico. Las entradas no cambian el costo/precio
comercial. Configurar mínimo no modifica cantidades reales ni crea movimientos.
La reposición se calcula como disponible <= mínimo, sin tablas de alertas.

Los servicios controlan la transacción y los repositorios no hacen commits
parciales. FOR SHARE mantiene estable el producto y FOR UPDATE serializa cambios
del mismo inventario. UNIQUE y ON CONFLICT evitan filas duplicadas en la primera
entrada concurrente. Una excepción revierte existencias y movimientos completos.

Verificación real: **365 Flask + 84 Django + 83 React + 4 integración = 536 pruebas
aprobadas**. Incluye concurrencia PostgreSQL, rollback tras flush, límites de
stock, costos ocultos, consultas SQL y disponibilidad agrupada. Compose quedó con
cuatro servicios healthy, migraciones coherentes y build correcto; persiste el
aviso previo de bundle mayor a 500 kB. No quedaron existencias/movimientos de prueba.

Pendiente de decisión: el modelo no contiene una clave para reconocer reintentos
HTTP. El doble envío durante una petición se bloquea en UI, pero repetir un POST
es otra operación; no se usa una deduplicación por contenido que pudiera rechazar
entregas legítimas iguales. Este criterio se conserva parcial en la matriz.
RN-08 y reservas/liberaciones/salidas por pedidos siguen pendientes. No se creó
order_items ni se implementó HU-69, proveedores, transferencias o CRUD de sucursales.

- [Contrato API](docs/api/inventory.md).
- [Modelo y migraciones](docs/models/inventory.md).
- [RN-09, RN-10 y transacciones](docs/rules/RN-09-RN-10.md).
- [Criterios por HU y SPEC](docs/traceability/HU-24-HU-28-HU-30.md).
- [Archivos, comandos, pruebas y pendientes](docs/verification/SPEC-005.md).

## Graduaciones — HU-32, HU-33 y HU-37

Rama local `feature/prescription-management`, desde 84783ad de SPEC-005, porque
el PR #83 sigue sin integrar. Se publicó su [PR #84 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/84),
en borrador, sin aprobación ni merge. Orden de integración:
SPEC-001 (#79), SPEC-002 (#80), SPEC-003 (#81), SPEC-004 (#82), SPEC-005 (#83) y
después SPEC-006; todos con destino main.

La página [Graduaciones](http://localhost/graduaciones) permite consultar
historial y detalle y registrar medidas internas o externas con un solo formulario.
Django crea únicamente content.prescriptions con los 17 campos aprobados mediante
0009_create_prescriptions. Flask reutiliza la tabla y conserva cada registro
anterior. Los decimales se validan sin redondeo silencioso; vacío es NULL y cero
se conserva. Las fechas son DATE sin conversión de zona horaria.

GET /api/prescriptions y GET /api/prescriptions/{id} requieren read:prescriptions;
POST requiere create:prescriptions. El responsable se obtiene del Access Token
validado. Los roles no reemplazan a los permisos del decorador. ADMIN y recepción
sin permisos clínicos no acceden al historial general.

En Auth0 asignar manualmente a los usuarios clínicos los permisos anteriores y
los existentes read:customers/read:inventory para reutilizar los selectores de
clientes y sucursales. Renovar el token después de cambiar asignaciones. No se
modificó el dashboard, el .env, las dependencias ni las credenciales.

Verificación real: **420 Flask + 97 Django + 96 React + 4 integración = 617 pruebas
aprobadas**. Compose tiene cuatro servicios healthy; migración 0009 aplicada y
coherente con los modelos; build correcto con aviso de bundle mayor a 500 kB.

RN-12 queda preparada con get_prescription_for_customer: consulta existencia y
rechaza un cliente distinto, sin caducidad automática. HU-33 y HU-37 permanecen
parciales hasta integrar pedidos y las medidas usadas en fabricación. El portal
del cliente no está implementado. La validación con cuentas Auth0 reales, revisión
manual completa móvil/teclado y benchmark de 100.000 prescripciones están pendientes.

- [Contrato API](docs/api/prescriptions.md).
- [Modelo de 17 campos e índices](docs/models/prescriptions.md).
- [Preparación de RN-12](docs/rules/RN-12.md).
- [Matriz HU-32/HU-33/HU-37](docs/traceability/HU-32-HU-33-HU-37.md).
- [Archivos, comandos y resultados reales](docs/verification/SPEC-006.md).

## Pedidos y descuentos — HU-17, HU-41, HU-42 y HU-44

Rama local `feature/orders-and-discounts`, desde 5c21408 de SPEC-006, todavía sin
integrar. Se publicó su [PR #85 hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/85),
en borrador, sin aprobación ni merge. Orden: SPEC-001 #79 → SPEC-002 #80 →
SPEC-003 #81 → SPEC-004 #82 → SPEC-005 #83 → SPEC-006 #84 → SPEC-007; todos a main.

La página [Pedidos](http://localhost/pedidos) reúne listado, detalle, creación,
edición y cotización con el mismo formulario. Se reutilizan clientes, catálogo,
disponibilidad por sucursal y promociones vigentes mediante consultas paginadas.
La referencia de prescripción comercial expone solo id, fecha y origen, sin
mediciones clínicas. El backend vuelve a validar pertenencia y stock al guardar.

Django aplica 0010_create_orders_and_items: orders (16 campos), order_items
(7 campos) y order_item_id nullable en inventory_movements. Flask reutiliza las
tablas. No hay payments ni transiciones de pago, fabricación, entrega o cancelación.

Precios/costos por detalle, descuento y porcentaje de anticipo son históricos.
DIRECT/CUSTOM, estado REGISTERED, origen IN_STORE, usuario, subtotal, total y
anticipo se determinan desde el backend. NONE, PROMOTION y NEGOTIATED no se
combinan. La promoción usa el cálculo existente; los límites de negociación
proceden de las políticas comerciales. No se cambiaron credenciales ni dependencias.

| Operación | Permisos |
|---|---|
| Listado y detalle | read:orders |
| Registro / edición | create:orders / update:orders |
| Cotizar creación / edición con order_id | create:orders / update:orders |
| Selector limitado de prescripciones | create:orders o update:orders |
| Aplicar promociones o negociar dentro de límites | apply:discounts adicional |
| Negociar fuera de límites | apply:special-discounts adicional |
| Ver costos internos | read:costs |

Mantener manualmente en Auth0 los permisos de catálogos read:customers,
read:products, read:inventory y, para seleccionar promociones, read:promotions.
Renovar el token tras cambiar asignaciones. Los permisos comerciales no abren
las rutas clínicas protegidas por read:prescriptions. No se modificó Auth0.

Pedido, detalles, descuentos, reservas y movimientos se guardan en una transacción.
Se bloquean pedido, productos e inventarios en orden estable. La edición ajusta
solo diferencias, libera lo retirado y conserva detalles en cero. Un fallo revierte
todos los cambios y una edición repetida no duplica movimientos.

Resultados reales: **477 Flask + 108 Django + 111 React + 7 integración = 703
pruebas aprobadas**. Cuatro servicios healthy; migraciones coherentes y build
correcto, con el aviso previo de bundle mayor a 500 kB. Las pruebas verifican
concurrencia PostgreSQL, rollback tras flush, históricos, límites, privacidad,
cotización y compatibilidad del selector de productos con inventario.

HU-17 y HU-41 tienen cubiertos sus criterios de este incremento. HU-42 y HU-44
siguen parciales por pagos/saldo, suficiencia real de anticipo y otros flujos
posteriores. RN-04, RN-07, RN-08 y RN-12 permanecen parciales. Cuentas Auth0 reales,
revisión manual móvil/teclado y benchmark con 100.000 registros siguen pendientes.

- [Contrato API](docs/api/orders.md).
- [Tablas y migración](docs/models/orders.md).
- [Reglas y transacciones](docs/rules/orders-and-discounts.md).
- [Estados y transiciones pendientes](docs/states/orders.md).
- [Criterios por HU](docs/traceability/HU-17-HU-41-HU-42-HU-44.md).
- [Archivos, commits, comandos y evidencia](docs/verification/SPEC-007.md).

## Pagos, fabricación y entrega — HU-56, HU-46 y HU-53

Rama `feature/payments-manufacturing-delivery`, desde 6d95d4a de SPEC-007,
todavía sin integrar. Publicada por autorización posterior mediante el
[PR #86](https://github.com/agustinmend/AplicacionesWebFinal/pull/86), en borrador
hacia main, sin aprobación ni merge. Orden de integración:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86, siempre hacia main.

Django aplica 0011_create_payments: única tabla nueva, content.payments, con seis
campos. No hay comprobantes, verificación QR, actor del pago ni campos bancarios.
Se registran únicamente pagos efectivamente recibidos; QR se comprueba fuera del
sistema. Efectivo y QR pueden registrarse juntos, una fila por componente dentro
de la misma transacción. No se permiten sobrepagos ni pagos arbitrarios REFUND.

El detalle de [Pedidos](http://localhost/pedidos) permite registrar pagos,
consultar historial autorizado, iniciar/finalizar fabricación y entregar o finalizar
ventas directas. Las operaciones definitivas requieren confirmación. Los importes,
saldo y estado se actualizan tras operar; los costos siguen bajo read:costs.

| Operación | Permiso |
|---|---|
| Historial de pagos | read:payments |
| Registrar pagos | create:payments |
| Iniciar/finalizar fabricación | manufacture:orders |
| Entregar o finalizar venta directa | deliver:orders |

Mantener estas asignaciones manualmente en Auth0 para el personal autorizado y
renovar el Access Token tras cambiarlas. No se modificó el tenant, .env, las
credenciales ni las dependencias. Las rutas clínicas mantienen su autorización.

El porcentaje de anticipo es el histórico del pedido. Cumplirlo confirma sin
iniciar fabricación automáticamente. Una edición puede devolver CONFIRMED a
REGISTERED si el anticipo deja de ser suficiente; no puede dejar total inferior
al neto pagado. Los totales cero no generan pagos ficticios.

Fabricación exige CUSTOM/CONFIRMED, anticipo, prescripciones y reservas propias.
Se seleccionan explícitamente los detalles/cantidades consumidos, sin inferir todos
los materiales de requires_manufacturing. El costo externo es un total real que
sustituye el anterior y no modifica precios ni se duplica en costos de productos.
READY no requiere saldo cero; entregar sí. DIRECT finaliza sin fabricación.

EXIT consume reservado, conserva disponible y se vincula al detalle con costo
histórico. La entrega descuenta solo lo pendiente, sin repetir materiales usados.
El pedido y las existencias se bloquean en orden estable. Pagos, estados, costos
e inventario involucrados se confirman o revierten juntos. delivered_at proviene
del servidor; no se añadió manufacturing_started_at.

Resultados reales: **535 Flask + 114 Django + 142 React + 12 integración = 803
pruebas aprobadas**. Compose mantiene cuatro servicios healthy; migración aplicada,
modelos coherentes y build correcto. Persiste el aviso de bundle mayor a 500 kB.

HU-46/HU-53 y las integraciones de HU-42/HU-44 tienen sus criterios funcionales
del incremento cubiertos. HU-56 CA-08 queda parcial respecto a idempotencia durable
de POST: sin una clave aprobada no se distingue un reintento de otro pago legítimo.
La UI bloquea doble envío, consulta estado tras fallos de red y no reenvía pagos
automáticamente. No se presenta esa limitación como resuelta.

SPEC-008 dejó pendientes las cancelaciones que integra SPEC-009; RN-12 conserva portal y
solicitudes; RN-16, reporte de utilidades. Siguen pendientes cuentas Auth0 reales,
revisión completa móvil/teclado y benchmark con 100.000 transacciones. No se
implementaron caja, laboratorios ni reportes económicos. Cancelaciones/reembolsos
se describen en el incremento siguiente.

- [Contrato API](docs/api/payments-manufacturing-delivery.md).
- [Modelo de seis campos](docs/models/payments.md).
- [Reglas, transacciones y límites](docs/rules/payments-manufacturing-delivery.md).
- [Diagrama de estados](docs/states/orders.md).
- [Criterios por HU e integraciones](docs/traceability/HU-56-HU-46-HU-53.md).
- [Archivos, commits, comandos y pruebas](docs/verification/SPEC-008.md).

## Cancelaciones y reembolsos — HU-54 y HU-59

Rama `feature/cancellations-refunds`, desde 65a198d, último commit revisado de
SPEC-008. Depende del PR #86 abierto y sus predecesores: #79 → #80 → #81 → #82 →
#83 → #84 → #85 → #86 → #87. Publicada por autorización posterior mediante el
[PR #87](https://github.com/agustinmend/AplicacionesWebFinal/pull/87), en borrador
hacia main, sin aprobación, merge ni cierre de issues; conserva sus 11 commits.

Sin tablas, campos ni migraciones nuevas: se reutilizan CANCELLED, REFUND y el
historial de inventario. Django conserva 0001..0011 aplicadas; SQLAlchemy mapea
las mismas tablas del esquema content. No se añadieron dependencias ni variables.

En el detalle de [Pedidos](http://localhost/pedidos), el personal autorizado
consulta las consecuencias y confirma una cancelación definitiva. Se admite
REGISTERED, CONFIRMED, IN_MANUFACTURING o READY. Se liberan solo reservas propias
utilizables mediante RELEASE; consumos, pérdidas y defectos no regresan al stock.
El pedido conserva detalles, precios, descuentos, costos y pagos históricos.

El reembolso se registra por separado en ese mismo detalle, en efectivo o QR,
únicamente después de cancelar. Su máximo restante es:

`max(0, dinero recibido − costo histórico de materiales consumidos − reembolsos previos)`.

El costo procede de los EXIT del pedido, sin usar el catálogo actual ni deducir
manufacturing_cost. Un anticipo de Bs 500 y materiales de Bs 180 permiten devolver
hasta Bs 320; después de devolver Bs 200 quedan Bs 120. No hay penalidad automática
ni deuda nueva cuando el costo supera lo pagado. El saldo exigible de CANCELLED es
cero; su total original se muestra como histórico.

| Operación | Permiso existente |
|---|---|
| Consultar y confirmar cancelación | cancel:orders |
| Consultar máximo y registrar reembolso | create:refunds |
| Consultar historial paginado PAYMENT/REFUND | read:payments |
| Mostrar costos internos | read:costs |

Revisar estas asignaciones manuales en Auth0 y renovar el token si cambian. No se
modificó el tenant. Las API siguen validando permisos con requires_auth; React no
es el mecanismo exclusivo de autorización. Las respuestas comerciales no incluyen
mediciones clínicas.

Cada operación bloquea el pedido y confirma una única transacción. Cancelar bloquea
además productos/inventarios en orden estable. Los errores revierten estado,
existencias y movimientos; un REFUND fallido no deja dinero registrado. Las pruebas
PostgreSQL verifican cancelación/reembolso simultáneo y carreras con entrega/pago.
Ante respuesta de red desconocida se consulta el estado; no se reenvía automáticamente.
Sin clave durable aprobada no se promete idempotencia de POST por contenido idéntico.

Resultados reales: **587 Flask + 114 Django + 159 React + 16 integración = 876 pruebas
aprobadas**. Build correcto, cuatro servicios healthy y conexiones PostgreSQL comprobadas.
No se detectaron cambios de modelos ni migraciones pendientes. Vite mantiene el aviso
previo de bundle mayor a 500 kB.

HU-54 tiene sus siete criterios funcionales cubiertos. HU-59 cubre CA-01..07; CA-08
queda parcial hasta los reportes económicos de RN-16/RN-17. Los REFUND y netos por
pedido ya están preparados, sin implementar caja/reportes ni cerrar issues. La lectura
del historial excluye ajustes reservados no utilizables; crear esos ajustes permanece
fuera de este incremento. Pendientes manuales: cuentas Auth0 reales y recorrido completo
móvil/teclado.

- [Contrato API](docs/api/cancellations-refunds.md).
- [Fórmulas, historial y transacciones](docs/rules/cancellations-refunds.md).
- [Modelo reutilizado, sin migraciones nuevas](docs/models/payments.md).
- [Estados](docs/states/orders.md).
- [Criterios por HU y SPEC](docs/traceability/HU-54-HU-59.md).
- [Archivos, commits, comandos y resultados reales](docs/verification/SPEC-009.md).

## Gestión y cierre de caja — HU-61

SPEC-010 se implementa exclusivamente en **Django REST Framework y Django ORM**.
Flask mantiene pedidos/pagos/reembolsos y no tiene rutas ni modelos de caja.
Django consulta las mismas filas PostgreSQL, sin HTTP entre backends ni duplicación.

Rama `feature/cash-management`, desde f2213d8 de SPEC-009, todavía sin integrar.
Orden de integración: #79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 →
#88. Publicada por autorización posterior mediante el
[PR #88](https://github.com/agustinmend/AplicacionesWebFinal/pull/88), en borrador
hacia main, conservando sus 13 commits, sin aprobación, merge ni cierre de issues.

La migración **0012_create_cash_expenses_and_closings** crea solo cash_expenses
(seis campos) y cash_closings (13 campos), dentro de content. Incluye UNIQUE por
sucursal/fecha, restricciones monetarias e índices de fecha/sucursal; Payment
añade un índice de fecha sin nuevos campos. No cambian dependencias ni variables.

En [Caja](http://localhost/caja), selecciona sucursal y jornada. El resumen
usa America/La_Paz y la fecha de cada transacción, incluso para pedidos anteriores
o cancelados. Se distinguen pagos, reembolsos y egresos; los costos de productos
y fabricación no se registran automáticamente como salidas de efectivo.

```text
Efectivo esperado = inicial + ingresos CASH − egresos − reembolsos CASH
Diferencia = contado − esperado
Neto QR = ingresos QR − reembolsos QR
```

El efectivo inicial se indica al cerrar, sin apertura formal ni turnos. Un faltante,
sobrante o esperado negativo se conserva y muestra. Se pueden cerrar jornadas con
diferencias y observaciones, sin ajustes, sanciones ni bloqueos comerciales automáticos.

El cierre recalcula los cinco agregados en **una sola sentencia SQL del ORM**,
para compartir la instantánea PostgreSQL y evitar multiplicar hechos económicos.
transaction.atomic registra el cierre y la restricción única resuelve concurrencia.
Los importes guardados permanecen históricos: si aparecen movimientos posteriores,
el resumen/detalle muestra la diferencia sin reescribir ni reabrir el cierre.

El historial combina payments y cash_expenses mediante UNION ALL, con búsqueda,
filtros, ordenamiento y paginación de servidor. Los cierres tienen filtros por
sucursal, período y diferencia. El detalle muestra responsable, observaciones,
efectivo y QR históricos. React usa exclusivamente djangoApi para esta página.

| Operación | Permiso existente |
|---|---|
| Consultar caja, resumen e historial | read:cash |
| Registrar egreso | create:cash-expenses |
| Registrar cierre | create:cash-closings |

Mantener las asignaciones manuales Auth0 y renovar el token tras cambios. No se
modificó el tenant ni se concedieron permisos locales por rol. Los responsables
y timestamps vienen del backend, sin información clínica ni costos privados.

Resultados finales ejecutados: **587 Flask + 170 Django + 177 React + 19 integración
= 953 pruebas aprobadas**. React se verificó con `npm test -- --maxWorkers=1` tras
un fallo intermitente previo de PrescriptionsPage.test.jsx: su comprobación de recarga
asíncrona no espera el efecto. Ese archivo/módulo no se modificó y queda señalado
para revisión posterior. Las 18 pruebas nuevas de caja pasaron también en paralelo.
Build correcto; persiste el aviso anterior de bundle mayor a 500 kB. Cuatro servicios
healthy, migraciones 0001..0012 aplicadas y ambas API con PostgreSQL conectado.

HU-61 cubre sus 15 criterios funcionales. Pendientes manuales: cuentas Auth0 reales,
revisión completa móvil/teclado y benchmark de 100.000 filas por conjunto. Los egresos
no tienen una clave durable de idempotencia aprobada: ante respuesta desconocida
se consulta el estado, conserva el formulario hasta revisión y no se reenvía POST.
El cierre duplicado sí está protegido por la base de datos.

No se implementaron utilidades, dashboard administrativo completo, bancos, apertura,
turnos, reapertura o edición/eliminación de cierres/egresos. HU-59 CA-08 incorpora
ahora la lectura económica de reembolsos en caja; los reportes de RN-16 siguen pendientes.

- [Contrato API Django](docs/api/cash-management.md).
- [Modelo y migración](docs/models/cash-management.md).
- [Regla RN-17](docs/rules/RN-17.md).
- [Arquitectura y responsabilidades](docs/architecture/cash-management.md).
- [Criterios y trazabilidad de HU-61](docs/traceability/HU-61.md).
- [Archivos, commits, comandos y evidencia](docs/verification/SPEC-010.md).

## Tres vistas administrativas — HU-68, HU-69 y HU-70

SPEC-011 utiliza Django REST Framework y Django ORM para consultar los datos
compartidos que registran Flask y el módulo de caja. No añade tablas, campos,
migraciones, dependencias ni variables de entorno. No guarda reportes calculados.

Rama local `feature/administrative-reports`, desde 19353cc de SPEC-010 sin integrar.
Dependencias: #79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88 →
SPEC-011. Todos los PR hacia main. Su publicación posterior está en
[PR #89](https://github.com/agustinmend/AplicacionesWebFinal/pull/89), todavía en borrador.

| Vista | Ruta React | Permiso existente |
|---|---|---|
| Utilidades | /reportes/utilidades | read:profits |
| Inventario administrativo | /reportes/inventario | read:inventory-report |
| Resumen financiero | /reportes/finanzas | read:financial-report |

Los reportes están en Django /api/reports, con filtros por sucursal/período,
indicadores globales y detalles paginados en servidor. Usan djangoApi y el mismo
Access Token. Mantener manualmente los permisos de reportes para las cuentas
autorizadas en Auth0; no se conceden por permisos operativos ni por roles locales.

Utilidades diferencia operaciones entregadas, canceladas y activas:

```text
Ingreso neto = PAYMENT − REFUND del pedido completo
Resultado entregado = ingreso neto − costo histórico de detalles activos − fabricación externa
Resultado cancelado = ingreso neto − costo histórico EXIT propio desde reservas − fabricación externa
Margen = resultado / ingreso neto × 100, solo si ingreso neto > 0
```

Los descuentos se informan sin volver a restarlos de lo cobrado. Los EXIT no duplican
costos ya incluidos en detalles entregados. Las reservas recuperadas no son pérdida.
Se muestran costos DEFECT/LOSS y egresos separados; no se fabrica una utilidad contable
exacta sin clasificación de esos egresos. Se permiten resultados y márgenes negativos.

Entregados usan delivered_at. Cancelados y anticipos activos usan la fecha de registro
del pedido, claramente identificada: no existe fecha de cancelación ni se infiere de
otro movimiento. Anticipos no se reconocen como utilidad. El resultado cancelado se
muestra separado, con el importe todavía potencialmente reembolsable.

Inventario distingue existencias actuales y movimientos históricos. Incluye productos
que controlan stock, activos o inactivos; un producto sin fila en la sucursal aparece
en cero sin crear un inventario. El consolidado suma por producto y detecta sucursales
bajas aunque otras tengan stock. La valoración es referencial con costos actuales,
sin FIFO/lotes/promedio histórico. Los filtros temporales afectan solo al historial.

Finanzas reutiliza RN-17: pagos/reembolsos por fecha y método, egresos, neto en efectivo,
neto QR y flujo total. El efectivo inicial no es ingreso. Los cierres conservan valores
originales, responsable y observaciones; faltantes y sobrantes se muestran separados.
La búsqueda/tipo del detalle acotan su tabla; los indicadores generales mantienen el
período/sucursales. No hay formularios operativos ni gráficos decorativos nuevos.

Las sumas de pagos, detalles y consumos utilizan agregaciones independientes o
subconsultas para evitar multiplicaciones entre relaciones. Los indicadores abarcan
todos los registros filtrados y no la página actual. La UI ignora respuestas antiguas,
permite reintentar consultas y limpia información al cerrar sesión.

Resultados finales reales: **587 Flask + 206 Django + 195 React + 24 integración =
1012 pruebas aprobadas**. React se ejecutó con `--maxWorkers=1` por la intermitencia
anterior documentada; ese módulo no se modificó. Los reportes tienen 36 pruebas Django,
18 React y cinco recorridos nuevos de integración. Build correcto, cuatro servicios
healthy, ambas API con PostgreSQL conectado y sin migraciones nuevas/pendientes.

HU-68 y HU-69 cubren sus ocho criterios funcionales; HU-70, sus once criterios
vigentes (el issue no tiene CA-04). Pendientes manuales: Auth0 real, revisión completa
móvil/teclado y benchmark masivo. Persiste el aviso previo de bundle mayor a 500 kB.
No se implementaron contabilidad general, bancos, predicciones, exportaciones o datos
sintéticos definitivos. Los límites temporales/contables se explican en cada vista.

- [Contrato API y fórmulas](docs/api/administrative-reports.md).
- [RN-16 y reconocimiento económico](docs/rules/RN-16.md).
- [Arquitectura de las tres vistas](docs/architecture/administrative-reports.md).
- [Criterios por HU y especificación](docs/traceability/HU-68-HU-69-HU-70.md).
- [Archivos, commits, comandos, pruebas y problemas](docs/verification/SPEC-011.md).

## Catálogo y portal del cliente — SPEC-012

SPEC-011 está publicada como [PR #89](https://github.com/agustinmend/AplicacionesWebFinal/pull/89),
en borrador hacia main, conservando sus 13 commits y Refs #68/#69/#70.
`feature/customer-portal` parte de b158e31 todavía sin integrar. Dependencias:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88 → #89 → SPEC-012.
Todos los PR tienen main como destino. SPEC-012 está publicada como
[PR #90](https://github.com/agustinmend/AplicacionesWebFinal/pull/90), en borrador,
sin aprobar ni integrar. [Evidencia de corrección y PR](docs/verification/SPEC-012-backend-distribution.md).

| Página React | Acceso |
|---|---|
| /catalogo | Público, sin sesión |
| /mis-graduaciones | read:own-prescriptions |
| /mis-pedidos | read:own-orders |
| /solicitar-pedido | create:own-orders |
| /pedidos, revisión de solicitudes | Lectura operativa y review:orders; descuentos con permisos específicos |

Flask implementa las operaciones del portal. El catálogo muestra productos activos,
características existentes, imagen, **precio normal** y disponibilidad por sucursal
sin cantidades privadas. Promociones vigentes únicamente informativas: nombre,
descripción y fechas. No hay precios promocionales automáticos ni descuentos
seleccionables por el cliente. Búsqueda/filtros/orden/paginación se ejecutan en SQL.

La identidad privada se resuelve desde el sub validado, users.auth0_sub y
customers.user_id. Las consultas filtran por cliente en backend; un recurso ajeno
responde el mismo 404 que uno inexistente. Sin asociación devuelve 403, sin token 401.
No se vincula por correo ni se almacenan roles/permisos o contraseñas en PostgreSQL.
Se conservan las cuentas, roles, conexiones y sincronización Auth0 ya existentes.

Mis graduaciones muestra medidas propias de solo lectura y referencias a pedidos.
Mis pedidos incluye estado, importes históricos, medidas propias y fechas existentes;
READY significa listo para recoger. Cancelados/rechazados no muestran deuda exigible.
El modelo guarda precios históricos, pero las características descriptivas provienen
del catálogo actual; no se inventan snapshots o fechas no disponibles.

La solicitud usa únicamente sucursal/productos/cantidades/prescripciones propias.
El servidor determina cliente, creador, tipo, precios y costos; guarda
ONLINE/PENDING_REVIEW, descuento cero y referencias de descuento NULL. No reserva,
cobra ni fabrica. Una referencia anterior reconsulta precios vigentes y permite
cambiar cantidades; no copia descuentos, pagos o estados. El importe visual es
preliminar y no se envía como precio o total autorizado.

El personal revisa desde Pedidos y acepta hacia REGISTERED o rechaza hacia REJECTED.
Aceptar revalida precios, políticas, recetas y disponibilidad y reserva en una sola
transacción. Rechazar conserva detalles sin movimientos. Bloqueos evitan doble
aceptación, aceptación/rechazo simultáneos y stock negativo. Después de aceptar se
reutilizan pagos, fabricación, entrega y cancelaciones existentes.

Único cambio de esquema: **0013_promotion_description**, TEXT nullable; ningún campo
o tabla adicional. La descripción se puede editar en el formulario de promociones.
El comando Flask `associate-demo-customer` asocia clientes/identidades existentes mediante
valores explícitos confirmados y rechaza reemplazos. Procedimiento reproducible:
[clientes de demostración](docs/setup/customer-demo.md). Su ejecución en la base
principal sigue pendiente de los dos sub e IDs confirmados; no se inventaron cuentas.

Verificaciones reales: **623 Flask + 207 Django + 220 React + 30 integración = 1080
pruebas aprobadas**. Flask, Django e integración se repitieron tras mover el inicializador
a Flask; React/build corresponden a la verificación previa, sin cambios de frontend.
React completo con `--maxWorkers=1`; cuatro servicios healthy,
ambas conexiones PostgreSQL correctas, build aprobado y migraciones aplicadas.
Dos identidades CUSTOMER controladas verifican pertenencia; concurrencia y rollback
se probaron con PostgreSQL. No se validó el tenant Auth0 real ni un volumen masivo.

Pendientes manuales: asociaciones confirmadas, acceso real con Google/GitHub/clave,
recorrido operativo con responsables, revisión completa móvil/teclado y benchmark.
Se conserva el aviso de bundle mayor a 500 kB. No se implementaron registro de
cuentas, asignación automática de roles, pagos en línea, carrito persistente,
vinculación desde UI, envíos, notificaciones, reclamos ni refactorizaciones generales.

- [Contrato y trece endpoints](docs/api/customer-portal.md).
- [Arquitectura y reutilización](docs/architecture/customer-portal.md).
- [Estados de pedidos](docs/states/orders.md).
- [Criterios por HU e issues reales](docs/traceability/HU-75-HU-76-HU-77-HU-78-HU-73.md).
- [Archivos, comandos, commits y resultados](docs/verification/SPEC-012.md).

### Correcciones del portal del 16/12/2026

«Ver graduación» lleva el foco y desplaza la pantalla al detalle, que antes
quedaba después de toda la lista. Al cerrar, el foco vuelve al botón utilizado.
En las solicitudes, los resultados de «Buscar producto» se muestran en una lista
visible con precio normal y total de coincidencias; la búsqueda y paginación
siguen realizándose desde el catálogo público de Flask, sin `read:products`.

Los 39 permisos distintos usados por los decoradores de ambos backends coinciden
con la lista de permisos proporcionada. El portal utiliza exclusivamente sus
permisos `read:own-prescriptions`, `read:own-orders` y `create:own-orders`.
Los decoradores autorizan mediante `permissions`; los servicios verifican
pertenencia mediante `auth0_sub` y `customers.user_id`. No se añaden asignaciones
locales de permisos a roles ni cambios en Auth0.

Verificación: 232 pruebas de React, 628 de Flask en la base aislada y compilación
de Vite aprobadas. Las pruebas nuevas comprueban apertura/cierre y foco del
detalle, búsqueda/selección pública y ausencia de resultados. En Flask comprueban
que el permiso propio permite consultar la graduación sin permisos del personal,
que el rol por sí solo no autoriza y que las rutas clínicas del personal siguen
respondiendo 403. Chrome verificó la búsqueda con el catálogo local real y el
desplazamiento/foco del detalle con 20 graduaciones sintéticas y sesión simulada
solo en esa pestaña; no se inició sesión con cuentas reales durante esta revisión.
