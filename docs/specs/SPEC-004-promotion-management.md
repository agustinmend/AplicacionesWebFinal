# SPEC-004 — Gestión de promociones

## 1. Objetivo

Implementar la gestión de promociones comerciales de Óptica Río, permitiendo configurar descuentos porcentuales o monetarios, establecer su período de vigencia y habilitar o deshabilitar promociones.

Preparar la lógica reutilizable de cálculo y validación de promociones para su posterior integración con los pedidos.

## 2. Historia de usuario

HU-11 — Gestionar promociones.

Antes de comenzar, recuperar mediante GitHub CLI la historia de usuario completa, sus criterios de aceptación, dependencias y definición de terminado.

Revisar RN-02 en REGLAS.md.

En caso de contradicciones entre los documentos, informar antes de implementar el comportamiento afectado.

## 3. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-003: Productos, precios y políticas comerciales.
- Tabla users existente.
- Decorador requires_auth existente.

## 4. Alcance funcional

Implementar:

- Registro de promociones.
- Consulta individual.
- Listado de promociones.
- Actualización de promociones.
- Habilitación y deshabilitación.
- Consulta de promociones vigentes.
- Búsqueda, filtrado, paginación y ordenamiento desde el servidor.
- Cálculo reutilizable de descuentos promocionales.

No implementar eliminación física de promociones.

## 5. Modelo de datos

Crear únicamente la tabla promotions dentro del esquema content.

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK, autogenerado |
| name | VARCHAR(150) | NOT NULL |
| discount_type | VARCHAR(20) | NOT NULL |
| discount_value | DECIMAL(12,2) | Mayor a cero |
| starts_at | TIMESTAMPTZ | NOT NULL |
| ends_at | TIMESTAMPTZ | NOT NULL |
| is_active | BOOLEAN | DEFAULT TRUE |
| created_by_id | BIGINT | FK → users |

Los tipos de descuento serán:

- PERCENTAGE
- FIXED

Django deberá crear la tabla mediante una migración.

Mapear la tabla existente mediante SQLAlchemy.

No crear tablas adicionales de tipos de descuentos, estados, categorías promocionales ni relaciones entre productos y promociones.

No almacenar campos calculados de vigencia.

## 6. Validaciones

Centralizar las validaciones en los servicios.

Validar:

- Nombre obligatorio y máximo de 150 caracteres.
- Tipo de descuento permitido.
- Valor del descuento mayor a cero.
- Porcentaje de descuento no superior a 100.
- Importes monetarios válidos y finitos.
- Fecha de finalización posterior a la fecha de inicio.
- Valores booleanos válidos.
- Existencia de la identidad responsable de registrar la promoción.

El responsable deberá obtenerse del contexto autenticado, nunca del cuerpo de la solicitud.

No exigir nombres únicos para las promociones.

Utilizar Decimal para todos los cálculos monetarios.

## 7. Vigencia de promociones

Una promoción estará vigente cuando:

- is_active sea verdadero.
- La fecha actual sea igual o posterior a starts_at.
- La fecha actual sea anterior a ends_at.

Centralizar esta validación mediante una función o servicio reutilizable.

Utilizar fechas con zona horaria y una referencia temporal consistente.

No utilizar tareas programadas para activar o desactivar promociones automáticamente.

No modificar is_active cuando una promoción expire. La expiración se determinará dinámicamente mediante sus fechas.

Permitir que existan múltiples promociones vigentes simultáneamente.

La prohibición de acumulación se aplicará a los pedidos, no a la existencia simultánea de promociones.

## 8. RN-02 — Cálculo de descuentos

Implementar las modalidades de descuento:

### Descuento porcentual

descuento = subtotal × porcentaje / 100

### Descuento monetario fijo

descuento = importe configurado

El descuento efectivo nunca podrá superar el subtotal del pedido.

El importe resultante no podrá ser negativo.

Utilizar Decimal y el mismo criterio de redondeo monetario establecido en SPEC-003.

