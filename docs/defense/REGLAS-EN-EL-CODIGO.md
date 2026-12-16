# Defensa: dónde se valida cada regla de negocio

Referencia del código revisado en esta entrega. Las líneas son las del código actual y pueden cambiar al editarlo. Los enlaces apuntan al inicio de las funciones; abre la función y sigue sus condiciones. No se modificó lógica para preparar esta guía.

## Respuesta general para comenzar

«Las reglas se validan en servicios. Los decoradores verifican permisos del Access Token. Los repositorios acceden a PostgreSQL y aplican los bloqueos que pide el servicio. El frontend facilita el uso, pero una petición directa recibe las mismas validaciones. Las restricciones de la base son un respaldo adicional».

Hay 13 reglas vigentes: RN-01 a RN-10, RN-12, RN-16 y RN-17. RN-11 y RN-13/14/15 quedaron fuera de alcance; no se renumeraron. El estado Done del tablero no elimina las limitaciones documentadas de una regla.

## Mapa rápido

| Regla | Abrir primero |
|---|---|
| RN-01: Determinación flexible del precio | [backend-flask/app/services/pricing.py:9 — `calculate_price`](../../backend-flask/app/services/pricing.py#L9) |
| RN-02: Vigencia y no acumulación de descuentos | [backend-flask/app/services/promotion_rules.py:13 — `is_current`](../../backend-flask/app/services/promotion_rules.py#L13) |
| RN-03: Límites de descuentos de recepción | [backend-flask/app/services/order_discounts.py:9 — `calculate_discount`](../../backend-flask/app/services/order_discounts.py#L9) |
| RN-04: Anticipo mínimo y condiciones de pago | [backend-flask/app/services/order_rules.py:15 — `amounts`](../../backend-flask/app/services/order_rules.py#L15) |
| RN-05: Entrega únicamente con pago completo | [backend-flask/app/services/deliveries.py:8 — `deliver_order`](../../backend-flask/app/services/deliveries.py#L8) |
| RN-06: Cancelación y reembolso según costos comprometidos | [backend-flask/app/services/cancellations.py:12 — `maximum_refundable`](../../backend-flask/app/services/cancellations.py#L12) |
| RN-07: Modificación antes del procesamiento | [backend-flask/app/services/orders.py:50 — `ensure_editable`](../../backend-flask/app/services/orders.py#L50) |
| RN-08: Exclusividad de reservas e historial | [backend-flask/app/services/inventory.py:125 — `adjust_order_reservations`](../../backend-flask/app/services/inventory.py#L125) |
| RN-09: Defectos y pérdidas de productos | [backend-flask/app/services/inventory.py:55 — `register_entry`](../../backend-flask/app/services/inventory.py#L55) |
| RN-10: Stock mínimo y alertas de reposición | [backend-flask/app/services/inventory_rules.py:18 — `is_low_stock`](../../backend-flask/app/services/inventory_rules.py#L18) |
| RN-12: Prescripción obligatoria y del cliente correcto | [backend-flask/app/services/orders.py:169 — `_prepare`](../../backend-flask/app/services/orders.py#L169) |
| RN-16: Cálculo de utilidad de operaciones | [backend-django/core/services/reports.py:18 — `net_revenue`](../../backend-django/core/services/reports.py#L18) |
| RN-17: Conciliación diaria de caja | [backend-django/core/services/cash.py:21 — `day_start`](../../backend-django/core/services/cash.py#L21) |

## RN-01 — Determinación flexible del precio

**Dónde está:**

- [backend-flask/app/services/pricing.py:9 — `calculate_price`](../../backend-flask/app/services/pricing.py#L9)
- [backend-flask/app/services/price_strategies.py:4 — `percentage_price`](../../backend-flask/app/services/price_strategies.py#L4)
- [backend-flask/app/services/price_strategies.py:8 — `fixed_profit_price`](../../backend-flask/app/services/price_strategies.py#L8)
- [backend-flask/app/services/price_strategies.py:12 — `manual_price`](../../backend-flask/app/services/price_strategies.py#L12)

**Cómo funciona:** `calculate_price` valida costo y modalidad, obtiene las políticas y selecciona una función del diccionario `PRICE_STRATEGIES`. Usa Decimal y redondea a centavos. Porcentaje: costo × (1 + porcentaje/100); ganancia fija: costo + valor; manual: el valor indicado. Devuelve `below_cost` para advertir una venta bajo costo, sin prohibirla.

**Ejemplo para explicar:** Costo 100, porcentaje 30: precio 130. Manual 90: pérdida de 10 y advertencia; no rechazo por la pérdida.

**Límite que debes reconocer:** Parcial: este Strategy calcula el precio del producto. No afirmar que suma automáticamente todos los componentes clínicos/materiales/laboratorio de un pedido. El pedido consulta precios vigentes y conserva precio/costo unitario histórico.

**Prueba para mostrar:** [backend-flask/tests/test_pricing.py:29 — `test_rn01_strategy_selection_profit_and_loss`](../../backend-flask/tests/test_pricing.py#L29). El archivo contiene otros casos relacionados.

## RN-02 — Vigencia y no acumulación de descuentos

**Dónde está:**

- [backend-flask/app/services/promotion_rules.py:13 — `is_current`](../../backend-flask/app/services/promotion_rules.py#L13)
- [backend-flask/app/services/promotion_rules.py:19 — `calculate_promotion_discount`](../../backend-flask/app/services/promotion_rules.py#L19)
- [backend-flask/app/services/promotion_rules.py:25 — `calculate_discount`](../../backend-flask/app/services/promotion_rules.py#L25)
- [backend-flask/app/services/order_discounts.py:9 — `calculate_discount`](../../backend-flask/app/services/order_discounts.py#L9)

**Cómo funciona:** Una promoción debe estar activa y cumplir inicio <= ahora < fin. Al llegar exactamente al fin deja de estar vigente. Se calcula descuento fijo o porcentual, limitado al subtotal. El pedido acepta una sola modalidad: NONE, PROMOTION o NEGOTIATED; rechaza campos mezclados.

**Ejemplo para explicar:** Subtotal 200 y promoción 10 %: descuento 20. Una promoción vencida se rechaza con 422; mezclar modalidades produce 400.

**Límite que debes reconocer:** El catálogo informa promociones, pero el cliente no las aplica. El personal vuelve a validar al aceptar la solicitud; se guarda el importe histórico.

**Prueba para mostrar:** [backend-flask/tests/test_orders.py:158 — `test_promotion_history_and_no_accumulation`](../../backend-flask/tests/test_orders.py#L158). El archivo contiene otros casos relacionados.

## RN-03 — Límites de descuentos de recepción

**Dónde está:**

- [backend-flask/app/services/order_discounts.py:9 — `calculate_discount`](../../backend-flask/app/services/order_discounts.py#L9)
- [backend-flask/app/api/orders.py:150 — `_standard_discount`](../../backend-flask/app/api/orders.py#L150)
- [backend-flask/app/api/orders.py:155 — `_special_discount`](../../backend-flask/app/api/orders.py#L155)

**Cómo funciona:** Los helpers decorados exigen apply:discounts o apply:special-discounts. El servicio recibe la autoridad obtenida desde esos decoradores, no un rol o permiso enviado por el formulario. Para una negociación STANDARD exige subtotal estrictamente menor al límite comercial y descuento no mayor al máximo; SPECIAL permite superar esos límites, conservando importe válido y motivo obligatorio.

**Ejemplo para explicar:** Con límite 1000 y máximo 20: subtotal 999 y descuento 20 caben; subtotal 1000 o descuento 21 requieren autorización especial. Los valores se leen de la política, no se fijan en la función.

**Límite que debes reconocer:** La condición de límites se aplica al descuento negociado. No decir que ADMIN autoriza por nombre de rol: se exige el permiso del token. Rechazo por autorización/límite: 403.

**Prueba para mostrar:** [backend-flask/tests/test_orders.py:141 — `test_rn03_configured_limits`](../../backend-flask/tests/test_orders.py#L141). El archivo contiene otros casos relacionados.

## RN-04 — Anticipo mínimo y condiciones de pago

**Dónde está:**

- [backend-flask/app/services/order_rules.py:15 — `amounts`](../../backend-flask/app/services/order_rules.py#L15)
- [backend-flask/app/services/order_rules.py:39 — `update_confirmation`](../../backend-flask/app/services/order_rules.py#L39)
- [backend-flask/app/services/payments.py:20 — `register_payments`](../../backend-flask/app/services/payments.py#L20)
- [backend-flask/app/services/manufacturing.py:9 — `start_manufacturing`](../../backend-flask/app/services/manufacturing.py#L9)

**Cómo funciona:** El mínimo es total × porcentaje histórico del pedido / 100. Un pago válido recalcula las finanzas y confirma cuando el neto pagado alcanza el mínimo. Se rechazan sobrepagos y estados no cobrables. Fabricación revalida estado CONFIRMED y anticipo antes de iniciar. El porcentaje histórico se conserva en orders._prepare al editar pedidos ordinarios.

**Ejemplo para explicar:** Total 400 y anticipo histórico 50 %: mínimo 200. Con 199 no confirma; con 200 sí. Confirmar no significa estar listo ni entregado.

**Límite que debes reconocer:** QR se comprueba fuera del sistema. No afirmar que un POST de cobro tiene idempotencia durable entre reintentos de red.

**Prueba para mostrar:** [backend-flask/tests/test_manufacturing_delivery.py:145 — `test_rejects_start_without_deposit_and_ordinary_edits_after_start`](../../backend-flask/tests/test_manufacturing_delivery.py#L145). El archivo contiene otros casos relacionados.

## RN-05 — Entrega únicamente con pago completo

**Dónde está:**

- [backend-flask/app/services/deliveries.py:8 — `deliver_order`](../../backend-flask/app/services/deliveries.py#L8)

**Cómo funciona:** La entrega abre transacción y bloquea el pedido. CUSTOM debe estar READY; DIRECT debe estar en un estado permitido. Se rechaza si net_paid_amount es menor al total. Se verifican las reservas propias, consumen las unidades pendientes y se registra DELIVERED con fecha del servidor.

**Ejemplo para explicar:** Un pedido listo con saldo 1 todavía no se entrega. Estar READY no sustituye el pago completo.

**Límite que debes reconocer:** Estado inválido produce 409; falta de pago, 422. La salida de inventario y la entrega se confirman juntas.

**Prueba para mostrar:** [backend-flask/tests/test_manufacturing_delivery.py:117 — `test_direct_sale_requires_full_payment_and_no_manufacturing`](../../backend-flask/tests/test_manufacturing_delivery.py#L117). El archivo contiene otros casos relacionados.

## RN-06 — Cancelación y reembolso según costos comprometidos

**Dónde está:**

- [backend-flask/app/services/cancellations.py:12 — `maximum_refundable`](../../backend-flask/app/services/cancellations.py#L12)
- [backend-flask/app/services/cancellations.py:16 — `refund_amounts`](../../backend-flask/app/services/cancellations.py#L16)
- [backend-flask/app/services/cancellations.py:38 — `cancel_order`](../../backend-flask/app/services/cancellations.py#L38)
- [backend-flask/app/services/refunds.py:17 — `register_refund`](../../backend-flask/app/services/refunds.py#L17)

**Cómo funciona:** Cancelar valida el estado y libera solo reservas utilizables propias; no registra por sí mismo una devolución de dinero. El máximo reembolsable es max(0, cobrado - costo de material consumido - ya reembolsado). El costo se calcula con cantidades y costos históricos de movimientos de salida. Registrar el reembolso vuelve a calcular el límite bajo bloqueo y exige pedido cancelado.

**Ejemplo para explicar:** Cobrado 200, consumido 80 y reembolsado 20: máximo adicional 100. No se devuelve íntegramente el anticipo por defecto.

**Límite que debes reconocer:** La fórmula implementada deduce material consumido identificado en movimientos; no inventar una penalización adicional ni afirmar que toda reserva se devuelve al stock.

**Prueba para mostrar:** [backend-flask/tests/test_cancellations_refunds.py:51 — `test_rn06_decimal_formula`](../../backend-flask/tests/test_cancellations_refunds.py#L51). El archivo contiene otros casos relacionados.

## RN-07 — Modificación antes del procesamiento

**Dónde está:**

- [backend-flask/app/services/orders.py:50 — `ensure_editable`](../../backend-flask/app/services/orders.py#L50)
- [backend-flask/app/services/orders.py:93 — `update_order`](../../backend-flask/app/services/orders.py#L93)
- [backend-flask/app/services/order_rules.py:44 — `validate_order_total`](../../backend-flask/app/services/order_rules.py#L44)

**Cómo funciona:** ensure_editable permite únicamente REGISTERED y CONFIRMED. update_order bloquea el pedido, prepara y valida el borrador, aplica cambios y ajusta reservas en la misma transacción. Recalcula confirmación según pagos y evita que el total quede por debajo de lo ya pagado.

**Ejemplo para explicar:** Un pedido en IN_MANUFACTURING no se edita ordinariamente, aunque el navegador envíe una petición directa: 409.

**Límite que debes reconocer:** Revisar una solicitud PENDING_REVIEW utiliza su propio flujo, no la edición ordinaria. Actualizar la política no reescribe el anticipo histórico del pedido.

**Prueba para mostrar:** [backend-flask/tests/test_manufacturing_delivery.py:145 — `test_rejects_start_without_deposit_and_ordinary_edits_after_start`](../../backend-flask/tests/test_manufacturing_delivery.py#L145). El archivo contiene otros casos relacionados.

## RN-08 — Exclusividad de reservas e historial

**Dónde está:**

- [backend-flask/app/services/inventory.py:125 — `adjust_order_reservations`](../../backend-flask/app/services/inventory.py#L125)
- [backend-flask/app/services/inventory.py:154 — `check_order_availability`](../../backend-flask/app/services/inventory.py#L154)
- [backend-flask/app/services/inventory.py:182 — `lock_order_stock_balances`](../../backend-flask/app/services/inventory.py#L182)
- [backend-flask/app/services/inventory.py:241 — `release_order_stock`](../../backend-flask/app/services/inventory.py#L241)
- [backend-flask/app/repositories/inventory.py:36 — `lock_inventory`](../../backend-flask/app/repositories/inventory.py#L36)

**Cómo funciona:** Cada detalle tiene su saldo propio de movimientos. Se calcula la diferencia entre reserva deseada y anterior y se bloquean las filas de inventario con FOR UPDATE. Los incrementos trasladan disponible a reservado; las reducciones hacen la operación inversa y dejan movimientos. La cotización suma las líneas del mismo producto. Consumos y liberaciones no pueden usar reservas de otro pedido.

**Ejemplo para explicar:** Hay 5 disponibles y dos líneas piden 3 cada una: se requieren 6, por lo que falla. Cotizar no reserva; aceptar sí lo hace dentro de la transacción.

**Límite que debes reconocer:** Parcial respecto del flujo general de ajustes de unidades reservadas: el sistema interpreta defectos/pérdidas históricos reservados, pero el formulario de ajuste actual opera sobre disponibles.

**Prueba para mostrar:** [backend-flask/tests/test_orders.py:132 — `test_inactive_and_aggregate_product_quantities`](../../backend-flask/tests/test_orders.py#L132). El archivo contiene otros casos relacionados.

## RN-09 — Defectos y pérdidas de productos

**Dónde está:**

- [backend-flask/app/services/inventory.py:55 — `register_entry`](../../backend-flask/app/services/inventory.py#L55)
- [backend-flask/app/services/inventory.py:80 — `register_adjustment`](../../backend-flask/app/services/inventory.py#L80)
- [backend-flask/app/services/inventory_rules.py:28 — `ensure_available`](../../backend-flask/app/services/inventory_rules.py#L28)

**Cómo funciona:** La entrada valida cantidades enteras positivas y que los defectuosos no superen lo recibido; aumenta disponible con recibidos menos defectuosos y deja ENTRY/DEFECT. El ajuste solo admite DEFECT o LOSS, exige motivo y stock disponible suficiente; resta disponibles y, para DEFECT, suma defectuosos. Todo se ejecuta bajo transacción y bloqueo.

**Ejemplo para explicar:** Entrada de 10 con 2 defectuosos: 8 disponibles y 2 defectuosos. Ajustar 9 defectuosos cuando hay 8 disponibles falla con 409.

**Límite que debes reconocer:** Pendientes: registrar ajustes sobre unidades reservadas e idempotencia HTTP durable. No defender esos puntos como terminados.

**Prueba para mostrar:** [backend-flask/tests/test_inventory.py:62 — `test_first_entry_defective_units_and_audit`](../../backend-flask/tests/test_inventory.py#L62). El archivo contiene otros casos relacionados.

## RN-10 — Stock mínimo y alertas de reposición

**Dónde está:**

- [backend-flask/app/services/inventory_rules.py:18 — `is_low_stock`](../../backend-flask/app/services/inventory_rules.py#L18)
- [backend-flask/app/services/inventory.py:104 — `configure_minimum_stock`](../../backend-flask/app/services/inventory.py#L104)
- [backend-flask/app/repositories/inventory.py:10 — `list_inventory`](../../backend-flask/app/repositories/inventory.py#L10)
- [backend-django/core/services/reports.py:110 — `_stock_query`](../../backend-django/core/services/reports.py#L110)

**Cómo funciona:** La condición es disponible <= mínimo, no solamente menor. El mínimo se valida como entero no negativo y se configura por producto/sucursal. Las consultas aplican la condición en SQL; Django reutiliza ese umbral en el reporte, incluyendo productos sin fila de inventario según el filtro.

**Ejemplo para explicar:** Mínimo 5: disponible 5 ya es bajo; disponible 6 no. No se suman reservados o defectuosos para ocultar la alerta.

**Límite que debes reconocer:** Es una consulta de alerta; no crea compras ni envía notificaciones automáticamente.

**Prueba para mostrar:** [backend-flask/tests/test_inventory_rules.py:10 — `test_rn10_threshold`](../../backend-flask/tests/test_inventory_rules.py#L10). El archivo contiene otros casos relacionados.

## RN-12 — Prescripción obligatoria y del cliente correcto

**Dónde está:**

- [backend-flask/app/services/orders.py:169 — `_prepare`](../../backend-flask/app/services/orders.py#L169)
- [backend-flask/app/services/prescriptions.py:39 — `get_prescription_for_customer`](../../backend-flask/app/services/prescriptions.py#L39)
- [backend-flask/app/services/manufacturing.py:9 — `start_manufacturing`](../../backend-flask/app/services/manufacturing.py#L9)
- [backend-flask/app/services/portal.py:26 — `own_prescription`](../../backend-flask/app/services/portal.py#L26)

**Cómo funciona:** Para productos activos que requieren prescripción, orders._prepare exige prescription_id. get_prescription_for_customer comprueba que exista y corresponda al customer_id del pedido. Se reutiliza al registrar/editar, revisar una solicitud y antes de fabricar. El portal limita previamente la consulta a las prescripciones del cliente resuelto por sub.

**Ejemplo para explicar:** Una prescripción existente de otra persona no sirve para el pedido: la regla no consiste solo en comprobar que el identificador exista.

**Límite que debes reconocer:** No se impone caducidad automática. Los registros clínicos se conservan; el optometrista decide pertinencia. En el portal los recursos ajenos se ocultan con 404.

**Prueba para mostrar:** [backend-flask/tests/test_prescriptions.py:159 — `test_rn12_customer_membership_no_expiry_and_missing_prescription`](../../backend-flask/tests/test_prescriptions.py#L159). El archivo contiene otros casos relacionados.

## RN-16 — Cálculo de utilidad de operaciones

**Dónde está:**

- [backend-django/core/services/reports.py:18 — `net_revenue`](../../backend-django/core/services/reports.py#L18)
- [backend-django/core/services/reports.py:22 — `commercial_result`](../../backend-django/core/services/reports.py#L22)
- [backend-django/core/services/reports.py:47 — `_order_query`](../../backend-django/core/services/reports.py#L47)
- [backend-django/core/services/reports.py:61 — `_profit_summary`](../../backend-django/core/services/reports.py#L61)
- [backend-django/core/repositories/profit_reports.py:17 — `order_queryset`](../../backend-django/core/repositories/profit_reports.py#L17)

**Cómo funciona:** Django calcula ingreso neto = cobros - reembolsos, y resultado = ingreso neto - costo reconocido de productos/materiales - costo de fabricación. Separa entregados, cancelados y activos. Los entregados usan costos históricos de sus detalles; los cancelados, material consumido; los activos no se presentan como utilidad realizada. Las agregaciones evitan multiplicar importes al unir pagos y detalles.

**Ejemplo para explicar:** Cobros 500, reembolsos 50, costo reconocido 200 y fabricación 50: resultado 200. No volver a restar un descuento que ya redujo lo cobrado.

**Límite que debes reconocer:** Es resultado comercial operativo, no contabilidad integral ni valoración histórica por lotes. Cancelados usan la fecha disponible de registro; el modelo no tiene fecha real de cancelación.

**Prueba para mostrar:** [backend-django/tests/test_reports.py:70 — `test_profit_does_not_multiply_details_payments_or_discounts`](../../backend-django/tests/test_reports.py#L70). El archivo contiene otros casos relacionados.

## RN-17 — Conciliación diaria de caja

**Dónde está:**

- [backend-django/core/services/cash.py:21 — `day_start`](../../backend-django/core/services/cash.py#L21)
- [backend-django/core/services/cash.py:25 — `calculate_balance`](../../backend-django/core/services/cash.py#L25)
- [backend-django/core/services/cash.py:93 — `register_closing`](../../backend-django/core/services/cash.py#L93)

**Cómo funciona:** Django convierte los límites de la jornada de America/La_Paz a UTC. Efectivo neto = ingresos efectivos - egresos - reembolsos efectivos; esperado = inicial + neto; diferencia = contado - esperado. QR se informa por separado. Al cerrar se recalculan datos del servidor y se impide un segundo cierre para la misma sucursal/día mediante transacción y restricción única.

**Ejemplo para explicar:** Inicial 100, cobros efectivos 300, egresos 40 y reembolsos efectivos 20: esperado 340. Si se cuentan 330, la diferencia es -10; QR no se añade al cajón.

**Límite que debes reconocer:** No se inventa un ajuste de caja para cuadrar. Los movimientos posteriores no reescriben el cierre guardado: se informa la diferencia. No hay apertura de caja como entidad/turno separado.

**Prueba para mostrar:** [backend-django/tests/test_cash.py:58 — `test_rn17_formula`](../../backend-django/tests/test_cash.py#L58). El archivo contiene otros casos relacionados.

## Preguntas habituales del docente

| Pregunta | Respuesta defendible |
|---|---|
| ¿Dónde está la validación exacta? | Abrir la función del mapa, señalar el if/raise o la fórmula y después su llamada desde el servicio que registra la operación. |
| ¿Quién guarda o confirma la transacción? | El servicio coordina el caso completo; db.session.begin o transaction.atomic hacen commit al salir bien y rollback ante una excepción. flush envía cambios dentro de la transacción, no es un commit independiente. |
| ¿Qué pasa si dos personas compran el último producto? | El servicio usa filas bloqueadas con FOR UPDATE y vuelve a comprobar existencias dentro de la transacción; no depende de la disponibilidad mostrada antes por React. |
| ¿Dónde se prueba? | Abrir el test enlazado y explicar preparación, acción y asserts, incluido el error o rollback esperado. |
| ¿Por qué aparecen permisos en servicios de descuento? | Los decoradores conceden la autoridad técnica; el servicio aplica límites comerciales a esa autoridad. No mantiene una tabla local de rol a permiso. |
| ¿Pasar las pruebas significa que no hay pendientes? | No: demuestra los casos implementados y ejecutados. RN-01, ajustes reservados e idempotencia tienen límites expresamente documentados. |

## Orden sugerido de ensayo

Practicar primero RN-12, RN-04, RN-05 y RN-08 siguiendo un pedido personalizado. Después RN-01/02/03 con precios y descuentos; RN-06/07 con cancelación/edición; RN-09/10 con inventario y RN-16/17 con Django. Para cada una: regla → función → condición/fórmula → excepción/resultado → prueba.

Fuentes: [REGLAS.md](../../REGLAS.md), [casos de uso](CASOS-DE-USO.md) y [auditoría](../audit/AUDITORIA-RUBRICA.md).
