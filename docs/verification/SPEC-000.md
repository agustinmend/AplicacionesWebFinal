# Verificación de SPEC-000 — Óptica Río

Fecha local: 13/12/2026. Rama: `bootstrap/spec-000-project-bootstrap`.

Este informe conserva el registro de la entrega inicial. Los ajustes solicitados
el 14/12/2026, incluida la eliminación de archivos y la nueva configuración, se
documentan en [SPEC-000-corrections.md](SPEC-000-corrections.md).

La especificación recibida se encuentra en `docs/SPEC-000-project-bootstrap.md`,
no en `docs/specs/`. Se leyó completa antes de modificar archivos. Se conservaron
su contenido, las entrevistas, `AGENTS.md` y `REGLAS.md`. Los seis documentos
inicialmente sin seguimiento se registraron en el commit independiente `72faf38`.
`main` conserva el commit inicial `0edee63`.

## Implementación y decisiones

- Flask: Application Factory, Blueprint `/api`, SQLAlchemy y esquema `content`.
  Salud mediante API → servicio → repositorio, sin modelos ni creación de tablas.
- Django: proyecto generado ejecutando `django-admin startproject config .` y
  app creada con `python manage.py startapp core`. La herramienta disponible al
  generar la plantilla era Django 4.2.11; el entorno final está fijado y probado
  con Django 5.2.20 LTS. Configuración exclusivamente PostgreSQL, DRF, CORS,
  Admin y capas preparadas sin modelos de dominio.
- Django crea `content` mediante `ensure_schema`, un comando idempotente que
  accede a su repositorio de infraestructura. Luego ejecuta sus migraciones
  iniciales. Flask espera a que Django esté saludable para evitar una carrera
  con la creación del esquema. No hay un servicio adicional de migraciones.
- Ambos endpoints `/api/health` comprueban la conexión y `current_schema()`;
  devuelven 200 si funcionan y 503 ante errores de base de datos.
- Manejo centralizado de errores JSON: 404, 405, errores de base y errores
  inesperados, sin detalles internos en las respuestas. Django conserva JSON
  para rutas API inexistentes incluso con el modo de desarrollo habilitado.
- React con Vite y JavaScript, React Router y clientes independientes basados
  en `fetch`; no se añadió Axios ni un framework visual. Un componente común
  muestra carga, éxito, error y reintento por API, con límite de ocho segundos.
- Compose contiene exactamente `frontend`, `flask`, `django` y `postgres`.
  Todos tienen comprobaciones de salud. PostgreSQL usa volumen persistente;
  el navegador usa URL públicas y los contenedores nombres de servicio.
- Dependencias Python directas y transitivas fijadas, lockfile npm y versiones
  explícitas de imágenes. `tzdata` permite reproducir la zona `America/La_Paz`.
- Secretos generados para este entorno únicamente en `.env`, ignorado por Git.
  `.env.example` no contiene contraseñas ni claves utilizables.

## Archivos creados y modificados

Modificado: `README.md` (documentación completa de instalación, arquitectura,
variables, pruebas, migraciones, URLs, persistencia y diagnóstico).

Archivos nuevos de infraestructura:

- Raíz: `.env.example`, `.gitignore`, `.gitattributes`, `docker-compose.yml`.
- `backend-flask/`: `Dockerfile`, `.dockerignore`, `requirements.txt`,
  `pytest.ini`, `wsgi.py`; `app/__init__.py`, `app/config.py`,
  `app/extensions.py`; `app/api/{__init__,health,errors}.py`;
  `app/services/{__init__,health}.py`;
  `app/repositories/{__init__,health}.py`; `app/models/__init__.py`;
  `tests/{conftest,test_health,test_database}.py`.
- `backend-django/`: `Dockerfile`, `.dockerignore`, `requirements.txt`,
  `pytest.ini`, `entrypoint.sh`, `manage.py`;
  `config/{__init__,settings,urls,wsgi,asgi}.py`;
  `core/{__init__,apps,models}.py`;
  `core/api/{__init__,health,errors}.py`;
  `core/services/{__init__,health}.py`;
  `core/repositories/{__init__,health,schema}.py`;
  `core/migrations/__init__.py`, `core/management/__init__.py`,
  `core/management/commands/{__init__,ensure_schema}.py`;
  `tests/{conftest,test_health,test_database}.py`.