Reutilizar el patrón Strategy mediante un diccionario de funciones cuando resulte conveniente.

La lógica de cálculo deberá ser independiente de HTTP y del ORM.

No introducir jerarquías de clases ni interfaces abstractas innecesarias.

Preparar un servicio reutilizable que permita comprobar la vigencia de una promoción y calcular su descuento para un subtotal determinado.

No implementar todavía la aplicación efectiva de promociones sobre pedidos.

## 9. Endpoints

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/promotions | read:promotions |
| GET | /api/promotions/{id} | read:promotions |
| POST | /api/promotions | create:promotions |
| PUT | /api/promotions/{id} | update:promotions |
| PATCH | /api/promotions/{id}/status | update:promotions |

Reutilizar los decoradores requires_auth existentes.

Respetar las convenciones de rutas y respuestas desarrolladas en las especificaciones anteriores.

No implementar un endpoint independiente para cada modalidad de descuento.

## 10. Registro y actualización

Ejemplo de solicitud:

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

El sistema deberá generar el identificador y obtener created_by_id desde el contexto autenticado.

No permitir modificar el identificador ni el responsable original mediante el endpoint de actualización.

La actualización de promociones no deberá modificar retroactivamente los descuentos monetarios registrados en pedidos existentes cuando estos sean implementados.

## 11. Listado de promociones

Reutilizar el contrato de paginación existente.

Admitir:

- search
- page
- limit
- sort_by
- sort_order
- discount_type
- is_active
- is_current

Permitir búsquedas por nombre.

Permitir ordenamiento por nombre, fecha de inicio y fecha de finalización.

Realizar búsqueda, filtrado, paginación y ordenamiento desde PostgreSQL.

El filtro is_current deberá representar la vigencia efectiva de la promoción, considerando sus fechas y habilitación.

Los usuarios que únicamente tengan permisos de consulta comercial deberán recibir promociones vigentes.

Los usuarios con permisos de gestión podrán consultar promociones vigentes, futuras, expiradas y deshabilitadas.

No almacenar estos estados en la base de datos.

## 12. Frontend

Implementar una página de gestión de promociones integrada con la navegación existente.

Mostrar:

- Nombre.
- Tipo de descuento.
- Valor.
- Fecha de inicio.
- Fecha de finalización.
- Vigencia.
- Acciones autorizadas.

Incluir:

- Búsqueda.
- Filtros.
- Paginación.
- Ordenamiento.
- Registro.
- Edición.
- Habilitación y deshabilitación.

Reutilizar un único formulario para registrar y editar promociones.

No crear formularios diferentes para descuentos porcentuales y monetarios.

Mostrar el símbolo de porcentaje o la moneda correspondiente según el tipo seleccionado.

Representar las fechas utilizando la zona horaria correspondiente a la aplicación.

## 13. Consulta de recepción

Permitir consultar las promociones vigentes mediante read:promotions.

No mostrar acciones de creación, edición o deshabilitación a usuarios que carezcan de los permisos correspondientes.

Reutilizar los componentes existentes.

Las restricciones deberán aplicarse también desde los endpoints, no únicamente desde React.

## 14. Experiencia de usuario

Mantener los requisitos transversales de las especificaciones anteriores:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas fallidas.
- Conservación de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización de datos después de modificaciones.
- Protección contra respuestas antiguas de búsquedas.
- Navegación mediante teclado.
- Adaptación a pantallas pequeñas.
- Limpieza de datos privados al cerrar sesión.

No introducir dependencias adicionales sin justificación.

## 15. Pruebas automatizadas

### Gestión de promociones

Verificar:

- Registro exitoso de una promoción porcentual.
- Registro exitoso de una promoción monetaria.
- Consulta individual.
- Actualización.
- Habilitación y deshabilitación.
- Promoción inexistente.
- Búsqueda, filtros, paginación y ordenamiento.

### Validaciones

Verificar:

