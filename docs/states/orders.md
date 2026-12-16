# Estados de pedidos — SPEC-009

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
    REGISTERED --> CANCELLED: Cancelación autorizada y liberación utilizable
    CONFIRMED --> CANCELLED: Cancelación autorizada y liberación utilizable
    IN_MANUFACTURING --> CANCELLED: Conserva consumos y libera solo lo restante
    READY --> CANCELLED: Conserva consumos y libera solo lo restante
    state "Pendientes de especificaciones posteriores" as Pending {
      PENDING_REVIEW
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

CANCELLED es definitivo. No acepta edición, PAYMENT, fabricación, entrega ni una
segunda cancelación. No modifica delivered_at ni elimina detalles/pagos/movimientos.
El reembolso requiere create:refunds y se registra como REFUND sin cambiar el estado.
No se cancela PENDING_REVIEW/REJECTED/DELIVERED; no hay reactivación.

Antes de cancelar, IN_MANUFACTURING/READY identifican fabricación iniciada; después
se recupera el costo material de los EXIT propios. El costo externo no se deduce.
Un pedido cancelado conserva importes históricos y tiene saldo exigible cero.
