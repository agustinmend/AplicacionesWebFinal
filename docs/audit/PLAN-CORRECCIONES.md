# Plan de correcciones — Óptica Río

Fecha: **16/12/2026**. Base auditada: **3293fd9**. Rama de documentos: **chore/rubric-audit**. Fuente: [AUDITORIA-RUBRICA.md](AUDITORIA-RUBRICA.md), con 71 requisitos consolidados, 13 RN y 275 CA de 30 HU.

**Este documento propone trabajo futuro; no aplica correcciones.** No autoriza modificar fuentes, reglas, modelo, datos, tenant Auth0 ni GitHub Projects. Las estimaciones son de trabajo individual aproximado y no incluyen esperas del docente, acceso a EC2 o revisión de PR.

## 1. Prioridades y orden

- **P0:** integridad/seguridad/reglas críticas. Primero aclarar y comprobar la repetición de operaciones y ajustes sobre reservas.
- **P1:** requisitos obligatorios de la rúbrica: RN-01, formularios, volumen, evidencia externa, documentación y recorrido completo.
- **P2:** fiabilidad funcional de las pruebas y recuperación ante fallos.
- **P3:** mantenibilidad y rendimiento inicial, después de resolver los bloqueos.
- **P4:** presentación opcional.

No se propone una reescritura general. La arquitectura por capas, Strategy por funciones, permisos por decorador, propiedad en servicios, Decimal y bloqueos actuales deben conservarse.

| Orden | Trabajo | Hallazgos de auditoría | Prioridad | Esfuerzo orientativo | Dependencias | Antes de defensa |
|---|---|---|---|---|---|---|
| 1 | Definir/reproducir doble registro comercial y prevenir repeticiones | FE-06; HU-24 CA-07, HU-28 CA-07, HU-56 CA-08; RN-09 | P0 | 6–12 h, sujeto a contrato/modelo | Autorización de alcance; decidir identidad estable de operación | Indispensable resolver o acreditar limitación aceptada |
| 2 | Cerrar ajustes de defectos/pérdidas de unidades reservadas | RN-08/RN-09 | P0 | 6–10 h | Contrato operativo y efectos económicos acordados; paso 1 | Indispensable para declarar completas ambas RN |
| 3 | Acordar brecha RN-01 y completar cálculo de precio de pedido | RN-00, RN-01; HU-09 CA-01–07 | P1 | 6–12 h | Definición docente/negocio, modelo aprobado | Indispensable |
| 4 | Validar formularios antes de enviar | FE-04; preservar FE-05 | P1 | 4–8 h | Ninguna; mantener backend como autoridad | Indispensable |
| 5 | Resolver excepciones de 100.000 filas | DA-02 | P1 | 1–3 h de documentación + eventual ejecución medida | Decisión docente; no inventar usuarios Auth0 | Indispensable |
| 6 | Acreditar entrevistas, decisiones y diagramas | DO-01–04, DO-07–11 | P1 | 6–10 h + acceso a evidencias | Datos reales del autor/entrevistados; modelo estable | Indispensable |
| 7 | Actualizar reglas, matrices y vínculos de gestión | GH-02/03; DO-04/06 | P1 | 3–5 h | read:project autorizado; pasos 1–6 para estados finales | Indispensable |
| 8 | Verificar Auth0 y autorización real | AU-03/06; HU-71 CA-01 | P1 | 2–4 h | Acceso manual autorizado al tenant; credenciales fuera de Git | Indispensable |
| 9 | Verificar despliegue HTTPS/renovación/main | DE-04–07 | P1 | 2–4 h | Autorización externa/EC2; integración revisada de PR | Indispensable |
| 10 | Medir reportes en EC2 y perfilar si procede | PE-02; DA-05 | P1 | 3–6 h | Instancia accesible, datos y presupuesto autorizados | Indispensable medir; optimizar según hallazgo |
| 11 | Recorrido entre vistas, jornada, móvil y teclado | FE-07–10; HU-01 CA-07 | P1 | 4–8 h | Pasos funcionales y entorno demostrable | Indispensable |
| 12 | Aislar pruebas frente a reutilización de base | TE-03 | P2 | 2–4 h | Bases desechables explícitas y autorización de pruebas | Recomendado antes de depender de repetición automática |
| 13 | Documentar entrega y fallos con pruebas finales | DO-12/13 | P1 | 2–4 h | Resultados finales de 1–12 | Indispensable |
| 14 | Reducir acoplamiento y duplicaciones comprobadas | QU-01/02 | P3 | 3–6 h | Regresiones verdes tras requisitos obligatorios | Puede posponerse |
| 15 | Medir/dividir bundle y personalizar portadas | PE-03; QU-03 | P3/P4 | 2–4 h | Recorrido y medición de red; sin agregar negocio | Puede posponerse salvo problema real de uso |

