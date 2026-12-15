# SPEC-011 — Reportes administrativos

## Inspección y control de versiones

Se revisaron AGENTS.md, SPEC-011 completa, RN-08/09/10/16/17, arquitectura Django,
modelos compartidos, decoradores, servicios/consultas de caja y cliente React.
GitHub CLI localizó y recuperó completas HU-68 #68, HU-69 #69 y HU-70 #70.
HU-70 absorbe HU-62 y conserva la numeración oficial de criterios sin CA-04.
No se encontraron contradicciones entre las historias y SPEC-011.

Se conservaron los 13 commits de SPEC-010 y se publicó solo feature/cash-management.
PR #88 hacia main, en borrador, sin aprobación, merge ni cierre de issues:
https://github.com/agustinmend/AplicacionesWebFinal/pull/88. Usa Refs #61 y cita las
953 pruebas anteriores reales, incluido el fallo intermitente previo de React y
su ejecución final con un trabajador; no se presenta como una ejecución nueva.

feature/administrative-reports parte de 19353cc33b8cbcdc1839486d0f265ef2ddf24306,
último commit revisado de SPEC-010 todavía sin integrar. Orden:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88 → SPEC-011.
Todos los PR a main. SPEC-011 solo tendrá commits locales, sin push ni PR.

## Decisiones de alcance

- Tres reportes en Django/DRF/ORM y tres páginas React con djangoApi. Sin tablas,
  campos, migraciones o dependencias nuevas; Flask conserva las operaciones.
- RN-16: entregados por delivered_at; pagos/reembolsos completos del pedido,
  costo de detalles activos y manufacturing_cost una sola vez. Descuento informativo,
  sin volver a restarlo de dinero ya cobrado.
- Cancelados por fecha de registro del pedido, claramente identificada; costo
  solo de EXIT propios desde reservas y manufacturing_cost. No inventar fecha
  de cancelación ni considerar reservas recuperadas como pérdida.
- Anticipos activos separados, por cohorte de registro; no son utilidad realizada.
- Movimientos DEFECT/LOSS históricos y egresos de caja separados, sin construir
  una utilidad contable artificial ni repetir costos incluidos en entregados.
- Inventario actual independiente del período histórico; faltantes de registros
  representan cero sin crear filas. Consolidado por producto y selección de sucursal
  para consultar sus cantidades concretas. La condición baja considera cada sucursal.
- Valoración referencial con costo actual, sin FIFO/promedio/lotes ni valoración
  histórica exacta. Historial completo de movimientos con filtros y paginación SQL.
- Resumen financiero reutiliza RN-17 y sus consultas. Cierres con valores históricos,
  faltantes/sobrantes separados y detalle autorizado con read:financial-report.
- Agregaciones independientes/subconsultas evitan multiplicar detalles y pagos.
  Los indicadores abarcan todos los registros filtrados; la página no modifica totales.
- Probar fórmulas, filtros, privacidad, no duplicación, períodos y recorrido real
  desde Flask; registrar resultados ejecutados y límites del modelo.

## Implementación y fórmulas

Los ocho endpoints GET de Django se detallan en
[contrato API](../api/administrative-reports.md). Incluyen los seis previstos y dos
consultas auxiliares necesarias: historial completo de inventario y detalle de
cierre con el permiso del reporte. No se trasladan reportes a Flask.

| Vista | React | Permiso en API |
|---|---|---|
| Rendimiento comercial | /reportes/utilidades | read:profits |
| Inventario administrativo | /reportes/inventario | read:inventory-report |
| Resumen financiero | /reportes/finanzas | read:financial-report |

Los decoradores existentes verifican el JWT/claim permissions. Los permisos de
caja, costos, pedidos o inventario operativo no sustituyen los del reporte. Los
serializadores excluyen identidad del cliente y datos clínicos. No hay roles locales.

