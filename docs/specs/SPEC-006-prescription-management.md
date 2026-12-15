# SPEC-006 — Gestión de prescripciones

## 1. Objetivo

Implementar el registro y consulta de prescripciones internas y externas de los clientes de Óptica Río, permitiendo conservar sus graduaciones y consultar las medidas utilizadas en futuras operaciones comerciales.

La implementación deberá respetar el modelo de datos aprobado, la arquitectura por capas y los mecanismos existentes de autenticación y autorización.

## 2. Historias de usuario

- HU-32: Consultar historial de graduaciones.
- HU-33: Registrar prescripciones internas.
- HU-37: Registrar prescripciones externas.

Antes de implementar, recuperar las tres historias mediante GitHub CLI y revisar sus criterios de aceptación, dependencias, fuentes y definición de terminado.

Consultar RN-12 en REGLAS.md.

En caso de contradicciones, informar antes de implementar el comportamiento afectado.

## 3. Dependencias

- SPEC-001: Autenticación y autorización.
- SPEC-002: Gestión de clientes.
- SPEC-005: Gestión de inventario y catálogo de sucursales.
- Tabla users.
- Tabla customers.
- Tabla branches.
- Decorador requires_auth.

## 4. Alcance funcional

Implementar:

- Registro de prescripciones internas.
- Registro de prescripciones externas.
- Consulta individual de prescripciones.
- Consulta del historial de graduaciones de un cliente.
- Búsqueda, filtrado, paginación y ordenamiento desde el servidor.
- Interfaz de optometría.
- Protección de la información de graduaciones.
- Servicio reutilizable para validar prescripciones en futuros pedidos.

No implementar consultas clínicas completas.

## 5. Modelo de datos

Crear únicamente la tabla prescriptions en el esquema content mediante una migración de Django.

| Campo | Tipo | Restricción |
|---|---|---|
| id | BIGINT | PK |
| customer_id | BIGINT | FK → customers |
| registered_by_id | BIGINT | FK → users |
| branch_id | BIGINT | FK → branches |
| origin | VARCHAR(20) | NOT NULL |
| external_professional | VARCHAR(150) | NULL |
| prescribed_at | DATE | NOT NULL |
| right_sphere | DECIMAL(5,2) | NULL |
| right_cylinder | DECIMAL(5,2) | NULL |
| right_axis | SMALLINT | NULL |
| right_addition | DECIMAL(5,2) | NULL |
| right_pupillary_distance | DECIMAL(5,2) | NULL |
| left_sphere | DECIMAL(5,2) | NULL |
| left_cylinder | DECIMAL(5,2) | NULL |
| left_axis | SMALLINT | NULL |
| left_addition | DECIMAL(5,2) | NULL |
| left_pupillary_distance | DECIMAL(5,2) | NULL |

Mapear la tabla existente mediante SQLAlchemy.

No añadir campos ni tablas adicionales.

No implementar tablas independientes para cada ojo.

No utilizar JSONB para almacenar las medidas.

## 6. Origen de las prescripciones

Definir los siguientes valores desde el backend:

- INTERNAL: prescripción obtenida mediante una evaluación realizada en la óptica.
- EXTERNAL: prescripción emitida por un profesional externo.

Ambos tipos deberán utilizar el mismo modelo y flujo general de registro.

Para prescripciones internas, external_professional deberá ser nulo.

Para prescripciones externas, permitir registrar el nombre del profesional emisor cuando esté identificado.

registered_by_id representará al usuario autenticado responsable de registrar la información.

En prescripciones externas, registered_by_id no representa al profesional que realizó originalmente la evaluación.

## 7. Registro de prescripciones

Permitir seleccionar:

- Cliente registrado.
- Sucursal.
- Origen de la prescripción.
- Fecha de emisión.
- Profesional externo, cuando corresponda.
- Medidas del ojo derecho.
- Medidas del ojo izquierdo.

El sistema deberá obtener registered_by_id desde el contexto autenticado.

No permitir que el consumidor establezca arbitrariamente el responsable del registro.

Las prescripciones deberán incorporarse al historial del cliente inmediatamente después de registrarse correctamente.

## 8. Validaciones

Centralizar las validaciones en los servicios.

Verificar:

- Existencia del cliente.
- Existencia de la sucursal.
- Origen permitido.
- Fecha válida.
- Valores numéricos válidos y finitos.
- Correspondencia de los datos con el origen de la prescripción.
- Longitud máxima del nombre del profesional externo.
- Presencia de las mediciones necesarias.

Las medidas de esfera y cilindro deberán admitir valores positivos, negativos y cero.

Distinguir los valores nulos de las mediciones cuyo valor sea cero.

El eje deberá ser un número entero entre 0 y 180 cuando se proporcione.

La distancia pupilar deberá ser positiva cuando se proporcione.

No permitir registros completamente vacíos de mediciones.

No inventar límites clínicos, diagnósticos, requisitos médicos o períodos de vigencia que no estén documentados.

Los campos clínicos específicos y sus condiciones deberán contrastarse con las historias de usuario y las decisiones aprobadas.

No establecer una fecha automática de expiración.

Las validaciones estructurales no deberán presentarse como una certificación de que una graduación es clínicamente adecuada.

## 9. Conservación histórica

Las prescripciones registradas deberán conservarse como registros históricos.

No implementar endpoints de actualización ni eliminación de prescripciones en esta etapa.

Cuando se obtengan nuevas medidas, registrar una nueva prescripción.

No sobrescribir las graduaciones anteriores del cliente.

Esta decisión permitirá que los futuros pedidos mantengan una referencia a las medidas utilizadas originalmente.

No crear tablas adicionales de auditoría o versiones.

## 10. Endpoints

Implementar las siguientes operaciones respetando las convenciones actuales del proyecto.

| Método | Ruta | Permiso |
|---|---|---|
| GET | /api/prescriptions | read:prescriptions |
| GET | /api/prescriptions/{id} | read:prescriptions |
| POST | /api/prescriptions | create:prescriptions |

Reutilizar los decoradores existentes.

Ejemplo:

```python
@requires_auth("read:prescriptions")
```

```python
@requires_auth("create:prescriptions")
```

No crear endpoints independientes para prescripciones internas y externas.

No implementar endpoints PUT, PATCH ni DELETE.

## 11. Contrato de registro

POST /api/prescriptions

Ejemplo de prescripción interna:

```json
{
  "customer_id": 15,
  "branch_id": 1,
  "origin": "INTERNAL",
  "prescribed_at": "2026-12-15",
  "right_sphere": "-1.50",
  "right_cylinder": "-0.75",
  "right_axis": 90,
  "right_addition": null,
  "right_pupillary_distance": "31.50",
  "left_sphere": "-2.00",
  "left_cylinder": "-0.50",
  "left_axis": 85,
  "left_addition": null,
  "left_pupillary_distance": "32.00"
}
```

Para una prescripción externa, utilizar el mismo contrato con origin igual a EXTERNAL y external_professional cuando corresponda.

Los valores de medición del ejemplo son únicamente ilustrativos.

Responder HTTP 201 cuando el registro sea exitoso.

Adaptar el contrato de respuestas y errores a las convenciones existentes.

## 12. Consulta de prescripciones

GET /api/prescriptions

Reutilizar el contrato de paginación existente.

Admitir parámetros:

- customer_id
- branch_id
- origin
- date_from
- date_to
- search
- page
- limit
- sort_by
- sort_order

Permitir buscar por nombre o teléfono del cliente.

Permitir filtrar por cliente, sucursal, origen y período.

Ordenar por fecha de prescripción de forma descendente de manera predeterminada.

Utilizar id como criterio secundario para garantizar un orden estable.

Realizar todas las operaciones de búsqueda, filtrado, ordenamiento y paginación desde PostgreSQL.

No cargar todas las prescripciones en memoria.

Evitar consultas N+1.

## 13. Consulta individual

GET /api/prescriptions/{id}

Mostrar:

- Identificador.
- Cliente correspondiente.
- Sucursal.
- Origen.
- Fecha.
- Profesional responsable del registro.
- Profesional externo, cuando corresponda.
- Medidas de ambos ojos.

Responder HTTP 404 cuando la prescripción no exista.

No incluir información privada de Auth0 ni datos ajenos al módulo.

## 14. Preparación de RN-12

Preparar un servicio reutilizable que permita posteriormente:

- Consultar una prescripción por identificador.
- Verificar que exista.
- Verificar que corresponda al cliente del pedido.
- Rechazar la utilización de una prescripción perteneciente a otro cliente.

Este servicio será utilizado posteriormente desde el módulo de pedidos.

No exigir que una prescripción sea reciente mediante un período de vigencia inventado.

No crear todavía orders ni order_items.

La obligación de asociar una prescripción cuando el producto la requiera se implementará completamente en HU-41.

No marcar RN-12 como completamente implementada hasta verificar su integración con pedidos.

## 15. Autorización

Utilizar los permisos existentes:

- read:prescriptions.
- create:prescriptions.

Únicamente los usuarios autorizados podrán consultar el historial general y registrar prescripciones.

ADMIN no deberá obtener automáticamente acceso a las graduaciones por su condición de administrador.

Un usuario con ADMIN y OPTOMETRIST podrá acceder mediante los permisos asociados al segundo rol.

Recepción no deberá acceder al historial general de prescripciones.

El futuro acceso a información estrictamente necesaria para registrar pedidos deberá resolverse en la especificación comercial sin exponer el historial completo.

No implementar todavía los endpoints de graduaciones propias del cliente.

## 16. Arquitectura

Mantener la estructura de capas existente.

### API

- Endpoints.
- Decoradores.
- Lectura de solicitudes.
- Respuestas HTTP.

### Servicios

- Registro de prescripciones.
- Validaciones.
- Consulta de historial.
- Verificación de pertenencia al cliente.

### Repositorios

- Persistencia.
- Consulta por identificador.
- Búsqueda y filtros.
- Paginación y ordenamiento.

### Modelos

- Prescription.
- Relaciones con customers, users y branches.

No acceder directamente al ORM desde las rutas.

No incorporar patrones de diseño innecesarios.

## 17. Frontend — Historial de graduaciones

Crear una página integrada en la navegación del optometrista.

Permitir:

- Buscar clientes.
- Seleccionar un cliente.
- Consultar sus prescripciones.
- Filtrar por origen y período.
- Consultar el detalle de una graduación.
- Registrar una nueva prescripción.

Mostrar cronológicamente:

- Fecha.
- Origen.
- Cliente.
- Profesional correspondiente.
- Sucursal.
- Acción para consultar las medidas.

Reutilizar los componentes existentes de búsqueda y selección de clientes.

No crear una segunda implementación del módulo de clientes.

## 18. Frontend — Formulario de prescripciones

Utilizar un único formulario para prescripciones internas y externas.

Incluir un selector de origen.

Mostrar el campo del profesional externo únicamente cuando corresponda.

Organizar las mediciones en dos grupos:

- Ojo derecho.
- Ojo izquierdo.

Presentar los campos de esfera, cilindro, eje, adición y distancia pupilar de manera clara.

No convertir automáticamente los campos vacíos en cero.

Mostrar los errores de validación devueltos por el backend.

No implementar gráficos clínicos, diagnósticos ni recomendaciones médicas.

## 19. Experiencia de usuario

Mantener los requisitos transversales existentes:

- Estados de carga, error y ausencia de resultados.
- Reintento de consultas fallidas.
- Conservación de datos de formularios ante errores.
- Prevención de envíos simultáneos.
- Actualización del historial después de registrar una prescripción.
- Protección contra respuestas antiguas de búsquedas.
- Adaptación a pantallas pequeñas.
- Navegación mediante teclado.
- Limpieza de datos privados al cerrar sesión.

Reutilizar los estilos y componentes existentes.

## 20. Pruebas automatizadas

### Registro

Verificar:

- Registro exitoso de una prescripción interna.
- Registro exitoso de una prescripción externa.
- Registro externo sin profesional identificado.
- Asociación correcta con el cliente.
- Asociación correcta con la sucursal.
- Registro del usuario autenticado.
- Rechazo de clientes inexistentes.
- Rechazo de sucursales inexistentes.
- Rechazo de orígenes inválidos.
- Rechazo de fechas inválidas.
- Rechazo de medidas no numéricas.
- Rechazo de registros sin mediciones.
- Imposibilidad de establecer arbitrariamente registered_by_id.

### Mediciones

