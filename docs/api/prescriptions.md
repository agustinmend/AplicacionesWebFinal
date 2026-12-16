# Prescripciones — SPEC-006

Backend Flask; base `/api/prescriptions`. Auth0 valida el Access Token compartido
con Django. Los permisos se verifican exclusivamente con `requires_auth` sobre
el claim `permissions`, sin autorización por nombres de roles.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /api/prescriptions | read:prescriptions | 200, página de historial |
| GET | /api/prescriptions/{id} | read:prescriptions | 200, detalle |
| POST | /api/prescriptions | create:prescriptions | 201, registro creado |

No existen PUT, PATCH ni DELETE. Se conserva cada registro anterior al incorporar
nuevas medidas. No hay endpoints de pedidos ni del portal del cliente.

## Consultar

| Parámetro | Valor predeterminado / validación |
|---|---|
| customer_id, branch_id | Sin filtro; enteros positivos |
| origin | Sin filtro; INTERNAL o EXTERNAL |
| date_from, date_to | Sin filtro; fechas YYYY-MM-DD, extremos incluidos |
| search | Vacío; nombre o teléfono del cliente, sin distinguir mayúsculas |
| page | 1; positivo, máximo nueve dígitos |
| limit | 20; de 1 a 100 |
| sort_by | prescribed_at; también customer_name, origin, id |
| sort_order | desc; asc o desc |

El inicio no puede superar el fin. Un intervalo con la misma fecha consulta ese
día. PostgreSQL aplica filtros, búsqueda escapada, COUNT, ORDER BY y LIMIT/OFFSET.
El desempate por id sigue la dirección solicitada. Las relaciones se cargan junto
a las filas, evitando N+1.

Respuesta de lista: `{ "items": [prescripcion], "pagination": { "page": 1,
"limit": 20, "total": 1, "total_pages": 1 } }`. Una búsqueda sin coincidencias
retorna items vacíos y total_pages 0. No se inventan registros.

## Registrar

Ejemplo ilustrativo con datos de prueba:

```json
{
  "customer_id": 15,
  "branch_id": 1,
  "origin": "EXTERNAL",
  "external_professional": "Profesional externo",
  "prescribed_at": "2026-12-15",
  "right_sphere": "-1.50",
  "right_cylinder": "-0.75",
  "right_axis": 90,
  "right_addition": null,
  "right_pupillary_distance": "31.50",
  "left_sphere": "0",
  "left_cylinder": null,
  "left_axis": 0,
  "left_addition": null,
  "left_pupillary_distance": "32.00"
}
```

INTERNAL usa el mismo contrato y external_professional nulo u omitido. Para
EXTERNAL el profesional es opcional, hasta 150 caracteres; se recortan espacios.
customer_id, branch_id, origin y prescribed_at son obligatorios. El actor local
se obtiene de la identidad Auth0 validada, sincronizada por el mecanismo existente.
El navegador no puede establecer id ni registered_by_id ni campos adicionales.

Cada medición es opcional, pero al menos una debe tener valor. Vacío significa
NULL; cero es una medición válida. Ejes enteros de 0 a 180; distancias pupilares
positivas. Los otros decimales admiten signo, incluido cero. DECIMAL(5,2) permite
hasta 999.99 en valor absoluto. Se rechaza precisión adicional no nula, sin
redondear silenciosamente: 1.005 es inválido; 1.500 se conserva como 1.50.
No se exigen medidas adicionales de un ojo ni fechas recientes no especificadas.

El detalle y el resultado POST contienen los 17 campos de la tabla más
customer_name, customer_phone, branch_name y registered_by_name. Los decimales
se serializan como cadenas de dos posiciones; los ejes como enteros; los nulos
como null. prescribed_at es una fecha sin zona horaria. registered_by_name indica
quién registró; external_professional distingue al emisor externo identificado.
No se exponen sub, correo, tokens ni datos privados de Auth0.

## Errores

Contrato existente: `{"error":{"code":"VALIDATION_ERROR","message":"…",
"fields":{"right_axis":"…"}}}`. fields se incluye cuando corresponde.

- 400: datos, precisión, filtros o campos no editables inválidos.
- 401: falta de Access Token o token inválido, según autenticación compartida.
- 403: token válido sin el permiso del endpoint.
- 404: prescripción, cliente o sucursal inexistente.
- 405: método no implementado.
- 422: prescripción ajena al cliente, desde el servicio preparado para RN-12.

React reutiliza GET /api/customers (`read:customers`) y GET /api/branches
(`read:inventory`) para los selectores. Estos permisos se asignan manualmente a
los usuarios clínicos que utilizarán la pantalla, además de read:prescriptions y,
para registrar, create:prescriptions. No se amplió el contrato de otros módulos.
ADMIN o recepción sin permisos clínicos reciben 403 en la API de prescripciones.
