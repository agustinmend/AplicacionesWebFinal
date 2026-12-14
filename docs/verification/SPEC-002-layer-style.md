# HU-01 — Capas de clientes al estilo del examen

Fecha: 14/12/2026. Rama: feature/spec-002-customer-management.
Trazabilidad: HU-01, issue #1.
Se revisaron AGENTS.md, SPEC-002 y el servicio completo de reservas del archivo
adjunto. Se volvió a consultar el issue con GitHub CLI: conserva los ocho
criterios originales y no tiene comentarios. No se modificó el issue.

## Corrección realizada

La implementación inicial utilizaba insert/update con RETURNING para devolver
filas y evitar la recarga de objetos tras el commit. Ese enfoque complicaba la
explicación frente al estilo del examen. Ahora el repositorio devuelve objetos
Customer y utiliza los métodos habituales del ORM.

| Capa | Responsabilidad y archivo |
|---|---|
| API | api/customers.py declara customers_bp con su url_prefix, lee parámetros/cuerpo, aplica requires_auth, llama a customer_service y devuelve JSON |
| Serializadores de presentación | api/serializers.py contiene customer_to_dict, customers_to_list y customer_page_to_dict |
| Servicios | services/customers.py valida, normaliza, comprueba existencia, prepara la búsqueda y calcula offset; asigna los tres atributos editables al actualizar |
| Excepciones de servicios | services/errors.py contiene BusinessRuleError, ValidationError y NotFoundError |
| Repositorios | repositories/customers.py consulta con Customer.query/db.session.get, crea con Customer(...)/add/commit y guarda mediante save_customer |
| Errores HTTP | api/error_handlers.py traduce las excepciones y conserva 400/401/403/404, sus códigos y error.fields |

Flujo de edición:

1. La ruta obtiene data y llama a customer_service.update_customer.
2. El servicio valida todos los campos antes de asignar ningún atributo.
3. get_customer obtiene el modelo y genera NotFoundError si no existe.
4. El servicio asigna full_name, phone y email.
5. save_customer confirma la operación y devuelve el modelo.
6. La ruta convierte ese objeto con customer_to_dict y responde.

El repositorio conserva únicamente la construcción de consultas y persistencia.
El filtro ILIKE, ORDER BY, COUNT, OFFSET y LIMIT se ejecutan en PostgreSQL; no son
reglas de negocio. La lista de campos permitidos, los límites, la normalización
de la búsqueda y el cálculo del desplazamiento se resuelven en el servicio.
Los caracteres % y _ se escapan allí para buscarlos literalmente; eso no utiliza
expresiones regulares. El listado sigue haciendo dos SELECT y no consulta User
por cada cliente.

El teléfono se comprueba recorriendo sus caracteres: debe contener algún dígito
y solo símbolos habituales de formato. El correo se comprueba con split, count,
isspace y condiciones simples. Los números de página se convierten con int y
try/except. Se retiraron todas las expresiones regulares del servicio de clientes.

Los commits de alta y edición quedan en el repositorio, igual que en el examen;
cada caso actual guarda un solo objeto. La sesión puede releer ese objeto cuando
el serializador accede a sus atributos después del commit. Se acepta ese
comportamiento normal del ORM para mantener el código sencillo. No se modifica
la configuración global de sesión ni la sincronización de identidad de Auth0.

No se copian strategies, fechas de hotel, conflictos ni reglas de reservas.
ValidationError conserva fields porque React necesita identificar errores por
campo. Se mantiene el JSON estructurado del proyecto, aunque el ejemplo del
examen devolvía una cadena. No se cambia código de React.

## Archivos

- Modificados backend-flask/app/__init__.py, api/customers.py,
  services/customers.py y repositories/customers.py.
- app/errors.py se mueve a app/services/errors.py y se adapta a la jerarquía.
- app/api/errors.py se mueve a app/api/error_handlers.py.
- app/serializers/customers.py se mueve a app/api/serializers.py; se elimina
  app/serializers/__init__.py. La carpeta anterior queda sin archivos de código.
- Actualizados README, ADR-001, contrato de clientes, modelo, matriz HU-01 y la
  referencia histórica del informe inicial. Se añade este informe.

No cambian modelos, campos, índices, migraciones, permisos ni endpoints. user_id
continúa sin poder establecerse ni modificarse. No se añaden dependencias.

## Comandos y resultados reales

```powershell
& 'C:\Program Files\GitHub CLI\gh.exe' issue list --state all --search 'HU-01 in:title' --limit 10 --json number,title,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 1 --json number,title,body,comments
docker compose build flask
docker compose run --rm --no-deps flask pytest -q -p no:cacheprovider
docker compose run --rm --no-deps --volume "${PWD}/frontend/src:/app/src:ro" frontend npm test -- --run
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --quiet --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose up --build -d --wait
git diff --check
```

| Prueba | Resultado |
|---|---|
| Flask | 110 aprobadas, sin modificar sus pruebas funcionales |
| React | 43 aprobadas |
| Integración con Django/PostgreSQL | 1 aprobada |
| Total de esta revisión | 154 aprobadas, ninguna fallida |
| Docker Compose | PostgreSQL, Django, Flask y React saludables después de reconstruir |

Se conservan los casos de teléfono/correo inválidos, campos protegidos, identidad
y fecha originales, paginación, orden estable, permisos, formulario y búsquedas
obsoletas. La prueba cruzada sigue comprobando el mismo token, la identidad y la
tabla customers compartida. No se ejecutó de nuevo la suite individual Django
ni la compilación React porque sus fuentes no cambiaron. Las 49 pruebas Django
del informe inicial no se presentan como ejecutadas en esta revisión.

Los ocho criterios de HU-01 siguen cubiertos por las mismas pruebas. Permanecen
las comprobaciones manuales del tenant Auth0 y de la interfaz autenticada que ya
estaban documentadas. No se hizo push ni PR de HU-01; los cambios se guardan en
commits locales para revisión.