No sumar las estimaciones como compromiso cerrado: algunos trabajos se solapan y otros requieren decisiones previas. El problema de autorización externa no se soluciona marcando un requisito como cumplido por inspección de archivos.

## 2. Integridad y reglas de negocio

### 2.1 Repetición de operaciones HTTP

**Evidencia y alcance.** inventory.register_entry y register_adjustment abren una transacción nueva para cada llamada. payments.register_payments bloquea el pedido y protege contra sobrepago, pero si el saldo aún admite otro abono, no identifica una petición anterior como la misma operación. La UI usa pending y, en pagos, consulta el resultado desconocido; esto no equivale a idempotencia durable entre procesos, sesiones o peticiones directas. No se ejecutó un nuevo ensayo de replay en datos reales durante la auditoría.

**Archivos candidatos, una vez autorizado:** backend-flask/app/services/inventory.py, payments.py; app/api/inventory.py y payments.py; repositorios respectivos; frontend/src/components/InventoryForm.jsx y OrderPayments.jsx; contratos de inventario/pagos.

**Secuencia propuesta:**

1. Aclarar qué identifica un único movimiento/pago frente a dos operaciones legítimas iguales.
2. Añadir pruebas en base aislada: mismo identificador y mismo cuerpo repetido, ejecución simultánea, mismo identificador con distinto cuerpo, respuesta perdida y reintento posterior. Comprobar saldo, movimientos y pagos, no solo el HTTP.
3. Elegir una solución que funcione con varios workers y reinicios. No deduplicar solamente por importe, fecha aproximada, usuario o JSON idéntico: podrían ser pagos/entradas legítimos distintos.
4. Si el contrato exige persistir un identificador y el modelo aprobado no lo admite, solicitar su ajuste formal **antes** de añadir una columna/tabla. No introducir almacenamiento alternativo oculto ni sostener que una bandera React resuelve el requisito de backend.
5. Conservar transacción única, bloqueo consistente, errores centralizados y decoradores existentes. Considerar el mismo riesgo en egresos/reembolsos al definir el alcance, sin ampliar módulos silenciosamente.

**Salida verificable:** una petición reintentada no genera un segundo hecho comercial, los casos legítimos siguen permitidos y las pruebas explican la semántica acordada.

### 2.2 Pérdidas/defectos de reservas

**Evidencia:** inventory.lock_order_stock_balances interpreta from_reserved/order_item_id; fabricación/cancelación rechazan historias inconsistentes o no devuelven unidades inutilizables. Sin embargo, register_adjustment solo retira unidades disponibles. Las pruebas de daño reservado preparan ese historial; no demuestran una operación de registro accesible al personal.

**Archivos:** app/services/inventory.py, inventory_rules.py, cancellations.py si el impacto acordado lo requiere; app/repositories/inventory_movements.py e inventory.py; app/api/inventory.py; interfaz de ajustes; pruebas unitarias/integración; REGLAS y contratos.

**Trabajo:** acordar selección de reserva propia/cantidad/motivo y efecto económico; reutilizar campos existentes donde alcance el modelo; bloquear pedido y stock en orden consistente; actualizar cantidades e historial en una sola transacción. No liberar reservas ajenas ni permitir negativos; no registrar un daño dos veces.

**Casos mínimos:** cantidad parcial/total, ajuste superior a reserva, reserva de otro pedido, concurrencia con fabricar/cancelar/entregar, fallo después de crear movimiento, liberación posterior solo de unidades reutilizables. Validar con negocio si el costo cambia el reembolso: no modificar RN-06 por deducción técnica.

**Salida:** recorrido completo desde API/UI hasta fabricación/cancelación, con coherencia de RN-08/RN-09 y evidencia de que no se reingresa material inutilizable.

### 2.3 Precio compuesto de pedido

**Evidencia:** HU-09 incluye producto o pedido. pricing/price_strategies cubren producto; orders._prepare usa sale_price de catálogo por cada detalle. Los históricos unit_price/unit_cost y minimum_deposit_percentage sí se conservan.

