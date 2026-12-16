# Pedidos y descuentos — SPEC-007

Flask es responsable del dominio operativo. Base `/api/orders`; Access Token
Auth0 compartido con Django. `requires_auth` conserva la semántica AND y valida
el claim permissions. No hay asignación local de roles ni permisos por navegador.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /api/orders | read:orders | 200, página |
| GET | /api/orders/{id} | read:orders | 200, detalle |
| POST | /api/orders | create:orders | 201 |
| PUT | /api/orders/{id} | update:orders | 200 |
| POST | /api/orders/quote | create:orders; update:orders cuando incluye order_id | 200, cotización |
| GET | /api/orders/customer-prescriptions | create:orders o update:orders | 200, referencias paginadas |

Para permisos alternativos se invoca un helper decorado con el permiso
correspondiente. Nunca se interpreta `requires_auth(a, b)` como OR.

## Registro y actualización

```json
{
  "customer_id": 15,
  "branch_id": 1,
  "estimated_delivery_date": "2026-12-22",
  "items": [
    {"product_id": 10, "quantity": 1, "prescription_id": null},
    {"product_id": 25, "quantity": 2, "prescription_id": 8}
  ],
  "discount": {"mode": "PROMOTION", "promotion_id": 3}
}
```

Es un ejemplo ilustrativo; los identificadores deben existir. El servicio valida
cliente, sucursal, productos activos, cantidades y prescripciones. Debe existir
al menos un detalle con cantidad positiva. Esfera/medidas clínicas no forman
parte de este contrato.

Otros descuentos: `{"mode":"NONE"}` o
`{"mode":"NEGOTIATED","amount":"20.00","reason":"Acuerdo con el cliente"}`.
Los campos de modalidades distintas no se pueden combinar. Se admite una sola
promoción. El monto negociado debe ser positivo y no superar el subtotal.

PUT utiliza el formulario completo, con discount explícito para evitar retirar
silenciosamente un descuento. Los detalles existentes envían también `id`.
Su product_id no puede cambiar: para otro producto se retira el anterior y se
agrega un detalle sin id. Los omitidos permanecen con quantity=0 y sus movimientos
históricos; también se admite cero explícito para retirar existentes. Los nuevos
requieren quantity>0. No se puede dejar el pedido sin detalles activos.

El backend obtiene precios/costos del catálogo para detalles nuevos. Los
existentes conservan sus precios/costos históricos, incluso al cambiar cantidad.
El servicio determina DIRECT/CUSTOM según requires_manufacturing, con independencia
de requires_prescription. El origen se establece en IN_STORE y el estado inicial
en REGISTERED. El responsable proviene de la identidad autenticada.

Se rechazan campos adicionales: precios, costos, estados, totales, origen,
porcentaje de anticipo, creador y cualquier permiso enviado por el navegador.
El formulario no permite editar created_at, manufacturing_cost o delivered_at.
La fecha estimada es DATE opcional, sin inventar un plazo de entrega obligatorio.

## Descuentos y permisos adicionales

PROMOTION requiere apply:discounts y vigencia comprobada por promotion_rules.
Su importe se calcula en el servidor y no está sometido a los límites de
negociación de recepción. El descuento efectivo no supera el subtotal.

NEGOTIATED requiere apply:discounts o apply:special-discounts, adicionales al
permiso de crear/editar. El alcance estándar usa receptionist_sale_limit y
receptionist_max_discount del servicio de políticas: subtotal estrictamente
inferior al límite y descuento menor o igual al máximo. Fuera de esos límites
se requiere un usuario autenticado con apply:special-discounts. No hay solicitudes
de aprobación ni un campo para indicar otro administrador como responsable.

Sin permisos de descuento se pueden registrar pedidos NONE. Las lecturas
conservan el importe guardado aunque cambie la promoción; las ediciones revalidan
vigencia, límites y subtotal. Una condición inválida rechaza toda la operación.

## Listado

