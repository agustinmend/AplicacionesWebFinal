# Auditoría de la rúbrica — Óptica Río

Fecha de corte: **16 de diciembre de 2026**, America/La_Paz. Especificación: [SPEC-014](../specs/SPEC-014-rubric-audit.md). Alcance auditado: árbol completo de **3293fd9**, heredado por **chore/rubric-audit**. Este informe y el [plan de correcciones](PLAN-CORRECCIONES.md) son los únicos documentos generados. No se corrigieron fuentes, modelos, reglas ni pruebas.

## 1. Resultado y límites de interpretación

El proyecto tiene una implementación funcional extensa y **1.095 pruebas aprobadas**, pero todavía no reúne evidencia suficiente para declarar cumplida toda la rúbrica. Los bloqueos principales son la repetición de operaciones comerciales, RN-01 a nivel pedido, ajustes sobre reservas, validación previa de formularios, excepciones de volumen, documentación obligatoria y verificación real del despliegue/identidad.

La unidad de conteo principal es cada fila identificada de la sección 3; no se suman otra vez sus desgloses RN/HU/CA:

| Registro evaluado | Total | CUMPLE | CUMPLE PARCIALMENTE | NO CUMPLE | NO VERIFICADO |
|---|---:|---:|---:|---:|---:|
| Requisitos consolidados | 71 | 35 | 21 | 6 | 9 |
| Reglas de negocio, desglose independiente | 13 | 10 | 3 | 0 | 0 |
| Criterios de aceptación oficiales, desglose independiente | 275 | 262 | 12 | 0 | 1 |
| HU, agregación técnica de sus CA | 30 | 23 | 6 | 0 | 1 |

**CUMPLE** significa que se encontró implementación y evidencia local adecuada al requisito concreto. No certifica el tenant de Auth0 ni el despliegue remoto. **CUMPLE PARCIALMENTE** identifica una parte demostrada y una brecha concreta. **NO CUMPLE** requiere una ausencia/incumplimiento identificado. **NO VERIFICADO** significa que faltó acceso o ejecución para concluir; no equivale a fallo.

Los estados de HU de la última fila solo agregan sus CA: no declaran terminada su definición de terminado, integración en main, validación con entrevistados ni verificación de producción. Los requisitos transversales se evalúan aparte. No se presenta cada test de una suite como una prueba distinta de un CA: los paquetes E01–E18 identifican código y pruebas relacionados, con los límites señalados.

La rúbrica separa **20 % del proyecto presentado y 80 % de defensa individual**, sin ponderar cada fila técnica. No corresponde convertir 35/71 o 262/275 en nota. La defensa no fue observada y no se estima su puntuación. Las decisiones técnicas exigidas deben ocupar una página por decisión, con alternativas descartadas.

## 2. Fuentes y control de versiones

Se revisaron la rúbrica original aportada en el adjunto de esta solicitud, AGENTS.md, REGLAS.md, SPEC-000–SPEC-014, README, documentos de API/modelos/arquitectura/reglas/trazabilidad/verificación, transcripciones, código y pruebas existentes.