**Archivos:** app/services/pricing.py, price_strategies.py, orders.py, commercial_policies.py; api/orders.py y serializadores pertinentes; components/OrderForm.jsx; tests/test_pricing.py y test_orders.py; documentación RN-01/HU-09.

**Primero decidir:** qué componentes conforman el costo y cuándo se conocen; cómo se expresa el precio resultante con los campos aprobados; qué usuarios pueden calcular/establecer el precio. Si se necesita un cambio de requisito/modelo, debe aprobarse antes. No aceptar importes arbitrarios del frontend.

**Trabajo:** reutilizar funciones Strategy y parámetros centrales; calcular en backend; informar ganancia y pérdida sin bloquear por debajo de costo, según RN-01; proteger mediante requires_auth. Preservar precios/costos anteriores cuando corresponda y revalidar anticipos/descuentos/reservas durante edición.

**Regresiones:** porcentaje por defecto/editado, ganancia fija, precio manual, redondeo, costo compuesto, pérdida permitida, falta de permiso, costo privado oculto, operación existente tras cambiar política/catálogo, rollback. Una vez completada esta RN habrá al menos 11 RN completas según el conteo conservador actual, pero deben revisarse también las otras dos parciales.

## 3. Formularios y coherencia de React

### 3.1 Validación previa sencilla

**Archivos confirmados:** frontend/src/components/CustomerForm.jsx, OrderForm.jsx, OrderPayments.jsx y pages/OrderRequestPage.jsx; revisar también los otros formularios existentes bajo el mismo criterio.

noValidate por sí solo es válido si existe una validación equivalente; en los submit revisados no la hay. Elegir validación nativa con presentación accesible o funciones pequeñas de validación por formulario. Evitar una biblioteca nueva si no aporta necesidad concreta.

Comprobar requeridos, formatos, cantidades enteras, decimales monetarios y referencias antes de llamar al cliente API. Mostrar errores junto al campo, enfocar el primer inválido cuando proceda y mantener valores. Precios, saldo, permisos y reglas complejas siguen validándose en backend.

**Pruebas de salida:** valores inválidos no invocan onSave/registerPayments/createOwnOrder; errores de backend conservan el formulario; corrección permite reenviar; doble clic no duplica; controles son utilizables con teclado. No copiar reglas de permisos al navegador para sustituir decoradores.

### 3.2 Vistas relacionadas y uso prolongado

Definir recorrido repetible con datos masivos, dos identidades y los cuatro roles:

1. Buscar/editar cliente, abrir pedido asociado y comprobar información coherente sin recargar documento.
2. Crear/editar pedido y observar reservas/disponibilidad en productos e inventario.
3. Registrar pago permitido, comprobar estado/saldo y revisar caja/finanzas según permisos.
4. Fabricar/entregar o cancelar/reembolsar en datos de ensayo; volver a los reportes.
5. Cambiar rápidamente filtros y páginas; comprobar que la última selección manda.
6. Provocar error de lectura/validación y comprobar reintento, ausencia de resultados y conservación.
7. Cerrar sesión durante una petición, entrar con otra cuenta y comprobar ausencia de información anterior.
8. Repetir navegación y medir memoria/tiempos, indicando duración, volumen y dispositivo. Verificar móvil y teclado sin simular que un test DOM reemplaza ese recorrido.

**Archivos si aparecen fallos:** únicamente páginas/hooks/componentes responsables, no una refactorización global. Los callbacks de operación y desmontaje existentes deben conservarse. El ensayo debe usar una base de demostración autorizada, no operaciones económicas reales.

## 4. Volumen y rendimiento

### 4.1 Excepciones de volumen

La auditoría volvió a contar 11 tablas con al menos 100.000 filas, branches=101, users=6, product_categories=6 y commercial_policies=1.

**Acción previa indispensable:** presentar al docente el modelo real y obtener criterio escrito sobre tablas de configuración/identidad. La rúbrica admite catálogos fijos; esto no convierte automáticamente sucursales o usuarios en catálogos. No alterar la rúbrica ni etiquetar una excepción como aprobada sin evidencia.

Si branches debe llegar a 100.000, definir coherencia/caja/volumen y consumo antes de ampliar el generador: actualmente branches tiene límite de 1.000 y no basta cambiar un número en el comando. Si users requiere una excepción por identidad externa, explicitar que no se crean cuentas Auth0 masivas ni usuarios ficticios que aparenten identidades reales. El singleton comercial no puede inflarse sin romper el modelo.