RN-16 está en core/services/reports.py. Ingreso neto = PAYMENT − REFUND; resultado
entregado = ingreso neto − sum(cantidad × unit_cost histórico de detalles activos)
− manufacturing_cost. Resultado cancelado = ingreso neto − EXIT propios desde
reservas × costo histórico − manufacturing_cost. Descuentos informativos, ya
incluidos en el cobro; no se deducen nuevamente. Tampoco se suman EXIT al costo de
detalles entregados. Margen = resultado / ingreso neto × 100 si ingreso > 0; en
otro caso null. Decimal y ROUND_HALF_UP, con resultados negativos permitidos.

Máximo reembolsable cancelado = max(0, PAYMENT − REFUND − EXIT propios históricos),
calculado por pedido antes de agregar; fabricación externa no reduce ese máximo.
Anticipos activos separados sin utilidad realizada. Pérdidas/defectos y egresos
de caja visibles por separado, sin deducción contable artificial de posibles
costos ya incluidos. Cada reporte explicita su base temporal.

RN-17 se reutiliza desde cash.py: net_cash = cash_income − cash_expenses −
cash_refunds; net_qr = qr_income − qr_refunds; total_net_flow = net_cash + net_qr.
El efectivo inicial no es ingreso del período. Diferencia histórica = contado −
(inicial + ingresos CASH − egresos CASH − reembolsos CASH). Faltantes y sobrantes
se agregan por separado; no se compensan para ocultar diferencias.

Repositorios agregan con ORM/Subquery/Sum/Coalesce y paginan en PostgreSQL. Pagos,
detalles y consumos se suman en subconsultas independientes, evitando el producto
cartesiano de relaciones múltiples. Los indicadores no se calculan sobre la página.
select_related evita consultas por cada fila del detalle. No se cargan todos los
hechos en listas ni se mantienen acumulados en React. Solo catálogos pequeños
de sucursales/categorías acompañan las respuestas para filtros.

React reutiliza djangoApi, ProtectedRoute, paginación, formato monetario y estilos.
El hook común coordina resumen/detalle, aborta consultas y descarta respuestas
antiguas. Contempla carga, vacío, error, reintento y limpieza al cerrar sesión.

## Archivos creados y modificados

Comparación contra 19353cc, sin incluir implementaciones heredadas: **31 archivos;
22 creados y 9 modificados**.

Backend Django, creados:

- core/api/reports.py y core/api/report_serializers.py.
- core/services/reports.py.
- core/repositories/profit_reports.py, inventory_reports.py y financial_reports.py.
- tests/test_reports.py.

Backend Django, modificados: config/urls.py; core/services/cash.py y
core/repositories/cash.py. Caja solo extrae/reutiliza fórmulas y agregados por
período para RN-17; no cambia su flujo de registro/cierre.

Frontend, creados:

- src/hooks/useReport.js.
- src/components/ReportFilters.jsx, ReportIndicators.jsx y ReportIndicators.css.
- src/pages/ProfitsReportPage.jsx, InventoryReportPage.jsx y FinancialReportPage.jsx.
- src/pages/Reports.test.jsx.

Frontend, modificados: src/App.jsx, src/api/django.js y
src/components/SessionNavigation.jsx. Fetch permanece en src/api/api.js.

Integración, creado: tests/integration/test_reports_integration.py.

Documentación creada:

- docs/specs/SPEC-011-administrative-reports.md: especificación aportada por el usuario.
- docs/api/administrative-reports.md.
- docs/architecture/administrative-reports.md.
- docs/rules/RN-16.md.
- docs/traceability/HU-68-HU-69-HU-70.md.
- docs/verification/SPEC-011.md.

Documentación modificada: README.md, REGLAS.md y
docs/traceability/HU-54-HU-59.md, esta última para registrar la integración económica
pendiente de HU-59 CA-08. Sin modificación de modelos, migraciones, Flask,
autenticación, dependencias, variables de entorno ni Docker Compose.

## Comandos ejecutados

En PowerShell, GitHub CLI se ejecutó desde C:\Program Files\GitHub CLI\gh.exe.
Se utilizaron git status/branch/log/diff, gh issue list y gh issue view para
#61/#68/#69/#70, y gh pr list/view para evitar duplicados y comprobar destinos.
Publicación autorizada: git push -u origin feature/cash-management y gh pr create
--draft --base main --head feature/cash-management, con título solicitado y cuerpo
mediante --body-file. Nueva rama: git switch -c feature/administrative-reports.

