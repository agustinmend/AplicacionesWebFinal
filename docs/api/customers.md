# API de clientes — HU-01

Fuente: [issue #1, HU-01](https://github.com/agustinmend/AplicacionesWebFinal/issues/1)
y [SPEC-002](../specs/SPEC-002-customer-management.md). Backend: Flask.
Base local: http://localhost:8001/api. Todas las rutas requieren el Access Token
de la API compartida en Authorization: Bearer ACCESS_TOKEN.

| Método | Ruta | Permiso | Éxito |
|---|---|---|---|
| GET | /customers | read:customers | 200 |
| GET | /customers/{id} | read:customers | 200 |
| POST | /customers | create:customers | 201 |
| PUT | /customers/{id} | update:customers | 200 |

No existe DELETE. No hay endpoints de clientes en Django: administra la migración.
Se reutiliza requires_auth; no se comprueban nombres de roles en las rutas.

## Registro y actualización

Enviar Content-Type: application/json y únicamente estos campos:

```json
{
  "full_name": "Ana Pérez",
  "phone": "+591 70012345",
  "email": "ana@example.com"
}
```

Nombre y teléfono son obligatorios. Se recortan espacios exteriores, con máximos
de 150 y 20 caracteres respectivamente. El teléfono admite dígitos, espacios,
signos +, -, puntos y paréntesis; debe contener algún dígito. No se exige un
formato exclusivo de Bolivia. El correo es opcional, con formato básico de
dirección y máximo 255 caracteres; vacío o ausente se normaliza a NULL.

PUT reemplaza los tres datos editables; si se omite email se guarda NULL. No
actualiza id, user_id ni created_at. Enviar esos campos o cualquier otro no
admitido devuelve 400, incluso si el valor coincide con el almacenado. No se
vinculan usuarios ni se impone unicidad a nombre, teléfono o correo.

Respuesta individual de registro, consulta y actualización:

```json
{
  "id": 1,
  "full_name": "Ana Pérez",
  "phone": "+591 70012345",
  "email": "ana@example.com",
  "created_at": "2026-12-14T12:00:00Z"
}
```

PostgreSQL genera id y created_at. La fecha se representa en UTC, ISO 8601 con Z.
La respuesta no expone user_id, datos de Auth0 ni la identidad relacionada.

## Consulta paginada

```http
GET /api/customers?search=Pérez&page=1&limit=20&sort_by=full_name&sort_order=asc
```

| Parámetro | Predeterminado | Valores |
|---|---|---|
| search | vacío | Coincidencia parcial de full_name o phone, sin distinguir mayúsculas |
| page | 1 | Entero positivo; valores malformados o excesivos se rechazan |
| limit | 20 | Entero de 1 a 100 |
| sort_by | full_name | id, full_name, created_at |
| sort_order | asc | asc, desc |

Los apellidos se buscan dentro de full_name. Los caracteres %, _ y barra inversa
del término se tratan literalmente. Los valores se envían como parámetros SQL.
Cuando se ordena por nombre o fecha se añade id en la misma dirección para un
orden estable compatible con los índices. Filtro, conteo, ORDER BY, LIMIT y
OFFSET se ejecutan en PostgreSQL; React no ordena ni filtra el conjunto completo.

```json
{
  "items": [],
  "pagination": {"page": 1, "limit": 20, "total": 0, "total_pages": 0}
}
```

Sin coincidencias se devuelve 200 con items vacío. Una página posterior a la
última también devuelve una colección vacía y conserva los totales reales.
El máximo admitido de page tiene nueve dígitos para evitar offsets desmedidos.

## Errores

| HTTP | Situación |
|---|---|
| 400 | Campos o parámetros inválidos; JSON malformado |
| 401 | Access Token ausente, inválido o expirado; incluye WWW-Authenticate: Bearer |
| 403 | Token válido sin el permiso de la operación |
| 404 | Cliente inexistente |
| 405 | Método no implementado, incluido DELETE |
| 500 | Error interno inesperado |
| 503 | Base de datos o proveedor de claves no disponible, según el manejo existente |

Las rutas leen el cuerpo con request.get_json(silent=True). Si no es un objeto,
se usa un diccionario vacío y el servicio informa los campos obligatorios con
400. La validación de datos se realiza en servicios y agrega fields al contrato
de error existente:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Revisa los datos enviados.",
    "fields": {"phone": "El teléfono es obligatorio."}
  }
}
```

Cliente inexistente usa CUSTOMER_NOT_FOUND; los errores de autenticación
conservan UNAUTHORIZED/FORBIDDEN. No se exponen SQL, tokens ni trazas.