- `frontend/`: `Dockerfile`, `.dockerignore`, `package.json`,
  `package-lock.json`, `vite.config.js`, `index.html`;
  `src/{App,main}.jsx`, `src/styles.css`;
  `src/api/{http,flask,django,http.test}.js`;
  `src/components/{ConnectionStatus,ConnectionStatus.test}.jsx`;
  `src/pages/HomePage.jsx`.
- Informe: `docs/verification/SPEC-000.md`.

Los archivos `AGENTS.md`, `REGLAS.md`, la especificación y las tres transcripciones
son evidencia de planificación preexistente; se incorporaron a Git sin cambios.
`.env` y el entorno virtual auxiliar local no se incorporan al repositorio.

## Comandos ejecutados y resultados

Inspección: `git status --short`, `git status --porcelain=v1
--untracked-files=all`, `git branch --show-current`, `git log`, `rg --files`,
lectura completa de `AGENTS.md` y de la especificación, revisión de `README.md`
y `REGLAS.md`, `docker version`, `docker compose version`, `docker info`,
`python --version`, `python -m django --version`, `node --version`,
`npm --version` y `Get-Command django-admin`.

Preparación:

```text
git switch -c bootstrap/spec-000-project-bootstrap
git add -- AGENTS.md REGLAS.md docs
git commit -m "docs: registrar planificación inicial de Óptica Río"
python -m venv backend-django/.venv
backend-django/.venv/Scripts/python.exe -m pip install "Django>=5.2,<5.3"
django-admin startproject config .       (dentro de backend-django)
python manage.py startapp core          (dentro de backend-django)
npm view ...                            (versiones y compatibilidad)
npm install --package-lock-only --ignore-scripts   (dentro de frontend)
docker compose config --quiet
docker compose build django flask
docker compose up -d --wait django flask
docker compose up --build -d --wait
```

El `.env` local se generó mediante Python `secrets.token_hex(32)` para cada
secreto, sin imprimir valores. Las primeras operaciones de Git y red encontraron
restricciones del sandbox; se realizaron las operaciones necesarias con permiso.
Docker Desktop se inició para disponer del motor Linux.

Verificaciones ejecutadas:

| Comando o comprobación | Resultado observado |
|---|---|
| `docker compose up --build -d --wait` | Construcción correcta y cuatro servicios saludables |
| `docker compose ps` | frontend, flask, django y postgres en ejecución y `healthy` |
| `docker compose exec -T flask pytest -q` | **10 passed** |
| `docker compose exec -T django pytest -q` | **10 passed** |
| `docker compose exec -T frontend npm test` | **7 passed**, dos archivos |
| `docker compose exec -T frontend npm run build` | Compilación correcta, 46 módulos |
| `docker compose exec -T frontend npm audit` | **0 vulnerabilidades** |
| `docker compose exec -T django python manage.py check` | Sin errores |
| `docker compose exec -T django python manage.py migrate --check` | Sin migraciones pendientes |
| `docker compose exec -T django python manage.py makemigrations --check --dry-run` | No changes detected |
| `docker compose exec -T django python manage.py showmigrations` | 18 migraciones propias aplicadas; core sin migraciones |
| `docker compose exec -T flask pip check` | Sin dependencias incompatibles |
| `docker compose exec -T django pip check` | Sin dependencias incompatibles |
| `docker compose config --quiet` | Configuración válida |
| `git diff --check` y `git diff --check 72faf38..HEAD` | Implementación sin errores de whitespace |
| `git diff --check main..HEAD` | Tres avisos en `REGLAS.md` preexistente, conservado sin modificaciones |

Las pruebas Flask verifican inicialización, salud con acceso real a PostgreSQL,
404/405/500/503, no filtración de errores, CORS permitido/rechazado, esquema y
ausencia de modelos. Las de Django prueban salud, los mismos errores, CORS,
PostgreSQL, migraciones completas, ausencia de tablas en `public` y de modelos
en `core`. pytest-django usa una base aislada que se elimina al terminar; una
señal exclusiva de pruebas prepara su esquema antes de aplicar las migraciones.

Las pruebas React comprueban los estados de carga, éxito, fallo y reintento, además
de URL configurable, rechazo de HTTP fallido, contrato inválido y URL ausente.

Verificaciones manuales de integración:

1. Solicitudes HTTP desde el anfitrión, con `Origin: http://localhost:5173`:
   ambas API respondieron 200, `database: ok` y la cabecera
   `Access-Control-Allow-Origin: http://localhost:5173`.
