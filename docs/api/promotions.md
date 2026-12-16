# API de promociones — HU-11

[SPEC-004](../specs/SPEC-004-promotion-management.md).
Backend Flask. Todas las operaciones requieren el mismo Access Token de Auth0
que usan las otras API, con `Authorization: Bearer <access_token>`.
La autorización de operaciones se comprueba mediante el requires_auth existente;
los servicios no reciben permisos ni deciden accesos por nombres de roles.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/promotions | read:promotions |
| GET | /api/promotions/{id} | read:promotions |
| POST | /api/promotions | create:promotions |
| PUT | /api/promotions/{id} | update:promotions |
| PATCH | /api/promotions/{id}/status | update:promotions |

No hay DELETE, endpoint público ni operación HTTP de aplicación a pedidos.

## Registro y edición

```json
{
  "name": "Promoción navideña",
  "discount_type": "PERCENTAGE",
  "discount_value": "10.00",
  "starts_at": "2026-12-15T00:00:00-04:00",
  "ends_at": "2027-01-01T00:00:00-04:00",
  "is_active": true
}
```

POST devuelve 201 y PUT devuelve 200. Ambos entregan el objeto completo:

```json
{
  "id": 1,
  "name": "Promoción navideña",
  "discount_type": "PERCENTAGE",
  "discount_value": "10.00",
  "starts_at": "2026-12-15T04:00:00Z",
  "ends_at": "2027-01-01T04:00:00Z",
  "is_active": true,
  "created_by_id": 1,
  "is_current": true
}
```

El ejemplo de is_current presupone un instante de consulta dentro del período.
Se calcula al responder; no es una columna ni se puede enviar como dato editable.
Los importes se serializan como cadenas de dos decimales y las fechas como ISO
8601 UTC. Los identificadores del ejemplo son ilustrativos, no datos precargados.

El servicio valida nombre obligatorio hasta 150 caracteres, tipo PERCENTAGE o
FIXED, valor positivo y finito, porcentaje hasta 100, fechas con zona horaria y
fin posterior al inicio. Se admiten nombres repetidos y períodos superpuestos.
El valor mínimo representable positivo es 0.01 por DECIMAL(12,2). No se aceptan
booleanos como importes ni cadenas como indicadores booleanos.

is_active es true por defecto al registrar. PUT conserva los campos omitidos y
valida el conjunto resultante antes de asignarlo. id y created_by_id son
inmutables; campos desconocidos se rechazan con 400. El creador se obtiene del
sub autenticado y la identidad local existente, reutilizando su sincronización
con Auth0 si todavía no existe. El servicio comprueba la existencia de users.

PATCH recibe exclusivamente `{"is_active": false}` o true y devuelve la promoción.
Habilitar una promoción futura o expirada no la convierte en vigente.

## Listado y consulta comercial

| Parámetro | Valores y comportamiento |
|---|---|
| search | Nombre parcial, sin distinguir mayúsculas; % y _ literales |
| page | Entero positivo, predeterminado 1, máximo técnico de nueve dígitos |
| limit | De 1 a 100; predeterminado 20 |
| sort_by | name, starts_at, ends_at; predeterminado name |
| sort_order | asc o desc; predeterminado asc, id como desempate |
| discount_type | PERCENTAGE o FIXED; omitido consulta ambos |
| is_active | true o false; omitido no filtra habilitación |
| is_current | true o false; vigencia efectiva, no solo habilitación |

```json
{"items": [], "pagination": {"page": 1, "limit": 20, "total": 0, "total_pages": 0}}
```

Los usuarios con create:promotions o update:promotions pueden consultar todos
los períodos y habilitaciones, siempre que también tengan read:promotions.
Los lectores comerciales sin permisos de gestión reciben solo vigentes: enviar
is_current=false no amplía ese alcance. Un filtro contradictorio como
is_active=false devuelve una lista vacía. El detalle de una no vigente devuelve
404 para ese lector. No se duplican rutas por rol.

Los filtros, COUNT, ORDER BY y LIMIT/OFFSET se ejecutan en PostgreSQL. La consulta
captura una referencia UTC y la reutiliza al serializar la página. No recorre
todo el catálogo en Python ni modifica las promociones que expiran.

## Vigencia y cálculo reutilizable

Vigente si `is_active` y `starts_at <= instante < ends_at`.
Las funciones de `services/promotion_rules.py` se pueden usar posteriormente
desde pedidos: is_current, calculate_discount y calculate_promotion_discount.
Esta última rechaza promociones futuras, expiradas o deshabilitadas.

El descuento es subtotal × porcentaje / 100, o el importe fijo configurado.
Se limita al subtotal, usa Decimal y ROUND_HALF_UP a dos decimales. El resultado
devuelto es el descuento efectivo; no modifica precios, promociones ni pedidos.
No hay validación de acumulación ni descuentos negociados en este incremento.

## Errores

Se conserva `{"error":{"code":"...","message":"...","fields":{}}}`,
con fields opcional para los errores del formulario.

| HTTP | Situación |
|---|---|
| 400 | Datos, consultas o campos no editables inválidos |
| 401 | Token ausente, inválido o vencido |
| 403 | Permiso ausente, comprobado por el decorador |
| 404 | Promoción inexistente o fuera del alcance de consulta |
| 405 | Método no disponible |
| 503 | Base o claves de autenticación no disponibles |

Los errores de cálculo/vigencia del servicio reutilizable son BusinessRuleError
(422 si una futura ruta los expone mediante el manejador existente).
Evidencias: test_promotions.py, test_promotion_rules.py, pruebas React y prueba
cruzada de ambos ORM. [Resultados](../verification/SPEC-004.md).