GitHub se consultó mediante CLI, sin editar issues ni Projects. La consulta completa devolvió **77 issues: 29 abiertos y 48 cerrados**. Se evaluaron los 29 abiertos y **HU-73 (#73), cerrada pero vigente**: 30 HU y 275 CA. REGLAS.md todavía habla de 31 HU e incluye HU-57 en referencias; HU-57 está descartada/cerrada y no se reintroduce como requisito. HU-70 no tiene CA-04 en el issue vigente: no se inventó un criterio para llenar ese salto.

- [PR #92 de generación masiva](https://github.com/agustinmend/AplicacionesWebFinal/pull/92): creado en borrador, OPEN, destino main, origen feature/mass-data-seeding. Se conservaron los siete commits existentes y se hizo push exclusivamente de esa rama. No se cerraron issues.
- Base revisada de esta auditoría: 3293fd9, último commit de generación. El PR #92 aún depende de [despliegue #91](https://github.com/agustinmend/AplicacionesWebFinal/pull/91) y de los incrementos anteriores.
- GitHub main y origin/main: **85a7973e1af9b5c1e7e38628f0637cb06de51809**, infraestructura inicial. main local: **0edee63fa3899a3f7f3a60e38c1cdc9d92c8adbd**, anterior y sin modificar. Se consultó el SHA remoto; no se actualizó ni implementó sobre main.
- PR #78 integrado; **#79–#92 abiertos**, todos hacia main. No se aprobaron ni integraron. Orden de revisión/integración pendiente: autenticación #79 → clientes #80 → productos #81 → promociones #82 → inventario #83 → prescripciones #84 → pedidos #85 → pagos/fabricación #86 → cancelaciones #87 → caja #88 → reportes #89 → portal #90 → despliegue #91 → datos #92. Las ramas son acumulativas; revisar diferencias después de integrar cada predecesor.
- No se publicó chore/rubric-audit. El SPEC-014 aportado estaba sin seguimiento al comenzar; se conserva sin incorporarlo a los commits de esta auditoría.

**Projects no pudo leerse**: gh project list indicó falta del alcance **read:project**. No se verificaron fechas de inicio/vencimiento, estados, vínculos ni automatizaciones. No se alteraron permisos del token.

## 3. Matriz consolidada

P0: seguridad/integridad/reglas críticas. P1: requisitos obligatorios. P2: errores funcionales. P3: mantenibilidad. P4: presentación opcional. La prioridad de una fila CUMPLE expresa qué protección conservar, no un defecto nuevo.

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| AR-01 — React, Flask, Django y PostgreSQL | CUMPLE | Dockerfiles, docker-compose.yml; 1.095 pruebas ejecutadas | Sin incumplimiento detectado en el entorno local. | Conservar la separación actual. | P3 |
| AR-02 — Distribución funcional aprobada | CUMPLE | app/api/catalog.py, portal.py; core/api/cash.py, reports.py; E12–E16 | Flask sirve catálogo/portal y operaciones; Django caja/reportes y migraciones. | Mantener esta distribución en futuras correcciones. | P3 |
| AR-03 — Capas de Flask | CUMPLE | app/api → services → repositories → models; E01–E13 | Inspección AST sin importaciones de ORM/repositorios en API/auth; rutas inspeccionadas usan servicios. | Conservar serialización en api y reglas en services. | P3 |
| AR-04 — Capas de Django | CUMPLE | core/api/cash.py y reports.py → core/services → core/repositories; E14–E16 | Las expresiones económicas se definen en servicios y ejecutan en repositorios; no se halló acceso ORM en vistas/decoradores. | Documentar esta decisión para la defensa. | P3 |
| AR-05 — Dependencias y excepciones centralizadas | CUMPLE | app/api/error_handlers.py; core/api/errors.py; services/errors.py; common/auth | Sin ciclos entre capas detectados por revisión de importaciones; errores HTTP centralizados. | Mantener error y formatos existentes. | P3 |
| AR-06 — Base compartida, esquema content y migraciones exclusivas de Django | CUMPLE | core/models.py; core/migrations/0001–0013; modelos SQLAlchemy; integración compartida | Mismos datos consultados por ambos ORM; sin create_all/Alembic en la implementación de dominio. | Mantener Django como dueño del esquema. | P3 |
| AR-07 — Atomicidad de operaciones comerciales | CUMPLE | orders, inventory, payments, manufacturing, deliveries, cancellations y refunds; integración concurrente | Los flujos compuestos delimitan begin/atomic; repositorios participantes no hacen commit independiente. | Conservar bloqueos y regresiones al corregir reglas. | P0 |
| RN-00 — Más de diez reglas no triviales completas | CUMPLE PARCIALMENTE | Matriz de 13 RN de esta auditoría; E03–E16 | 10 reglas verificadas completas y 3 parciales; no contar identificadores como reglas terminadas. | Resolver alcance/precios y ajustes reservados, y volver a verificar las 13. | P1 |
| AU-01 — Auth0 compartido y mismo Access Token | CUMPLE | SessionProvider.jsx; common/auth/tokens.py; tests/integration/test_shared_token.py | Un token obtenido por el SDK se envía a ambas API; usuarios por auth0_sub. | Conservar una audiencia/emisor. | P0 |
| AU-02 — Firma RS256, kid, issuer, audience y expiración | CUMPLE | common/auth/tokens.py::verify_decode_jwt; tests/test_auth.py de ambos backends | Casos válidos e inválidos ejecutados; no se autoriza con ID Token. | Mantener algoritmo fijo y pruebas. | P0 |
| AU-03 — Google, GitHub y contraseña operativos en producción | NO VERIFICADO | AuthProvider.jsx; guía Auth0 y declaración del usuario; sin sesión externa observada | El usuario informó haber configurado los tres métodos; no se probaron durante esta auditoría. | Realizar tres accesos reales y conservar evidencia sin tokens/contraseñas. | P1 |
| AU-04 — requires_auth y todos los permisos requeridos | CUMPLE | app/auth/decorators.py; core/auth/decorators.py; common/auth/decorators.py; E17 | Validación del claim permissions y conjunción de permisos; pruebas de petición directa. | No sustituir por nombres de rol ni controles exclusivos de UI. | P0 |
| AU-05 — Cuatro roles y navegación diferenciada | CUMPLE | frontend/src/auth/roles.js; App.jsx; components/SessionNavigation.jsx; pruebas RequireAccess | ADMIN, RECEPTIONIST, OPTOMETRIST y CUSTOMER; páginas operativas/clínicas/administrativas/propias diferenciadas por permisos. | Mejorar después las portadas RolePage, actualmente genéricas. | P3 |
| AU-06 — RBAC real y asignaciones vigentes de Auth0 | NO VERIFICADO | ADR-001; configuración de permisos documentada; sin exportación/consulta del tenant | Las pruebas usan JWT firmados de ensayo, no demuestran el estado actual del dashboard. | Verificar manualmente roles, permisos y claim de roles del tenant. | P1 |
| AU-07 — 401, 403 y peticiones directas | CUMPLE | test_auth.py; test_customer_portal.py; test_report_permissions_are_distinct_from_operational_permissions | Privados rechazan falta de token o permisos; catálogo/health públicos son excepciones intencionales. | Conservar distinción y contratos. | P0 |
| AU-08 — Propiedad con dos identidades de cliente | CUMPLE | portal.authenticated_customer; repositorio portal; test_two_identities_prescriptions_related_orders_and_same_not_found_response; integración portal | Otro cliente obtiene 404; identidad no vinculada 403; sub del JWT determina al cliente. | Repetir después con dos cuentas reales sin sustituir las pruebas locales. | P0 |
| AU-09 — Costos internos e información clínica protegidos | CUMPLE | serializers y portal_serializers; read:costs/read:prescriptions; pruebas de privacidad | DTO público/propio explícito; ADMIN no adquiere permiso clínico por su nombre. | Conservar protección en backend y verificar asignaciones externas. | P0 |
| AU-10 — Logout y limpieza de estado privado local | CUMPLE | SessionProvider.jsx; RequireAccess.jsx; pruebas de logout y cambio de usuario | Perfil eliminado, solicitudes abortadas y respuestas tardías descartadas; formularios se desmontan. | Añadir en etapa posterior ensayo real de cambio de cuenta. | P1 |
| AU-11 — Sin registro masivo, autoasignación ni secretos versionados actuales | CUMPLE | git ls-files sobre .env/.env.prod/identidades/llaves sin resultados; .gitignore; User; inicializadores | No se encontraron esos archivos en el árbol rastreado ni persistencia local de roles/tokens; no es una auditoría exhaustiva del historial. | Mantener secretos fuera de Git y de estos informes. | P0 |
| HU-00 — Cobertura de las 30 HU vigentes | CUMPLE PARCIALMENTE | 275 CA individualizados en el anexo; issues oficiales por gh | Persisten CA parciales y externos no verificados; una suite verde no completa automáticamente una HU. | Resolver hallazgos por CA antes de cerrar historias. | P1 |
| FE-01 — Listados con búsqueda, filtros, orden y página en servidor | CUMPLE | repositories de clientes/productos/pedidos/caja/reportes; pruebas SQL; mediciones LIMIT/OFFSET | Catálogos fijos pequeños y sucursales se leen como auxiliares; listados masivos paginados. | Mantener límite de página y orden estable. | P1 |
| FE-02 — Carga, vacío, error y reintento | CUMPLE | CustomersPage/ProductsPage/OrdersPage/Reports/CustomerPortal y sus pruebas React | Estados diferenciados y reintentos de lectura verificados con respuestas simuladas. | Conservar casos al personalizar pantallas. | P1 |
| FE-03 — La última búsqueda prevalece | CUMPLE | AbortController y comprobación de solicitud en páginas/hooks; pruebas de respuestas antiguas | No se reproducen sobrescrituras tardías en los escenarios automatizados existentes. | Conservar abort y validación de respuesta. | P1 |
| FE-04 — Validación de formularios antes de enviar | NO CUMPLE | CustomerForm.jsx::submit; OrderForm.jsx::submit; OrderPayments.jsx::submit; OrderRequestPage.jsx | noValidate desactiva validación nativa y los submit revisados no tienen guardas equivalentes para campos inválidos; validación backend sí existe. | Añadir validación sencilla previa, mensajes por campo y pruebas de que no se llama a la API. | P1 |
| FE-05 — Conservar valores al fallar | CUMPLE | CustomerForm, ProductForm, OrderForm, OrderPayments y pruebas de formularios rechazados | Los valores no se reinician en el catch de errores de validación. | Mantener el comportamiento al corregir FE-04. | P1 |
| FE-06 — Prevención de doble envío | CUMPLE PARCIALMENTE | pending refs/disabled; OrderPayments uncertain; inventory.register_entry/register_adjustment y payments.register_payments | UI bloquea envíos simultáneos y ciertas respuestas desconocidas; no hay identidad de operación reutilizable entre reintentos HTTP. | Definir/revisar contrato de repetición y verificar HU-24 CA-07, HU-28 CA-07 y HU-56 CA-08. | P0 |
| FE-07 — Actualización de información relacionada sin recargar documento | CUMPLE PARCIALMENTE | onUpdated en pagos/workflow; recarga de listados y useReport; HU-01 CA-07 | Actualización de operación/vista activa probada; no hay recorrido completo de consistencia entre módulos durante una jornada. | Probar navegación entre clientes, pedidos, caja y reportes tras cada cambio. | P1 |
| FE-08 — Jornada completa con 100.000 registros | NO VERIFICADO | Suites locales y mediciones puntuales; sin ensayo prolongado | No se midió degradación por navegación repetida ni una jornada completa de React con volumen. | Ejecutar un recorrido repetido, medir recursos y registrar fallos. | P1 |
| FE-09 — Adaptación móvil | CUMPLE PARCIALMENTE | CSS de páginas/componentes con media queries y tablas desplazables | Hay soporte en código; sin ejecución visual en dispositivos/tamaños pequeños durante la auditoría. | Verificar formularios, tablas y navegación en tamaños de demostración. | P1 |
| FE-10 — Navegación completa por teclado | CUMPLE PARCIALMENTE | label, button, nav, aria-* en componentes; tests DOM | Uso de elementos nativos verificado; orden/foco en toda la aplicación no probado en navegador. | Recorrer con Tab/Shift+Tab/Enter/Escape y registrar incidencias. | P1 |
| FE-11 — API única de transporte y estados en React | CUMPLE | frontend/src/api/api.js único fetch; clientes flask/django; ApiError; hooks | Componentes consumen clientes API; no se halló fetch directo en componentes. | Mantener separación y reutilización. | P3 |
| AD-01 — Tres vistas administrativas propias | CUMPLE | ProfitsReportPage, InventoryReportPage, FinancialReportPage; core/api/reports.py; E16 | No dependen de Django Admin; consultan datos reales compartidos y exigen permisos distintos. | Conservar autorización por reporte. | P1 |
| AD-02 — Indicadores, históricos y no duplicación de reembolsos | CUMPLE | core/services/reports.py; repositorios profit/financial/inventory; test_reports.py e integración | Costos de venta históricos, anticipos separados de entregas; caja/QR sin multiplicación por joins. | Explicar que utilidad comercial no es contabilidad completa. | P1 |
| AD-03 — Alcance temporal de resultados comerciales | CUMPLE PARCIALMENTE | PROFIT_GROUPS en reports.py; docs/rules/RN-16.md | Cancelados se filtran por created_at al faltar fecha de cancelación; valoración física usa costo vigente. Límites explicitados, no fecha real del evento. | Validar interpretación con docente/negocio y rotularla de forma consistente; no inventar historia. | P1 |
| DA-01 — Comando configurable, lotes y reproducibilidad | CUMPLE | management/commands/seed_data.py; services/seed_data.py; test_seed_data.py | Semilla, cantidad, fechas y lote; lotes de 16 escenarios; inserciones por repositorio. | Explicar redondeo de count y ejecutar sobre destino explícito. | P1 |
| DA-02 — 100.000 en cada tabla de dominio sin excepciones no aprobadas | NO CUMPLE | Conteos SQL de 15 tablas; tabla de volumen en esta auditoría | 11 tablas superan el mínimo; branches=101 y users=6. Políticas=1 y categorías=6 requieren distinguir singleton de catálogo fijo. | Acordar por escrito excepciones admisibles; no fabricar cuentas Auth0 ni alterar el modelo para inflar cantidades. | P1 |
| DA-03 — Integridad referencial y coherencia comercial | CUMPLE | seed_validation.validate_data, seed_checks; revalidación READ ONLY 14,89 s; FK validadas | Inventario, reservas, importes, prescripciones y cierres reconciliados; 0 FK sin validar. | Conservar chequeos y evidencias de volumen. | P0 |
| DA-04 — Conservación de cuentas y asociaciones | CUMPLE | read_identities; repositorio seed_data; test_seed_data.py; archivo privado ignorado | No usa Management API ni crea identidades externas; pruebas preservan asociaciones preexistentes. | Usar únicamente identidades confirmadas. | P0 |
| DA-05 — Consumo y generación completa en EC2 | NO VERIFICADO | SPEC-013 registra entorno local 20 CPU/~7,57 GiB; generación no ejecutada en EC2 | 534 MB de base local no equivale al consumo total del host ni al tiempo en EC2. | Medir después recursos de EC2 con autorización y presupuesto. | P1 |
| PE-01 — Paginación SQL y ausencia de N+1 en listados medidos | CUMPLE | 2–4 consultas por listado Flask; 2–3 por detalle Django; pruebas de conteo constante | Páginas de 20 filas y página 5.000 verificadas; no se extrapola a todo endpoint no medido. | Mantener proyecciones/agregaciones por lote. | P1 |
| PE-02 — Rendimiento de resúmenes generales | CUMPLE PARCIALMENTE | profits 4.268,64/3.103,64 ms; financial 4.319,42/4.166,96 ms; inventario 392,11/159,35 ms | Agregaciones generales costosas en equipo local; sin umbral oficial ni concurrencia/EC2 medidos. | Perfilar SQL con filtros representativos y medir en EC2 antes de optimizar. | P1 |
| PE-03 — Peso inicial de React | CUMPLE PARCIALMENTE | npm run build: JS 695,63 kB, gzip 191,87 kB; advertencia Vite >500 kB | Carga todas las páginas en el bundle principal; advertencia no es fallo de compilación. | Medir red móvil y considerar división por rutas si aporta una mejora real. | P3 |
| DE-01 — Compose de desarrollo y salud local | CUMPLE | docker compose ps: 5 servicios healthy, migrate Exited(0); nginx -t correcto | No se recreó la instalación desde cero durante la auditoría; servicios existentes operativos. | Conservar comando único y ensayo desde entorno limpio para entrega. | P1 |
| DE-02 — Configuración de producción WSGI/Nginx/React compilado | CUMPLE | Dockerfile.prod de ambos backends: gunicorn; frontend/Dockerfile.prod; docker-compose.prod.yml; nginx.prod.conf | Configuración real presente y compilación local correcta; no demuestra proceso vivo remoto. | Conservar separación desarrollo/producción. | P1 |
| DE-03 — Migraciones controladas y persistencia | CUMPLE | servicio migrate; depends_on; volúmenes postgres_data/django_static; suites con migraciones | Arranque depende de migraciones exitosas; PostgreSQL no publica puerto en producción. | Verificar operación remota posteriormente. | P1 |
| DE-04 — HTTPS público de los tres subdominios | NO VERIFICADO | nginx.prod.conf y dominios de SPEC-014; consulta externa no autorizada | No se consultaron DNS, cadena TLS ni HTTP público; no se declara caída ni certificado inválido. | Realizar GET/TLS no destructivos con autorización. | P1 |
| DE-05 — Certbot y renovación automática reales | NO VERIFICADO | README instrucciones Certbot en host y montaje /etc/letsencrypt:ro | No se inspeccionaron timer, dry-run, vigencia ni recarga de Nginx en EC2. | Comprobar timer, renovación y hook en EC2 sin emitir certificados innecesarios. | P1 |
| DE-06 — CORS/hosts/redirects correctos en producción | CUMPLE PARCIALMENTE | settings_prod.py, CORS_ORIGINS, compose.prod; Auth0 redirect al origin de React | Restricciones configuradas en código; sin comprobación de valores reales/tenant ni flujo navegador remoto. | Comprobar origen admitido, origen rechazado y callback/logout HTTPS. | P1 |
| DE-07 — Producción corresponde a main revisado | NO VERIFICADO | GitHub main=85a7973; PR #79–#92 abiertos; no inspección SSH | La rama auditada contiene incrementos no integrados; no se conoce commit remoto desplegado. | Tras revisión, integrar por orden y registrar commit desplegado; sin merge en esta tarea. | P1 |
| TE-01 — Suites completas existentes | CUMPLE | 623 Flask + 221 Django + 220 React + 31 integración = 1.095; salidas de ejecución | 0 fallidas/omitidas reportadas en ejecuciones finales; datos de prueba aislados. | Conservar comandos y bases separadas. | P1 |
| TE-02 — Casos inválidos, permisos, propiedad, rollback y concurrencia | CUMPLE | test_auth, customer_portal, orders, payments; tests/integration; E01–E18 | Pruebas ejecutadas cubren las reglas existentes y accesos cruzados; no demuestran casos futuros no implementados. | Añadir regresiones solo al corregir brechas concretas. | P0 |
| TE-03 — Repetibilidad de pruebas con base reutilizada | CUMPLE PARCIALMENTE | docs/verification/SPEC-013.md: 47 fallos históricos por residuos content; auditoría usa DB nuevas | La pasada actual no falló; reaprovechar DB puede conservar filas de integraciones. | Corregir aislamiento en una etapa autorizada y comprobar dos ejecuciones consecutivas. | P2 |
| GH-01 — HU recuperadas completas y números reales | CUMPLE | gh issue list --state all --limit 150 --json ...; 77 issues; anexo de 30 HU | 29 abiertas + HU-73 cerrada vigente; HU-75→#74, HU-76→#75, HU-77→#76, HU-78→#77. | Usar números reales en documentación/PR. | P1 |
| GH-02 — Fechas y estados de GitHub Projects | NO VERIFICADO | gh project list --owner agustinmend --format json: missing scopes [read:project] | Token CLI carece del permiso de lectura; no se accedió ni alteró Projects. | Consultar con autorización read:project y revisar fechas/vínculos. | P1 |
| GH-03 — Integración de PR y correspondencia de cierres | CUMPLE PARCIALMENTE | PR #78 integrado; #79–#92 abiertos hacia main; HU-73 cerrada 2026-12-14T20:24:34Z | Gran parte de la entrega aún no está en main; no se acreditó que cierre de HU-73 resolviera su CA de propiedad en ese momento. | Revisar evidencias y dependencias con el usuario, sin aprobar ni cerrar automáticamente. | P1 |
| DO-01 — Tres entrevistas de personas/roles distintos | CUMPLE | docs/interviews/Env 1-transcript.txt, Ent 2-transcript.txt, Ent 3-transcript.txt | Transcripciones con preguntas/respuestas y contextos de propietario/personal/cliente; identidad formal/documentación aparte. | Conservar originales y asociar fichas de metadatos. | P1 |
| DO-02 — Fecha y rol formal por entrevista | CUMPLE PARCIALMENTE | Transcripciones sin fecha calendario encontrada; roles inferibles en contenido | No se halló ficha fechada para ENT-01/02/03 que acredite formalmente cada sesión. | Documentar fechas/roles reales, sin reconstruirlos de memoria como hechos. | P1 |
| DO-03 — Consentimiento y evidencia original firmada/grabada | NO VERIFICADO | No se localizaron audios, actas firmadas ni consentimiento en el árbol revisado | Ausencia en Git no demuestra que no existan fuera del repositorio; no hay evidencia aportada verificable. | Localizar evidencia real y acreditar consentimiento, protegiendo datos personales. | P1 |
| DO-04 — Fuente y trazabilidad de reglas/roles/HU | CUMPLE PARCIALMENTE | REGLAS.md; docs/traceability; issues con Fuentes; ADR-001 | Existen enlaces y timestamps; referencias exactas pendientes y decisiones posteriores sin validación formal; falta cobertura homogénea. | Completar entrevista→HU→RN/rol→issue→endpoint→prueba con evidencia real. | P1 |
| DO-05 — README y contratos API | CUMPLE | README.md; docs/api de cada módulo; rutas contrastadas | Comandos y contratos por módulo disponibles; los límites técnicos están documentados. | Mantenerlos sincronizados al corregir. | P1 |
| DO-06 — REGLAS y matrices vigentes | CUMPLE PARCIALMENTE | REGLAS.md: 31 HU, HU-57, RN-01/históricos; HU-05-HU-09-HU-10 con pedidos pendientes | Conteos/dependencias y varios estados quedaron desactualizados frente al código actual. | Consolidar estado actual sin borrar evidencia histórica. | P1 |
| DO-07 — ADR de reparto de dominio y persistencia | NO CUMPLE | Solo docs/adr/ADR-001-auth0-rbac.md; arquitectura por módulo | No hay decisiones completas de reparto/persistencia con alternativas y razones en formato requerido. | Redactar decisiones fieles a lo implementado, justificando alternativas. | P1 |
| DO-08 — Decisión de autenticación y generador, con alternativas | CUMPLE PARCIALMENTE | ADR-001 describe Auth0; docs/setup/data-seeding.md explica generación | Falta comparación explícita de alternativas y hoja de decisiones completa pedida por rúbrica. | Completar autenticación y estrategia masiva con alternativas reales. | P1 |
| DO-09 — Diagrama global de componentes/comunicación | CUMPLE PARCIALMENTE | Mermaid en docs/architecture/customer-portal.md, cash-management.md, administrative-reports.md | Diagramas parciales disponibles; falta vista global completa y actual. | Integrar una vista global sin cambiar arquitectura. | P1 |
| DO-10 — Diagrama entidad-relación vigente | NO CUMPLE | core/models.py y docs/models son inventarios textuales; sin erDiagram/archivo gráfico localizado | No se encontró ER global de tablas/FK/cardinalidades. | Generar ER desde el modelo real y revisar content. | P1 |
| DO-11 — Diagramas de despliegue y autenticación por cada método | NO CUMPLE | README despliegue textual; ADR auth; sin diagrama de EC2/TLS ni secuencias de los tres métodos | Documentación textual no sustituye los diagramas obligatorios. | Añadir topología y flujos Google/GitHub/contraseña sin credenciales. | P1 |
| DO-12 — Informe final con URLs y estado real | NO CUMPLE | Informes incrementales docs/verification; no informe final consolidado localizado | Falta documento de entrega global que diferencie implementado, desplegado y pendiente. | Redactarlo tras cerrar verificaciones externas y correcciones. | P1 |
| DO-13 — Informe de fallos y limitaciones | CUMPLE PARCIALMENTE | docs/verification por SPEC; límites RN-16; esta auditoría | Hay fallos históricos y límites descritos, dispersos; no inventario final único previo. | Consolidar a partir de evidencias, conservando lo no verificado. | P1 |
| QU-01 — Simplicidad y acoplamiento de servicios | CUMPLE PARCIALMENTE | portal.create_order→orders._prepare; orders._prepare→prescriptions._parse_date; servicios de paginación | Reutilización evita duplicados, pero consume helpers privados entre módulos y concentra preparación de pedidos. | Exponer solo funciones de servicio necesarias, después de requisitos críticos; sin jerarquías nuevas. | P3 |
| QU-02 — Repetición de transporte/estado de listados | CUMPLE PARCIALMENTE | CustomersPage, ProductsPage, OrdersPage; usePortalList y useReport | Repetición de carga/abort/errores aumenta mantenimiento; no se halló patrón Strategy mal aplicado ni necesidad de más clases. | Extraer únicamente responsabilidades comunes comprobadas tras estabilizar comportamiento. | P3 |
| QU-03 — Portadas por rol y personalización | CUMPLE PARCIALMENTE | RolePage.jsx comparte estructura y texto «interfaz inicial» | La navegación funcional sí difiere; portadas todavía poco específicas para presentación académica. | Personalizar contenido útil sin agregar funciones comerciales. | P4 |

## 4. Reglas de negocio

Se contrastaron las 13 vigentes con REGLAS.md, sus fuentes/HU y servicios/pruebas. RN-11, RN-13, RN-14 y RN-15 descartadas no se evalúan como pendientes. Los códigos E remiten a la sección 9.

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| RN-01 | CUMPLE PARCIALMENTE | E03, E04, E09 | Strategy por diccionario, Decimal, ganancia/pérdida y precios históricos sí. orders._prepare suma precios de catálogo; no calcula precio de pedido por costo compuesto + porcentaje/fijo/manual. | Completar o aprobar explícitamente el recorte de HU-09; no presentar RN-01 como completa. | P1 |
| RN-02 | CUMPLE | E05, E06, E09 | Vigencia activa/fechas, una sola modalidad, descuentos no negativos y conservación histórica probados. | Mantener vigencia en servicios al registrar/editar/revisar. | P0 |
| RN-03 | CUMPLE | E04, E06 | Límite exclusivo de venta y máximo negociado provienen de policy; autoridad especial exige decorador. Pruebas de límites y cambios de política. | No codificar relaciones locales de rol-permiso. | P0 |
| RN-04 | CUMPLE | E04, E09, E10, E11 | mínimo = total × porcentaje histórico; pagos confirman, edición revalida y fabricación vuelve a comprobar; Decimal. | Conservar histórico aunque cambie la política. | P0 |
| RN-05 | CUMPLE | E10, E11 | Entrega exige saldo cero y estado apropiado; venta directa sin fabricación; consumos/salidas una vez, incluso concurrentes. | Mantener bloqueo de pedido y transacción. | P0 |
| RN-06 | CUMPLE | E12, E15, E14, E16 | máximo = max(0, recibido − material consumido histórico − reembolsado); no revierte pagos originales; caja/reportes evitan doble cómputo. | Explicar límites aprobados: sin garantía/devolución de entregados ni deuda adicional. | P0 |
| RN-07 | CUMPLE | E09, E10, E11 | Edición antes de fabricación, recalcula total/anticipo/descuento/prescripción y delta de reservas; fallo revierte todo. | Conservar invariantes y bloqueo compartido. | P0 |
| RN-08 | CUMPLE PARCIALMENTE | E07, E09, E11, E12 | Reservas por detalle exclusivas, saldos e historial; pruebas de concurrencia/repetición de edición/liberación. Ajustes de unidades reservadas se interpretan, pero no hay operación que los registre. | Cerrar flujo de defectos/pérdidas reservados según alcance aprobado; no manipular ORM en interfaz. | P1 |
| RN-09 | CUMPLE PARCIALMENTE | E07, E12 | Entradas defectuosas y ajustes disponibles excluyen stock y guardan costo/motivo; pérdidas/defectos de reservas sin operación y reintentos HTTP sin contrato. | Diseñar ajuste reservado atómico y prevención de repetición con aprobación del alcance/modelo si cambia. | P0 |
| RN-10 | CUMPLE | E07, E16 | available_quantity <= minimum_stock, por producto/sucursal; derivados en consulta, sin alerta persistida; faltante de inventario se trata como cero. | Mantener umbral centralizado y proyección de reportes coherente. | P1 |
| RN-12 | CUMPLE | E08, E09, E11, E13 | get_prescription_for_customer exige cliente y receta existente; registrar/editar/aceptar/fabricar la revalidan; sin caducidad clínica inventada. | Validar posteriormente el recorrido operativo con responsables. | P0 |
| RN-16 | CUMPLE | E16, E12, E15 | Ingresos netos, costos históricos y fabricación; activos separados de vendidos; agregaciones sin multiplicación y reembolsos una vez. Resultado comercial, no contabilidad completa. | Conservar advertencia de fechas/valoración descrita en AD-03. | P1 |
| RN-17 | CUMPLE | E14, E16 | efectivo esperado = inicial + ingresos − egresos − reembolsos; QR separado; instantánea, diferencia y cierre único por sucursal/fecha; backend calcula. | Conservar advertencia de movimientos posteriores al cierre. | P0 |

La parcialidad de RN-08/RN-09 no significa que se haya reproducido una doble reserva: las regresiones concurrentes pasaron. Falta cerrar el recorrido operativo de pérdidas/defectos de unidades ya reservadas; el motor interpreta ese historial cuando existe, mientras register_adjustment solo descuenta available_quantity. REGLAS.md también reconoce esta limitación.

RN-01 sí aplica Strategy correctamente para productos mediante funciones en un diccionario. La brecha funcional no se resuelve agregando más patrones: HU-09 dice expresamente «producto o pedido», pero _prepare usa los precios de catálogo y no ofrece las tres modalidades sobre el costo compuesto de pedido. Los históricos unit_price/unit_cost y el anticipo histórico sí están implementados.

## 5. Historias de usuario y criterios

Fuente de verdad: cuerpos completos recuperados de los issues vigentes. Los 275 criterios se conservan por su identificador original en el anexo. La revisión incluye roles, fuentes, dependencias y definición de terminado, aunque la agregación siguiente corresponde únicamente a CA técnicos.

| HU e issue real | Estado técnico de CA | C / Parcial / No cumple / No verificado | Evidencia |
|---|---|---|---|
| [HU-01 — #1](https://github.com/agustinmend/AplicacionesWebFinal/issues/1) | CUMPLE PARCIALMENTE | 7 / 1 / 0 / 0 | E01 |
| [HU-05 — #5](https://github.com/agustinmend/AplicacionesWebFinal/issues/5) | CUMPLE | 8 / 0 / 0 / 0 | E02, E07, E09 |
| [HU-09 — #9](https://github.com/agustinmend/AplicacionesWebFinal/issues/9) | CUMPLE PARCIALMENTE | 2 / 7 / 0 / 0 | E03, E09 |
| [HU-10 — #10](https://github.com/agustinmend/AplicacionesWebFinal/issues/10) | CUMPLE | 9 / 0 / 0 / 0 | E04, E06, E10 |
| [HU-11 — #11](https://github.com/agustinmend/AplicacionesWebFinal/issues/11) | CUMPLE | 8 / 0 / 0 / 0 | E05 |
| [HU-17 — #17](https://github.com/agustinmend/AplicacionesWebFinal/issues/17) | CUMPLE | 9 / 0 / 0 / 0 | E06 |
| [HU-24 — #24](https://github.com/agustinmend/AplicacionesWebFinal/issues/24) | CUMPLE PARCIALMENTE | 7 / 1 / 0 / 0 | E07 |
| [HU-28 — #28](https://github.com/agustinmend/AplicacionesWebFinal/issues/28) | CUMPLE PARCIALMENTE | 6 / 1 / 0 / 0 | E07 |
| [HU-30 — #30](https://github.com/agustinmend/AplicacionesWebFinal/issues/30) | CUMPLE | 10 / 0 / 0 / 0 | E07, E16 |
| [HU-32 — #32](https://github.com/agustinmend/AplicacionesWebFinal/issues/32) | CUMPLE | 7 / 0 / 0 / 0 | E08 |
| [HU-33 — #33](https://github.com/agustinmend/AplicacionesWebFinal/issues/33) | CUMPLE | 8 / 0 / 0 / 0 | E08 |
| [HU-37 — #37](https://github.com/agustinmend/AplicacionesWebFinal/issues/37) | CUMPLE | 8 / 0 / 0 / 0 | E08, E09 |
| [HU-41 — #41](https://github.com/agustinmend/AplicacionesWebFinal/issues/41) | CUMPLE | 11 / 0 / 0 / 0 | E09, E07, E08 |
| [HU-42 — #42](https://github.com/agustinmend/AplicacionesWebFinal/issues/42) | CUMPLE | 11 / 0 / 0 / 0 | E09, E10, E11 |
| [HU-44 — #44](https://github.com/agustinmend/AplicacionesWebFinal/issues/44) | CUMPLE | 9 / 0 / 0 / 0 | E09, E10 |
| [HU-46 — #46](https://github.com/agustinmend/AplicacionesWebFinal/issues/46) | CUMPLE | 8 / 0 / 0 / 0 | E11, E08 |
| [HU-53 — #53](https://github.com/agustinmend/AplicacionesWebFinal/issues/53) | CUMPLE | 8 / 0 / 0 / 0 | E11, E10 |
| [HU-54 — #54](https://github.com/agustinmend/AplicacionesWebFinal/issues/54) | CUMPLE | 7 / 0 / 0 / 0 | E12 |
| [HU-56 — #56](https://github.com/agustinmend/AplicacionesWebFinal/issues/56) | CUMPLE PARCIALMENTE | 10 / 1 / 0 / 0 | E10 |
| [HU-59 — #59](https://github.com/agustinmend/AplicacionesWebFinal/issues/59) | CUMPLE | 8 / 0 / 0 / 0 | E15, E14, E16 |
| [HU-61 — #61](https://github.com/agustinmend/AplicacionesWebFinal/issues/61) | CUMPLE | 15 / 0 / 0 / 0 | E14 |
| [HU-68 — #68](https://github.com/agustinmend/AplicacionesWebFinal/issues/68) | CUMPLE | 8 / 0 / 0 / 0 | E16 |
| [HU-69 — #69](https://github.com/agustinmend/AplicacionesWebFinal/issues/69) | CUMPLE | 8 / 0 / 0 / 0 | E16, E07 |
| [HU-70 — #70](https://github.com/agustinmend/AplicacionesWebFinal/issues/70) | CUMPLE | 11 / 0 / 0 / 0 | E16, E14 |
| [HU-71 — #71](https://github.com/agustinmend/AplicacionesWebFinal/issues/71) | NO VERIFICADO | 8 / 0 / 0 / 1 | E17 |
| [HU-73 — #73](https://github.com/agustinmend/AplicacionesWebFinal/issues/73) | CUMPLE | 14 / 0 / 0 / 0 | E17, E13 |
| [HU-75 — #74](https://github.com/agustinmend/AplicacionesWebFinal/issues/74) | CUMPLE | 9 / 0 / 0 / 0 | E13 |
| [HU-76 — #75](https://github.com/agustinmend/AplicacionesWebFinal/issues/75) | CUMPLE | 8 / 0 / 0 / 0 | E13, E08 |
| [HU-77 — #76](https://github.com/agustinmend/AplicacionesWebFinal/issues/76) | CUMPLE PARCIALMENTE | 9 / 1 / 0 / 0 | E13, E10 |
| [HU-78 — #77](https://github.com/agustinmend/AplicacionesWebFinal/issues/77) | CUMPLE | 11 / 0 / 0 / 0 | E13, E09, E11 |

Hallazgos que impiden declarar completos todos los CA:

- HU-01 CA-07: está demostrado el refresco del listado actual; falta evidencia completa de vistas relacionadas.
- HU-09 CA-01–07: cálculo/advertencia/edición de precio para producto implementados; falta alcance equivalente sobre el pedido compuesto. CA-08 y CA-09 sí tienen respaldo técnico.
- HU-24 CA-07 y HU-28 CA-07: cantidades/concurrencia/stock negativo se controlan; no se reconoce una repetición de la misma operación HTTP.
- HU-56 CA-08: las consultas no duplican una fila de pago, pero repetir una petición puede crear otra fila si el saldo lo admite. Debe distinguirse de dos pagos legítimos del mismo importe.
- HU-71 CA-01: los tres proveedores requieren ejecución real. La afirmación previa del usuario de que fueron configurados se registra como información aportada, no como prueba ejecutada.
- HU-77 CA-03: el DTO propio usa item.product para nombres/material/marca/color/tamaño actuales. El modelo conserva precios/costos y la prescripción, no una instantánea de esas características. La UI advierte la limitación; no demuestra qué texto tenía el producto al comprarlo. Resolver interpretación con docente/negocio antes de cambiar el modelo aprobado.

Hay dependencias documentales obsoletas, como HU-30→HU-21 absorbida y HU-37→HU-13 absorbida. No implican reimplementar historias descartadas. HU-73 se cerró el 14/12/2026 a las 20:24:34 UTC; su propiedad se verifica ahora mediante E13/E17. No se reconstruyó la versión del issue al cerrarse: el cierre anterior no prueba por sí solo el cumplimiento de sus 14 CA actuales, que pudieron ampliarse después. No se reabrió/cerró nada.

## 6. Pruebas y verificaciones realmente ejecutadas

Entorno: Docker Desktop/Linux sobre Windows/WSL2; PostgreSQL 16.11; código de 3293fd9. Las suites escriben únicamente datos de ensayo; no se accedió a EC2 ni se modificaron datos de producción. Se usaron bases distintas para suites Django e integración porque los ensayos históricos con content y reutilización de base habían dejado residuos.

| Ejecución | Resultado final | Tiempo informado por la herramienta |
|---|---|---:|
| Flask pytest | 623 aprobadas, 0 fallidas, 0 omitidas reportadas | 42,65 s |
| Django pytest | 221 aprobadas, 0 fallidas, 0 omitidas reportadas | 12,02 s |
| React/Vitest, 19 archivos | 220 aprobadas, 0 fallidas, 0 omitidas reportadas | 39,42 s |
| Integración PostgreSQL/Flask/Django | 31 aprobadas, 0 fallidas, 0 omitidas reportadas | 17,48 s |
| Total de casos, sin volver a sumar ejecuciones dirigidas | **1.095 aprobadas** | No sumar tiempos como duración secuencial: se lanzaron suites independientes |
| npm run build | Correcto, 116 módulos | Vite: 2,36 s |
| nginx -t, proxy de desarrollo | Sintaxis y prueba correctas | No aplica |
| Compose local | django/flask/frontend/nginx/postgres healthy; migrate Exited(0) | Instantánea, no arranque limpio |
| Validador masivo existente en READ ONLY | Coherencia de pedidos, detalles, inventario, prescripciones y cierres correcta; 0 FK sin validar | 14,89 s, RSS máximo 63,0 MiB |

El build emitió una **advertencia**, no un error: JS minificado de 695,63 kB, gzip 191,87 kB; CSS de 6,23 kB, gzip 1,69 kB. No se cambió el umbral para ocultarla.

No falló ninguna suite de la ejecución final. El fallo histórico de 47 tests mencionado en SPEC-013 correspondió a residuos de otra base reutilizada y no se presenta como fallo nuevo. El acceso directo a Docker desde el sandbox fue denegado; la consulta se repitió con autorización y funcionó. La comprobación externa DNS/HTTP/TLS fue rechazada antes de ejecutarse: no hay resultados públicos que atribuirle.

### 6.1 Comandos de pruebas

Comandos principales efectivamente utilizados en PowerShell; los nombres de bases aíslan esta auditoría. No incluyen contraseñas ni tokens.

```powershell
docker compose run --rm --no-deps --env POSTGRES_DB=optica_audit_unit_20261216 --volume "${PWD}/backend-django/tests:/app/tests:ro" django pytest -q --tb=short -p no:cacheprovider

docker compose exec -T frontend npm test -- --maxWorkers=1

docker compose run --rm --no-deps --env POSTGRES_DB=optica_audit_integration_20261216 --volume "${PWD}:/workspace:ro" --env PYTHONPATH=/workspace/backend-flask:/workspace/backend-django:/workspace --env DJANGO_SETTINGS_MODULE=config.settings django sh -c "pip install --no-cache-dir -q -r /workspace/tests/integration/requirements.txt && python -m pytest -c /workspace/backend-django/pytest.ini /workspace/tests/integration -q --tb=short -p no:cacheprovider"
```

Para Flask se creó exclusivamente la base local nueva optica_audit_flask_20261216 mediante PostgreSQL y se ejecutaron ensure_schema/migrate con Django contra ella. Después se ejecutó pytest con la URL construida desde el entorno del contenedor, sin mostrar secretos:

```powershell
@'
import os, sys
from sqlalchemy import URL
os.environ['DATABASE_URL'] = URL.create(
    'postgresql+psycopg',
    username=os.environ['POSTGRES_USER'],
    password=os.environ['POSTGRES_PASSWORD'],
    host='postgres', port=5432,
    database=os.environ['POSTGRES_DB'],
).render_as_string(hide_password=False)
import pytest
sys.exit(pytest.main(['-q', '--tb=short', '-p', 'no:cacheprovider']))
'@ | docker compose run --rm --no-deps -T --env POSTGRES_DB=optica_audit_flask_20261216 flask python -

docker compose exec -T frontend npm run build
docker compose exec -T nginx nginx -t
docker compose ps --all --format json
```

Las bases temporales y de ensayo se conservaron; no se hicieron DROP, truncados de datos reales ni regeneraciones. Las pruebas gestionan sus propias filas temporales. Compilar React escribió dist dentro del contenedor, sin cambiar fuentes rastreadas.

### 6.2 Cobertura real y pendiente

Pruebas existentes ejecutadas: JWT inválido/expirado/audiencia/emisor, permisos múltiples, costos/privacidad, dos sujetos con recursos propios/ajenos, validaciones Decimal y límites, descuentos, anticipo histórico, fabricación/entrega, cancelación/reembolso, rollback, carreras por últimas unidades/pagos/cancelación/cierre, tres reportes y reproducibilidad/coherencia de datos. Las pruebas de tokens emplean claves locales/JWKS controlado; no llaman al login de Auth0.

Falta evidencia específica de reenvío de una **misma** operación con identidad estable, precio compuesto de pedido en las tres modalidades, registro por API de pérdida/defecto reservado, validación previa que impida llamar a API con formularios inválidos, navegación móvil/teclado completa, jornada prolongada, consumo en EC2 y Auth0/HTTPS reales. Esta auditoría no añadió tests ni cambió los existentes para cubrir estas brechas.

## 7. Generación masiva y rendimiento

### 7.1 Volumen comprobado de nuevo

Base local **optica_seed_full_v2**, carga existente de SPEC-013. Cada cifra se contó otra vez con SELECT count(*) dentro de una transacción READ ONLY; no se ejecutó generación. Tamaño SQL de la base: **534 MB**; no incluye imágenes, volumen total, WAL ni máximo de memoria.

| Tabla content | Registros reales | Evaluación de volumen |
|---|---:|---|
| customers | 100000 | Supera/iguala mínimo |
| products | 110000 | Incluye productos sin control de stock |
| promotions | 100000 | Supera/iguala mínimo |
| inventory | 100000 | Supera/iguala mínimo |
| inventory_movements | 374481 | Incluye todos los movimientos necesarios |
| prescriptions | 100000 | Supera/iguala mínimo |
| orders | 100000 | Supera/iguala mínimo |
| order_items | 200000 | Supera/iguala mínimo |
| payments | 187500 | Pagos y reembolsos coherentes |
| cash_expenses | 100000 | Supera/iguala mínimo |
| cash_closings | 100000 | Supera/iguala mínimo |
| branches | 101 | **No alcanza**; sucursales no son automáticamente catálogo fijo |
| users | 6 | **No alcanza**; proyección de cuentas Auth0 existentes, excepción académica no acreditada |
| product_categories | 6 | Catálogo fijo de migración; justificar explícitamente la excepción permitida |
| commercial_policies | 1 | Singleton con CHECK id=1; requiere justificar configuración única, no asumir aprobación docente |

Se cumplen los mínimos de las 11 tablas volumétricas definidas por SPEC-013, pero **eso no demuestra el mínimo literal de todas las tablas de dominio de la rúbrica**. No se acepta automáticamente que branches/users sean catálogos fijos. Multiplicar identidades Auth0 contradiría las instrucciones del proyecto; inflar políticas contradice el singleton. El plan pide decisión académica expresa antes de tocar datos/modelo, no alterar silenciosamente la rúbrica.

El comando tiene count, seed, batch-size, branches, fechas e identities; count se redondea al múltiplo de 16 para cubrir escenarios. Las pruebas reducidas comprueban reproducibilidad y preservación. Al detectar carga previa, el servicio valida sin duplicar. Revalidar existencia no prueba por sí solo que un cambio de semilla regenere datos.

El tiempo de generación completa **239,11 s y RSS 240,2 MiB** pertenece a la ejecución previa documentada en [SPEC-013](../verification/SPEC-013.md), no se vuelve a atribuir a esta auditoría. Ahora se ejecutó únicamente la revalidación de **14,89 s y 63,0 MiB RSS**. Se comprobaron 15 conteos de tabla y 0 restricciones FK sin validar. Las asociaciones existentes se probaron sin imprimir identidades ni crear cuentas externas.

### 7.2 Mediciones nuevas

Condiciones: mismo servidor PostgreSQL local, 20 CPU visibles al contenedor y alrededor de 7,57 GiB disponibles a Docker según el registro de SPEC-013; sin pruebas de carga simultánea ni reinicio de caché. Dos ejecuciones consecutivas por operación. Duraciones incluyen servicio/ORM; catálogo incluye Flask test_client local. **No incluyen red Internet, navegador, TLS ni autenticación real**. La primera ejecución no se etiqueta como caché fría.

Django se ejecutó con POSTGRES_DB=optica_seed_full_v2, django.setup(), transaction.atomic(), SET TRANSACTION READ ONLY y CaptureQueriesContext; rollback al salir. Flask usó URL SQLAlchemy con options=-c default_transaction_read_only=on, escucha before_cursor_execute y rollback entre consultas. No se llamó /api/auth/me ni otros endpoints que sincronizan identidades.

| Operación | Primera / segunda (ms) | Consultas SQL | Filas/página y total |
|---|---:|---:|---|
| Flask GET /api/catalog/products, orden name asc | 77,53 / 23,66 | 4 / 4 | Página 20; HTTP 200 |
| Mismo catálogo, search=montura | 102,80 / 92,14 | 4 / 4 | Página 20; HTTP 200 |
| customers.list_customers, página 1 | 13,99 / 4,85 | 2 / 2 | 20 / 100000 |
| Mismo listado, search=Cliente | 115,61 / 52,15 | 2 / 2 | 20 / 100000 |
| orders.list_orders, página 1 | 137,52 / 101,05 | 4 / 4 | 20 / 100000 |
| reports.profits, todas las sucursales/sin período | 4268,64 / 3103,64 | 5 / 5 | Resumen |
| reports.inventory, todas/sin período | 392,11 / 159,35 | 3 / 3 | Resumen |
| reports.financial, todas/sin período | 4319,42 / 4166,96 | 2 / 2 | Resumen |
| reports.profit_details, DELIVERED, página 1 | 31,16 / 27,61 | 2 / 2 | 20 / 12500 |
| reports.inventory_details, página 1 | 338,70 / 296,94 | 3 / 3 | 20 / 100000 |
| Mismo inventario, página 5000 | 374,33 / 382,95 | 3 / 3 | 20 / 100000 |
| reports.financial_details, movements, página 1 | 115,27 / 111,03 | 2 / 2 | 20 / 287500 |

Los cinco listados Flask medidos emitieron LIMIT y OFFSET. Las pruebas de conteo de consultas verifican que el costo no crece por cada fila de una página. Los detalles de reportes se materializan después del slice; no se cargaron 100.000 entidades para mostrar 20. Hay índices B-tree y GIN trigram en migraciones para búsqueda/orden relevantes. No se capturó EXPLAIN ANALYZE ni se hizo inventario de planes de todos los filtros.

Utilidades/finanzas generales justifican perfilar agregaciones antes de la defensa, especialmente en EC2 de menos recursos. La rúbrica no fija un umbral numérico; no se declara un fallo de latencia por superar un límite inventado. Filtros mensuales/sucursal, concurrencia y jornada requieren mediciones adicionales.

### 7.3 Reproducción de la validación de solo lectura

Este es el procedimiento aplicado, ejecutado por stdin; no se creó un script en el repositorio:

```powershell
@'
import os, time, json, resource
from datetime import date, timedelta
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection, transaction
from core.services.seed_validation import validate_data
from core.services.cash import day_start

start = time.perf_counter()
with transaction.atomic():
    with connection.cursor() as cursor:
        cursor.execute('SET TRANSACTION READ ONLY')
    result = validate_data(
        '[DEMO-013 42]', 100000, 100,
        day_start(date(2026, 12, 2)) - timedelta(microseconds=1), print,
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM pg_constraint WHERE connamespace='content'::regnamespace AND contype='f' AND NOT convalidated")
        print(json.dumps({'unvalidated_foreign_keys': cursor.fetchone()[0]}))
    transaction.set_rollback(True)
print(json.dumps({
    'validation_seconds': round(time.perf_counter() - start, 2),
    'rss_mib': round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    'table_count': len(result),
}))
'@ | docker compose run --rm --no-deps -T --env POSTGRES_DB=optica_seed_full_v2 django python -
```

La guía de generación de desarrollo/producción ya existe en [docs/setup/data-seeding.md](../setup/data-seeding.md). No se ejecutó esa generación contra EC2 ni contra una base real.

## 8. Despliegue, documentos y calidad

Los nombres configurados son [React](https://appopticario.duckdns.org), [Flask](https://flaskopticario.duckdns.org) y [Django](https://djangoopticario.duckdns.org). Son destinos declarados, **no servicios certificados como accesibles en esta auditoría**. No se pudo ejecutar la consulta pública por falta de autorización. No se usó bypass de TLS ni se concluyó que un dominio estuviera caído.

La configuración de producción usa Gunicorn en ambos backends, build estático de Vite, Nginx contenerizado, PostgreSQL persistente, migraciones separadas y certificados montados desde el host. Las instrucciones Certbot/renovación del README no prueban que el timer esté activo ni que la recarga ocurra en EC2. La instancia no fue inspeccionada por SSH; versión/recursos/costo no se midieron. Los 14 PR abiertos impiden afirmar que toda esta implementación esté integrada en main; el commit remoto desplegado permanece desconocido.

Documentación que existe: tres transcripciones completas con etiquetas de hablante/preguntas/respuestas, reglas, roles/permisos, ADR Auth0, contratos y modelos por módulo, tres diagramas parciales de arquitectura, flujo de estados de pedidos, matrices por incremento y verificaciones con fallos/límites.

Falta acreditar fechas y consentimiento de entrevistas. El contenido permite distinguir propietario, empleada y cliente, pero no se halló metadato de fecha calendario ni archivo firmado/audio/consentimiento. No se inventaron nombres, fechas ni autorizaciones, ni se interpretó una transcripción como consentimiento.

Faltan ADR completos de reparto/persistencia y comparación de alternativas del generador/autenticación; ER global; topología de despliegue; flujos de login por método; informe final con URLs verificadas e informe de fallos consolidado. Los diagramas de módulos no sustituyen automáticamente los globales exigidos. REGLAS y matrices conservan pendientes ya resueltos en código: HU-05 inactivos/históricos, HU-10 anticipos y parte de RN-12 son ejemplos.

Refactorizaciones justificadas, sin implementarlas:

- portal.create_order usa orders._prepare y orders._prepare usa prescriptions._parse_date: contratos privados compartidos crean acoplamiento. Exponer funciones necesarias con nombres públicos y pruebas cuando se autorice, conservando centralización.
- Repetición de carga/filtros/abort entre páginas. Ya existen usePortalList/useReport: revisar responsabilidades comunes sin construir un framework genérico.
- _prepare concentra validación, carga y armado del borrador. Conviene separar pasos legibles solo después de asegurar el comportamiento; no reemplazar por una jerarquía de clases.
- Configuración de pruebas sobre content con base reutilizada: verificar aislamiento antes de depender de --reuse-db.
- Portadas RolePage genéricas y bundle inicial grande: mejoras posteriores, con prioridad menor que seguridad y evidencia obligatoria.

No se identificó en la inspección una violación que obligue a reescribir la arquitectura por capas. Los booleanos de proyección no sustituyen requires_auth; el contexto de autoridad de descuentos se obtiene en rutas protegidas, no de permisos enviados por React. Los commits simples de repositorios CRUD no son commits internos de los flujos compuestos inspeccionados. No se detectó necesidad de más patrones ni se declara código muerto sin haberlo demostrado.

## 9. Índice de evidencias de implementación y pruebas

Rutas app/* se refieren a backend-flask/app; core/* a backend-django/core. Los nombres de pruebas React sin prefijo corresponden a frontend/src/pages o components según el componente. Todos los archivos de prueba citados pertenecen a las suites ejecutadas, sin cambios durante la auditoría.

### E01 — Clientes

- Código: backend-flask/app/api/customers.py; app/services/customers.py; app/repositories/customers.py; app/api/serializers.py.
- Pruebas: backend-flask/tests/test_customers.py; frontend/src/pages/CustomersPage.test.jsx.
- Comportamiento/contrato contrastado: /api/customers; list_customers, get_customer, create_customer, update_customer.

### E02 — Productos y existencias

- Código: backend-flask/app/services/products.py; inventory.get_product_availability; repositorios products/inventory; ProductForm.jsx.
- Pruebas: backend-flask/tests/test_products_policies.py y test_inventory.py; frontend/src/pages/ProductsPage.test.jsx.
- Comportamiento/contrato contrastado: /api/products; tests de costo oculto, estado, filtros y availability por sucursal.

### E03 — Strategy de precios

- Código: backend-flask/app/services/pricing.py::calculate_price; price_strategies.py; ProductForm.jsx.
- Pruebas: backend-flask/tests/test_pricing.py::test_rn01_strategy_selection_profit_and_loss, test_percentage_uses_central_default, test_consistent_decimal_half_up_rounding.
- Comportamiento/contrato contrastado: POST /api/products/calculate-price; porcentaje, ganancia fija y manual.

### E04 — Políticas

- Código: backend-flask/app/services/commercial_policies.py; core/migrations/0005_initial_categories_and_policies.py; CommercialPoliciesPage.jsx.
- Pruebas: backend-flask/tests/test_products_policies.py; backend-django/tests/test_products_policies.py; CommercialPoliciesPage.test.jsx.
- Comportamiento/contrato contrastado: /api/commercial-policies; mínimo histórico en orders._prepare y prueba test_special_discounts_and_changed_policies.

### E05 — Promociones

- Código: backend-flask/app/services/promotions.py, promotion_rules.py, discount_strategies.py; PromotionsPage.jsx.
- Pruebas: backend-flask/tests/test_promotions.py y test_promotion_rules.py; frontend/src/pages/PromotionsPage.test.jsx.
- Comportamiento/contrato contrastado: /api/promotions; vigencia y Decimal; no estado calculado persistido.

### E06 — Descuentos

- Código: backend-flask/app/services/order_discounts.py::calculate_discount; order_rules.py; órdenes y políticas.
- Pruebas: test_orders.py::test_rn03_configured_limits, test_special_discounts_and_changed_policies, test_promotion_history_and_no_accumulation, test_promotion_must_be_current.
- Comportamiento/contrato contrastado: /api/orders, /api/orders/quote; decoradores de apply:discounts/apply:special-discounts.

### E07 — Inventario

- Código: backend-flask/app/services/inventory.py y inventory_rules.py; repositorios inventory/inventory_movements.
- Pruebas: backend-flask/tests/test_inventory.py y test_inventory_rules.py; tests/integration/test_inventory_concurrency.py; InventoryPage.test.jsx.
- Comportamiento/contrato contrastado: /api/inventory; ENTRY/DEFECT/LOSS, mínimos, reservas, consumos y liberaciones.

### E08 — Prescripciones

- Código: backend-flask/app/services/prescriptions.py::get_prescription_for_customer; repositorio prescriptions; PrescriptionsPage.jsx.
- Pruebas: backend-flask/tests/test_prescriptions.py; backend-django/tests/test_prescriptions.py; PrescriptionsPage.test.jsx; test_orders.py::test_prescriptions_membership_and_limited_selector.
- Comportamiento/contrato contrastado: /api/prescriptions; /api/orders/customer-prescriptions según contrato vigente; modelos históricos sin edición.

### E09 — Pedidos

- Código: backend-flask/app/services/orders.py::_prepare, create_order, update_order; order_rules.py; OrdersPage.jsx y OrderForm.jsx.
- Pruebas: backend-flask/tests/test_orders.py; tests/integration/test_orders_concurrency.py; OrdersPage.test.jsx.
- Comportamiento/contrato contrastado: /api/orders; pruebas test_register_reserves_historical_prices_costs_and_identity, test_update_rollback_and_branch_transfer y consultas de conteo fijo.

### E10 — Pagos y anticipo

- Código: backend-flask/app/services/payments.py::register_payments; order_rules.py; components/OrderPayments.jsx.
- Pruebas: backend-flask/tests/test_payments.py; tests/integration/test_payments_fulfillment_concurrency.py::test_concurrent_payments_do_not_overpay; OrderPayments.test.jsx.
- Comportamiento/contrato contrastado: /api/orders/<id>/payments; efectivo/QR, saldo, mínimo histórico y confirmación automática.

### E11 — Fabricación y entrega

- Código: backend-flask/app/services/manufacturing.py::start_manufacturing; deliveries.py; inventory.consume_order_stock.
- Pruebas: backend-flask/tests/test_manufacturing_delivery.py; tests/integration/test_payments_fulfillment_concurrency.py; OrderWorkflow.test.jsx.
- Comportamiento/contrato contrastado: operaciones de /api/orders/<id> de fabricación/listo/entrega; consultar contrato para verbos y rutas exactos.

### E12 — Cancelación

- Código: backend-flask/app/services/cancellations.py::cancel_order, validate_cancellation, refund_amounts; inventory.release_order_stock.
- Pruebas: backend-flask/tests/test_cancellations_refunds.py::test_cancel_all_allowed_states, test_reserved_unusable_units_are_excluded_from_release, test_cancel_rolls_back_stock_movements_and_status; integración concurrente.
- Comportamiento/contrato contrastado: cancelación y cálculo máximo de reembolso; no restaurar consumos ni unidades inutilizables.

### E13 — Catálogo y portal

- Código: backend-flask/app/api/catalog.py y portal.py; services/catalog.py y portal.py; api/portal_serializers.py; Catalog/MyPrescriptions/MyOrders/OrderRequestPage.
- Pruebas: backend-flask/tests/test_customer_portal.py; test_customer_associations.py; tests/integration/test_customer_portal_integration.py; frontend/src/pages/CustomerPortal.test.jsx.
- Comportamiento/contrato contrastado: /api/catalog/*; /api/me/orders y /api/me/prescriptions; test_two_identities_prescriptions_related_orders_and_same_not_found_response y test_accept_revalidates_prices_policy_and_reserves_once.

### E14 — Caja y cierre

- Código: backend-django/core/api/cash.py; services/cash.py; repositories/cash.py; frontend/src/pages/CashPage.jsx.
- Pruebas: backend-django/tests/test_cash.py; tests/integration/test_cash_integration.py; frontend/src/pages/CashPage.test.jsx.
- Comportamiento/contrato contrastado: /api/cash/{movements,expenses,summary,closings}; fórmulas y transacción centralizadas; diferencia histórica.

### E15 — Reembolsos

- Código: backend-flask/app/services/refunds.py; cancellations.maximum_refundable; repositorio payments.
- Pruebas: test_cancellations_refunds.py::test_partial_refunds_up_to_exact_limit_preserve_payments_and_no_debt y test_refund_rolls_back_inserted_transaction; integración de reembolsos/caja/reportes.
- Comportamiento/contrato contrastado: reembolso de pedido cancelado; pagos originales conservados; costo material histórico.

### E16 — Tres reportes

- Código: backend-django/core/api/reports.py; services/reports.py; repositories/profit_reports.py, inventory_reports.py, financial_reports.py; *ReportPage.jsx.
- Pruebas: backend-django/tests/test_reports.py; tests/integration/test_reports_integration.py; frontend/src/pages/Reports.test.jsx.
- Comportamiento/contrato contrastado: /api/reports/{profits,inventory,financial} y detalles; test_profit_does_not_multiply_details_payments_or_discounts, test_financial_reuses_cash_formulas_without_opening_or_duplicate_refunds y test_query_count_does_not_grow_per_result.

### E17 — Identidad y autorización

- Código: common/auth/tokens.py y decorators.py; app/auth/decorators.py; core/auth/decorators.py; SessionProvider, RequireAccess, roles, App y SessionNavigation.
- Pruebas: test_auth.py en ambos backends; tests/integration/test_shared_token.py; SessionProvider.test.jsx; RequireAccess.test.jsx; pruebas de propiedad en E13.
- Comportamiento/contrato contrastado: /api/auth/me en ambos backends; claim permissions verificado y sub como identidad; prueba real del tenant separada.

### E18 — Generación masiva

- Código: backend-django/core/management/commands/seed_data.py; services/seed_data.py, seed_validation.py; repositories/seed_data.py, seed_checks.py.
- Pruebas: backend-django/tests/test_seed_data.py; tests/integration/test_seed_data.py; revalidación SQL/READ ONLY de esta auditoría.
- Comportamiento/contrato contrastado: 100.000 base, semilla 42, lotes 1.000; optica_seed_full_v2; guía docs/setup/data-seeding.md.

## 10. Anexo: los 275 criterios oficiales

Cada fila conserva el texto del issue a la fecha de corte. E01–E18 identifican evidencia local concreta en la sección anterior; los estados no certifican validaciones externas aún pendientes. Los CA marcados CUMPLE no tienen una prueba manual de producción implícita.

### HU-01 — [issue #1](https://github.com/agustinmend/AplicacionesWebFinal/issues/1)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Registrar clientes con sus datos personales y de contacto. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Consultar y buscar clientes por nombre, apellido o teléfono. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Actualizar los datos de clientes existentes. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Realizar búsqueda, paginación y ordenamiento desde el servidor. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Validar los datos desde el backend. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Conservar los datos del formulario cuando ocurra un error. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Reflejar los cambios en las vistas relacionadas. | CUMPLE PARCIALMENTE | E01 | El listado activo se refresca; no está demostrado todo el recorrido de vistas relacionadas. | Completar ensayo entre módulos sin recargar documento. | P1 |
| CA-08: Restringir las modificaciones a los roles autorizados. | CUMPLE | E01 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-05 — [issue #5](https://github.com/agustinmend/AplicacionesWebFinal/issues/5)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: El administrador puede registrar y actualizar productos indicando categoría, características y costo. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Se permite consultar, buscar y filtrar productos mediante paginación desde el servidor. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: El administrador puede desactivar productos sin eliminar su información histórica. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Los productos desactivados no pueden utilizarse en nuevas ventas. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Los cambios de costos no alteran las operaciones históricas. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: La recepcionista puede consultar productos activos, precios y existencias disponibles. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: La recepcionista no puede modificar productos ni consultar sus costos internos. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Las existencias disponibles excluyen unidades reservadas, defectuosas y perdidas. | CUMPLE | E02, E07, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-09 — [issue #9](https://github.com/agustinmend/AplicacionesWebFinal/issues/9)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: El sistema calcula y muestra los costos asociados. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-02: El sistema sugiere un precio utilizando el porcentaje de ganancia predeterminado. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-03: El administrador puede establecer el precio mediante un porcentaje de ganancia. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-04: El administrador puede establecer una ganancia monetaria fija. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-05: El administrador puede introducir directamente el precio de venta. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-06: El sistema muestra la ganancia estimada según el precio establecido. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-07: Si el precio es inferior al costo, el sistema advierte sobre la pérdida sin bloquear la operación. | CUMPLE PARCIALMENTE | E03, E09 | Implementado para productos; falta modalidad equivalente para precio/costo compuesto de pedido exigido por el contexto de HU-09. | Concretar RN-01 a nivel pedido conservando precios históricos y permisos. | P1 |
| CA-08: Los cálculos se realizan en el backend. | CUMPLE | E03, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Los cambios no alteran los precios de pedidos previamente confirmados. | CUMPLE | E03, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-10 — [issue #10](https://github.com/agustinmend/AplicacionesWebFinal/issues/10)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Configurar el porcentaje de ganancia sugerido. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Configurar el importe límite de venta para descuentos de recepción. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Configurar el descuento máximo autorizado a recepción. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Configurar el porcentaje mínimo de anticipo. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Utilizar inicialmente un límite exclusivo de venta de Bs 1.000, descuento máximo de Bs 20 y anticipo del 50 %. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Validar los valores configurados desde el backend. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Aplicar los cambios a las operaciones posteriores sin modificar los valores históricos. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Restringir la configuración a administradores. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Registrar el responsable de los cambios. | CUMPLE | E04, E06, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-11 — [issue #11](https://github.com/agustinmend/AplicacionesWebFinal/issues/11)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Registrar promociones indicando nombre, descuento y período de vigencia. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Validar las fechas y el valor del descuento. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Consultar las promociones registradas y su vigencia. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Modificar o desactivar promociones existentes. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Permitir que recepción consulte únicamente las promociones disponibles para su aplicación. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Impedir la aplicación de promociones vencidas, futuras o desactivadas. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Conservar los descuentos históricos aunque cambien las promociones. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Restringir las modificaciones a administradores. | CUMPLE | E05 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-17 — [issue #17](https://github.com/agustinmend/AplicacionesWebFinal/issues/17)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Permitir aplicar una promoción vigente o un descuento negociado. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Impedir la acumulación de promociones y descuentos. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Validar los límites configurados para recepción. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Permitir inicialmente descuentos de hasta Bs 20 en pedidos inferiores a Bs 1.000. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Requerir intervención del administrador para descuentos fuera de los límites autorizados. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir al administrador aplicar descuentos extraordinarios. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Recalcular el importe final desde el backend. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Conservar el descuento aplicado y el usuario responsable. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Impedir descuentos que produzcan importes finales negativos. | CUMPLE | E06 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-24 — [issue #24](https://github.com/agustinmend/AplicacionesWebFinal/issues/24)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar el producto y la sucursal correspondiente. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Registrar una cantidad positiva de unidades ingresadas y su costo unitario. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Diferenciar las unidades disponibles de las defectuosas. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Actualizar las existencias correspondientes. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Registrar el movimiento, fecha y usuario responsable. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Actualizar la condición de stock mínimo. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir movimientos duplicados o cantidades inválidas. | CUMPLE PARCIALMENTE | E07 | Cantidades y concurrencia validadas; no hay clave/contrato de reintento que reconozca la misma entrada HTTP. | Definir prevención de repetición y regresión de replay. | P0 |
| CA-08: Ejecutar la entrada y actualización de inventario dentro de una misma transacción. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-28 — [issue #28](https://github.com/agustinmend/AplicacionesWebFinal/issues/28)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar producto, sucursal y cantidad afectada. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Identificar el movimiento como defecto o pérdida. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Registrar una descripción del motivo. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Excluir las unidades afectadas del stock disponible. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Registrar el costo económico asociado. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Conservar el movimiento, fecha y administrador responsable. | CUMPLE | E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir existencias negativas y descuentos duplicados de unidades. | CUMPLE PARCIALMENTE | E07 | Stock negativo bloqueado; una nueva petición idéntica puede registrar otro ajuste si queda saldo. | Definir repetición de ajustes sin confundir dos ajustes legítimos. | P0 |

### HU-30 — [issue #30](https://github.com/agustinmend/AplicacionesWebFinal/issues/30)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Establecer el stock mínimo por producto y sucursal. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Actualizar el stock mínimo establecido. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Evaluar existencias utilizando el nuevo valor. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: No modificar existencias reales al cambiar la configuración. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Almacenar el valor de manera centralizada en el backend. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Restringir la configuración a administradores. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Identificar productos cuyo stock disponible sea igual o inferior al mínimo configurado. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Excluir unidades reservadas, defectuosas y perdidas del cálculo. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Actualizar las alertas cuando cambien las existencias o el stock mínimo. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Dejar de mostrar la alerta cuando el stock disponible supere el mínimo. | CUMPLE | E07, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-32 — [issue #32](https://github.com/agustinmend/AplicacionesWebFinal/issues/32)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Buscar un cliente registrado. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Consultar sus graduaciones internas y externas. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Mostrar las medidas, fechas, origen y profesional correspondiente. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Ordenar cronológicamente los resultados. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Realizar búsqueda, filtrado y paginación desde el servidor. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Restringir el acceso al personal autorizado. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Mostrar estados de carga, error y ausencia de resultados. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-33 — [issue #33](https://github.com/agustinmend/AplicacionesWebFinal/issues/33)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar un cliente registrado. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Registrar las medidas correspondientes al ojo derecho e izquierdo. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Registrar la fecha y el optometrista responsable. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Identificar la prescripción como interna. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Validar los campos requeridos desde el backend. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Incorporar la prescripción al historial de graduaciones. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Conservar las medidas históricas utilizadas en pedidos. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Impedir el registro por personal no autorizado. | CUMPLE | E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-37 — [issue #37](https://github.com/agustinmend/AplicacionesWebFinal/issues/37)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar un cliente registrado. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Registrar las medidas de la prescripción externa. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Registrar su fecha de emisión y profesional externo, cuando esté identificado. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Identificar la prescripción como externa. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Registrar al usuario responsable de introducir la información. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Validar las medidas requeridas. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Permitir utilizar la prescripción en pedidos del cliente correspondiente. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Conservar las medidas históricas utilizadas en pedidos. | CUMPLE | E08, E09 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-41 — [issue #41](https://github.com/agustinmend/AplicacionesWebFinal/issues/41)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar un cliente y los productos o servicios solicitados. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Identificar si la operación corresponde a una venta directa o a un pedido que requiere fabricación. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Calcular el importe total utilizando los precios establecidos y descuentos autorizados. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Exigir una prescripción válida correspondiente al cliente cuando se requieran lentes graduados. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Verificar las existencias disponibles y reservar las unidades correspondientes. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Impedir reservas superiores al stock disponible, incluso ante operaciones simultáneas. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Conservar los precios y costos históricos de la operación. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Registrar fecha, sucursal y recepcionista responsable. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Registrar inicialmente el pedido sin autorizar automáticamente su fabricación. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Conservar los movimientos históricos de las reservas. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Garantizar que el registro y sus reservas se realicen de manera consistente y transaccional. | CUMPLE | E09, E07, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-42 — [issue #42](https://github.com/agustinmend/AplicacionesWebFinal/issues/42)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Consultar los pedidos registrados y su estado. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Buscar por identificador, cliente o teléfono. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Filtrar por sucursal, fecha, cliente y estado. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Realizar búsqueda, paginación, filtrado y ordenamiento desde el servidor. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Consultar productos, precios y descuentos de un pedido. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Mostrar los pagos asociados al pedido, indicando importe, método de pago y fecha. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Mostrar importe total, importe abonado y saldo pendiente. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Permitir consultar pedidos pendientes de fabricación y entrega mediante filtros. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Mostrar el historial comercial de un cliente mediante los pedidos asociados. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Restringir los costos internos y la información clínica según el rol. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Actualizar la información tras cambios en pagos o estados. | CUMPLE | E09, E10, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-44 — [issue #44](https://github.com/agustinmend/AplicacionesWebFinal/issues/44)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Modificar productos, materiales y tratamientos antes de fabricar. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Actualizar reservas de inventario. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Validar disponibilidad de nuevos productos. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Recalcular importe total y saldo pendiente. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Verificar nuevamente el anticipo mínimo. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Validar la prescripción cuando corresponda. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Rechazar modificaciones ordinarias después de iniciar fabricación. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Validar nuevamente las condiciones del descuento aplicado cuando se modifique el importe del pedido. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Mantener datos y reservas originales si la operación falla. | CUMPLE | E09, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-46 — [issue #46](https://github.com/agustinmend/AplicacionesWebFinal/issues/46)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Consultar los pedidos pendientes de fabricación. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Permitir iniciar la fabricación únicamente cuando se cumpla el anticipo requerido. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Verificar las prescripciones necesarias. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Registrar el consumo de los materiales comprometidos. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Registrar el costo externo de fabricación cuando corresponda. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Impedir modificaciones ordinarias una vez comenzada la fabricación. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Permitir marcar el pedido como listo cuando finalice su elaboración. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Impedir transiciones de estado inválidas. | CUMPLE | E11, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-53 — [issue #53](https://github.com/agustinmend/AplicacionesWebFinal/issues/53)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Verificar que el pedido se encuentre completamente pagado. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Verificar que los pedidos personalizados estén listos para entregar. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Permitir finalizar ventas directas sin pasar por fabricación. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Registrar la salida de las unidades correspondientes que todavía estén reservadas. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Evitar descontar nuevamente materiales consumidos durante la fabricación. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Registrar el estado ENTREGADO y la fecha de entrega. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir entregas duplicadas. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Ejecutar la entrega y los movimientos correspondientes dentro de una misma transacción. | CUMPLE | E11, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-54 — [issue #54](https://github.com/agustinmend/AplicacionesWebFinal/issues/54)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Permitir cancelar únicamente pedidos registrados, confirmados, en fabricación o listos para entregar. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Determinar, a partir del estado actual del pedido, si comenzó su fabricación antes de efectuar la cancelación. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Determinar los costos históricos de los materiales comprometidos. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Calcular el importe máximo que puede reembolsarse. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Liberar únicamente las unidades reservadas que continúen siendo reutilizables. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Impedir la reincorporación de materiales consumidos, perdidos o defectuosos. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir cancelaciones y liberaciones duplicadas. | CUMPLE | E12 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-56 — [issue #56](https://github.com/agustinmend/AplicacionesWebFinal/issues/56)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Permitir registrar pagos en efectivo, mediante QR o combinando ambos métodos. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Registrar los importes correspondientes a cada método de pago. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Calcular automáticamente el importe abonado y el saldo pendiente. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Confirmar el pedido al alcanzar el anticipo mínimo conforme a RN-04. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Impedir pagos superiores al saldo pendiente, considerando el importe aplicado al pedido y no el efectivo recibido para dar cambio. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir el anticipo y la liquidación del saldo sin establecer planes de cuotas ni créditos. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Registrar la fecha, importe y método de pago de cada operación. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Impedir que un mismo registro de pago se contabilice dos veces. | CUMPLE PARCIALMENTE | E10 | Un pago persistido se agrega una vez; reenvíos HTTP no se reconocen como la misma operación. | Aclarar y verificar contrato de doble registro/reintento. | P0 |
| CA-09: Calcular el anticipo mínimo utilizando la política comercial correspondiente al pedido. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Mantener el estado REGISTRADO cuando el importe abonado sea insuficiente. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Impedir confirmaciones manuales que incumplan la política de anticipo. | CUMPLE | E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-59 — [issue #59](https://github.com/agustinmend/AplicacionesWebFinal/issues/59)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Seleccionar un pedido cancelado. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Consultar los importes efectivamente recibidos y los reembolsos anteriores. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Calcular el importe máximo disponible para reembolso. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Considerar los costos de materiales comprometidos cuando corresponda. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Impedir reembolsos superiores al importe autorizado. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Registrar el pedido asociado, importe, método y fecha del reembolso. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Conservar los registros originales de los pagos. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Reflejar el reembolso en los resultados económicos correspondientes. | CUMPLE | E15, E14, E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-61 — [issue #61](https://github.com/agustinmend/AplicacionesWebFinal/issues/61)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Identificar la sucursal y jornada que se está cerrando. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Permitir registrar el efectivo inicial de la jornada. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Calcular automáticamente los ingresos en efectivo registrados. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Considerar los egresos y reembolsos realizados en efectivo. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Mostrar los pagos QR por separado, sin sumarlos al efectivo físico. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir introducir el importe de efectivo contado. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Calcular la diferencia entre el efectivo contado y el esperado. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Permitir finalizar el cierre aunque exista una diferencia. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Permitir registrar observaciones sobre las diferencias. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Conservar los importes calculados, fecha y recepcionista responsable. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Evitar cierres duplicados para la misma sucursal y jornada. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-12: Registrar egresos de efectivo indicando concepto, importe y responsable. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-13: Exigir importes de egreso mayores que cero. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-14: Asociar los movimientos a la sucursal y jornada correspondiente. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-15: Evitar contabilizar dos veces los movimientos generados por pagos y reembolsos. | CUMPLE | E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-68 — [issue #68](https://github.com/agustinmend/AplicacionesWebFinal/issues/68)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Consultar ingresos correspondientes a las operaciones comerciales. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Considerar los costos históricos de los productos y materiales. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Considerar los costos externos de fabricación cuando correspondan. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Descontar los reembolsos sin contabilizarlos dos veces. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Diferenciar los anticipos de las ventas finalizadas. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Calcular los resultados desde el backend Django. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Permitir filtrar por sucursal y período. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Restringir el acceso a administradores. | CUMPLE | E16 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-69 — [issue #69](https://github.com/agustinmend/AplicacionesWebFinal/issues/69)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Consultar las existencias por producto y sucursal. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Diferenciar cantidades disponibles, reservadas y defectuosas. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Identificar los productos con stock igual o inferior al mínimo. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Consultar el historial de movimientos de inventario. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Consultar las pérdidas y sus costos registrados. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir filtrar por producto, categoría, sucursal y tipo de movimiento. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Realizar paginación, búsqueda y ordenamiento desde el servidor. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Restringir el acceso a administradores. | CUMPLE | E16, E07 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-70 — [issue #70](https://github.com/agustinmend/AplicacionesWebFinal/issues/70)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Mostrar ingresos en efectivo y QR por separado. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Mostrar egresos y reembolsos sin duplicarlos. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Mostrar cierres de caja y diferencias. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Filtrar por sucursal y período. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Realizar los cálculos en el backend. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Restringir el acceso a administradores. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Consultar el detalle de los cierres diarios registrados. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Mostrar efectivo inicial, esperado, contado y diferencia. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Mostrar las observaciones y responsables de los cierres. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Conservar los valores originales registrados durante el cierre. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-12: Permitir filtrar y paginar los cierres desde el servidor. | CUMPLE | E16, E14 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-71 — [issue #71](https://github.com/agustinmend/AplicacionesWebFinal/issues/71)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Permitir autenticarse mediante Google, GitHub y usuario y contraseña. | NO VERIFICADO | E17 | No se ejecutaron accesos reales por los tres proveedores en esta auditoría. | Validar los tres métodos y el mismo JWT en ambas API. | P1 |
| CA-02: Utilizar una fuente de identidad compartida. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Validar el mismo token de acceso en Django y Flask. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Identificar al usuario y sus roles. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Rechazar credenciales o tokens inválidos. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Dirigir al usuario a la interfaz correspondiente a sus roles. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Permitir cerrar sesión desde cualquier vista privada. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Eliminar las credenciales y limpiar la caché, formularios y estado del usuario anterior. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Impedir que un nuevo usuario visualice información de la sesión anterior. | CUMPLE | E17 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-73 — [issue #73](https://github.com/agustinmend/AplicacionesWebFinal/issues/73)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Presentar interfaces y navegación diferenciadas para los cuatro roles. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Permitir a usuarios con múltiples roles acceder a sus funciones autorizadas. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Validar los permisos desde los endpoints de Django y Flask. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Responder HTTP 401 ante solicitudes sin autenticación realizadas a endpoints privados. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Responder HTTP 403 ante operaciones sin permisos. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Restringir al cliente a sus propios recursos privados. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir que recepción acceda al historial de graduaciones restringido, permitiendo únicamente consultar la información necesaria para gestionar pedidos. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: No conceder automáticamente permisos clínicos a administradores. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Aplicar las restricciones incluso mediante peticiones directas a la API. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Utilizar cuatro roles fijos: administrador, recepcionista, optometrista y cliente. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Administrar las asignaciones de roles desde una única fuente de identidad. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-12: Impedir que un usuario se asigne privilegios por cuenta propia. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-13: Aplicar las asignaciones de roles de forma consistente en Django y Flask. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-14: Verificar mediante pruebas que un cliente no pueda acceder a recursos privados de otro cliente. | CUMPLE | E17, E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-75 — [issue #74](https://github.com/agustinmend/AplicacionesWebFinal/issues/74)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Permitir consultar el catálogo sin iniciar sesión. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Mostrar los productos activos ofrecidos por la óptica. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Mostrar modelos, características, materiales y tratamientos disponibles. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Mostrar los precios de venta establecidos cuando corresponda. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Mostrar las promociones vigentes. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir buscar y filtrar los productos. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Realizar paginación, filtrado y ordenamiento desde el servidor. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: No exponer costos internos ni información administrativa. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Mostrar estados de carga, error y ausencia de resultados. | CUMPLE | E13 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-76 — [issue #75](https://github.com/agustinmend/AplicacionesWebFinal/issues/75)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Requerir autenticación para acceder a las graduaciones. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Mostrar únicamente las graduaciones correspondientes al cliente autenticado. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Mostrar las fechas y medidas registradas. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Permitir consultar las graduaciones utilizadas en pedidos anteriores. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Ordenar cronológicamente los resultados. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Impedir que el cliente modifique sus graduaciones. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Impedir el acceso a graduaciones de otros clientes desde el backend. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Mostrar un estado informativo cuando no existan graduaciones registradas. | CUMPLE | E13, E08 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-77 — [issue #76](https://github.com/agustinmend/AplicacionesWebFinal/issues/76)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Requerir autenticación para consultar pedidos personales. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Mostrar únicamente los pedidos correspondientes al cliente autenticado. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Consultar los productos, modelos, materiales y tratamientos adquiridos. | CUMPLE PARCIALMENTE | E13, E10 | Características se leen del producto actual; solo precio/costo y prescripción son históricos. | Validar con docente si basta la referencia actual o requiere otra solución aprobada. | P1 |
| CA-04: Consultar las medidas utilizadas cuando corresponda. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Mostrar el estado actual del pedido. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Mostrar la fecha estimada de entrega cuando esté disponible. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Informar cuando el pedido esté listo para recoger. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Mostrar el importe total, importe abonado y saldo pendiente. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Permitir consultar el historial mediante paginación, filtrado y ordenamiento desde el servidor. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Impedir el acceso a pedidos de otros clientes. | CUMPLE | E13, E10 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

### HU-78 — [issue #77](https://github.com/agustinmend/AplicacionesWebFinal/issues/77)

| Requisito | Estado | Evidencia | Problema encontrado | Acción recomendada | Prioridad |
|---|---|---|---|---|---|
| CA-01: Requerir autenticación para enviar una solicitud. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-02: Permitir seleccionar productos ofrecidos por la óptica. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-03: Permitir seleccionar los materiales, modelos y tratamientos correspondientes. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-04: Permitir utilizar las características de un pedido anterior como referencia. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-05: Permitir indicar una graduación propia previamente registrada cuando corresponda. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-06: Permitir enviar la solicitud a la óptica. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-07: Permitir al personal autorizado consultar y revisar las solicitudes recibidas. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-08: Verificar la disponibilidad, condiciones comerciales y requisitos de prescripción antes de autorizar el procesamiento. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-09: Permitir al cliente conocer el resultado de su solicitud. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-10: Impedir que una solicitud autorice directamente la fabricación incumpliendo las reglas de negocio. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |
| CA-11: Aplicar las reglas comerciales existentes a los pedidos originados en línea. | CUMPLE | E13, E09, E11 | Sin incumplimiento detectado en código/pruebas locales de este criterio. | Conservar regresiones; completar validaciones externas generales. | P3 |

## 11. Limitaciones y cierre de la auditoría

No se inspeccionó producción, se emitieron certificados, se autenticaron cuentas reales, se realizó recorrido de navegador completo ni se midió EC2. La consulta externa no autorizada y el alcance read:project ausente se mantienen como límites explícitos. No se auditó exhaustivamente el historial de secretos, seguridad de dependencias, pruebas de penetración ni contabilidad fiscal; no son conclusiones inferibles de las suites ejecutadas.

Los hallazgos de repetición HTTP se fundamentan en código y contrato actual, no en un nuevo ensayo de replay realizado sobre datos reales. Las mediciones son puntuales, locales y de solo lectura. La semilla no se volvió a ejecutar; los conteos y la coherencia sí se comprobaron otra vez.

No se cambiaron fuentes, datos de producción, modelos, reglas, tests, issues ni Projects. No se hizo merge ni push de auditoría. Las correcciones quedan propuestas en [PLAN-CORRECCIONES.md](PLAN-CORRECCIONES.md), pendientes de revisión del usuario.
