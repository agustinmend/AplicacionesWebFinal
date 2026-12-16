# SPEC-002 — Gestión de clientes

## 1. Objetivo

Implementar el registro, consulta, búsqueda y actualización de clientes de Óptica Río, respetando la arquitectura por capas, el modelo de datos aprobado y el mecanismo de autenticación y autorización implementado anteriormente.

## 2. Historia de usuario

HU-01 — Gestionar clientes.

Antes de comenzar la implementación, consultar mediante GitHub CLI el issue correspondiente a HU-01 y revisar su descripción completa, criterios de aceptación, fuentes y definición de terminado.

GitHub será la fuente de verdad de la historia de usuario.

## 3. Dependencias

- SPEC-000: infraestructura base.
- SPEC-001: autenticación y autorización.
- HU-71: inicio y cierre de sesión.
- Mecanismo de autorización de HU-73.
- Tabla users existente.

## 4. Alcance funcional

Implementar:

- Registro de clientes.
- Consulta de clientes.
- Consulta individual de clientes.
- Búsqueda por nombre, apellido o teléfono.
- Actualización de datos personales y de contacto.
- Paginación y ordenamiento desde el servidor.
- Autorización mediante permisos de Auth0.
- Interfaz React para gestionar clientes.

No implementar eliminación de clientes.

## 5. Modelo de datos

Crear únicamente la tabla customers.

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK, autogenerado |
| user_id | BIGINT | FK → users, UNIQUE, NULL |
| full_name | VARCHAR(150) | NOT NULL |
| phone | VARCHAR(20) | NOT NULL |
| email | VARCHAR(255) | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

### Relaciones

Un cliente podrá estar vinculado opcionalmente con una identidad de la tabla users.

Una identidad podrá estar vinculada como máximo con un cliente.

Un cliente podrá existir sin tener una cuenta de acceso a la aplicación.

### Persistencia

- Django deberá crear la tabla mediante una migración.
- La tabla deberá pertenecer al esquema content.
- Flask deberá mapear la tabla existente mediante SQLAlchemy.
- No utilizar db.create_all(), Alembic ni Flask-Migrate.
- No modificar innecesariamente la tabla users.
- No crear tablas adicionales.

## 6. Vinculación con usuarios

Durante esta especificación, los clientes registrados por recepción tendrán user_id nulo.

No implementar todavía una interfaz para vincular clientes con cuentas de Auth0.

No vincular automáticamente clientes y usuarios mediante coincidencias de correo electrónico, nombre o teléfono.

No permitir modificar user_id mediante los endpoints de registro o actualización de clientes.

La vinculación segura con cuentas del portal se resolverá en la especificación correspondiente al acceso de clientes a sus recursos propios.

## 7. Arquitectura del backend

Implementar la funcionalidad en Flask respetando la estructura existente.

### Capa de presentación

Responsabilidades:

- Definir los endpoints.
- Leer los parámetros de las solicitudes.
- Aplicar los decoradores de autorización.
- Invocar los servicios correspondientes.
- Devolver las respuestas HTTP.

No acceder directamente al ORM.

### Capa de servicios

Responsabilidades:

- Validar los datos de entrada.
- Normalizar los valores recibidos.
- Ejecutar los casos de uso de clientes.
- Coordinar las operaciones de persistencia.
- Generar las excepciones correspondientes.

No depender de request, jsonify ni objetos HTTP.

### Capa de repositorios

Responsabilidades:

- Registrar clientes.
- Consultar clientes por identificador.
- Actualizar clientes.
- Buscar y paginar registros.
- Ejecutar consultas mediante SQLAlchemy.

No implementar reglas de negocio.

### Modelos

Definir el mapeo SQLAlchemy de customers y su relación con users.

Respetar la organización y convenciones de código establecidas en las especificaciones anteriores.

No incorporar abstracciones genéricas, repositorios base ni patrones adicionales que no aporten una utilidad concreta.