- Rechazo de nombre vacío.
- Rechazo de tipos desconocidos.
- Rechazo de descuentos negativos o iguales a cero.
- Rechazo de porcentajes superiores a 100.
- Rechazo de fechas inconsistentes.
- Imposibilidad de establecer arbitrariamente created_by_id.

### Vigencia

Verificar:

- Promoción vigente.
- Promoción futura.
- Promoción expirada.
- Promoción deshabilitada.
- Comportamiento exacto al alcanzar la fecha de inicio.
- Comportamiento exacto al alcanzar la fecha de finalización.

Utilizar fechas controladas para que las pruebas no dependan del día de ejecución.

### Cálculos de descuento

Verificar los siguientes casos:

| Subtotal | Tipo | Valor | Descuento esperado |
|---:|---|---:|---:|
| 500 | PERCENTAGE | 10 | 50 |
| 500 | PERCENTAGE | 100 | 500 |
| 500 | FIXED | 75 | 75 |
| 100 | FIXED | 150 | 100 |

Verificar también:

- Redondeo monetario.
- Subtotal igual a cero.
- Rechazo de subtotales negativos.
- Imposibilidad de aplicar promociones no vigentes mediante el servicio de aplicación.

### Autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin permiso correspondiente.
- Consulta mediante read:promotions.
- Registro mediante create:promotions.
- Actualización mediante update:promotions.
- Restricción de modificaciones para recepción.
- Restricción de promociones no vigentes para usuarios de consulta comercial.

## 16. Rendimiento

Preparar el módulo para consultar al menos 100.000 promociones.

Ejecutar filtros y paginación directamente en PostgreSQL.

No calcular la vigencia recorriendo todos los registros en memoria.

Crear índices cuando estén justificados.

No generar todavía los datos sintéticos definitivos.

## 17. Trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Matriz de trazabilidad de HU-11.
- Referencias y pruebas relacionadas con RN-02.

Distinguir entre las partes implementadas de RN-02 y aquellas pendientes de HU-17.

No modificar el significado de las reglas de negocio aprobadas.

## 18. Fuera de alcance

- Aplicación de promociones a pedidos.
- Descuentos negociados.
- Acumulación de descuentos en pedidos.
- Límites comerciales de recepción.
- Promociones exclusivas para productos particulares.
- Cupones promocionales.
- Tareas programadas.
- Catálogo público.
- Generación masiva definitiva de datos.

## 19. Criterios de aceptación

- [ ] CA-01: La tabla promotions se crea mediante una migración de Django.
- [ ] CA-02: Se pueden registrar, consultar y actualizar promociones.
- [ ] CA-03: Se pueden habilitar y deshabilitar promociones.
- [ ] CA-04: Se admiten descuentos porcentuales y monetarios.
- [ ] CA-05: Los datos se validan desde los servicios.
- [ ] CA-06: La vigencia se determina utilizando fechas y habilitación.
- [ ] CA-07: Existe una lógica reutilizable de cálculo de descuentos.
- [ ] CA-08: Los cálculos monetarios utilizan Decimal.
- [ ] CA-09: El descuento efectivo no supera el subtotal.
- [ ] CA-10: Los endpoints utilizan los permisos correspondientes.
- [ ] CA-11: Recepción únicamente consulta las promociones vigentes.
- [ ] CA-12: La búsqueda, filtrado y paginación se realizan desde el servidor.
- [ ] CA-13: React cumple los requisitos transversales.
- [ ] CA-14: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-15: Se actualiza la documentación y trazabilidad.
- [ ] CA-16: Se cumplen los criterios vigentes de HU-11.
- [ ] CA-17: Se documenta la integración pendiente de RN-02 con HU-17.

## 20. Definición de terminado

La especificación estará terminada cuando se hayan implementado y verificado las funcionalidades incluidas en su alcance, las migraciones se ejecuten correctamente y las pruebas automatizadas sean satisfactorias.

No marcar RN-02 como completamente implementada mientras falte verificar la prohibición de acumulación de descuentos en pedidos.

No realizar commits, push, Pull Requests ni cierres de issues sin autorización.