Contrato `{items: [...], pagination: {page, limit, total, total_pages}}` existente.
Parámetros:

| Parámetro | Valores |
|---|---|
| search | Identificador como texto, nombre o teléfono; búsqueda escapada |
| customer_id, branch_id | Enteros positivos opcionales |
| status | Cualquiera de los ocho estados aprobados |
| order_type | DIRECT, CUSTOM |
| origin | IN_STORE, ONLINE; este incremento no registra ONLINE |
| starts_at, ends_at | ISO 8601 con zona; inicio incluido y fin excluido |
| page, limit | 1 y 20 predeterminados; limit máximo 100 |
| sort_by | created_at predeterminado; id, estimated_delivery_date |
| sort_order | desc predeterminado; asc o desc |

El fin debe ser posterior al inicio. El orden desempata por id y coloca las
fechas estimadas nulas al final. COUNT, filtros y paginación se ejecutan en SQL.
El listado carga una página de detalles con selectinload: tres SELECT sin N+1.
No se calcula el listado descargando todos los pedidos.

La respuesta incluye cliente, sucursal, tipo, origen, estado, fecha, entrega
estimada, descuento y responsable, porcentaje histórico, subtotal, total y
minimum_deposit. SPEC-008 lo calcula con el porcentaje histórico para ambos tipos;
DIRECT requiere pago completo para finalizar. Se agregan paid_amount,
refunded_amount, net_paid_amount, pending_amount y paid_percentage.

El detalle agrega created_by_name e items. Cada item expone id, product_id,
product_name, quantity, prescription_id, unit_price, line_total y el indicador
requires_prescription necesario para el formulario. Se muestran los retirados
con cantidad cero, fuera del subtotal activo.

unit_cost y manufacturing_cost solo se serializan con read:costs. No se exponen
ganancias, medidas clínicas, datos privados de Auth0 ni pagos ficticios. Todos los
importes son cadenas con dos posiciones decimales. El historial de pagos se consulta
separadamente con read:payments; ver [contrato SPEC-008](payments-manufacturing-delivery.md).

## Cotización y selección de prescripciones

POST /quote usa el mismo cuerpo; para editar agrega order_id y los id de detalles.
Reutiliza la preparación, validaciones y cálculos del registro/edición. No guarda
pedidos ni movimientos y no reserva stock. La disponibilidad se comprueba otra
vez bajo bloqueo al guardar. El presupuesto no garantiza existencias futuras.

GET /customer-prescriptions requiere customer_id, page y limit opcionales.
Su única proyección por fila es `{id, prescribed_at, origin}`, ordenada por fecha
descendente e id. No devuelve mediciones ni habilita el historial clínico general.
Las rutas clínicas de SPEC-006 siguen requiriendo read:prescriptions. El servicio
comprueba nuevamente la pertenencia al guardar, independientemente del selector.

## Errores y catálogos React

Formato existente `{"error":{"code":"…","message":"…","fields":{...}}}`.
400: contrato/filtros/importes inválidos; 401: token ausente/inválido; 403:
permisos insuficientes o límite de negociación que requiere autorización especial;
404: recurso inexistente; 409: stock/estado incompatibles; 422: regla incumplida,
prescripción ajena o promoción no vigente. Los fallos revierten pedido y reservas.

React reutiliza read:customers, read:products y read:inventory para buscar
clientes/productos y sucursales; read:promotions para seleccionar promociones.
Estas consultas siguen paginadas en servidor. Configurar los permisos manualmente
en Auth0 y renovar el token. read:costs solo corresponde a quienes estén autorizados.
No se cambiaron permisos externos ni variables de entorno.

## Integración de cancelaciones y reembolsos

[SPEC-009](cancellations-refunds.md) incorpora las operaciones específicas cancel,
cancellation-preview, refund-summary y refunds. No amplía PUT con un estado arbitrario.
Las consultas conservan total/precios históricos y devuelven pending_amount cero
para CANCELLED. El historial separado distingue PAYMENT/REFUND con read:payments.
