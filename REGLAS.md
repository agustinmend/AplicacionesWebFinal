# REGLAS.md — Reglas de negocio de la óptica

**Fecha de revisión:** 15/12/2026
**Estado:** trazabilidad incremental; módulos comerciales, cancelaciones, caja y reportes implementados según sus especificaciones. SPEC-012 integra catálogo, recursos propios y revisión de solicitudes; quedan verificaciones externas/manuales documentadas.
**Alcance:** 13 reglas de negocio vigentes y 31 HU previstas tras el recorte de alcance. ENT-03 (cliente) realizada; conservar evidencia y consentimiento. Las reglas descartadas mantienen su identificador histórico.

## Convenciones y trazabilidad

Cada regla contiene identificador, descripción, fuente, HU relacionadas, validación, respuesta de API y pruebas. Lo todavía no implementado o comprobado se marca **FALTA IMPLEMENTAR**. Los estados y evidencias se actualizan por incremento sin presentar integraciones pendientes como verificadas.

Las fuentes ENT-01 (propietario) y ENT-02 (recepcionista) se recuperan de las referencias consignadas en el listado de HU y las aclaraciones de requisitos. Los intervalos reproducidos proceden de ese listado y están pendientes de cotejo con las grabaciones originales. Cuando no existe intervalo disponible se indica el tema, sin inventar minutos. Las decisiones de configuración y los detalles técnicos no se presentan como citas literales de entrevistados.

## Arquitectura y centralización

Decisiones confirmadas: ambos backends utilizarán la misma base PostgreSQL y el mismo esquema `content` (sin esquemas separados por dominio). Django será el único responsable de las migraciones de todas las tablas. Flask no ejecutará `create_all()` ni migraciones independientes. Ambos tendrán presentación, servicios y repositorios/modelos; React no decidirá reglas de negocio.

**Distribución aprobada (opción D):** Flask implementa el dominio operativo (RN-01 a RN-10 y RN-12): clientes, graduaciones internas y externas, productos, promociones, políticas, inventario, pedidos, fabricación básica, pagos y reembolsos por cancelación. Django implementa el dominio de control económico (RN-16 y RN-17), las tres vistas administrativas personalizadas y todas las migraciones. Auth0 centraliza la identidad (Google, GitHub y usuario/contraseña); ambos backends validarán el mismo token y los permisos.

| Backend | HU vigentes previstas | Vistas React |
|---|---|---|
| Flask | HU-01, HU-05, HU-09, HU-10, HU-11, HU-17, HU-24, HU-28, HU-30, HU-32, HU-33, HU-37, HU-41, HU-42, HU-44, HU-46, HU-53, HU-54, HU-56, HU-57, HU-59, HU-75, HU-76, HU-77, HU-78 | Clientes, productos, promociones, políticas, inventario, graduaciones, pedidos, fabricación, pagos y portal público/privado |
| Django | HU-61, HU-68, HU-69, HU-70 | Caja y cierre diario; rendimiento comercial; resumen de inventario; resumen financiero |
| Ambos | HU-71, HU-73 | Autenticación y autorización compartidas |

Cada vista consume los endpoints de su backend responsable. Las tres vistas administrativas personalizadas permanecen en React y consumen Django. Django Admin es complementario; no debe permitir escrituras que eludan reglas de Flask. Django consulta los datos operativos sin duplicar su lógica y escribe únicamente egresos y cierres dentro de su dominio. Las operaciones transaccionales de pedidos, reservas y pagos permanecen en Flask. No se requieren tablas de estadísticas.

El catálogo público, el portal del cliente y la inicialización explícita de sus
asociaciones pertenecen a Flask. Django crea y migra sus tablas compartidas, pero
no implementa esas operaciones. El comando de demostración utiliza Flask CLI.

**Fuera de alcance:** compras a proveedores y conciliación de mercadería esperada, consultas clínicas completas (se conservan graduaciones), seguimiento individual de laboratorio y reprocesamientos, reclamos internos y del cliente, reembolsos asociados a reclamos. HU-22, HU-50, HU-64, HU-65 y HU-79 quedan fuera de alcance; HU-79 ya estaba descartada antes de esta revisión. Los cambios de issues todavía deben aplicarse en GitHub. 

**ENT-03:** consulta pública de catálogo (03:10–03:50 y 05:32–05:59), historial propio de graduaciones (02:27–04:12), pedidos propios y seguimiento (01:32–01:45 y 02:27–03:50), solicitudes en línea (04:20–04:45). La revisión de solicitudes y reutilización clínica de medidas anteriores siguen pendientes de validación operativa con los propietarios. No se establece una caducidad automática a partir del ejemplo de tres meses. El acceso público no requiere rol; las operaciones privadas requieren autenticación y propiedad.

Las políticas modificables (margen sugerido, límite de venta y descuento de recepción, porcentaje de anticipo, mínimos de stock, promociones) se almacenarán centralmente en el backend. Los servicios serán la fuente de validación; restricciones de base de datos complementarán la integridad. Importes monetarios se manejarán con precisión decimal.

