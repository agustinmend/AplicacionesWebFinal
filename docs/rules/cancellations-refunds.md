# RN-06 y RN-08 — SPEC-009

Fuentes: SPEC-009, REGLAS.md, [HU-54 #54](https://github.com/agustinmend/AplicacionesWebFinal/issues/54)
y [HU-59 #59](https://github.com/agustinmend/AplicacionesWebFinal/issues/59).

## RN-06

cancellations.refund_amounts y maximum_refundable concentran el cálculo:

`máximo restante = max(0, pagos recibidos − materiales consumidos − reembolsos anteriores)`.

Los importes son Decimal y se redondean con ROUND_HALF_UP a centavos. El costo se
recupera una sola vez de cada EXIT asociado a order_items del pedido, usando quantity
× unit_cost del movimiento. Se excluyen otros pedidos, RESERVE, RELEASE, defectos,
pérdidas y productos no consumidos. No se utilizan precios ni costos actuales, ni
se descuenta manufacturing_cost, que representa un concepto económico distinto.

REGISTERED/CONFIRMED indican fabricación no iniciada: costo material cero. Un EXIT
en esos estados es inconsistente y provoca 409. IN_MANUFACTURING/READY indican
fabricación iniciada. DELIVERED no admite cancelación; por ello los EXIT válidos
de un pedido cancelable proceden de fabricación. Se exige from_reserved=true;
una salida cuya procedencia no se pueda interpretar provoca 409, sin mutaciones.

Después de CANCELLED se consultan otra vez los EXIT históricos. No se necesita
manufacturing_started_at ni un historial nuevo. Sin EXIT no se puede reconstruir
si hubo elaboración externa sin materiales internos o no hubo fabricación; ambos
casos tienen costo material cero y el mismo máximo. El resumen posterior no inventa
un indicador de fabricación previa.

El máximo autoriza un límite, sin obligar a devolverlo automáticamente. Cancelar y
registrar REFUND son operaciones separadas. No se impone penalización adicional ni
se crea deuda si los materiales cuestan más que los pagos recibidos. CANCELLED
conserva el total histórico, pero pending_amount es cero.

## RN-08

La reserva propia por detalle, producto y sucursal es:

`RESERVE − RELEASE − EXIT reservados − DEFECT reservados − LOSS reservados`.

inventory.lock_order_stock_balances valida que reservado + consumido + inutilizable
coincida con la cantidad activa, y que el inventario global cubra las reservas propias.
Los defectos/pérdidas disponibles no se atribuyen a reservas y no vuelven al stock.
Si existen movimientos reservados DEFECT/LOSS identificables, sus unidades se excluyen
de RELEASE. No se añadió un endpoint para generar esos ajustes de unidades reservadas.

release_order_stock solo devuelve el saldo reservado utilizable. Disminuye reservado,
aumenta disponible y registra RELEASE con detalle, costo histórico y responsable
autenticado. No modifica consumos, unidades defectuosas, pérdidas ni reservas ajenas.
No genera movimientos en productos sin control de stock. Las inconsistencias se
rechazan, en lugar de prestar existencias de otro pedido o crear saldos negativos.

El bloqueo usado por fabricación/entrega reutiliza la lectura común, conservando el
rechazo de reservas inutilizables. Ese cambio se limita a la integración necesaria;
no implementa reposición ni un flujo nuevo de incidencias.

## Transacciones y seguridad

Cancelación: pedido FOR UPDATE → productos por id → inventarios por (producto,sucursal)
→ validación completa → RELEASE/contadores → CANCELLED → un solo commit.

Reembolso: pedido FOR UPDATE → sumas PAYMENT/REFUND y EXIT históricos → límite
actual → REFUND positivo con fecha del servidor → un solo commit. El pedido cancelado
no admite operaciones que cambien sus materiales. Los fallos revierten todo; no hay
commits independientes en repositorios. Las pruebas concurrentes usan PostgreSQL.

cancel:orders y create:refunds se validan exclusivamente con requires_auth. read:costs
filtra los costos serializados; no hay autorización local por roles ni confianza en
permisos enviados en el formulario. Las operaciones no exponen mediciones clínicas.

## Preparación de RN-16/RN-17 y pendientes

REFUND conserva pedido, tipo, método CASH/QR, importe positivo y fecha; PAYMENT no
se reescribe. Los resúmenes existentes agregan ambos tipos por separado y calculan
el neto sin duplicar filas. Esto prepara ingresos, utilidad y caja por método, pero
no implementa reportes ni cierres y no completa HU-59 CA-08, RN-16 o RN-17.

Se conserva el límite conocido de reintentos HTTP sin identificador durable aprobado:
los bloqueos impiden exceder el máximo y duplicar liberaciones, pero no identifican
un reembolso idéntico legítimo frente a un reintento. La UI consulta y pide revisión.
