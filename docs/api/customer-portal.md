# Catálogo y portal — SPEC-012

API operativa Flask, puerto interno 8001, accesible localmente por Nginx en /flask/api. Reutiliza JWT/permissions, excepciones y formato
de errores existentes. También es de Flask el inicializador explícito de asociaciones.
Django incorpora promotions.description mediante su migración; no replica estas rutas.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/catalog/products | Público, sin decorador |
| GET | /api/catalog/products/{id} | Público |
| GET | /api/catalog/categories | Público |
| GET | /api/catalog/branches | Público |
| GET | /api/catalog/promotions | Público |
| GET | /api/me/prescriptions | read:own-prescriptions |
| GET | /api/me/prescriptions/{id} | read:own-prescriptions |
| GET | /api/me/orders | read:own-orders |
| GET | /api/me/orders/{id} | read:own-orders |
| POST | /api/me/orders | create:own-orders |
| POST | /api/orders/{id}/accept | review:orders |
| POST | /api/orders/{id}/reject | review:orders |
| POST | /api/orders/{id}/review-quote | review:orders |

review-quote permite reutilizar el formulario comercial sin exigir update:orders
para revisar, sin autorizar cambios ordinarios mediante review:orders. Es de solo
cálculo, revalida la solicitud pendiente y no escribe/reserva. Las promociones y
negociaciones conservan además los decoradores apply:discounts/apply:special-discounts.
El permiso de revisión nunca concede esos permisos ni permisos clínicos.

## Catálogo

Productos: search, category_id, branch_id, brand, material, color, size, page,
limit, sort_by=name/sale_price y sort_order=asc/desc. PostgreSQL ejecuta ILIKE,
filtros, conteo y página; page=1/limit=20, máximo 100. Desempate estable por id.
Los detalles aceptan branch_id opcional. En el listado, seleccionar sucursal filtra
en SQL los productos con stock disponible mayor que cero en esa sucursal antes
del conteo y la paginación. Se excluyen los que no tienen inventario o solo tienen
unidades reservadas/defectuosas. Los productos sin control de stock se mantienen
porque no tienen existencias físicas que asignar a una sucursal. La disponibilidad
devuelta también se acota a la sucursal seleccionada.

Solo productos activos. Cada producto devuelve id/nombre, categoría, descripción,
marca/material/color/tamaño, image_url, sale_price normal, requires_prescription
y availability por sucursal: branch_id/branch_name/available. Available es booleano
según unidades disponibles >0; ausencia de fila implica false. Para productos sin
control de stock es null, sin inventar existencias. No devuelve cantidades,
costos, márgenes, políticas, mínimos, reservas, defectos ni movimientos.

Promociones usa el servicio existente y vigencia SQL: activa e inicio <= ahora < fin.
Acepta search/page/limit/sort_by=name/starts_at/ends_at/sort_order. Devuelve solo
id/name/description/starts_at/ends_at; no ofrece precios promocionales, porcentajes
seleccionables ni elegibilidad automática por producto. Categorías/sucursales son
los catálogos pequeños de referencia existentes. Los listados paginados devuelven
items y pagination(page,limit,total,total_pages); importes son cadenas decimales.

## Pertenencia e historiales

Todos los endpoints /me resuelven sub validado → users.auth0_sub → customers.user_id.
Sin asociación: 403. No sincronizan/vinculan por correo, nombre o teléfono. La
sincronización local de identidad al iniciar sesión permanece intacta.
customer_id enviado en filtros nunca sustituye ese contexto. En POST se rechaza.

Las consultas individuales y listas aplican customer_id en SQL. Un identificador
ajeno o inexistente responde el mismo 404, sin datos de terceros. La respuesta
privada es una proyección explícita incluso si el token también tiene read:costs.

Graduaciones: fecha, origen, profesional externo, las diez medidas existentes y
order_ids propios relacionados. Lista con date_from/date_to inclusivos, origin,
page/limit y orden cronológico prescribed_at asc/desc; reutiliza validación y
repositorio clínico con filtro obligatorio de cliente. No ofrece escrituras ni
expiración automática. El detalle del pedido incluye únicamente sus medidas propias.

Pedidos: search, branch_id, status, starts_at/ends_at ISO con zona (fin exclusivo),
page/limit/sort_by=id/created_at/estimated_delivery_date/sort_order. Reutiliza
consultas/importes comerciales. Lista: id, sucursal, tipo/origen/estado, registro,
entrega estimada/efectiva, subtotal/descuento/total, pagado/reembolsado/neto/saldo y
porcentaje pagado. CANCELLED/REJECTED tienen saldo exigible cero.
Detalle añade productos activos del pedido, cantidades, precios históricos,
características actuales y prescripciones propias. No incluye costos, actor/razón
administrativa del descuento, identidad del creador, teléfonos de terceros o reservas.
El modelo no guarda snapshots de nombres/características: se identifica esa limitación.

## Enviar una solicitud

```json
{"branch_id": 1, "items": [{"product_id": 10, "quantity": 2, "prescription_id": null}]}
```

IDs ilustrativos del contrato, no credenciales ni datos definitivos inicializados.
Únicamente branch_id/items son editables. Los detalles admiten product_id/quantity/
prescription_id; no precios, costos, identidades o estados. Se valida producto activo,
cantidad entera positiva, sucursal y prescripción propia, reutilizando RN-12.

El backend obtiene precios/costos y tipo DIRECT/CUSTOM desde productos; determina
customer_id/created_by_id desde la identidad. Guarda ONLINE/PENDING_REVIEW, descuento
cero, promotion_id/discount_reason/discount_applied_by_id NULL. Sin inventario,
pagos, reembolsos ni fabricación. Responde 201 con la misma proyección privada.

La reutilización de un pedido es una referencia del frontend obtenida por GET
propio. Reconsulta los productos activos/precios normales y deja modificar cantidades.
No copia registros históricos, pagos, descuentos, estados o movimientos.

## Revisión comercial

accept admite branch_id, customer_id original, estimated_delivery_date, items y
discount; el cuerpo vacío conserva sucursal/detalles y selecciona ningún descuento.
No puede cambiar de cliente. Los detalles pueden conservar id propio o añadir
productos sin id. Reutiliza el contrato comercial de pedidos para NONE/PROMOTION/
NEGOTIATED. La cotización recibe esos campos; el id de la URL prevalece.

La aceptación bloquea el pedido ONLINE/PENDING_REVIEW, revalida productos,
prescripciones, precios/costos vigentes, política de anticipo y descuento autorizado,
actualiza los detalles y pasa a REGISTERED. Reserva mediante el servicio existente
con bloqueos de inventario y una sola transacción. No confirma automáticamente por
el solo envío/aceptación ni inicia fabricación. El porcentaje aceptado permanece
histórico para el flujo posterior de pagos. Un fallo revierte todos los cambios.

reject acepta únicamente {} y pasa a REJECTED bajo bloqueo. Conserva los detalles y
no crea movimientos ni pagos. Segunda aceptación/rechazo y operación concurrente
perdedora: 409. El seguimiento propio refleja el resultado sin notificaciones nuevas.

Estados HTTP existentes: 200/201; 400 contrato/filtros, 401 sin token/vencido,
403 permiso/asociación ausente o alcance de descuento, 404 recurso inexistente/ajeno,
409 estado/stock/concurrencia y 422 regla comercial. No existe idempotencia durable
de creación ONLINE ante reenvíos HTTP; la UI bloquea el envío simultáneo, sin añadir
campos/tablas para inventar un contrato de reintentos.
