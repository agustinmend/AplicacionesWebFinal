# SPEC-007 — Pedidos y descuentos

## Control de versiones y revisión previa

Se inspeccionaron estado, rama, historial y diff de SPEC-006. Sus ocho commits
se conservaron y publicaron sin incorporar SPEC-007. PR de prescripciones:
https://github.com/agustinmend/AplicacionesWebFinal/pull/84, en borrador hacia main,
sin aprobación ni merge. Closes #32; referencias #33 y #37 con sus pendientes.
La evidencia previa es de 617 pruebas ejecutadas, detallada en SPEC-006.

La rama feature/orders-and-discounts parte de 5c21408, último commit revisado de
SPEC-006 todavía no integrada. Orden: SPEC-001 #79 → SPEC-002 #80 → SPEC-003 #81 →
SPEC-004 #82 → SPEC-005 #83 → SPEC-006 #84 → SPEC-007. Todos los PR a main.
No se autoriza push ni PR de SPEC-007.

Se revisaron AGENTS.md, SPEC-007 completa, REGLAS.md y clientes, productos,
políticas, promociones, inventario, prescripciones, autenticación y paginación.
GitHub CLI localizó y recuperó completas HU-17 #17, HU-41 #41, HU-42 #42 y HU-44
#44. Los criterios relacionados con pagos, fabricación y entrega se conservan
pendientes, como establece la especificación; no se simulan.

## Decisiones de contrato

PUT representa el formulario comercial completo: cliente, sucursal, detalles y
modalidad de descuento explícita. Cada detalle existente se identifica por id;
su producto y precios históricos se conservan. Para cambiar producto se retira
el detalle anterior y se agrega uno nuevo. Los omitidos se conservan en cero.
Los detalles nuevos deben tener cantidad positiva; cero solo retira existentes.

La cotización de edición recibe order_id y usa el mismo cálculo y precios
históricos. El selector operativo de prescripciones devuelve solo id, fecha y
origen y usa permisos de creación o edición, sin abrir el historial clínico.
requires_auth conserva la semántica AND; auxiliares eligen un helper decorado
con create:orders o update:orders según los permisos autenticados.

Los descuentos se autorizan mediante helpers decorados. El servicio recibe el
alcance comercial ya autorizado (STANDARD/SPECIAL), nunca roles o permisos del
navegador. Los límites configurables permanecen en el servicio de descuentos.
Los descuentos promocionales siempre requieren apply:discounts.

El pedido conserva porcentaje de anticipo, precios, costos y descuento histórico.
Las lecturas no recalculan descuentos de promociones modificadas; las ediciones
sí revalidan vigencia y condiciones usando la intención explícita del formulario.

Los bloqueos siguen un orden estable: pedido existente, productos por id e
inventarios por (producto, sucursal). Los movimientos netos por detalle se
conservan; las liberaciones preceden a nuevas reservas dentro de la transacción.
No hay commits de repositorios internos ni cotizaciones persistidas.
