# Reglas comerciales y transacciones — SPEC-007

Fuente normativa: [REGLAS.md](../../REGLAS.md), contrastada con las HU oficiales
#17/#41/#42/#44 y [SPEC-007](../specs/SPEC-007-orders-and-discounts.md).

## RN-02 y RN-03

`order_discounts.calculate_discount` recibe la modalidad única, subtotal,
política y alcance comercial autorizado por los helpers de la API. NONE limpia
las referencias de descuento. PROMOTION reutiliza promotions.get_promotion y
promotion_rules.calculate_promotion_discount, incluidas vigencia [inicio,fin),
estado activo, Strategy y tope al subtotal. NEGOTIATED valida importe, motivo,
tope al subtotal y límites de la política. No se duplicaron fórmulas promocionales.

Los helpers requires_auth verifican apply:discounts o apply:special-discounts
antes de entrar a la operación. STANDARD/SPECIAL no son roles ni valores del
frontend: indican al servicio cuál de los alcances ya autorizados corresponde.
El servicio compara el alcance con los límites de la política; un exceso del
alcance estándar produce 403. Los nombres de roles no conceden operaciones.

La política inicial admite 20 sobre 800 y 999.99; rechaza 21 sobre 800 y una
negociación positiva sobre 1000 para alcance estándar. Las pruebas cambian la
configuración para comprobar que no hay constantes comerciales duplicadas.
Un usuario autorizado especial puede superar estos límites, nunca el subtotal.
Una promoción válida exige apply:discounts y no usa límites de negociación.

Se guardan descuento, referencia promocional, motivo cuando corresponde y actor.
Las lecturas mantienen el descuento aunque luego cambie la promoción. La edición
revalida; no elimina ni reduce silenciosamente una condición que se volvió inválida.

## RN-01 y RN-04

Se reutilizan los precios del catálogo establecidos por el módulo RN-01. Cada
detalle nuevo copia unit_price/unit_cost; un detalle existente conserva ambos.
El pedido copia minimum_deposit_percentage de commercial_policies al crearse y
lo conserva al editar. No se duplicó Strategy ni se permite cambiar precios
mediante el formulario comercial.

`orders.amounts` calcula subtotal de detalles activos, total menos descuento y
anticipo con Decimal y ROUND_HALF_UP. Una base 0.01 con porcentaje 50 produce
anticipo 0.01. DIRECT no presenta un anticipo de fabricación; CUSTOM lo muestra.
RN-04 sigue parcial: no se suman pagos, confirma pedidos ni evalúa suficiencia real.

## RN-07

`orders.ensure_editable` admite REGISTERED y CONFIRMED. El segundo se verifica
con datos de prueba; este incremento solo crea REGISTERED. Se rechazan los otros
seis estados. No existe un plazo fijo de edición. Cliente, sucursal, detalles,
prescripciones, fecha estimada y descuento se validan antes de escribir.
RN-07 sigue parcial hasta integrar pagos y fabricación: no se cambia CONFIRMED
a REGISTERED por un anticipo insuficiente todavía.

## RN-08 y atomicidad

`create_order` y `update_order` abren una sola transacción con db.session.begin.
Los repositorios de pedidos/movimientos agregan filas y hacen consultas; no
confirman transacciones. Los flush asignan identificadores dentro de la operación.

Orden de bloqueos: pedido existente FOR UPDATE, productos ordenados por id
FOR SHARE, inventarios ordenados por (producto,sucursal) FOR UPDATE. Esto mantiene
estable el catálogo mientras se registra y serializa operaciones sobre la misma
existencia. Las entradas y ajustes anteriores usan el mismo bloqueo de inventario.

`inventory.adjust_order_reservations` compara la reserva vigente del historial
RESERVE menos RELEASE por detalle/producto/sucursal con la cantidad deseada.
Aplica primero liberaciones, luego reservas adicionales. Disponible y reservado
se actualizan juntos, sin negativos ni desbordar INTEGER. Cada movimiento lleva
detalle, usuario y costo histórico. Los productos sin tracks_stock no reservan.

Un cambio de sucursal libera las reservas anteriores y adquiere las nuevas en
la misma transacción. Retirar un detalle conserva la fila en cero y registra su
liberación. Repetir un PUT con las mismas cantidades produce delta cero y no
movimientos duplicados. Varios detalles de un producto compiten por el mismo saldo
bloqueado; si su demanda combinada excede stock, se revierte toda la operación.

Una excepción, incluso después de flush de inventario/movimientos, revierte el
pedido, detalles, descuentos y reservas. Los cambios anteriores permanecen intactos
cuando falla una edición. La cotización solo lee, acredita las reservas propias
para estimar disponibilidad de edición y no guarda pedidos/movimientos ni stock.

La prevención de reservas repetidas de una edición no equivale a deduplicación
de POST tras pérdida de respuesta HTTP: el modelo aprobado no tiene clave de
idempotencia y dos POST son operaciones nuevas. No se inventó un campo ni se
rechazaron pedidos legítimos iguales mediante comparación de contenido.

RN-08 permanece parcial por salidas, cancelaciones y otros escenarios posteriores.
No se generan EXIT ni pérdidas de reservas en este incremento.

## RN-12 y privacidad

Cada detalle activo verifica requires_prescription independientemente de
requires_manufacturing. Se reutiliza get_prescription_for_customer: existencia,
pertenencia al cliente y sin caducidad automática. Se revalida al editar y para
cada detalle, incluso si el selector ya filtró por cliente.

La consulta comercial limitada proyecta solo id, fecha y origen. Los detalles
comerciales guardan prescription_id sin incluir las mediciones. Las prescripciones
previas no se actualizan ni eliminan. RN-12 sigue parcial por fabricación y los
flujos posteriores, aunque ya existe asociación a pedidos internos/externos.

Costos solo con read:costs en los serializadores. El backend mantiene el historial
clínico general bajo read:prescriptions; los permisos comerciales no lo habilitan.

Evidencia: test_orders.py en ambos backends; test_orders_concurrency.py y
test_shared_token.py en integración; OrdersPage.test.jsx en React.