HTTP 401 para falta de autenticación, 403 para falta de permiso, 404 para recurso inexistente, 422 para incumplimiento de una regla y 409 para conflicto de estado o concurrencia. Las respuestas de éxito utilizan 200 o 201 según la operación. Contratos implementados: [inventario general y contratos por módulo](docs/api/CONTRATO-API.md). Esto no elimina las brechas de reglas expresamente marcadas como parciales.

## RN-01 — Determinación flexible del precio de venta

- **Fuente:** ENT-01, costos de montura, material y laboratorio y ganancia deseada; HU original 09–10 (10:26–12:42). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-09, HU-10, HU-41.
- **Backend responsable:** Flask.
- **Regla:** El administrador establece el precio a partir del costo total: porcentaje de ganancia, ganancia monetaria fija o precio manual. El porcentaje predeterminado es una sugerencia, no una obligación. Se advierte si el precio queda por debajo del costo, sin bloquearlo. Los precios y costos históricos no cambian.
- **Validación en backend:** Calcular costo = suma de componentes; precio = costo × (1 + porcentaje/100), costo + ganancia fija, o precio manual. Validar importes y permisos; usar Decimal. Obtener porcentaje de configuración central.
- **Ubicación de la validación (archivo, servicio y función):** backend-flask/app/services/pricing.py, calculate_price; estrategias puras en price_strategies.py y parámetros en commercial_policies.get_policy. Suma de componentes de pedido pendiente.
- **Endpoint (método y ruta):** POST /api/products/calculate-price, requires_auth("update:prices", "read:costs").
- **Respuesta de API comprobada para productos:** 200 con cost, suggested_price, sale_price, estimated_profit y below_cost; 422 para valores inválidos; 403 sin permisos. El cálculo no persiste cambios. POST/PUT products guarda el precio definitivo y admite pérdidas.
- **Pruebas previstas:** Costo 100, margen 20% → 120; ganancia fija 30 → 130; manual 90 → advertencia y aceptación; actualización no modifica pedidos históricos.
- **Archivo, identificador y resultado de prueba automatizada:** backend-flask/tests/test_pricing.py, test_rn01_strategy_selection_profit_and_loss y test_consistent_decimal_half_up_rounding; test_products_policies.py verifica permisos, ausencia de escrituras y políticas. React prueba modalidades y pérdida consciente. Suite completa: 320 aprobadas; [evidencia](docs/verification/SPEC-003.md).
- **Issue real / PR:** [HU-09 #9](https://github.com/agustinmend/AplicacionesWebFinal/issues/9), [HU-10 #10](https://github.com/agustinmend/AplicacionesWebFinal/issues/10); [PR #81](https://github.com/agustinmend/AplicacionesWebFinal/pull/81) en borrador. HU-41 pendiente.
- **Estado:** **PARCIAL**: cálculo de productos implementado; costos compuestos y conservación histórica por pedido pendientes. [Detalle técnico](docs/rules/RN-01.md).

## RN-02 — Vigencia y no acumulación de promociones y descuentos

- **Fuente:** ENT-01, promociones de temporada; ENT-02, atención y promociones; HU originales 11–19 (ENT-01 12:43–13:25; ENT-02 04:51–05:20). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-11, HU-17, HU-41.
- **Backend responsable:** Flask.
- **Regla:** Solo se aplica una promoción vigente y activa o un descuento negociado por operación; no se acumulan. Los descuentos históricos se conservan.
- **Validación en backend:** Validar fechas de inicio/fin, estado activo, valor de descuento y ausencia de otro descuento; recalcular total sin permitir valores negativos.
- **Ubicación implementada:** promotions.py/promotion_rules.py conservan gestión, vigencia y Strategy; order_discounts.calculate_discount valida modalidad única y reutiliza el cálculo. orders.py conserva descuento y actor por pedido y revalida al editar.
- **Endpoints implementados:** Gestión existente y POST/PUT /api/orders, POST /api/orders/quote. Las lecturas no recalculan descuentos históricos con promociones posteriores.
- **Respuesta comprobada:** 200/201; 400 por modalidades combinadas, 422 por promoción no vigente y 401/403 por autenticación/permisos. Total no negativo e históricos probados.
- **Pruebas previstas:** Promoción vigente aceptada; futura, vencida o inactiva rechazada; segundo descuento rechazado; histórico intacto.
- **Pruebas ejecutadas:** Las pruebas anteriores de SPEC-004 se complementan con test_orders.py, OrdersPage.test.jsx y test_shared_token.py. Suites completas SPEC-007: 477 Flask, 108 Django, 111 React y 7 integración; evidencia en docs/verification/SPEC-007.md.
- **Issue real / PR:** HU-11 #11, PR #82; HU-17 #17/HU-41 #41 integradas en SPEC-007 local, sin push ni PR.
- **Estado:** IMPLEMENTADA EN EL ALCANCE COMERCIAL ACTUAL: gestión, aplicación, vigencia, no acumulación e históricos probados. SPEC-012 muestra promociones solo informativas en público; únicamente el personal aplica descuentos al aceptar, conservando sus permisos específicos. Ver docs/rules/orders-and-discounts.md.

## RN-03 — Límites y autorización de descuentos de recepción

**Preparación en SPEC-003:** receptionist_sale_limit y receptionist_max_discount
se consultan mediante commercial_policies.get_policy(). Configuración y rangos
probados. SPEC-007 incorpora aplicación del límite exclusivo y descuentos por pedido.

- **Fuente:** ENT-02, descuentos autorizados; ENT-01, restricciones del personal; HU originales 18–20 (ENT-02 07:17–08:03; ENT-01 24:04–24:36). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-10, HU-17.
- **Backend responsable:** Flask.
- **Regla:** Recepción puede descontar hasta Bs 20 en operaciones inferiores a Bs 1.000, según la política inicial. Fuera de esos límites interviene el administrador desde su propia cuenta. No se acumulan descuentos.
- **Validación en backend:** Leer límites configurados y autorización mediante permisos Auth0. SPEC-007 exige subtotal estrictamente inferior al umbral para apply:discounts; fuera del alcance estándar requiere apply:special-discounts. Actor autenticado, sin asignaciones locales por rol.
- **Ubicación de la validación (archivo, servicio y función):** order_discounts.calculate_discount y helpers decorados en api/orders.py. Parámetros desde commercial_policies.get_policy.
- **Endpoint (método y ruta):** POST/PUT /api/orders y POST /api/orders/quote; SPEC-012 añade accept/review-quote para solicitudes. Permiso comercial y permiso adicional de descuento, sin concesión implícita desde review:orders.
- **Respuesta de API prevista:** 200/201 comprobados; 403 por exceso de alcance estándar; 400/422 por contrato o importe inválido.
- **Pruebas previstas:** 800/20 y 999.99/20 aceptados; 800/21 y 1000/20 rechazados para alcance estándar; especial autorizado y políticas modificadas comprobados.
- **Archivo, identificador y resultado de prueba automatizada:** backend-flask/tests/test_orders.py, test_rn03_configured_limits y test_special_discounts_and_changed_policies; resultados reales en docs/verification/SPEC-007.md.
- **Issue real / PR:** HU-10 #10 y HU-17 #17; SPEC-007 local, sin PR.
- **Estado:** IMPLEMENTADA EN EL ALCANCE COMERCIAL ACTUAL, sin flujo independiente de aprobación. Ver docs/rules/orders-and-discounts.md.

## RN-04 — Anticipo mínimo y condiciones de pago

**Preparación en SPEC-003:** minimum_deposit_percentage se consulta mediante
commercial_policies.get_policy(). Configuración y rango probados; validación de
pagos y confirmación implementados en SPEC-008 con porcentaje histórico por pedido. No se administra verificación bancaria.

- **Fuente:** ENT-01, anticipo y prohibición de crédito; ENT-02, efectivo, QR y saldos; HU originales 45, 56, 57, 63. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-10, HU-44, HU-46, HU-56, HU-57.
- **Backend responsable:** Flask.
- **Regla:** El anticipo inicial es 50% del total final antes de fabricar. Se admite efectivo, QR o combinación. No hay créditos ni planes de cuotas. El pedido se confirma automáticamente al alcanzar el anticipo. La política aplicada se conserva por pedido.
- **Validación en backend:** SPEC-008/HU-56 vigentes: registrar exclusivamente dinero recibido, con QR comprobado externamente, sin comprobantes ni estados de verificación. Sumar pagos/reembolsos en SQL, impedir sobrepagos y confirmar al alcanzar el mínimo histórico. Revalidar tras edición y antes de fabricar.
- **Ubicación de la validación (archivo, servicio y función):** services/payments.register_payments, order_rules.financial_amounts/update_confirmation y orders._prepare/update_order. Porcentaje histórico del pedido, Decimal/ROUND_HALF_UP.
- **Endpoint (método y ruta):** GET/POST /api/orders/{id}/payments y consultas/edición existentes. Solo PAYMENT en esta etapa.
- **Respuesta de API prevista:** 200/201 comprobados; 400 por contrato/importe inválido, 422 por sobrepago y 409 por estado incompatible. Confirmación automática sin fabricación automática; totales cero sin pago ficticio.
- **Pruebas previstas:** Anticipo inferior/igual/superior, efectivo/QR/mixto, porcentaje histórico, total cero, concurrencia y edición con pagos; casos comprobados en SPEC-008.
- **Archivo, identificador y resultado de prueba automatizada:** test_payments.py, test_manufacturing_delivery.py, test_payments_fulfillment_concurrency.py y test_shared_token.py; 535 Flask, 114 Django, 142 React y 12 integración aprobadas, evidencia en docs/verification/SPEC-008.md.
- **Issue real / PR:** HU-56 #56 y HU-44 #44 en PR #86 hacia main. HU-56 CA-08 conserva la limitación documentada de idempotencia ante reintentos HTTP.
- **Estado:** IMPLEMENTADA EN EL ALCANCE DE PAGOS RECIBIDOS. No se implementan verificaciones bancarias, crédito ni reembolsos. No se afirma idempotencia durable de POST.

## RN-05 — Entrega únicamente con pago completo

- **Fuente:** ENT-01, prohibición de entregar con deuda; ENT-02, saldo pendiente al retirar; HU originales 53, 55, 56. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-53, HU-56, HU-57.
- **Backend responsable:** Flask.
- **Regla:** Los pedidos personalizados se entregan únicamente cuando están listos y completamente pagados. Las ventas directas no requieren fabricación, pero sí pago total.
- **Validación en backend:** Verificar estado, saldo cero, ausencia de entrega previa y validez de pagos. Registrar salida de inventario sin duplicar consumos.
- **Ubicación de la validación (archivo, servicio y función):** deliveries.deliver_order, order_rules e inventory.lock_order_stock/consume_order_stock. Estado/saldo y reservas propias bajo bloqueo.
- **Endpoint (método y ruta):** POST /api/orders/{id}/deliver, requiere deliver:orders.
- **Respuesta de API prevista:** 200 DELIVERED y delivered_at del servidor; 422 por saldo, 409 por estado/reservas o entrega repetida; sin consumo duplicado.
- **Pruebas previstas:** Pedido listo con saldo 1 rechazado; listo con saldo 0 aceptado; pedido no listo rechazado; venta directa pagada finaliza sin fabricación; segunda entrega rechazada.
- **Archivo, identificador y resultado de prueba automatizada:** test_manufacturing_delivery.py y test_payments_fulfillment_concurrency.py; entrega personalizada y directa, saldo, fecha, otras reservas, rollback y concurrencia aprobados en SPEC-008.
- **Issue real / PR:** HU-53 #53 y HU-56 #56, PR #86 hacia main, sin aprobar ni integrar.
- **Estado:** IMPLEMENTADA EN EL CICLO PRESENCIAL ACTUAL: CUSTOM/READY y DIRECT/REGISTERED-CONFIRMED completamente pagados.

## RN-06 — Cancelación y reembolso según costos comprometidos

- **Fuente:** ENT-01, cancelaciones y retención del costo de materiales; aclaraciones posteriores; HU originales 54, 59. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-54, HU-59.
- **Backend responsable:** Flask.
- **Regla:** Solo el administrador autoriza cancelaciones y devoluciones. Antes de procesar puede devolver hasta lo abonado; después, debe retener al menos el costo de materiales comprometidos. No existe penalidad adicional automática.
- **Validación en backend:** Antes de cancelar, REGISTERED/CONFIRMED identifican fabricación no iniciada; IN_MANUFACTURING/READY, iniciada. Después de CANCELLED se recuperan EXIT propios × costo histórico, sin depender del estado cancelado ni de campos nuevos. Máximo restante = max(0, PAYMENT − costo material consumido − REFUND). No deducir manufacturing_cost, no imponer penalidad ni deuda nueva. Liberar solo reservas utilizables; no cancelar entregados.
- **Ubicación de la validación (archivo, servicio y función):** services/cancellations.py: refund_amounts, maximum_refundable, cancellation_preview y cancel_order; services/refunds.py: refund_summary/register_refund; inventory.release_order_stock. Coordinación transaccional sin commits internos.
- **Endpoint (método y ruta):** GET /api/orders/{id}/cancellation-preview y POST /cancel (cancel:orders); GET /refund-summary y POST /refunds (create:refunds).
- **Respuesta de API comprobada:** 200/201; 401/403 diferenciados, 400 por contrato, 404 inexistente, 409 por estado/historial inconsistente y 422 si excede máximo o no recibió pagos. Costos solo con read:costs.
- **Pruebas previstas:** Abonado 500, costo 200 → máximo 300; costo 600 → máximo 0; antes de fabricar máximo 500; devolución acumulada superior al tope rechazada.
- **Archivo, identificador y resultado de prueba automatizada:** test_cancellations_refunds.py, test_cancellations_refunds_concurrency.py, test_shared_token.py y pruebas React; 876 pruebas completas aprobadas en SPEC-009. Casos históricos, fórmula, rollback, privacidad y concurrencia PostgreSQL.
- **Issue real / PR:** HU-54 #54 y HU-59 #59, SPEC-009 local sin push/PR. Depende de PR #86. [Trazabilidad](docs/traceability/HU-54-HU-59.md).
- **Estado:** IMPLEMENTADA en cancelaciones y reembolsos presenciales; SPEC-010/011 completan HU-59 CA-08 mediante caja y resultados comerciales RN-16/RN-17. Sin reactivación, garantías ni devolución de entregados.

## RN-07 — Modificación de pedidos antes del procesamiento

- **Fuente:** ENT-01 y aclaración posterior sobre inicio de procesamiento; HU original 44. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-44, HU-46.
- **Backend responsable:** Flask.
- **Regla:** Se permiten cambios ordinarios antes de comenzar la fabricación, sin utilizar un plazo fijo en horas. Una vez iniciado el procesamiento no se modifican ordinariamente productos ni especificaciones.
- **Validación en backend:** Verificar estado e historial de inicio; revalidar prescripción, stock, descuentos y anticipo; ajustar reservas y total en una transacción. Si anticipo queda insuficiente antes de fabricar, regresar a REGISTRADO.
- **Ubicación de la validación (archivo, servicio y función):** orders.ensure_editable/update_order, order_rules.update_confirmation y validaciones compartidas de descuentos, inventario y prescripciones. Conserva pagos y bloquea total inferior al neto pagado.
- **Endpoint (método y ruta):** PUT /api/orders/{id}; cotización de edición con order_id.
- **Respuesta de API prevista:** 200 comprobado en REGISTERED/CONFIRMED; 409 por estado no editable o stock; 400/422 por contrato/reglas y rollback completo.
- **Pruebas previstas:** Modificar antes de fabricar aceptado; después rechazado; stock insuficiente revierte cambios; incremento del total revalida anticipo.
- **Archivo, identificador y resultado de prueba automatizada:** test_payments.py comprueba retorno/confirmación y rollback; test_manufacturing_delivery.py bloquea edición tras inicio real; integración verifica pago concurrente con edición. Evidencia SPEC-008.
- **Issue real / PR:** HU-44 #44 y HU-46 #46 en PR #86; PR #85 conserva la implementación anterior.
- **Estado:** IMPLEMENTADA EN EL CICLO ACTIVO ACTUAL. Edición y pagos son atómicos; la fabricación requiere acción explícita.

## RN-08 — Exclusividad de reservas e historial de inventario

- **Fuente:** ENT-01, reserva física identificada por cliente; HU originales 26–27 (15:14–15:26 y 14:17–15:26). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-41, HU-44, HU-53, HU-54, HU-69.
- **Backend responsable:** Flask.
- **Regla:** Las unidades reservadas para un pedido no están disponibles para otros clientes. Se conserva historial de reserva, liberación y salida; las unidades reutilizables vuelven al stock al cancelar.
- **Validación en backend:** Verificar disponibilidad por producto y sucursal dentro de una transacción con bloqueo de filas o actualización condicional. Evitar cantidades negativas, doble reserva, doble liberación y doble salida.
- **Ubicación de la validación (archivo, servicio y función):** inventory.adjust_order_reservations, lock_order_stock_balances, lock_order_stock, consume_order_stock y release_order_stock. Saldo propio RESERVE−RELEASE−EXIT−DEFECT/LOSS reservados; las unidades inutilizables identificadas no se liberan. Coordinación de pedidos/manufacturing/deliveries/cancellations sin commits internos. SPEC-012 reserva únicamente al aceptar la solicitud, bajo el mismo bloqueo/transacción; crear PENDING_REVIEW no reserva.
- **Endpoint (método y ruta):** POST/PUT /api/orders y operaciones específicas manufacturing/start, manufacturing/complete, deliver y cancel. No hay reserva/salida arbitraria del navegador.
- **Respuesta de API prevista:** 200/201; 409 por estado o reservas inconsistentes. EXIT desde reservas mantiene disponible, conserva costo y no repite materiales ya consumidos.
- **Pruebas previstas:** Dos solicitudes simultáneas por última unidad: solo una prospera; cancelar libera una vez; entregar no descuenta dos veces.
- **Archivo, identificador y resultado de prueba automatizada:** Pruebas anteriores más test_cancellations_refunds.py y test_cancellations_refunds_concurrency.py: liberaciones propias antes/después de fabricar, defectos/pérdidas excluidos, no devolución de consumos, rollback y cancelación concurrente. Evidencia SPEC-009.
- **Issue real / PR:** HU-41 #41/HU-44 #44 en PR #85; HU-46 #46/HU-53 #53 en PR #86. HU-54 #54 en SPEC-009 local.
- **Estado:** Reservas, edición, consumo, entrega y liberación por cancelación implementados. HU-69 consulta su historial en SPEC-011. PARCIAL en el flujo general de pérdidas/defectos de unidades reservadas: se interpreta su historial sin añadir una operación para registrarlos.

## RN-09 — Gestión de productos defectuosos y pérdidas

- **Fuente:** ENT-01, costos asumidos por la óptica; HU originales 28–29 (15:35–15:42). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-24, HU-28, HU-54, HU-69.
- **Backend responsable:** Flask.
- **Regla:** Los productos dañados o perdidos no se comercializan y su costo queda registrado como asumido por el negocio. No se reincorporan unidades inutilizables al stock disponible.
- **Validación en backend:** Validar cantidad positiva y existencia afectable; registrar tipo, motivo, costo histórico, sucursal y responsable; ajustar existencias sin duplicar el movimiento.
- **Ubicación implementada:** backend-flask/app/services/inventory.py, register_entry/register_adjustment; inventory_rules.quantity/ensure_available. Transacción central y bloqueo de stock. Reintentos HTTP sin clave de solicitud no se reconocen como duplicados.
- **Endpoints implementados:** POST /api/inventory/entries y /api/inventory/adjustments; GET /api/inventory/movements.
- **Respuesta comprobada:** 201 con inventory/movements, 422 para cantidades inválidas, 409 si stock insuficiente; costos históricos solo con read:costs. Fallos revierten existencias e historial juntos.
- **Pruebas previstas:** Defecto de 2 sobre 5 disponibles deja 3; pérdida registra costo; cantidad mayor que stock rechazada; entrada de unidades defectuosas no aumenta stock disponible.
- **Pruebas ejecutadas:** test_inventory.py y test_inventory_rules.py de Flask/Django; test_inventory_concurrency.py verifica PostgreSQL real, test_shared_token.py verifica ambos ORM. Suite completa: 536 aprobadas; [evidencia](docs/verification/SPEC-005.md).
- **Issue real / PR:** [HU-24 #24](https://github.com/agustinmend/AplicacionesWebFinal/issues/24), [HU-28 #28](https://github.com/agustinmend/AplicacionesWebFinal/issues/28); sin PR de SPEC-005.
- **Estado:** Implementada para ENTRY/DEFECT/LOSS disponibles en SPEC-005; HU-54 interpreta los movimientos propios y HU-69 consulta cantidades/costos históricos en SPEC-011. Pendientes registro de ajustes sobre unidades reservadas y contrato de idempotencia HTTP. [Detalle](docs/rules/RN-09-RN-10.md).

## RN-10 — Stock mínimo y alertas de reposición

- **Fuente:** ENT-01, necesidad de definir mínimo de stock; HU originales 30–31 (15:52–16:02); aprobación posterior. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-30, HU-69.
- **Backend responsable:** Flask.
- **Regla:** El administrador configura el stock mínimo por producto y sucursal. Se identifica necesidad de reposición cuando la disponibilidad es igual o inferior al mínimo. No se generan compras automáticamente.
- **Validación en backend:** Comparar stock disponible (sin reservas, defectos ni pérdidas) con mínimo no negativo; recalcular tras movimientos o configuración.
- **Ubicación implementada:** inventory.configure_minimum_stock e inventory_rules.is_low_stock; condición equivalente en la consulta SQL. No se guarda is_low_stock.
- **Endpoints implementados:** PUT /api/inventory/minimum-stock; GET /api/inventory con low_stock opcional.
- **Respuesta comprobada:** 200 con cantidades, mínimo e is_low_stock; 422 para mínimo inválido y 403 sin update:inventory.
- **Pruebas previstas:** Mínimo 5: disponible 6 sin alerta, 5 y 4 con alerta; reposición a 6 elimina alerta.
- **Pruebas ejecutadas:** test_rn10_threshold, test_rn10_minimum_changes_no_balances_or_movements_and_refreshes_threshold y pruebas React; casos bajo/igual/sobre, cambios y sucursales independientes aprobados.
- **Issue real / PR:** [HU-30 #30](https://github.com/agustinmend/AplicacionesWebFinal/issues/30); sin PR de SPEC-005.
- **Estado:** Regla central implementada en SPEC-005 y consultada desde HU-69 en SPEC-011. Umbral disponible <= mínimo por sucursal, incluidos productos sin fila de inventario. No hay compras ni notificaciones automáticas.

## RN-11 — Recepción y verificación de mercadería

- **Estado:** FUERA DE ALCANCE (no contabilizar como regla implementable).
- **Motivo:** Se elimina la gestión de compras a proveedores y la comparación de cantidades solicitadas y recibidas. Se conservan entradas directas de stock y RN-09/RN-10.

## RN-12 — Prescripción obligatoria para lentes graduados

- **Fuente:** ENT-01, evaluaciones, recetas internas y externas; HU originales 34, 36–37 (34:02–36:19; 36:55–37:30; 38:38–39:28). Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-32, HU-33, HU-37, HU-41, HU-44, HU-46, HU-76, HU-78.
- **Backend responsable:** Flask.
- **Regla:** Los pedidos de lentes graduados requieren una prescripción interna o externa válida del mismo paciente. Productos sin graduación no la requieren. Las especificaciones utilizadas en fabricación no cambian retroactivamente.
- **Validación en backend:** Flask registra medidas, origen, paciente y profesional autorizado y verifica existencia, pertenencia y campos requeridos antes de registrar/modificar/iniciar fabricación. Conservar las prescripciones utilizadas sin sobrescribir sus medidas históricas. Registrar origen interno o externo sin depender de una consulta clínica. Los 17 campos están aprobados en SPEC-006, asociados a pedidos en SPEC-007 y revalidados al fabricar en SPEC-008. Para solicitudes web, verificar pertinencia de la graduación antes de autorizar el procesamiento; procedimiento pendiente de validación.
- **Ubicación de la validación (archivo, servicio y función):** prescriptions.get_prescription_for_customer reutilizado al registrar/editar y en manufacturing.start_manufacturing. SPEC-012 resuelve el cliente por sub/user_id, consulta recetas propias y revalida RN-12 antes de aceptar. Sin caducidad automática ni modificación de prescripciones históricas.
- **Endpoint (método y ruta):** Rutas clínicas existentes; POST/PUT /api/orders y POST /api/orders/quote validan prescripciones. GET /api/orders/customer-prescriptions proyecta solo referencias con permisos comerciales.
- **Respuesta de API prevista:** 201 al registrar receta/pedido válido; 422 si falta receta o no corresponde al paciente; 403 si operación clínica no autorizada. Respuestas reales del incremento: 201 al registrar, 400 por campos inválidos, 401/403 por autenticación/permisos y 404 por referencias inexistentes; la pertenencia ajena lanza BusinessRuleError (422) desde el servicio preparado.
- **Pruebas previstas:** Graduado sin receta rechazado; receta de otro paciente rechazada; receta interna/externa válida aceptada; accesorio sin receta aceptado; corrección no altera fabricación iniciada.
- **Archivo, identificador y resultado de prueba automatizada:** backend-flask/tests/test_prescriptions.py, test_rn12_customer_membership_no_expiry_and_missing_prescription y casos de registro, historial y permisos; backend-django/tests/test_prescriptions.py y tests/integration/test_shared_token.py. Suites completas aprobadas en SPEC-006: 420 Flask, 97 Django, 96 React y 4 integración; evidencia en docs/verification/SPEC-006.md.
- **Issue real / PR:** HU-32 #32/HU-33 #33/HU-37 #37 en PR #84 hacia main; HU-41 #41/HU-44 #44 en SPEC-007 local, sin PR.
- **Estado:** Asociación y pertenencia revalidadas al solicitar, aceptar y fabricar; edición posterior bloqueada y medidas históricas conservadas. Portal técnico implementado en SPEC-012. Pendiente validación operativa con responsables y cuentas reales, sin inventar expiración clínica.

## RN-13 — Reprocesamiento por error de laboratorio sin costo adicional

- **Estado:** FUERA DE ALCANCE (no contabilizar como regla implementable).
- **Motivo:** Se elimina el seguimiento detallado de laboratorio y reprocesamientos. Se conserva la fabricación básica y sus costos históricos.

## RN-14 — Incidencias relacionadas con prescripciones externas

- **Estado:** FUERA DE ALCANCE (no contabilizar como regla implementable).
- **Motivo:** Se elimina la gestión de incidencias y reclamos. Se conserva el registro de prescripciones externas mediante RN-12.

## RN-15 — Evaluación individual y resolución de reclamos

- **Estado:** FUERA DE ALCANCE (no contabilizar como regla implementable).
- **Motivo:** Se elimina la gestión de reclamos. Los reembolsos en el sistema se limitan a cancelaciones según RN-06.

## RN-16 — Cálculo de utilidad de operaciones

- **Fuente:** ENT-01, control diario de ingresos y ganancias descontando costos; HU originales 07, 68. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-05, HU-09, HU-41, HU-46, HU-53, HU-59, HU-68.
- **Backend responsable:** Django.
- **Regla:** La utilidad se obtiene de los ingresos efectivos atribuibles a las operaciones menos sus costos y devoluciones correspondientes, sin depender de los precios actuales ni duplicar conceptos.
- **Validación en backend:** PAYMENT−REFUND completos por pedido; entregados por delivered_at con detalles activos históricos y manufacturing_cost una sola vez. Cancelados por fecha de registro, claramente identificada, con EXIT propios desde reservas más fabricación externa. Anticipos activos separados, sin utilidad realizada. Descuentos ya incluidos no se restan de nuevo. DEFECT/LOSS y egresos se muestran separados sin inventar una utilidad contable exacta.
- **Ubicación de la validación (archivo, servicio y función):** Django core/services/reports.py: net_revenue, commercial_result, margin, profits y _order_query. Repositorios de reportes usan agregaciones/subconsultas independientes para evitar multiplicar pagos/detalles.
- **Endpoint (método y ruta):** GET /api/reports/profits y /profits/details, requiere read:profits. Inventario/finanzas tienen sus permisos y rutas de reporte propios.
- **Respuesta comprobada:** 200 con componentes, resultados negativos y margen null si ingreso no positivo; 400 por filtros, 401/403 diferenciados y 404 por referencias inexistentes. No hay costos actuales en utilidades ni nuevas columnas.
- **Pruebas previstas:** Venta completada 1.000, costo 600, devolución 100 → utilidad 300; cambios de catálogo no alteran históricos; pagos múltiples/detalles no multiplican importes; cancelados y anticipos separados.
- **Archivo, identificador y resultado de prueba automatizada:** test_reports.py, Reports.test.jsx y test_reports_integration.py; verificaciones completas de SPEC-011: 1012 aprobadas. [Evidencia](docs/verification/SPEC-011.md).
- **Issue real / PR:** HU-68 #68, HU-69 #69 y HU-70 #70, [PR #89](https://github.com/agustinmend/AplicacionesWebFinal/pull/89) en borrador hacia main, desde PR #88. HU-59 CA-08 se integra en resultados comerciales/caja, sin cerrar issues.
- **Estado:** IMPLEMENTADA como resultado comercial operativo con límites del modelo explícitos. No se presenta contabilidad exacta, fecha real de cancelación ni valoración histórica por lotes. [Regla](docs/rules/RN-16.md).

## RN-17 — Conciliación diaria de caja

- **Fuente:** ENT-01, cierre diario; ENT-02, conteo de efectivo, gastos y rendición; HU originales 60–62, 70. Referencia exacta a evidencia original: pendiente de verificar.
- **Historias vigentes:** HU-61, HU-70.
- **Backend responsable:** Django.
- **Regla:** El cierre compara efectivo esperado y contado por sucursal y jornada. Los pagos QR se muestran por separado. Las diferencias se registran y comunican al propietario sin bloquear el cierre ni generar sanciones automáticas.
- **Validación en backend:** Esperado = efectivo inicial + ingresos en efectivo − egresos en efectivo − reembolsos en efectivo (si no incluidos ya en egresos). Diferencia = contado − esperado. Guardar valores históricos y evitar cierres duplicados.
- **Ubicación de la validación (archivo, servicio y función):** Django core/services/cash.py: register_expense, daily_summary, calculate_balance y register_closing. core/repositories/cash.py agrega las transacciones compartidas con ORM en una sola sentencia consistente, sin joins que dupliquen hechos.
- **Endpoint (método y ruta):** Django GET movements/expenses/summary/closings/closings/{id}, POST expenses/closings bajo /api/cash. requires_auth valida read:cash/create:cash-expenses/create:cash-closings.
- **Respuesta comprobada:** 200/201; permite diferencias positivas/negativas y esperado negativo; 400 por contrato/fecha/importe, 401/403 diferenciados, 404 inexistente y 409 duplicado. No actualiza cierres históricos ni bloquea Flask por una jornada cerrada.
- **Pruebas previstas:** Inicial 200, ingresos 1.800, gastos 150, devoluciones 100 → esperado 1.750; contado 1.730 → diferencia −20 y cierre permitido; QR no altera efectivo; cierre duplicado rechazado.
- **Archivo, identificador y resultado de prueba automatizada:** backend-django/tests/test_cash.py, tests/integration/test_cash_integration.py y frontend/src/pages/CashPage.test.jsx: fórmulas, medianoche de Bolivia, históricos, permisos, agregados, concurrencia y pagos posteriores. Suites finales: 953 aprobadas; React con un trabajador tras intermitencia anterior documentada. [Evidencia](docs/verification/SPEC-010.md).
- **Issue real / PR:** HU-61 #61 (absorbe HU-60), [PR #88](https://github.com/agustinmend/AplicacionesWebFinal/pull/88), dependiente de PR #87. HU-70 #70 implementada en SPEC-011 local, sin cerrar issues. [Trazabilidad](docs/traceability/HU-68-HU-69-HU-70.md).
- **Estado:** IMPLEMENTADA en gestión y cierre diario de caja; SPEC-011 reutiliza fórmulas y agregados en el resumen financiero. Efectivo inicial al cerrar, sin apertura/turnos; nuevos movimientos advierten diferencia respecto al histórico sin modificarlo.

## Decisiones pendientes de confirmar

- ENT-03: confirmar con propietarios el flujo de revisión de solicitudes web y reutilización de graduaciones; verificar evidencia y consentimiento.
- RN-04/RN-05: SPEC-008 y HU-56 vigentes confirman QR comprobado externamente y registro exclusivo de dinero recibido. No existen pagos pendientes ni verificación bancaria en este modelo.
- RN-06: SPEC-009 limita a cero el máximo si el costo supera el anticipo, sin cobro adicional. SPEC-011 consulta el resultado comercial con las limitaciones de reconocimiento documentadas.
- RN-12: SPEC-012 concreta técnicamente la solicitud/revisión de graduaciones propias, sin plazo automático. Falta validar el recorrido operativo con responsables y cuentas confirmadas; [trazabilidad](docs/traceability/HU-75-HU-76-HU-77-HU-78-HU-73.md).
- RN-16: SPEC-011 define entrega para ventas, registro para cancelados/activos y transacción para flujo financiero; conserva la limitación de no conocer la fecha de cancelación ni clasificar contablemente egresos.
- RN-17: SPEC-010 registra el efectivo inicial durante el cierre, conserva la instantánea histórica y advierte nuevos movimientos sin bloquearlos ni reabrir.
- Contratos de API, modelo de datos, propiedad detallada de tablas, implementación, pruebas y referencias exactas de entrevistas. La distribución de dominios está aprobada (opción D).

## Resumen de responsabilidades

| Backend | Reglas | Cantidad |
|---|---|---:|
| Flask | RN-01 a RN-10 y RN-12 | 11 |
| Django | RN-16 y RN-17 | 2 |
| Total | 13 vigentes; RN-11, RN-13, RN-14 y RN-15 descartadas | 13 |

## Resumen de avance

| Estado | Cantidad |
|---|---:|
| Reglas vigentes especificadas | 13 |
| Reglas fuera de alcance | 4 |
| Reglas implementadas en el ciclo presencial actual (RN-02/RN-03/RN-04/RN-05/RN-06/RN-07) | 6 |
| Reglas de control económico implementadas en Django (RN-16/RN-17) | 2 |
| Reglas parciales integradas (RN-08/RN-12), más otros incrementos documentados | 2 |
| Pruebas automatizadas aprobadas en verificaciones completas de SPEC-012 | 1080 |

Actualizar este archivo junto con cada PR funcional y completar la matriz entrevista → HU → regla/rol → issue → endpoint → prueba. No marcar una regla como implementada hasta verificar su comportamiento y su prueba.