Verificar:

- Conservación de valores negativos de esfera y cilindro.
- Conservación de medidas iguales a cero.
- Diferenciación entre valores nulos y cero.
- Validación de ejes.
- Validación de distancia pupilar.
- Conservación de la precisión decimal.

### Historial

Verificar:

- Consulta del historial de un cliente.
- Historial vacío.
- Consulta individual.
- Prescripción inexistente.
- Orden cronológico.
- Búsqueda por cliente.
- Filtrado por origen y período.
- Paginación y ordenamiento.
- Conservación de prescripciones anteriores al registrar nuevas medidas.

### Preparación de RN-12

Verificar:

- Aceptación de una prescripción correspondiente al cliente.
- Rechazo de una prescripción inexistente.
- Rechazo de una prescripción perteneciente a otro cliente.

### Autorización

Verificar:

- HTTP 401 sin token válido.
- HTTP 403 sin los permisos correspondientes.
- Consulta permitida mediante read:prescriptions.
- Registro permitido mediante create:prescriptions.
- Rechazo de acceso con permisos exclusivos de recepción.
- Rechazo de acceso con permisos exclusivos de administración.
- Acceso correcto para usuarios con múltiples roles que posean los permisos necesarios.

Reutilizar las herramientas de pruebas existentes.

## 21. Rendimiento

Preparar las consultas para soportar al menos 100.000 prescripciones.

Utilizar paginación y filtros directamente desde PostgreSQL.

Crear índices apropiados cuando estén justificados, especialmente para consultas por cliente y fecha.

Evitar consultas repetitivas e innecesarias.

No generar todavía los datos sintéticos definitivos.

## 22. Documentación y trazabilidad

Actualizar:

- Contrato API.
- Modelo de datos.
- Matriz de trazabilidad de HU-32, HU-33 y HU-37.
- Evidencias de pruebas.
- Referencias a RN-12.

Documentar los criterios pendientes de integración con pedidos y el portal del cliente.

No modificar el significado de las reglas de negocio aprobadas.

## 23. Fuera de alcance

- Consultas clínicas completas.
- Antecedentes médicos.
- Anamnesis.
- Diagnósticos.
- Impresión de recetas.
- Subida de documentos de prescripciones externas.
- Actualización o eliminación de prescripciones.
- Vigencia automática de graduaciones.
- Gestión de citas.
- Pedidos.
- Fabricación.
- Portal del cliente.
- Generación masiva definitiva de datos.

## 24. Criterios de aceptación

- [ ] CA-01: Django crea la tabla prescriptions mediante una migración.
- [ ] CA-02: Se pueden registrar prescripciones internas.
- [ ] CA-03: Se pueden registrar prescripciones externas.
- [ ] CA-04: Las medidas quedan asociadas al cliente correspondiente.
- [ ] CA-05: Las mediciones son validadas desde los servicios.
- [ ] CA-06: Se distingue correctamente el origen de las prescripciones.
- [ ] CA-07: Se conserva el historial de graduaciones.
- [ ] CA-08: Se puede consultar el detalle de una prescripción.
- [ ] CA-09: La búsqueda, filtrado y paginación se realizan desde el servidor.
- [ ] CA-10: Los endpoints utilizan requires_auth.
- [ ] CA-11: Se protege la información de graduaciones según los permisos.
- [ ] CA-12: Existe una lógica reutilizable de validación de pertenencia de prescripciones.
- [ ] CA-13: React cumple los requisitos transversales.
- [ ] CA-14: Las pruebas automatizadas se ejecutan correctamente.
- [ ] CA-15: La documentación y trazabilidad están actualizadas.
- [ ] CA-16: Se cumplen los criterios vigentes de las HU correspondientes.
- [ ] CA-17: Se documentan las integraciones pendientes.
- [ ] CA-18: No se implementan funcionalidades fuera del alcance.

## 25. Definición de terminado

La especificación estará terminada cuando las funcionalidades incluidas hayan sido implementadas y verificadas, las migraciones se ejecuten correctamente y las pruebas automatizadas sean satisfactorias.

No marcar como completadas las reglas o historias que todavía tengan criterios obligatorios pendientes.

Priorizar código sencillo, organizado y fácil de explicar durante la defensa académica.