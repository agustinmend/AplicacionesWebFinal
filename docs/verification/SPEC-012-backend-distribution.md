# SPEC-012 — Distribución de backends y publicación

## Inspección

La rama feature/customer-portal estaba limpia en 888daac. Se conservaron sus 16
commits anteriores. No había PR para esa rama. GitHub CLI confirmó los issues reales
HU-75 #74, HU-76 #75, HU-77 #76, HU-78 #77 y HU-73 #73.

El catálogo, las trece rutas de catálogo/portal/revisión, la pertenencia y las
consultas React ya utilizaban Flask. El componente que sí estaba en Django era
la inicialización explícita de asociaciones de clientes de demostración.

## Corrección

- Flask conserva clientes, productos, promociones, inventario, prescripciones,
  pedidos, pagos, fabricación, catálogo y portal, incluidas sus asociaciones.
- Django conserva caja, cierres diarios y los reportes de utilidades, inventario
  y finanzas. Sigue creando y migrando todas las tablas compartidas.
- Se trasladaron servicio y repositorio de asociaciones a backend-flask y se
  sustituyó el comando Django por app/cli.py registrado en la fábrica Flask.
- Comando actual: flask --app wsgi:app associate-demo-customer. Mantiene asociación
  explícita, idempotencia, rechazo de reemplazos y ausencia de coincidencias por correo.
- El servicio usa db.session.begin y el repositorio SQLAlchemy bloquea usuario/cliente;
  el repositorio solo hace flush, sin commits independientes.
- Se trasladaron las dos pruebas de asociaciones a Flask; Django conserva la
  comprobación de description nullable en test_promotions.py. La integración prepara
  sus asociaciones mediante el CLI de Flask y continúa leyendo la misma PostgreSQL.
- Sin nuevas tablas, migraciones, campos, dependencias, permisos o cambios en Auth0.
  No se modificó código React ni se refactorizaron los módulos de caja/reportes.
- AGENTS.md, REGLAS.md, README, contrato, arquitectura, procedimiento y matriz
  aclaran la distribución. La evidencia original conserva los resultados anteriores.

## Comandos y resultados ejecutados

```powershell
docker compose up --build -d --wait
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T flask flask --app wsgi:app associate-demo-customer --help
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose ps
git diff --check
```

| Verificación de esta corrección | Resultado real |
|---|---|
| Flask asociaciones + portal dirigidas | 36 aprobadas, 3,29 s |
| Integración dirigida del portal | 6 aprobadas, 4,80 s |
| Flask completo | **623 aprobadas, 44,94 s** |
| Django completo | **207 aprobadas, 4,43 s** |
| Integración completa | **30 aprobadas, 15,89 s** |
| Compose | Cuatro servicios running/healthy |
| Django check/migraciones | Sin problemas, No changes detected y migrate --check correcto |
| CLI Flask | Ayuda disponible con ambas opciones obligatorias |
| Comandos Django | associate_demo_customer no está registrado |

No se volvió a ejecutar React/build porque su código no cambió. Su evidencia previa
real es 220 pruebas aprobadas y build correcto con aviso de bundle >500 kB.
La combinación de suites verificadas sigue sumando **1080**, ahora distribuida como
623 Flask + 207 Django + 220 React + 30 integración. No son 1080 pruebas ejecutadas
de nuevo durante esta corrección; las 220 React pertenecen a la verificación anterior.
Los subconjuntos dirigidos no se suman de nuevo. Ninguna prueba ejecutada falló.

HTTP comprobado con Invoke-WebRequest:

- Flask :8001/api/catalog/products: 200 sin token.
- Flask :8001/api/me/orders: 401 sin token.
- Django :8000/api/catalog/products y /api/me/orders: 404.

El procedimiento real usa el contenedor Flask y permanece pendiente de recibir los
dos auth0_sub e IDs confirmados. No se crearon cuentas, clientes o asociaciones
definitivas para sustituirlos. Las integraciones comprueban dos identidades CUSTOMER,
recursos propios/ajenos, pagos/entrega, concurrencia y rollback en bases de prueba.

## Control de versiones

El usuario autorizó publicar SPEC-012 y crear su PR hacia main. Se mantienen los
16 commits originales y se añaden commits descriptivos de corrección/documentación.
La rama conserva la base b158e31 de SPEC-011, PR #89, con sus dependencias previas.
Se publicó mediante push de feature/customer-portal y se creó, sin duplicar,
[PR #90](https://github.com/agustinmend/AplicacionesWebFinal/pull/90), en borrador
hacia main, titulado feat: HU-75, HU-76, HU-77, HU-78, HU-73 - Catálogo y portal del cliente.
Utiliza Refs #74, #75, #76, #77 y #73; no Closes. No se aprueban PR,
no se realiza merge ni se cierran issues.

Commits añadidos a los 16 originales:

- 7d6e6ae fix: trasladar la inicialización de clientes de Django a Flask.
- b310581 docs: precisar responsabilidades de Flask y Django.
- docs: registrar publicación del portal hacia main (este cierre documental).

Se comprobó que 888daac sigue siendo ancestro del HEAD, por lo que no se reescribió
el historial existente. diff --check correcto. Revisión de los 56 archivos del
incremento contra valores privados PASSWORD/SECRET de .env: cero coincidencias.
