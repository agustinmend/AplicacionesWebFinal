# Óptica Río

Proyecto académico de Aplicaciones Web I. Esta entrega implementa únicamente
la infraestructura de [SPEC-000](docs/SPEC-000-project-bootstrap.md).
El archivo de especificación recibido está directamente en `docs/`.

El entorno contiene React, dos API independientes y una base PostgreSQL
compartida. Aún no hay modelos de dominio, historias de usuario, datos de ejemplo
ni autenticación del sistema. Auth0 se integrará en una especificación posterior.

## Stack y arquitectura

| Componente | Versiones principales | Responsabilidad prevista |
|---|---|---|
| Frontend | React 19.3.1, Vite 7.3.8, React Router 7.18.7, JavaScript | Presentación y clientes HTTP independientes |
| Flask | Python 3.12.12, Flask 3.1.3, SQLAlchemy 2.0.48 | Dominio operativo: clientes, productos, inventario, pedidos y pagos |
| Django | Python 3.12.12, Django 5.2.20 LTS, DRF 3.16.1 | Dominio administrativo y económico; todas las migraciones |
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
Los directorios de modelos están preparados sin modelos de negocio.

La clase `Config` de Flask lee las variables con `os.getenv`, incluida
`DATABASE_URL`. Django usa `os.environ.get` y carga el `.env` de la raíz con
`python-dotenv==1.2.4`. Su `settings.py` reúne cuatro archivos de
`config/components/` mediante `include()` de `django-split-settings==1.3.2`:
base de datos, plantillas, middleware y aplicaciones instaladas.

## Estructura

```text
backend-flask/
  app/{api,services,repositories,models}/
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
  src/{api,components,pages}/
  src/{App,main}.jsx  src/styles.css
  package.json  package-lock.json  vite.config.js  Dockerfile
docs/
  SPEC-000-project-bootstrap.md
  interviews/
  verification/SPEC-000.md
docker-compose.yml  .env.example  .gitignore
AGENTS.md  REGLAS.md  README.md
```

## Requisitos y configuración

- Git, Docker Engine y Docker Compose v2; en Windows, Docker Desktop con
  contenedores Linux iniciado.
- Puertos locales 5173, 8000 y 8001 disponibles.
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
| `VITE_FLASK_API_URL` | URL pública de Flask: `http://localhost:8001/api` |
| `VITE_DJANGO_API_URL` | URL pública de Django: `http://localhost:8000/api` |

Los contenedores se comunican por nombres de servicio. El navegador utiliza
`localhost`, porque no puede resolver los nombres internos `flask` y `django`.
Las URL de Vite son públicas y nunca deben contener secretos. CORS permite por
defecto `http://localhost:5173` y `http://127.0.0.1:5173`.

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

Para ejecutar en segundo plano y esperar la salud de los cuatro servicios:

```bash
docker compose up --build -d --wait
docker compose ps
```

Orden: PostgreSQL saludable → Django crea `content`, ejecuta migraciones y
expone su API → Flask → frontend. Flask espera a Django para que el esquema
esté listo. El comando de creación del esquema es idempotente y pertenece a
Django; no requiere scripts SQL de inicialización ni un quinto servicio.
El comando de arranque se define directamente en el Dockerfile de Django, sin
depender de un script `.sh` ni de su formato de saltos de línea.

| Acceso | URL |
|---|---|
| React | http://localhost:5173 |
| Flask health | http://localhost:8001/api/health |
| Django health | http://localhost:8000/api/health |
| Django Admin | http://localhost:8000/admin/ |

La página inicial muestra carga, éxito o error de cada API y permite reintentar
independientemente. Cada solicitud tiene un tiempo límite de ocho segundos.
Las clases CSS siguen BEM: bloque (`connection-status`), elemento
(`connection-status__state`) y modificador (`connection-status__state--error`).
Django Admin está configurado con los componentes propios de Django; no se crea
un superusuario ni se integra autenticación del sistema en esta etapa.

Los servicios usan servidores de desarrollo. PostgreSQL no publica su puerto al
anfitrión y los otros puertos se vinculan a `127.0.0.1`. Esta configuración es local.

## Migraciones y persistencia

**Django es el único responsable de crear o modificar tablas**, incluidas las
futuras tablas que utilice Flask. Flask no ejecuta `create_all()`, Alembic ni
Flask-Migrate. Los dos motores usan exclusivamente `search_path=content`.

Las migraciones iniciales crean solamente las tablas propias de Django
(Admin, auth, sesiones, tipos de contenido y registro de migraciones), sin tablas
de negocio. No confundir `auth_user` de Django con la futura tabla de dominio.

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

Con los cuatro servicios iniciados:

```bash
docker compose exec -T flask pytest -q
docker compose exec -T django pytest -q
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose exec -T frontend npm audit
docker compose exec -T django python manage.py check
```

Las pruebas de Flask verifican la factory, salud, errores 404/405/500/503, CORS,
PostgreSQL, `content` y ausencia de modelos. Sus consultas de integración solo leen
la base del entorno. Las de Django crean y eliminan automáticamente la base
aislada `test_optica_rio`, preparan su esquema antes de las migraciones y comprueban
salud, errores, CORS, PostgreSQL y las tablas/migraciones propias de Django. El
usuario local inicial de PostgreSQL tiene permiso para crear esa base de pruebas.
Las pruebas de React verifican carga, éxito, error, reintento y contrato HTTP.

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

Resultado de la entrega: 10 pruebas Flask, 10 Django y 7 React aprobadas;
compilación correcta y auditoría npm sin vulnerabilidades. La evidencia, comandos,
criterios CA-01 a CA-15 e incidencias corregidas están en el
[informe de verificación](docs/verification/SPEC-000.md).
La adaptación al estilo solicitado y sus comprobaciones están en el
[informe de correcciones](docs/verification/SPEC-000-corrections.md).
