# Estados de pedidos — SPEC-007

```mermaid
stateDiagram-v2
    [*] --> REGISTERED: Registro presencial
    state "Transiciones posteriores pendientes" as Pending {
        PENDING_REVIEW
        CONFIRMED
        IN_MANUFACTURING
        READY
        DELIVERED
        CANCELLED
        REJECTED
    }
```

Solo la creación presencial en REGISTERED está implementada. Los otros nombres
forman parte del modelo aprobado y los filtros; no representan transiciones
disponibles mediante esta API. ONLINE y PENDING_REVIEW corresponden al futuro
ingreso de solicitudes. No se simulan pagos ni confirmaciones.

| Estado | Edición comercial ordinaria |
|---|---|
| REGISTERED | Permitida |
| CONFIRMED | Permitida por el servicio, estado solo preparado para pagos |
| PENDING_REVIEW | Fuera del flujo de edición presencial |
| IN_MANUFACTURING, READY, DELIVERED | Rechazada |
| CANCELLED, REJECTED | Rechazada |

La edición conserva el estado. No permite establecerlo desde el cuerpo de la
solicitud. La vuelta de CONFIRMED a REGISTERED cuando el anticipo ya no sea
suficiente requiere integrar HU-56; no se implementa con pagos ficticios.

No hay campos temporales ni historial de transiciones adicionales. La validación
se concentra en orders.ensure_editable y se comprueba con todos los estados.