**Archivos eventuales:** SPEC-013, docs/setup/data-seeding.md, services/seed_data.py y seed_validation.py, repositorios, test_seed_data.py, documentación del modelo; solo después de aprobar qué cambia.

No regenerar producción ni borrar datos. Cualquier nueva ejecución debe tener nombre de base/destino explícito y permiso. Volver a contar por SQL, validar coherencia y registrar tiempo/RSS/tamaño. No sustituir evidencia real por una cantidad configurada.

### 4.2 Reportes y EC2

Mediciones locales: utilidades generales 3,10–4,27 s y finanzas generales 4,17–4,32 s; detalles paginados mantienen 2–3 consultas. Son resultados sin filtro temporal/sucursal y sin límite oficial de respuesta.

**Próxima verificación:** mismo volumen y filtros reales en EC2; anotar vCPU/RAM/disco/swap y presupuesto disponible; observar CPU/RSS/WAL/disco sin atribuir 534 MB de datos al consumo completo. Obtener EXPLAIN ANALYZE de SELECT representativos en ensayo, revisar agregaciones y planes antes de proponer índices/caché.

**Archivos candidatos si el perfil lo exige:** core/repositories/profit_reports.py, financial_reports.py, cash.py; services/reports.py y cash.py solo si cambia ejecución, no fórmulas. Mantener sumas históricas y no multiplicar importes por joins. No introducir vistas materializadas, Redis o nuevas tablas sin necesidad demostrada/aprobación.

**Salida:** condiciones y tiempos comparables con filtros habituales y concurrencia moderada; tres reportes coherentes y fluidez observada. No inventar un umbral de aprobación que la rúbrica no tiene.

## 5. Evidencia externa y entrega

### 5.1 Auth0 y pertenencia real

Con acceso manual autorizado, comprobar los cuatro roles ya existentes, los permisos de API y el claim de roles. No crear cuentas ni asignar privilegios automáticamente. Usar Google, GitHub y contraseña por separado, y demostrar que cada login sirve para Flask/Django con el mismo Access Token.

No guardar tokens, contraseñas, correos innecesarios ni capturas del dashboard con secretos. Registrar fecha, método, rol, endpoints, estado HTTP y resultado anonimizado. Verificar un usuario con varios roles si forma parte del alcance de HU-73.

Asociar las cuentas de demostración existentes mediante el procedimiento ya documentado en docs/setup/customer-demo.md o la carga autorizada. La base masiva local ya tiene las asociaciones de ensayo; esto no prueba asociaciones en EC2/base habitual. Comprobar con dos clientes que GET propios funciona y el ajeno devuelve 404; usuario sin vínculo 403; recepción sin permisos clínicos y administrador sin concesión clínica implícita.

**Salida:** HU-71 CA-01 y AU-03/06 verificables con evidencia real, conservando las pruebas locales de E17/E13.

### 5.2 HTTPS, renovación y commit desplegado

Con autorización para consultas públicas, verificar los tres destinos de SPEC-014 mediante DNS/GET/TLS sin ignorar certificados. Comprobar redirección HTTP→HTTPS, cadena/SAN/expiración y /api/health.

Tras autorizar inspección de EC2, verificar procesos Gunicorn, Nginx, PostgreSQL, volúmenes, migración, variables sin imprimir secretos, CORS admitido/rechazado y callbacks/logout Auth0. Confirmar Certbot timer, ensayo de renovación y hook que recarga Nginx; una ruta de certificado en nginx.prod.conf no demuestra renovación.

No probar el flujo económico con datos reales. No emitir certificados repetidamente ni modificar DNS/seguridad de EC2 sin alcance expreso.

**Integración pendiente:** revisar PR #79→#92 en orden, todos hacia main. No aprobar/merge desde esta tarea. Cuando el usuario autorice y complete integración, registrar SHA remoto main, SHA desplegado y fecha. main local está atrasado; no desplegar suponiendo que su estado es el de GitHub. El PR futuro de auditoría también deberá ir hacia main, pero **no se crea ni publica ahora**.

### 5.3 Entrevistas, decisiones, diagramas y trazabilidad

**Entrevistas:** añadir fichas con fecha/rol y referencia a evidencia original/consentimiento existente. Si faltan, solicitar una ratificación real; no fabricar actas retroactivas. Mantener datos personales sensibles fuera de repositorio público y documentar cómo verifica el docente la evidencia.