2. Navegador real en `http://localhost:5173`: ambas tarjetas mostraron
   «Conexión exitosa · PostgreSQL disponible».
3. Consulta SQL con `docker compose exec -T postgres psql -U optica_rio -d
   optica_rio -c ...`: exactamente diez tablas propias de Django en `content`,
   ninguna de dominio y 18 registros en `content.django_migrations`.
4. `docker compose stop postgres`: al recargar el navegador se observó carga,
   luego error en ambas API y sus respectivos botones de reintento.
5. `docker compose up -d --no-deps --force-recreate --wait postgres`:
   contenedor recreado conservando el volumen. La consulta a
   `content.django_migrations` siguió devolviendo 18 registros.
6. `docker compose up -d --wait`: los cuatro servicios volvieron a estar
   saludables. Se pulsaron los dos botones de reintento sin recargar la página;
   ambas tarjetas recuperaron el estado exitoso.

## Incidencias corregidas durante la implementación

- Docker inicialmente no tenía el motor disponible; se inició Docker Desktop.
- La versión inicial de Vitest 3.2.4 produjo tres alertas en npm. La resolución
  de Vitest 4.1.12 falló con `Cannot read properties of null (reading 'edgesOut')`
  tanto en Windows como en Docker. Se comprobó la compatibilidad de Vitest
  5.1.2 con Node 22 y Vite 7 y se regeneró el lockfile: instalación, pruebas,
  compilación y auditoría finalizaron correctamente.
- Un intento de instalar usando `npm --prefix frontend` buscó `package.json`
  en la raíz; se ejecutó desde el directorio frontend.
- Una construcción intermedia de frontend falló mientras su lockfile estaba
  siendo regenerado. La construcción completa posterior pasó con `npm ci`.
- Una solicitud HTTP desde el sandbox expiró; la misma comprobación ejecutada
  con permiso desde el anfitrión comprobó ambos 200 y CORS.
- La comparación completa con `main` detectó espacios finales preexistentes en
  `REGLAS.md` (líneas 3, 4 y 27). Se conservaron para respetar la evidencia de
  planificación y la restricción de no modificar reglas de negocio. La revisión
  de los cambios de implementación posteriores al commit de planificación pasó.

No hubo pruebas automatizadas fallidas: las suites ejecutadas aprobaron. Las
incidencias anteriores fueron de preparación, dependencias o construcción y se
corrigieron antes de la verificación final.

## Criterios de aceptación

| Criterio | Estado | Evidencia |
|---|---|---|
| CA-01 | Cumplido | Stack construido, cuatro servicios saludables |
| CA-02 | Cumplido | Arranque mediante un único comando Compose |
| CA-03 | Cumplido | Integración PostgreSQL aprobada en ambos backends |
| CA-04 | Cumplido | `current_schema() = content` y consulta de tablas |
| CA-05 | Cumplido | 18 migraciones aplicadas, sin pendientes |
| CA-06 | Cumplido | Flask sin modelos ni llamadas de creación de tablas |
| CA-07 | Cumplido | API → servicios → repositorios en ambos backends |
| CA-08 | Cumplido | Ambos `/api/health` responden 200 con base disponible |
| CA-09 | Cumplido | Navegador muestra conexión exitosa con ambas API |
| CA-10 | Cumplido | Pruebas y navegador: carga, éxito, error y reintento |
| CA-11 | Cumplido | 27 pruebas aprobadas |
| CA-12 | Cumplido | Secretos solo en `.env` ignorado; plantilla sin valores |
| CA-13 | Cumplido | README con configuración, arranque, URLs y pruebas |
| CA-14 | Cumplido | Volumen conserva migraciones tras recrear PostgreSQL |
| CA-15 | Cumplido | Sin HU, modelos de dominio, reglas, Auth0 ni datos sintéticos |

## Pendientes y límites

No quedan impedimentos técnicos conocidos dentro de SPEC-000. Se entrega un
entorno local de desarrollo, sin despliegue de producción. Auth0, modelos de
dominio, reglas de negocio e historias de usuario quedan para especificaciones
posteriores. No se creó un superusuario.

Los cambios se separan en commits descriptivos conforme a la autorización
confirmada. No se hicieron push, merge ni Pull Requests. Los servicios quedan
levantados para revisión.
