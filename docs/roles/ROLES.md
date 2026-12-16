# Roles, permisos y fuentes

Auth0 es la única fuente de asignación de roles/permisos. La tabla reproduce la
distribución confirmada por el autor. Los nombres técnicos son una decisión del
proyecto; las entrevistas fundamentan responsabilidades, no el texto de un claim.

| Rol | Responsabilidad | Fuente del dominio |
|---|---|---|
| ADMIN | Productos, precios, políticas, promociones, inventario, fabricación, excepciones y reportes; consulta comercial | ENT-01: propietario y decisiones; ENT-02: autorizaciones y caja |
| RECEPTIONIST | Clientes, registro y seguimiento de pedidos, revisión de solicitudes, cobros y caja | ENT-02: atención, fichas, pagos y cierre; ENT-01: límites comerciales |
| OPTOMETRIST | Clientes como referencia y prescripciones internas/externas | ENT-01: graduación, profesional responsable y fichas |
| CUSTOMER | Catálogo público, graduaciones propias, pedidos propios y solicitudes | ENT-03; propiedad y seguridad exigidas por la rúbrica |

El propietario puede cumplir varias responsabilidades en el negocio; eso no
implica que ADMIN tenga permisos clínicos. Auth0 permite múltiples roles cuando
el autor los configura. Las cuentas de demostración pueden separar esas funciones.

## Matriz confirmada

✓ indica asignación prevista en Auth0, no una asignación local ni privilegio heredado.

| Permiso | ADMIN | RECEPTIONIST | OPTOMETRIST | CUSTOMER |
|---|---|---|---|---|
| read:customers | ✓ | ✓ | ✓ | — |
| create:customers | — | ✓ | — | — |
| update:customers | — | ✓ | — | — |
| read:products | ✓ | ✓ | — | — |
| create:products | ✓ | — | — | — |
| update:products | ✓ | — | — | — |
| read:costs | ✓ | — | — | — |
| update:prices | ✓ | — | — | — |
| read:policies | ✓ | — | — | — |
| update:policies | ✓ | — | — | — |
| read:promotions | ✓ | ✓ | — | — |
| create:promotions | ✓ | — | — | — |
| update:promotions | ✓ | — | — | — |
| apply:discounts | ✓ | ✓ | — | — |
| apply:special-discounts | ✓ | — | — | — |
| read:inventory | ✓ | ✓ | — | — |
| create:inventory-movements | ✓ | — | — | — |
| update:inventory | ✓ | — | — | — |
| read:prescriptions | — | — | ✓ | — |
| create:prescriptions | — | — | ✓ | — |
| read:orders | ✓ | ✓ | — | — |
| create:orders | — | ✓ | — | — |
| update:orders | — | ✓ | — | — |
| manufacture:orders | ✓ | — | — | — |
| deliver:orders | — | ✓ | — | — |
| cancel:orders | ✓ | — | — | — |
| review:orders | ✓ | ✓ | — | — |
| read:payments | ✓ | ✓ | — | — |
| create:payments | — | ✓ | — | — |
| create:refunds | ✓ | — | — | — |
| read:cash | ✓ | ✓ | — | — |
| create:cash-expenses | — | ✓ | — | — |
| create:cash-closings | — | ✓ | — | — |
| read:profits | ✓ | — | — | — |
| read:inventory-report | ✓ | — | — | — |
| read:financial-report | ✓ | — | — | — |
| read:own-prescriptions | — | — | — | ✓ |
| read:own-orders | — | — | — | ✓ |
| create:own-orders | — | — | — | ✓ |

## Aplicación en código

`requires_auth()` valida autenticación; con argumentos exige todos los permisos
del claim `permissions` del Access Token. No consulta tablas de roles. React puede
ocultar controles según claims, pero esa visibilidad nunca sustituye al decorador.
El portal agrega pertenencia en servicios y consultas: `auth0_sub` → users →
customers.user_id. Recepción solo obtiene referencias de prescripción para pedidos;
el contenido clínico exige su permiso específico.

Graduaciones usa el catálogo público de sucursales para sus opciones. No se le
concede `read:inventory` al optometrista para solucionar una dependencia de pantalla.
Pruebas: `test_auth.py` de ambos backends, `test_prescriptions.py`,
`test_customer_portal.py`, `RequireAccess.test.jsx` y pruebas de las pantallas.
