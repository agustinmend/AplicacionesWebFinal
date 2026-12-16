# SPEC-012 — Catálogo y portal del cliente

## Inspección y ramas

Se revisaron AGENTS.md, SPEC-012 completa, REGLAS.md, arquitectura por capas,
identidad Auth0, clientes, productos/promociones, prescripciones, pedidos,
reservas, importes y componentes React existentes.

GitHub CLI recuperó completas HU-75 #74, HU-76 #75, HU-77 #76, HU-78 #77 y
HU-73 #73. Los números de las primeras cuatro no coinciden con el identificador HU.
SPEC-012 concreta la revisión comercial que las entrevistas dejaban pendiente;
la validación operativa con responsables seguirá documentada como manual.

SPEC-011 conservó sus 13 commits, sin modificaciones pendientes. Se publicó como
[PR #89](https://github.com/agustinmend/AplicacionesWebFinal/pull/89), en borrador
hacia main, con Refs #68/#69/#70 y las 1012 pruebas reales previas. No incluye este
incremento, no se aprobó/integró ni se cerraron issues.

feature/customer-portal parte de b158e31, último commit revisado de SPEC-011 aún
sin integrar. Orden #79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88
→ #89 → SPEC-012. Todos los PR a main. Esta rama solo tendrá commits locales.

## Decisiones de alcance

- Flask opera catálogo/portal/revisión; Django añade solo promotions.description
  TEXT nullable. Sin tablas ni otras columnas nuevas.
- Catálogo público con precios normales; promociones informativas, sin elegibilidad
  automática ni descuentos seleccionables por clientes.
- Cliente resuelto por JWT sub → users.auth0_sub → customers.user_id, nunca por
  correo o identidad enviada desde el navegador. Recursos ajenos responden 404.
- Solicitud ONLINE/PENDING_REVIEW sin reservas/pagos/descuentos. Aceptar/rechazar
  requiere review:orders; aplicar descuentos conserva sus decoradores específicos.
- Reutilizar preparación comercial, RN-12, RN-02/03, importes y reservas existentes.
  Aceptación con bloqueo de pedido y una transacción; error revierte todo.
- Inicializador reproducible con asociaciones explícitas de identidades confirmadas;
  sin inventar sub reales, crear cuentas Auth0, roles o vinculación automática.
- No afirmar fecha de entrega o características históricas que el modelo no guarda.
- Registrar pruebas ejecutadas, fallos corregidos y pendientes manuales al cierre.
