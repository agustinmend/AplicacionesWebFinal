# SPEC-008 — Pagos, fabricación y entrega

## Inspección y control de versiones

Se revisaron AGENTS.md, SPEC-008 completa, REGLAS.md y las implementaciones de
pedidos, reservas, prescripciones, identidad, permisos y políticas comerciales.
GitHub CLI localizó las historias y recuperó completas HU-56 #56, HU-46 #46,
HU-53 #53 y las integraciones HU-42 #42/HU-44 #44. También se revisaron #17/#41
para publicar el incremento anterior.

SPEC-007 no tenía cambios pendientes; sus siete commits se conservaron y
publicaron sin incluir el archivo SPEC-008, que estaba sin seguimiento.
PR #85: https://github.com/agustinmend/AplicacionesWebFinal/pull/85, en borrador
hacia main, sin aprobación ni merge. Usa Refs #17/#41/#42/#44 y la evidencia
ejecutada del incremento anterior: 703 pruebas, no una ejecución nueva atribuida
a este incremento.

La rama feature/payments-manufacturing-delivery parte de 6d95d4a, último commit
revisado de SPEC-007 sin integrar. Orden: SPEC-001 #79 → SPEC-002 #80 → SPEC-003
#81 → SPEC-004 #82 → SPEC-005 #83 → SPEC-006 #84 → SPEC-007 #85 → SPEC-008.
Todos los PR a main. No se autoriza push, PR ni merge de SPEC-008.

## Decisiones de alcance y contrato

Se respeta la tabla payments de seis campos. No se guarda actor, comprobante,
verificación QR ni datos bancarios. Los textos previos de REGLAS.md sobre QR
pendientes/verificadores contradicen la HU-56 vigente y la instrucción expresa
del usuario: se registra únicamente dinero ya recibido, con comprobación externa.
Se informó esta diferencia antes de implementar el comportamiento afectado.

HU-46 no identifica por sí sola cuáles detalles son materiales. SPEC-008, §14/25,
permite identificar detalles y cantidades en el caso de uso. Por ello el inicio
recibe consumptions explícito: una lista de order_item_id/quantity validada contra
las reservas propias. Puede estar vacía para elaboración sin materiales internos.
No se infiere consumo de requires_manufacturing ni se consumen accesorios de forma
automática. El usuario con manufacture:orders selecciona y confirma lo utilizado;
lo restante reservado se descuenta al entregar, sin repetir los EXIT previos.

Los cálculos de pagos se agrupan en SQL, incluidos REFUND para el futuro, aunque
este incremento solo registra PAYMENT. El porcentaje de anticipo es el histórico
del pedido. Un total cero se confirma sin crear pagos positivos ficticios.

El modelo no tiene una clave de idempotencia: se impide contabilizar dos veces
una misma fila, se controla sobrepago concurrente y no se reenvían pagos de forma
automática. No se afirma deduplicación completa de POST ante reintentos de red.
Esta limitación se mantendrá visible al revisar HU-56 CA-08.

Los nuevos commits conservan prefijos convencionales y descripciones en español,
separados por modelo, pagos, integración, fabricación, entrega, interfaces y pruebas.