Las pruebas dirigidas se ejecutaron inicialmente con montajes de los archivos
editados sobre contenedores temporales. Después del build se ejecutaron las suites
completas sobre las imágenes actualizadas:

```powershell
docker compose up --build -d --wait
docker compose exec -T django pytest -q -p no:cacheprovider
docker compose exec -T flask pytest -q -p no:cacheprovider
docker compose exec -T frontend npm test -- --maxWorkers=1
docker compose exec -T frontend npm run build
docker compose run --rm --no-deps --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q -p no:cacheprovider"
docker compose exec -T django python manage.py check
docker compose exec -T django python manage.py makemigrations --check --dry-run
docker compose exec -T django python manage.py migrate --check
docker compose exec -T django python manage.py showmigrations
docker compose config --quiet
docker compose ps
git diff --check 19353cc
git ls-remote --heads origin feature/administrative-reports
```

También se ejecutaron test_reports.py, test_cash.py, Reports.test.jsx y
test_reports_integration.py por separado; comprobaciones HTTP con Invoke-WebRequest
para salud, rutas React, 401 y CORS; manage.py shell para inspeccionar las tablas
existentes y contar operaciones persistentes. No se imprimieron secretos de .env.

## Resultados reales

| Ejecución | Resultado observado |
|---|---|
| Primera dirigida Django reportes + caja | 80 aprobadas, 8 fallidas, 4,93 s |
| Reportes tras corregir alias SQL | 32 aprobadas, 3,44 s |
| Reportes + caja tras corrección | 88 aprobadas, 4,97 s |
| Reportes finales con casos adicionales | 36 aprobadas, 3,57 s |
| React reportes inicial | 17 aprobadas, 2,58 s |
| React reportes final | 18 aprobadas, 2,74 s |
| Primera integración nueva | 1 aprobada, 4 fallidas, 8,12 s |
| Integración nueva corregida | 5 aprobadas, 6,11 s |
| Django completo final | **206 aprobadas, 7,31 s** |
| Flask completo final | **587 aprobadas, 43,52 s** |
| React completo final, un trabajador | **195 aprobadas en 18 archivos, 34,00 s** |
| Integración completa final | **24 aprobadas, 13,54 s** |
| Build Vite | Correcto, 109 módulos; aviso de bundle mayor a 500 kB |

Total final: **1012 pruebas aprobadas**. Las ejecuciones dirigidas son subconjuntos,
no se suman nuevamente. Los reportes aportan 36 Django, 18 React y 5 recorridos
de integración, 59 pruebas nuevas frente a las 953 del incremento anterior.

Problemas detectados y corregidos:

1. Django generaba SQL inválido si un alias de aggregate coincidía con la
   anotación que se sumaba. Se separaron alias de salida con total_, también en
   caja e inventario. La traducción existente de errores devolvía 503; la causa
   era ProgrammingError por alias, no una caída real de PostgreSQL. Las pruebas
   completas finales y las 56 regresiones existentes de caja pasan.
2. Cuatro escenarios de integración esperaban un único producto sin existencias.
   Los productos creados en escenarios anteriores también carecían de fila en
   la nueva sucursal y debían incluirse. Se corrigió esa expectativa global y se
   conservó la comprobación exacta del producto identificado sin fila/cantidad cero.
   No se alteró el comportamiento de producción para acomodar la prueba.
3. Se ejecutó React con un trabajador por la intermitencia anterior de
   PrescriptionsPage.test.jsx:114 documentada en SPEC-010. No se modificó ese
   módulo ni se atribuye su resolución a este incremento. No hubo un fallo nuevo
   de esa prueba en la ejecución completa de SPEC-011.