## 8. Endpoints

Implementar los siguientes endpoints en Flask:

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/customers | read:customers |
| GET | /api/customers/{id} | read:customers |
| POST | /api/customers | create:customers |
| PUT | /api/customers/{id} | update:customers |

Utilizar el decorador personalizado existente.

Ejemplo:

```python
@requires_auth("read:customers")
```

```python
@requires_auth("create:customers")
```

```python
@requires_auth("update:customers")
```

No repetir la validación JWT ni implementar verificaciones locales de roles dentro de los endpoints.

## 9. Registro de clientes

POST /api/customers

### Solicitud

```json
{
  "full_name": "Juan Pérez",
  "phone": "70012345",
  "email": "juan@example.com"
}
```

El correo electrónico será opcional.

### Respuesta

HTTP 201 Created.

```json
{
  "id": 1,
  "full_name": "Juan Pérez",
  "phone": "70012345",
  "email": "juan@example.com",
  "created_at": "2026-12-14T12:00:00Z"
}
```

El identificador y la fecha de creación serán generados por el sistema.

No permitir que el consumidor establezca directamente id, user_id o created_at.

## 10. Consulta individual

GET /api/customers/{id}

Devolver la información del cliente correspondiente.

Responder HTTP 404 cuando el cliente no exista.

No devolver tokens, información de Auth0 ni datos privados de la identidad asociada.

## 11. Consulta y búsqueda de clientes

GET /api/customers

Admitir los siguientes parámetros:

| Parámetro | Descripción | Valor predeterminado |
|---|---|---|
| search | Búsqueda por nombre, apellido o teléfono | Vacío |
| page | Número de página | 1 |
| limit | Cantidad de resultados por página | 20 |
| sort_by | Campo de ordenamiento | full_name |
| sort_order | Dirección de ordenamiento | asc |

Ejemplo:

```http
GET /api/customers?search=perez&page=1&limit=20&sort_by=full_name&sort_order=asc
```

### Respuesta esperada

```json
{
  "items": [
    {
      "id": 1,
      "full_name": "Juan Pérez",
      "phone": "70012345",
      "email": "juan@example.com",
      "created_at": "2026-12-14T12:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 1,
    "total_pages": 1
  }
}
```

Si el proyecto ya cuenta con un contrato general de paginación, reutilizarlo en lugar de introducir uno incompatible.

### Requisitos de consulta

- Realizar búsqueda, ordenamiento y paginación directamente en PostgreSQL.
- Buscar coincidencias parciales por nombre completo o teléfono.
- Realizar búsquedas de texto sin distinguir mayúsculas y minúsculas.
- Permitir buscar apellidos mediante el campo full_name.
- Validar los parámetros de paginación.
- Limitar el tamaño máximo de página a 100 registros.
- Permitir ordenar por id, full_name y created_at.
- Rechazar campos de ordenamiento no permitidos.
- Garantizar un orden estable mediante id como criterio secundario cuando corresponda.
- No cargar todos los clientes en memoria para aplicar filtros posteriormente.
- Devolver una colección vacía cuando no existan resultados.

## 12. Actualización de clientes

PUT /api/customers/{id}

### Solicitud

```json
{
  "full_name": "Juan Carlos Pérez",
  "phone": "70054321",
  "email": "juan@example.com"
}
```

Permitir actualizar únicamente:

- full_name
- phone
- email

Conservar el identificador, la fecha de creación y la relación existente con users.

Devolver HTTP 200 cuando se complete correctamente la actualización.

Devolver HTTP 404 cuando el cliente no exista.

## 13. Validaciones

Centralizar las validaciones en los servicios.

### Nombre completo

- Obligatorio.
- No permitir valores vacíos.
- Eliminar espacios innecesarios al inicio y final.
- Máximo de 150 caracteres.

### Teléfono

- Obligatorio.
- No permitir valores vacíos.
- Máximo de 20 caracteres.
- Admitir números y caracteres habituales de formatos telefónicos.

