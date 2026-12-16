# Responsabilidad de caja — SPEC-010

```mermaid
flowchart LR
    React[React: Pedidos] --> Flask[Flask: pedidos, pagos y reembolsos]
    Cash[React: Caja, djangoApi] --> API[Django REST Framework y requires_auth]
    API --> Services[Servicios: RN-17, validaciones y transaction.atomic]
    Services --> Repositories[Repositorios: Django ORM, agregados y UNION ALL]
    Repositories --> Shared[(PostgreSQL content: orders, payments, branches, users)]
    Repositories --> Own[(PostgreSQL content: cash_expenses, cash_closings)]
    Flask --> Shared
    Auth0[Auth0: mismo Access Token y permissions] --> Flask
    Auth0 --> API
```

Django implementa el dominio de caja. Las vistas solo leen parámetros, aplican
decoradores, invocan servicios y serializan respuestas. Las reglas RN-17, límites,
fechas y transacciones viven en servicios. Los repositorios consultan/persisten
con ORM; no ejecutan decisiones comerciales ni commits independientes.

Los modelos representan las tablas aprobadas y no dependen de capas superiores.
La conversión de Decimal/fechas/objetos a respuestas se concentra en serializers.py.
Las excepciones de negocio se traducen a HTTP desde el manejador central existente.

Django consulta directamente payments y obtiene la sucursal desde orders.branch_id.
No llama a Flask ni sincroniza otra tabla de pagos. Flask conserva sus operaciones
sin incorporar caja. No se desplazan fabricación, reservas o reembolsos a Django.

Una sentencia ORM obtiene los cinco totales diarios mediante subconsultas agregadas
independientes, evitando joins que multipliquen hechos económicos. Esa sentencia
comparte una instantánea PostgreSQL. La transacción conserva exactamente esos valores
al crear el cierre y la restricción única arbitra solicitudes concurrentes.

No hay un bloqueo de caja que detenga ventas. Si entra un movimiento después de la
instantánea, el cierre mantiene sus valores; el resumen/detalle actual advierte el
cambio. No se presenta el cierre como una barrera temporal de las operaciones.

React usa djangoApi y el único fetch existente en api.js. Caja tiene una página,
un historial coherente y un resumen reutilizado para valores actuales/históricos.
Reutiliza permisos, navegación, formularios, tablas, fechas y paginación. La metadata
de sucursales llega con movements para no añadir permisos/rutas ajenas al alcance.
