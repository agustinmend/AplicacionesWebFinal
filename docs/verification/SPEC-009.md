# SPEC-009 — Cancelaciones y reembolsos

## Inspección y dependencias

Se revisaron AGENTS.md, SPEC-009 completa, REGLAS.md y las capas de pedidos,
pagos, fabricación e inventario. GitHub CLI recuperó HU-54 #54 y HU-59 #59
completas. HU-59 CA-08 depende de resultados económicos posteriores: se
conservarán REFUND y netos, sin implementar reportes ni completar RN-16/RN-17.

Se conservaron los nueve commits de SPEC-008 y se publicó exclusivamente
feature/payments-manufacturing-delivery. PR #86 en borrador hacia main:
https://github.com/agustinmend/AplicacionesWebFinal/pull/86. La descripción cita
las 803 pruebas ejecutadas en SPEC-008, sin presentarlas como una ejecución nueva,
y referencia #56/#46/#53/#42/#44 sin cerrar issues.

feature/cancellations-refunds parte de 65a198dc75d54241402271da7b7a4a10d07d2cd7,
último commit revisado de SPEC-008, cuyo PR continúa abierto. Orden de integración:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → SPEC-009.
Todos los PR tienen main como destino. No se autoriza push ni PR de SPEC-009,
aprobaciones o merges.

## Plan y decisiones

- No modificar el modelo: CANCELLED y REFUND ya existen. No crear migraciones,
  columnas de auditoría ni historial de estados.
- Reutilizar el bloqueo del pedido, los bloqueos ordenados de productos/inventario,
  los saldos propios por detalle y la validación monetaria de pagos.
- RN-06: máximo = max(0, PAYMENT − costo histórico EXIT propio − REFUND), con
  Decimal y ROUND_HALF_UP. No deducir manufacturing_cost ni usar el catálogo actual.
- Antes de cancelar, el estado determina si empezó la fabricación. Después de
  CANCELLED, los EXIT recuperan el costo sin inventar una fecha ni un estado previo.
  Sin EXIT no se puede distinguir fabricación externa sin materiales internos de
  ausencia de fabricación; ambos tienen costo material cero y el mismo límite.
- La cancelación no registra dinero devuelto. Un REFUND posterior no modifica
  PAYMENT, inventario ni el total histórico; el pedido cancelado no tiene deuda
  comercial pendiente.
- Los cuatro endpoints usan los decoradores existentes. read:costs controla solo
  la proyección de costos; cancel:orders y create:refunds autorizan las operaciones.
- Mantener React dentro de Pedidos, con confirmación explícita, historial protegido,
  estados de carga/error y consulta de estado ante una respuesta POST desconocida.
- Verificar rollback y concurrencia real PostgreSQL, suites de regresión, ausencia
  de migraciones nuevas y Docker Compose. Registrar resultados cuando se ejecuten.