Las cinco integraciones registran operaciones por Flask y consultan Django con el
mismo JWT de prueba: entrega directa, entrega con fabricación, anticipo activo,
cancelación antes y después de consumir materiales. Incluyen múltiples detalles,
pagos CASH/QR, reembolsos, pérdidas/defectos, cambios posteriores de costo/precio,
producto sin inventario, egreso y cierre. Resultado esperado entregado 270/220;
cancelado 200/140 y anticipo 100 sin utilidad. Los JWT/JWKS son locales de pruebas,
no credenciales ni configuración inventada del tenant Auth0.

## Docker, base de datos y HTTP

- PostgreSQL, Flask, Django y React quedaron running/healthy.
- /api/health en 127.0.0.1:8000 y :8001: HTTP 200, database ok.
- Las tres rutas React: HTTP 200. Las tres API de resumen sin token: HTTP 401.
- Preflight CORS de profits con Authorization: HTTP 200 y origen localhost:5173.
- Django check sin problemas; makemigrations: No changes detected; migrate --check
  correcto. Migraciones existentes 0001–0012 aplicadas; ninguna creada por SPEC-011.
- Inspección de information_schema: tablas existentes, ninguna tabla de reportes.
  Recuento final en la base principal: Order=0, Payment=0, CashExpense=0,
  CashClosing=0. Las pruebas no dejaron operaciones comerciales definitivas.
- main local permanece en 0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd.
  PR #88 sigue OPEN/draft hacia main, head 19353cc. ls-remote no devuelve rama
  feature/administrative-reports. Sin merges, aprobaciones ni cierres de issues.
- Revisión local de los 31 archivos contra los valores privados PASSWORD/SECRET
  existentes de .env: cero coincidencias. diff --check sin errores; fetch solo
  aparece en el cliente HTTP api.js.

## Criterios y pendientes

HU-68: ocho criterios funcionales cubiertos; HU-69: ocho; HU-70: once con numeración
oficial sin CA-04. Los 26 criterios de SPEC-011 se contrastan en la
[matriz](../traceability/HU-68-HU-69-HU-70.md). No se cierran issues.

Pendientes manuales: verificar permisos existentes/asignaciones de Auth0 con cuentas
reales y recorrido de las tres páginas; revisión visual completa móvil/teclado;
benchmark con volumen masivo. No se ejecutó ni se afirma una prueba de 100.000
filas. Las consultas agregan/paginan en SQL y se probaron consultas acotadas sin
N+1, pero no se afirma rendimiento medido con un catálogo masivo.

Límites aceptados: no hay fecha real de cancelación, clasificación contable de
egresos ni valoración histórica por lotes. El reporte de cancelados/anticipos usa
cohorte de registro; inventario muestra valoración actual referencial. No se
implementaron ajustes reservados, contabilidad general, conciliación bancaria,
exportaciones, gráficos ni tareas programadas. Persiste aviso previo de bundle
JS de 668,16 kB (gzip 186,13 kB); CSS 5,77 kB (gzip 1,59 kB).

## Commits locales

Se conservaron por separado, todos sobre feature/administrative-reports:

1. 4713e71 docs: registrar alcance y dependencias de reportes administrativos.
2. 393ea6c feat: reutilizar totales y fórmulas de caja en períodos consolidados.
3. b438a9c feat: consultar agregados administrativos sin duplicar relaciones.
4. 1ecb7fc feat: exponer reportes protegidos de utilidades inventario y finanzas.
5. 5af76d0 test: comprobar cálculos históricos filtros y permisos de reportes.
6. 8771473 test: verificar umbrales por sucursal y devoluciones agregadas por pedido.
7. b1e4930 feat: reutilizar filtros consultas e indicadores de reportes en React.
8. d4dfebf feat: integrar tres vistas administrativas personalizadas.
9. 40f6f3e test: verificar vistas administrativas filtros y respuestas antiguas.
10. 5f8810f test: verificar reportes con operaciones reales de Flask y Django.
11. 4e46e0b docs: describir contrato y arquitectura de reportes administrativos.
12. 891e13c docs: actualizar RN-16 y trazabilidad de vistas administrativas.
13. docs: registrar resultados y evidencia de reportes administrativos (este cierre).

Los tres commits finales de documentación separan contrato/arquitectura,
reglas/trazabilidad y README/evidencia; no sustituyen los commits anteriores.
