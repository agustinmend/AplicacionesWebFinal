# RN-04/RN-05 e integración del ciclo comercial — SPEC-008

Fuentes: REGLAS.md, HU-56 #56, HU-46 #46, HU-53 #53, HU-42 #42 y HU-44 #44.
SPEC-008 y HU-56 vigentes confirman que QR se comprueba externamente y solo se
registra dinero recibido. Los textos antiguos de comprobantes/estados de QR se
actualizan a ese alcance; no se implementa verificación bancaria.

## RN-04 y RN-07

order_rules concentra las fórmulas monetarias existentes y las transiciones.
orders.amounts sigue disponible mediante la misma función reutilizada. La
integración evita duplicar cálculos entre pagos, pedidos y fabricación.

repositories.payments.get_totals agrupa en SQL pagos/reembolsos por los pedidos solicitados.
El servicio calcula neto, saldo, porcentaje y anticipo usando Decimal/ROUND_HALF_UP.
El porcentaje proviene de orders.minimum_deposit_percentage; la configuración
vigente solo se copia al crear pedidos nuevos. El total cero se considera saldado
y no requiere un pago ficticio.

payments.register_payments valida todos los componentes y bloquea el pedido
antes de leer saldo y escribir. Si la suma supera el saldo rechaza toda la
operación. Cada fila se cuenta una sola vez, sin joins que multipliquen importes.
Al cumplir el anticipo actualiza REGISTERED a CONFIRMED; no inicia fabricación.
Los pagos posteriores conservan IN_MANUFACTURING/READY.

La preparación común de edición/cotización revalida total frente a neto pagado.
La edición conserva pagos, porcentaje y precios/costos históricos, ajusta reservas
y cambia entre REGISTERED/CONFIRMED según corresponda. Un fallo revierte todo.
ensure_editable continúa bloqueando cambios comerciales tras iniciar fabricación.

RN-04 queda implementada en el alcance de pagos recibidos y RN-07 en el ciclo
activo actual. No hay confirmación arbitraria ni un plazo fijo de edición.

## RN-08: reserva, consumo y entrega

El saldo propio por detalle/producto/sucursal es RESERVE − RELEASE − EXIT desde
reservas; los EXIT también se agregan como consumidos. inventory.lock_order_stock
comprueba que reservado+consumido corresponda a la cantidad del detalle activo,
que sucursal/producto sean los correctos y que el contador global cubra la suma
de reservas propias. El contador global por sí solo no acredita propiedad.

Se bloquea primero el pedido, luego los productos por id y las existencias por
(producto,sucursal), conservando el orden del módulo anterior. Los consumos no
abren ni confirman otra transacción. Restan reservado, conservan disponible y
agregan EXIT inmutables con costo histórico del detalle.

Al iniciar fabricación el administrador selecciona explícitamente detalles y
cantidades de materiales. Esta decisión usa la adaptación autorizada en §14/25
de SPEC-008: HU-46 no determina una clasificación adicional. No se crea una regla
por categoría ni se infieren todos los materiales de requires_manufacturing.
Una selección vacía es válida para elaboración sin materiales internos.

La entrega consume solo las reservas restantes. Un material consumido parcialmente
se completa con lo que falta, sin repetir los EXIT previos. Las reservas de otros
pedidos permanecen intactas. Si el catálogo cambia tracks_stock y deja de coincidir
con el historial, se rechaza la operación en vez de consumir inconsistencias.

SPEC-009 integra cancelaciones y liberaciones utilizables: el saldo también excluye
DEFECT/LOSS desde reservas si existen en el historial. La lectura común valida
reservado+consumido+inutilizable; fabricación/entrega rechazan unidades reservadas
inutilizables. No se añadió un endpoint para registrar esos ajustes reservados.
Ver [reglas de cancelación](cancellations-refunds.md); RN-08 permanece parcial en
el flujo general de esos ajustes y su integración económica posterior.

## RN-05 y fabricación

manufacturing.start_manufacturing exige CUSTOM/CONFIRMED, anticipo histórico,
prescripciones requeridas y reservas propias; consume la selección y pasa a
IN_MANUFACTURING en una transacción. complete_manufacturing admite solamente
CUSTOM/IN_MANUFACTURING, registra costo externo total opcional y pasa a READY.
No requiere saldo cero ni envía notificaciones.

deliveries.deliver_order exige CUSTOM/READY o DIRECT/REGISTERED-CONFIRMED y saldo
cero. Consume únicamente lo pendiente, pasa a DELIVERED y asigna delivered_at
desde el servidor. Una repetición falla por estado antes de modificar inventario.
RN-05 queda implementada en el alcance actual de pedidos/ventas presenciales.

## RN-12, RN-16 y seguridad

El inicio reutiliza get_prescription_for_customer y exige las referencias necesarias
para el cliente, sin inventar caducidad. El bloqueo posterior de edición y la
inmutabilidad de prescripciones conservan las medidas utilizadas. No se exponen
medidas en las respuestas comerciales. Portal/solicitudes siguen pendientes.

manufacturing_cost representa gastos externos no incluidos en unit_cost. Se
asigna el total real, nunca se incrementa automáticamente al finalizar ni modifica
precios. Su significado se explica en el formulario y contrato; no se inventa una
factura que permita validar la composición contable de un importe agregado.
RN-16 permanece pendiente del reporte de utilidades en Django.

Los decoradores verifican read:payments/create:payments/manufacture:orders/
deliver:orders. read:costs controla la proyección de costos. Los roles no reemplazan
los permisos y ningún estado, costo de producto, fecha de entrega o tipo PAYMENT
provisto por el navegador sustituye los datos del servidor.

## Evidencia y límite de reintentos

test_payments.py y test_manufacturing_delivery.py verifican casos válidos/inválidos,
históricos, dinero cero, pagos mixtos, rollback, privacidad y no duplicar consumos.
La integración PostgreSQL comprueba sobrepagos concurrentes, doble inicio, doble
entrega y pago concurrente con edición. El mismo token recorre ambos backends y
las tablas se leen con Django en test_shared_token.py.

HU-56 CA-08 permanece parcial si se exige idempotencia durable ante reintentos
HTTP. Sin clave aprobada, un POST idéntico podría representar otro pago legítimo.
No se deduplican importes por contenido ni se afirma una garantía inexistente.
La UI bloquea el doble envío y consulta antes de permitir revisión/reenvío manual.