No imponer un formato exclusivamente boliviano si no existe una regla de negocio que lo exija.

### Correo electrónico

- Opcional.
- Validar su formato cuando se proporcione.
- Máximo de 255 caracteres.
- Normalizar los valores vacíos como nulos.

No imponer unicidad sobre el correo electrónico, nombre o teléfono.

No rechazar clientes únicamente por compartir un apellido, correo o teléfono con otro cliente.

Estas validaciones corresponden a integridad de datos y no se contabilizarán como nuevas reglas de negocio.

## 14. Manejo de errores

Reutilizar el mecanismo centralizado de errores existente.

| Código HTTP | Situación |
|---|---|
| 400 | Datos o parámetros inválidos |
| 401 | Token ausente o inválido |
| 403 | Permiso insuficiente |
| 404 | Cliente inexistente |
| 500 | Error interno inesperado |

Mantener el contrato de errores establecido en las especificaciones anteriores.

Cuando existan errores de validación asociados a campos, proporcionar información suficiente para que React pueda identificarlos.

No exponer trazas, consultas SQL ni información sensible.

## 15. Frontend React

Implementar una página de gestión de clientes integrada con la navegación existente.

Reutilizar los clientes HTTP autenticados y los mecanismos de protección de rutas implementados en SPEC-001.

### Listado de clientes

Mostrar:

- Nombre completo.
- Teléfono.
- Correo electrónico.
- Acciones autorizadas.

Incluir:

- Campo de búsqueda.
- Paginación.
- Ordenamiento.
- Acción para registrar un cliente cuando exista el permiso correspondiente.
- Acción para editar cuando exista el permiso correspondiente.

### Formulario

Reutilizar un mismo componente para registrar y editar clientes.

Campos:

- Nombre completo.
- Teléfono.
- Correo electrónico.

Mostrar mensajes de validación claros.

No duplicar formularios con las mismas responsabilidades.

## 16. Comportamiento de la interfaz

La interfaz deberá:

- Mostrar un estado de carga durante las consultas.
- Mostrar un mensaje cuando no existan clientes.
- Mostrar un mensaje cuando una búsqueda no tenga resultados.
- Mostrar los errores de conexión.
- Permitir reintentar las consultas.
- Conservar los datos introducidos cuando falle un formulario.
- Impedir envíos simultáneos del mismo formulario.
- Actualizar el listado después de registrar o modificar un cliente.
- Evitar recargar toda la página.
- Reiniciar la paginación al cambiar la búsqueda.
- Evitar que respuestas antiguas sobrescriban resultados de búsquedas más recientes.
- Permitir navegación mediante teclado.
- Adaptarse a pantallas pequeñas.

Utilizar debounce en el campo de búsqueda y cancelar o ignorar solicitudes anteriores cuando corresponda.

No introducir bibliotecas adicionales si el comportamiento puede implementarse de manera sencilla con las herramientas existentes.

## 17. Autorización en React

Mostrar las acciones de registro y actualización únicamente cuando el usuario tenga el permiso correspondiente.

Los usuarios con read:customers podrán consultar el listado sin disponer de permisos de modificación.

No permitir que un usuario CUSTOMER acceda al listado general de clientes.

La ocultación de botones no sustituye la autorización del backend.

No introducir una segunda asignación local de roles y permisos.

## 18. Rendimiento

La funcionalidad deberá estar preparada para consultar al menos 100.000 registros de clientes.

- Utilizar paginación desde el servidor.
- Evitar consultas innecesarias.
- Crear índices cuando exista una necesidad concreta.
- Evitar consultas N+1.
- No devolver información ajena a la funcionalidad.
- Evaluar el comportamiento de las consultas de búsqueda.

No generar todavía los 100.000 clientes definitivos.

La generación masiva y coherente de datos se realizará en una especificación transversal posterior.

## 19. Pruebas automatizadas

Implementar pruebas que cubran como mínimo:

### Registro

- Registro exitoso con todos los campos.
- Registro exitoso sin correo electrónico.
- Rechazo de nombre vacío.
- Rechazo de teléfono vacío.
- Rechazo de correo inválido.
- Rechazo de valores que excedan las longitudes permitidas.

### Consulta

- Consulta de clientes existentes.
- Consulta individual exitosa.
- Cliente inexistente.
- Listado vacío.
- Búsqueda por nombre.
- Búsqueda por apellido.
- Búsqueda por teléfono.
- Búsqueda sin distinguir mayúsculas y minúsculas.
- Paginación.
- Ordenamiento.
- Parámetros inválidos.

### Actualización

- Actualización exitosa.
- Actualización de cliente inexistente.
- Rechazo de datos inválidos.
- Conservación de los datos originales cuando falle la actualización.
- Imposibilidad de modificar la relación user_id.

### Autorización

- Rechazo de solicitudes sin token.
- Consulta permitida con read:customers.
- Registro permitido con create:customers.
- Actualización permitida con update:customers.
- Rechazo de operaciones cuando falte el permiso correspondiente.
- Imposibilidad de acceder al listado general utilizando únicamente los permisos del rol CUSTOMER.

Reutilizar los mecanismos de prueba de autenticación desarrollados en SPEC-001.

No depender de cuentas reales de Auth0 para ejecutar las pruebas automatizadas.

## 20. Documentación y trazabilidad

Actualizar:

- Contrato de la API.
- Modelo de datos documentado.
- Matriz de trazabilidad de HU-01.
- Instrucciones de pruebas cuando corresponda.

Relacionar los criterios de aceptación con sus endpoints y pruebas automatizadas.

No modificar las reglas de negocio existentes.

HU-01 no introduce reglas de negocio nuevas.

## 21. Fuera de alcance

- Eliminación de clientes.
- CRUD de usuarios.
- Creación de cuentas de Auth0.
- Vinculación automática de identidades.
- Gestión de prescripciones.
- Historial clínico.
- Historial comercial.
- Pedidos y ventas.
- Generación masiva definitiva de datos.
- Nuevas funcionalidades administrativas.

## 22. Criterios de aceptación

- [ ] CA-01: Django crea la tabla customers mediante una migración.
- [ ] CA-02: Flask utiliza la tabla mediante SQLAlchemy.
- [ ] CA-03: Se pueden registrar clientes.
- [ ] CA-04: Se pueden consultar clientes.
- [ ] CA-05: Se pueden buscar clientes por nombre, apellido o teléfono.
- [ ] CA-06: La paginación y ordenamiento se ejecutan desde el servidor.
- [ ] CA-07: Se pueden actualizar clientes existentes.
- [ ] CA-08: Los datos son validados desde los servicios.
- [ ] CA-09: Los endpoints utilizan requires_auth con sus permisos correspondientes.
- [ ] CA-10: Los usuarios sin permisos reciben HTTP 403.
- [ ] CA-11: React conserva los datos del formulario ante errores.
- [ ] CA-12: React contempla estados de carga, error y resultados vacíos.
- [ ] CA-13: Los cambios se reflejan en el listado sin recargar toda la aplicación.
- [ ] CA-14: Las búsquedas antiguas no sobrescriben resultados más recientes.
- [ ] CA-15: Se respeta la arquitectura por capas.
- [ ] CA-16: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-17: Se cumplen los criterios vigentes de HU-01.
- [ ] CA-18: La documentación y trazabilidad están actualizadas.

## 23. Definición de terminado

La implementación estará terminada cuando los criterios de HU-01 y SPEC-002 hayan sido verificados, las migraciones funcionen correctamente, las pruebas automatizadas sean satisfactorias y la interfaz pueda utilizarse desde Docker Compose.

No implementar funcionalidades ajenas al alcance de esta especificación.

No realizar commits, push, Pull Requests ni cierres de issues sin autorización.