**Decisiones:** la rúbrica pide **una página por decisión**, con alternativas descartadas: reparto Django/Flask, autenticación compartida y generación de datos. Completar ADR-001 y preparar las otras dos decisiones; SPEC-014 pide también ADR de persistencia. Documentar lo que se decidió realmente, no razones inventadas después.

**Diagramas:** global de componentes y comunicación; despliegue EC2/domains/servicios/TLS/DB; flujo de Google, GitHub y contraseña; ER de tablas/FK/cardinalidades. Usar el modelo vigente, incluido content. No llamar ER a una lista textual de campos.

**Actualizar:** REGLAS.md y matrices por incremento, sin borrar evidencias históricas de fallos. Corregir 31→30 HU vigentes si el alcance oficial sigue igual, retirar dependencias obsoletas como HU-57 de referencias vigentes y enlazar historias absorbidas correctamente. No cambiar cuerpos de issues sin autorización.

Completar entrevista→HU→RN/rol→issue real→endpoint→prueba. Con permiso de lectura read:project, revisar fechas de inicio/vencimiento, vínculos y estados; no inventarlos ni editarlos como parte de esta auditoría. Revisar el cierre previo de HU-73 y el uso actual de Refs/Closes sin cerrar nada automáticamente. PR #84 tiene referencia de cierre a #32; su integración también debe esperar revisión.

**Informe final:** URLs verificadas, SHA/entorno, funcionalidades, decisiones, pruebas, limitaciones y criterios pendientes. **Informe de fallos:** qué ocurrió, causa, solución, prueba posterior y qué se haría distinto. Distinguir fallos históricos, nuevos hallazgos e imposibilidad de verificar. Las suites verdes no sustituyen el consentimiento ni la documentación académica.

## 6. Mantenibilidad y presentación posponibles

Después de los requisitos obligatorios:

- Publicar contratos de servicio mínimos para orders._prepare/prescriptions._parse_date si continúan usándose desde otros módulos. No duplicar validaciones para evitar un import ni crear capas nuevas.
- Revisar carga/abort/errores repetidos entre páginas a partir de usePortalList/useReport, extrayendo solo una responsabilidad común comprobada.
- Separar pasos legibles dentro de preparación de pedido si mejora explicación, manteniendo la transacción comercial y pruebas.
- Medir el bundle inicial antes de dividir por rutas. La advertencia de 695,63 kB no obliga por sí sola a cambiar bibliotecas ni aumentar el umbral.
- Cambiar textos de «interfaz inicial» por contenido útil del rol, reutilizando navegación y módulos existentes; conservar BEM, CSS por responsabilidad, accesibilidad y poco fragmentado.

No se propone instalar más patrones, librerías, cachés ni infraestructura por apariencia académica.

## 7. Criterio de cierre para cada corrección

Una corrección futura se considera lista para revisar cuando:

1. Su requisito/fuente y alcance estén claros, especialmente si cambia contrato o modelo.
2. Tenga prueba relevante del caso exitoso, inválido y de regresión correspondiente.
3. Las suites relacionadas se ejecuten de verdad y sus resultados se registren; ampliar pruebas solo cuando haya cambios/fallos que lo justifiquen.
4. Se compruebe el flujo con datos de ensayo y sin exponer información privada.
5. Se actualicen contrato, regla y trazabilidad cuando corresponda.
6. Se haga un commit pequeño en español con prefijo convencional y se deje revisar antes de publicar/integrar.

No se deben cerrar los 71 hallazgos como si fueran 71 errores: 35 requisitos ya tienen evidencia de cumplimiento y deben conservarse. Los 21 parciales, 6 incumplidos y 9 no verificados necesitan acciones distintas. Revalidar el inventario de 275 CA al concluir; no asignar una nota proporcional al conteo, porque 80 % de la evaluación depende de la defensa individual.

## 8. Estado de esta rama

Solo se generan AUDITORIA-RUBRICA.md y PLAN-CORRECCIONES.md. No se cambia README, REGLAS, código, datos de producción, modelos, pruebas, Projects ni issues. Los commits de auditoría son locales. El archivo de SPEC-014 aportado por el usuario se mantiene fuera de los commits al no formar parte de los dos documentos autorizados para generación.

[PR #92 de datos](https://github.com/agustinmend/AplicacionesWebFinal/pull/92) quedó abierto hacia main, sin merge. chore/rubric-audit depende de 3293fd9 y conserva los predecesores no integrados. Esta tarea no hace push ni PR de auditoría.
