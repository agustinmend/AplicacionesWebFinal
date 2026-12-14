# Correcciones de estilo y configuración de SPEC-000

Fecha local: 14/12/2026. Rama: `bootstrap/spec-000-project-bootstrap`.

## Cambios realizados

- Eliminado `.gitattributes` por solicitud del usuario. El arranque de Django
  queda directamente en el `CMD` de su Dockerfile; se elimina `entrypoint.sh`
  para evitar que los saltos de línea de Windows afecten su ejecución.
- Flask usa `error` como nombre del parámetro en los manejadores de excepciones.
  La clase `Config` usa `os.getenv`, lee `DATABASE_URL` y declara
  `SQLALCHEMY_TRACK_MODIFICATIONS = False` y `JSON_SORT_KEYS = False`. La factory
  aplica este último valor al proveedor JSON de Flask 3.
- Django usa `os.environ.get` para leer la configuración del entorno y carga
  el `.env` de la raíz mediante `python-dotenv==1.2.4`, sin sobrescribir las
  variables que ya existan. Compose continúa inyectándolas en los contenedores.
- Se crean los cuatro archivos pedidos en `config/components/` y se cargan
  desde `settings.py` mediante `include()` de `django-split-settings==1.3.2`.
  La configuración de PostgreSQL y del esquema `content` se conserva.
- Se usa exactamente `DEBUG = os.environ.get('DEBUG', False) == 'True'`.
  `.env.example` y Compose usan ahora `DEBUG`; Flask mantiene `FLASK_DEBUG`.
  Se añade `DATABASE_URL` a la plantilla y al entorno de Flask en Compose.
- Las clases del frontend siguen BEM, incluidas las de la página no encontrada.
  Ejemplos: `home-page`, `home-page__title`, `connection-status__state` y
  `connection-status__state--error`. Se conserva la lógica de conexión y reintento.
- Se actualiza el README con las variables, versiones, estructura y convención BEM.

La URL de Flask de la plantilla reutiliza las variables `POSTGRES_*`. Si el
usuario o la contraseña contienen caracteres reservados de URL, deben escribirse
con codificación porcentual en `DATABASE_URL`. Esto se documenta en el README.
El `.env` local existente se adaptó sin cambiar sus secretos y sigue ignorado.

## Archivos afectados

| Acción | Archivos |
|---|---|
| Creados | `backend-django/config/components/{__init__,database,templates,middleware,installed_apps}.py` |
| Creados | `docs/verification/SPEC-000-corrections.md` |
| Modificados | `backend-flask/app/{__init__,config}.py`, `backend-flask/app/api/errors.py` |
| Modificados | `backend-django/config/settings.py`, `backend-django/requirements.txt`, `backend-django/Dockerfile` |
| Modificados | `.env.example`, `docker-compose.yml` |
| Modificados | `frontend/src/App.jsx`, `frontend/src/pages/HomePage.jsx`, `frontend/src/components/ConnectionStatus.jsx`, `frontend/src/styles.css` |
| Modificados | `README.md`, `docs/verification/SPEC-000.md` |
| Eliminados | `.gitattributes`, `backend-django/entrypoint.sh` |

## Comandos y resultados reales

Antes de editar se ejecutaron `git status --short`, `git branch --show-current`,
`rg --files`, búsquedas con `rg` y lecturas de `AGENTS.md`, la configuración,
los Dockerfiles, las pruebas y los componentes del frontend. La rama era la de
trabajo y no había cambios pendientes.

| Comando o comprobación | Resultado |
|---|---|
| `docker compose config --quiet` | Configuración válida |
| `docker compose up --build -d --wait` | Construcción y arranque correctos |
| `docker compose exec -T flask pytest -q` | **10 passed** |
| `docker compose exec -T django pytest -q` | **10 passed** |
| `docker compose exec -T django python manage.py check` | Sin errores |
| `docker compose exec -T django python manage.py migrate --check` | Sin migraciones pendientes |
| `docker compose exec -T django pip check` | Sin dependencias incompatibles |
| `docker compose exec -T frontend npm test` | **7 passed** |
| `docker compose exec -T frontend npm run build` | Compilación correcta, 46 módulos |
| `docker compose ps` | Los cuatro servicios saludables |
| `git diff --check` | Sin errores de whitespace en las correcciones |

Se ejecutó además una comprobación de configuración en procesos Python aislados
dentro del contenedor Django: `DEBUG` ausente, `False` y `true` producen `False`;
solo `True` produce `True`. No se imprimieron valores secretos.

La revisión visual en el navegador confirmó la presentación de la página y
«Conexión exitosa · PostgreSQL disponible» para ambas API después de reconstruir.
Las pruebas de ambos backends incluyen acceso real a PostgreSQL.

## Cumplimiento y pendientes

Se aplicaron las correcciones solicitadas: eliminación de `.gitattributes`,
nombre `error`, estilo de `Config`, `os.environ.get`, dotenv con versión fijada,
cuatro componentes cargados con `include()`, expresión exacta de `DEBUG` y BEM.
No se modificaron requisitos de negocio ni se añadieron funcionalidades.

Las 27 pruebas automatizadas aprobaron y no quedan impedimentos conocidos.
Se preparan commits pequeños por responsabilidad. `main` permanece intacto;
no se realizan push, merge ni Pull Requests.
