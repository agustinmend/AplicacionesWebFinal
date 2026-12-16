# Arquitectura del portal — SPEC-012

```mermaid
flowchart LR
    Public[React: catálogo sin sesión] --> API[Flask: API y serializadores públicos]
    Customer[React: historiales y solicitud] --> Auth[requires_auth con permisos propios]
    Auth --> Service[Servicios: pertenencia y reglas reutilizadas]
    API --> Service
    Staff[React: Pedidos y revisión comercial] --> Review[requires_auth review:orders y descuentos]
    Review --> Orders[Servicio de pedidos: bloqueo y transacción]
    Service --> Repo[Repositorios SQLAlchemy]
    Orders --> Repo
    Repo --> DB[(PostgreSQL content)]
    CLI[Flask CLI: asociaciones explícitas] --> Association[Servicio Flask de asociaciones]
    Association --> Repo
    Django[Django: migración description y modelos compartidos] --> DB
```

El decorador valida token/permisos y no consulta el ORM. El servicio portal resuelve
la asociación exacta por sub y centraliza la pertenencia. Los repositorios filtran
por cliente antes de devolver recursos; la API no accede al ORM ni decide identidades.

Los DTO privados se serializan en api/portal_serializers.py mediante listas explícitas
de campos. No se reutiliza el DTO administrativo completo para una vista de cliente.
Las reglas comerciales se reutilizan desde orders._prepare, order_rules, prescriptions,
commercial_policies, order_discounts e inventory. El helper _apply_draft comparte la
actualización de detalles con la edición existente, sin duplicar transacciones.

La solicitud no llama al servicio de reservas. Aceptar/rechazar bloquea el mismo pedido;
aceptar además bloquea inventario y registra RESERVE. No hay commits internos en esas
operaciones. Las seis integraciones verifican concurrencia y rollback con PostgreSQL.

React reutiliza ProductPicker, OrderForm, OrderSummary, Pagination, Button, ProductImage,
autenticación y estilos. El selector público usa catálogo sin requerir read:products.
usePortalList comparte solo lecturas privadas paginadas. Fetch permanece en api.js;
flaskApi dispara consultas. El preliminar visual usa centavos enteros, nunca se envía
como total o precio autorizado. El backend vuelve a obtener los importes.

Se abortan/descartan respuestas antiguas y se conservan formularios ante errores.
RequireAccess desmonta vistas privadas al salir o cargar otra identidad. No hay
carrito persistente, registro de cuentas, asignaciones locales de roles o nuevas tablas.

La distribución incluye la inicialización del portal: Flask CLI llama a su servicio
y repositorio SQLAlchemy para asociar usuarios/clientes existentes. Django conserva
todas las migraciones y modelos compartidos, pero no contiene esa operación comercial.
Caja, cierres diarios y los tres reportes económicos permanecen en Django.
