# Estados de pedidos — SPEC-008

```mermaid
stateDiagram-v2
    [*] --> REGISTERED: Registro presencial
    REGISTERED --> CONFIRMED: Anticipo histórico alcanzado o total cero
    CONFIRMED --> REGISTERED: Edición con anticipo insuficiente
    CONFIRMED --> IN_MANUFACTURING: CUSTOM, anticipo y reservas válidos
    IN_MANUFACTURING --> READY: Fabricación finalizada
    READY --> DELIVERED: CUSTOM, saldo cero y salida restante
    REGISTERED --> DELIVERED: DIRECT, saldo cero
    CONFIRMED --> DELIVERED: DIRECT, saldo cero
    state "Pendientes de especificaciones posteriores" as Pending {
      PENDING_REVIEW
      CANCELLED
      REJECTED
    }
```

La creación presencial inicia en REGISTERED y se confirma sin pago ficticio si
el total es cero. Los pagos recibidos y ediciones válidas actualizan la confirmación
según el anticipo histórico. No inician fabricación automáticamente. ONLINE y
PENDING_REVIEW siguen pendientes del futuro ingreso de solicitudes.

| Estado | Edición comercial ordinaria |
|---|---|
| REGISTERED | Permitida |
| CONFIRMED | Permitida, revalida pagos/anticipo y puede volver a REGISTERED |
| PENDING_REVIEW | Fuera del flujo de edición presencial |
| IN_MANUFACTURING, READY, DELIVERED | Rechazada |
| CANCELLED, REJECTED | Rechazada |

No se establece el estado mediante el cuerpo de una actualización genérica.
order_rules.update_confirmation lo determina en la edición y registro de pagos;
manufacturing y deliveries ejecutan las transiciones específicas tras validar.
READY no requiere estar saldado; DELIVERED sí. DIRECT no pasa por fabricación.

No hay campos temporales ni historial de transiciones adicionales. Se conserva
delivered_at y no se añade manufacturing_started_at. El estado y los EXIT protegen
el ciclo activo y los consumos; las transiciones están centralizadas en order_rules.
