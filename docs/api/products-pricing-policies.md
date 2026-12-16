# API de productos, precios y políticas comerciales

Implementación de [SPEC-003](../specs/SPEC-003-products-pricing-policies.md).
Todas las rutas pertenecen a Flask y requieren el Access Token compartido:
`Authorization: Bearer <access_token>`. La firma, expiración, audiencia y emisor
se verifican con el decorador existente; los permisos proceden de su claim
`permissions`. No se aceptan roles ni permisos enviados en el cuerpo.

## Endpoints y permisos

| Método | Ruta | Permisos requeridos, todos |
|---|---|---|
| GET | /api/product-categories | read:products |
| GET | /api/products | read:products |
| GET | /api/products/{id} | read:products |
| POST | /api/products | create:products, update:prices |
| PUT | /api/products/{id} | update:products; adicionalmente update:prices si envía cost o sale_price |
| PATCH | /api/products/{id}/status | update:products |
| POST | /api/products/calculate-price | update:prices, read:costs |
| GET | /api/commercial-policies | read:policies |
| PUT | /api/commercial-policies | update:policies |

El alta establece un precio y exige `update:prices`. El cálculo devuelve costos
y ganancias, por lo que también exige `read:costs`. Cualquier respuesta de
producto omite `cost` sin ese permiso, incluso al crear, editar o cambiar estado.
Los precios no se pueden filtrar ni ordenar por costos internos.

No hay eliminación física, escritura de categorías ni alta/eliminación de políticas.
Un acceso no autenticado responde 401; un permiso ausente, 403.

## Categorías y listado

Las categorías se devuelven como una lista de objetos `id`, `name`, `description`.
El listado de productos acepta:

| Parámetro | Contrato |
|---|---|
| search | Coincidencia parcial sin distinguir mayúsculas en nombre, marca o material; % y _ se interpretan literalmente |
| page | Entero positivo, predeterminado 1; máximo técnico de nueve dígitos |
| limit | Entero de 1 a 100, predeterminado 20 |
| sort_by | name, sale_price o updated_at; predeterminado name |
| sort_order | asc o desc; predeterminado asc; desempate estable por id |
| category_id | Identificador positivo opcional |
| is_active | true o false; omitido consulta ambos estados para gestores |

`create:products` o `update:products` permiten consultar inactivos. Los lectores
sin esos permisos reciben únicamente activos, incluso si solicitan
`is_active=false`; un detalle inactivo responde 404 para ellos.
La búsqueda, conteo, filtros, orden y LIMIT/OFFSET se ejecutan en PostgreSQL.

```json
{
  "items": [],
  "pagination": {"page": 1, "limit": 20, "total": 0, "total_pages": 0}
}
```

Cada producto incluye los campos aprobados del modelo y `category_name` para
presentación. `cost` aparece solo con `read:costs`. Los importes son cadenas con
dos decimales; las fechas usan ISO 8601 UTC. No hay campos de existencias ni
ganancias en el contrato de productos.

## Alta, edición y estado

Ejemplo mínimo de alta, sustituyendo category_id por una categoría existente:

```json
{"category_id": 1, "name": "Montura", "cost": "200.00", "sale_price": "260.00", "tracks_stock": true}
```

Devuelve 201 y el producto. La edición devuelve 200 y acepta los campos
editables presentes, conservando los omitidos. Los campos opcionales de texto
vacíos se normalizan a NULL. Las características no son obligatorias para tipos
de producto que no las necesitan. No se exige nombre único.

`requires_prescription` y `requires_manufacturing` inician en false; `is_active`
inicia en true. `tracks_stock` es obligatorio en el alta. Los booleanos son
booleanos JSON, no cadenas. Nombre, categoría, longitudes, URL HTTP(S), importes
finitos no negativos y límites de representación se validan en servicios.
Campos desconocidos o de solo lectura se rechazan.

Un editor sin `update:prices` puede cambiar características omitiendo los importes.
Enviar `cost` o `sale_price` sin ese permiso produce 403 y conserva los valores.
Esta autorización se verifica con `@requires_auth("update:prices")` en la función
de API para editar importes. El servicio no recibe indicadores de permisos ni
decide autorizaciones. `only_active` es un filtro de consulta y `include_costs`
controla la serialización según el payload ya validado.
PATCH de estado recibe exclusivamente `{"is_active": false}` o true y devuelve
el producto actualizado; no lo elimina.

## Cálculo sin persistencia — RN-01

```json
{"cost": "200.00", "mode": "percentage", "value": "30"}
```

```json
{"cost": "200.00", "suggested_price": "260.00", "sale_price": "260.00", "estimated_profit": "60.00", "below_cost": false}
```

Modalidades: `percentage`, `fixed_profit` y `manual`. Si se omite `value` en
percentage, se consulta el porcentaje vigente de políticas. `suggested_price`
siempre usa esa política, independientemente de la modalidad elegida.
Los ejemplos suponen el 30 % inicial de demostración, no una decisión de los dueños.

`Decimal` y `ROUND_HALF_UP` redondean a dos decimales. Se rechazan costos o
resultados negativos, valores no finitos y resultados fuera de DECIMAL(12,2).
Una ganancia negativa es admisible si el precio final sigue siendo no negativo.
Precio menor al costo devuelve `below_cost=true`; no bloquea guardar el producto.
La consulta no modifica productos ni políticas y no almacena la estrategia.

## Políticas

GET devuelve id=1, los cuatro parámetros, `updated_by_id` y `updated_at`.
PUT exige los cuatro valores y rechaza campos adicionales:

```json
{"default_markup_percentage": "30.00", "receptionist_sale_limit": "1000.00", "receptionist_max_discount": "20.00", "minimum_deposit_percentage": "50.00"}
```

Markup y descuento deben ser no negativos, el límite de venta positivo y el
anticipo mayor a cero y hasta 100. El responsable se obtiene del `sub` verificado
y de `users`, reutilizando la sincronización existente si todavía no existe.
El navegador no puede elegirlo. Los cambios no actualizan precios del catálogo.
RN-03 y RN-04 solo tienen parámetros disponibles; su aplicación espera pedidos/pagos.

## Errores

Se conserva `{"error":{"code":"...","message":"...","fields":{}}}`.
`fields` es opcional y relaciona los mensajes con campos del formulario.

| HTTP | Situación |
|---|---|
| 400 | Validación de producto, consulta o políticas; cuerpo/campo inválido |
| 401 | Token ausente, inválido o vencido |
| 403 | Falta un permiso o se intenta modificar importes sin autorización |
| 404 | Producto o configuración inexistente; producto inactivo para lector |
| 405 | Método no disponible |
| 422 | Modalidad o valores inválidos en el cálculo RN-01 |
| 503 | Base o proveedor de claves no disponible |

Evidencia: tests Flask `test_products_policies.py`, `test_pricing.py`, tests React
de ambas páginas y `tests/integration/test_shared_token.py`.
