# Verificación de SPEC-004 — 14/12/2026

Rama local: feature/spec-004-promotion-management, creada desde 9a50a22.
La especificación proporcionada se conservó en el commit independiente 8478166.
No se publicaron esta rama ni un PR de promociones y no se modificaron issues.

Antes de comenzar se creó, por autorización explícita del usuario, el
[PR #81 de productos hacia main](https://github.com/agustinmend/AplicacionesWebFinal/pull/81).
Está en borrador, sin aprobación ni merge. Incluye las dependencias de los PR
#79/#80 todavía pendientes en main. El único push de esta tarea fue el de la
rama anterior feature/spec-003-products-pricing-policies para abrir ese PR.

## Inspección y alcance

Se revisaron AGENTS.md, REGLAS.md/RN-02 y la infraestructura de productos,
políticas, Strategy, autenticación, paginación y errores. GitHub CLI permitió
recuperar HU-11, issue #11, completa y sin comentarios. La especificación estaba
inicialmente vacía; se informó y el usuario la guardó. Se leyó completa antes de
crear modelos o modificar la implementación. No se inventaron los ocho campos.

El incremento implementa gestión de promociones y reglas reutilizables de
vigencia/descuento. No implementa HU-17, pedidos, acumulación, descuentos
negociados, catálogo público, relaciones a productos ni tareas programadas.
HU-11 y RN-02 conservan pendientes de integración documentados en la matriz.

## Implementación

- Migración 0006_create_promotions: una tabla en content, exactamente ocho
  columnas, FK obligatoria a users, restricciones e índices justificados.
- SQLAlchemy mapea esa tabla; Django sigue siendo el único responsable del esquema.
- Cinco endpoints Flask por capas. Rutas reciben/serializan, servicios validan y
  asignan atributos, repositorios ejecutan consultas y persistencia.
- requires_auth comprueba read/create/update:promotions. Los servicios no reciben
  permisos. only_current es un filtro de datos y restringe lectores comerciales.
- El creador se obtiene del sub validado y se reutiliza la sincronización de
  identidad existente. El servicio verifica que el usuario exista. Creador/id
  no se editan y se rechazan campos desconocidos.
- La vigencia es is_active y starts_at <= instante < ends_at. Una referencia UTC
  sirve para filtrar y serializar cada consulta; no se persiste is_current ni se
  cambia la habilitación al expirar. Varias promociones vigentes son válidas.
- promotion_rules centraliza vigencia, descuento y su validación conjunta. Dos
  estrategias puras, Decimal y ROUND_HALF_UP; descuento limitado al subtotal.
  No hay HTTP/ORM ni escrituras en esas funciones.
- React reutiliza estilos BEM, Button, Pagination, RequireAccess y flaskApi.
  Un formulario sirve para los dos tipos y para alta/edición. Las fechas se
  muestran/capturan en America/La_Paz y se envían con zona; fechas originales
  no modificadas conservan su precisión.
- Sin dependencias, variables de entorno ni cambios de Auth0 adicionales.

## Comandos ejecutados

Desde la raíz, GitHub CLI mediante su ruta instalada:

```powershell
& 'C:\Program Files\GitHub CLI\gh.exe' issue list --state all --limit 100 --json number,title,url
& 'C:\Program Files\GitHub CLI\gh.exe' issue view 11 --json number,title,body,comments,url,state
```

También se consultaron PR existentes y se creó #81 en borrador con base main y
descripción sencilla mediante --body-file. Se usaron git status/diff/log, rg y
lecturas de archivos antes de implementar, y commits por grupos revisables.

Generación de la migración, desde PowerShell:

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend-django/core:/app/core" django python manage.py makemigrations core --name create_promotions
```

Verificación final sobre servicios reconstruidos:

```powershell
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test
docker compose exec -T frontend npm run build
docker compose exec -T django python manage.py showmigrations core
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py check
docker compose config --quiet
docker compose ps
```

En desarrollo también se ejecutaron pytest/npm test en contenedores temporales
con tests/src montados en modo lectura. No se generaron datos masivos.

La prueba de integración usa una base aislada:

```powershell
$projectPath = (Get-Location).Path
docker compose run --rm --no-deps --volume "${projectPath}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
```

Las dependencias de ambos backends se instalan solo en ese contenedor temporal.
Se usa el mismo JWT RSA en ambas API y una descarga JWKS sustituida en pruebas;
no se contacta el tenant real. La prueba crea/edita promociones desde Flask,
lee la misma fila con Django y comprueba el descuento limitado al subtotal.

## Resultados reales

| Comprobación | Resultado |
|---|---|
| Flask completo | 292 aprobadas en la revisión final |
| Django completo | 73 passed, 1.99 s |
| React completo | 70 passed en 9 archivos, 3.65 s |
| Integración | 1 passed, 2.97 s |
| Total | 436 aprobadas |
| Build Vite | Correcto, 77 módulos; JS 552.04 kB y gzip 163.48 kB |
| Migraciones | core 0001 a 0006 [X] |
| migrate --check | Código 0, sin pendientes |
| makemigrations --check --dry-run | No changes detected |
| Django check | 0 problemas |
| Compose config | Código 0 |
| Compose servicios | postgres, django, flask y frontend healthy |
| GET health Flask/Django | HTTP 200, database ok en ambas API |
| GET React /promociones | HTTP 200, documento SPA servido |
| GET /api/promotions sin token | HTTP 401 con error JSON de requires_auth |
| Promociones después de pruebas | 0; no quedan registros artificiales |

El HTTP 200 de React no implica haber probado una cuenta autenticada en el tenant.
Los flujos privados están verificados mediante JWT firmados de prueba y tests de
componentes/integración. Las pruebas de catálogo usan transacción exterior y
savepoints revertidos; Django/integración usan una base aislada. Se conservó el
volumen y no se borraron los datos de desarrollo.

## Problemas detectados y resueltos

1. El archivo de especificación tenía 0 bytes. Se pidió guardarlo y se continuó
   solo con preparación independiente del PR hasta disponer de su contenido.
2. Una prueba de formato horario esperaba 08:34:56, pero el formato regional
   devolvía 8:34:56 a. m. Se fijó hourCycle h23 para una presentación uniforme de
   24 horas. La siguiente ejecución aprobó las 70 pruebas React.
3. Persiste el aviso previo de Vite por bundle mayor a 500 kB; build termina con
   código 0. No se añadieron bibliotecas para este módulo.
4. La revisión final quitó del subtotal del cálculo un límite técnico heredado
   del precio de producto: el subtotal no es una columna de esta especificación.
   El valor guardado del descuento conserva DECIMAL(12,2); el subtotal se valida
   como decimal finito no negativo sin inventar un límite de operación futuro.

## Criterios y pendientes

La [matriz](../traceability/HU-11.md) revisa los ocho criterios oficiales y los 17
de SPEC-004. Gestión, validaciones, consultas, permisos, vigencia, cálculo y UX
tienen cobertura ejecutada. CA-16 no supone que la HU completa esté terminada:
faltan aplicar/revalidar sobre pedidos y conservar descuentos históricos.
RN-02 permanece parcial hasta probar no acumulación en HU-17/pedidos.

Pendientes manuales: asignaciones de read/create/update:promotions en Auth0,
ensayo con cuentas reales, revisión visual móvil/teclado completa. No se modificó
el dashboard ni se introdujeron credenciales. No se ejecutó un benchmark con
100.000 promociones ni se afirmó haberlo hecho.

## Archivos creados y modificados

A: creado; M: modificado. Listado respecto del inicio de la rama (9a50a22).

```text
A	backend-django/core/migrations/0006_create_promotions.py
A	backend-django/tests/test_promotions.py
A	backend-flask/app/api/promotions.py
A	backend-flask/app/models/promotion.py
A	backend-flask/app/repositories/promotions.py
A	backend-flask/app/services/discount_strategies.py
A	backend-flask/app/services/promotion_rules.py
A	backend-flask/app/services/promotions.py
A	backend-flask/tests/test_promotion_rules.py
A	backend-flask/tests/test_promotions.py
A	docs/api/promotions.md
A	docs/models/promotions.md
A	docs/rules/RN-02.md
A	docs/specs/SPEC-004-promotion-management.md
A	docs/traceability/HU-11.md
A	docs/verification/SPEC-004.md
A	frontend/src/components/PromotionForm.jsx
A	frontend/src/pages/PromotionsPage.jsx
A	frontend/src/pages/PromotionsPage.test.jsx
A	frontend/src/utils/dates.js
A	frontend/src/utils/dates.test.js
M	backend-django/core/models.py
M	backend-django/tests/test_database.py
M	backend-flask/app/__init__.py
M	backend-flask/app/api/serializers.py
M	backend-flask/app/repositories/users.py
M	backend-flask/tests/test_database.py
M	frontend/src/api/flask.js
M	frontend/src/App.jsx
M	frontend/src/components/SessionNavigation.jsx
M	README.md
M	REGLAS.md
M	tests/integration/test_shared_token.py
```
