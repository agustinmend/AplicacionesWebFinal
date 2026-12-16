# AGENTS.md

## Contexto

Este repositorio contiene el proyecto académico Óptica Río, correspondiente a la asignatura Aplicaciones Web I.

El desarrollo se realiza incrementalmente mediante especificaciones e historias de usuario.

## Arquitectura

- Frontend: React con JavaScript y Vite.
- Backend operativo: Flask y SQLAlchemy.
- Backend administrativo: Django y Django REST Framework.
- Flask implementa clientes, productos, promociones, inventario, prescripciones, pedidos, pagos, fabricación, catálogo público y portal del cliente, incluida su inicialización de asociaciones.
- Django implementa caja, cierres diarios, reporte de utilidades, resumen de inventario y resumen financiero.
- Base de datos compartida: PostgreSQL.
- Esquema de dominio: content.
- Django es el único responsable de las migraciones.
- La responsabilidad de las migraciones de Django abarca todas las tablas, aunque la funcionalidad correspondiente esté implementada en Flask.
- Autenticación compartida prevista mediante Auth0.

## Reglas de desarrollo

- Respetar el alcance de la especificación solicitada.
- No implementar funcionalidades adicionales sin autorización.
- No modificar historias de usuario ni reglas de negocio por iniciativa propia.
- Mantener una arquitectura por capas en ambos backends.
- Las rutas no deben acceder directamente al ORM.
- Las reglas de negocio deben implementarse en servicios.
- Los repositorios deben limitarse al acceso a datos.
- Los modelos no deben depender de capas superiores.
- Los estados y transiciones deben gestionarse desde los servicios.
- Centralizar las excepciones y su traducción a HTTP.
- Utilizar Decimal para cálculos monetarios.
- Evitar duplicaciones, abstracciones innecesarias y sobreingeniería.
- Priorizar código sencillo, legible y fácil de explicar durante una defensa académica.
- No añadir campos o tablas que no estén justificados por los requisitos.
- No utilizar JSONB como sustituto injustificado de relaciones.
- No utilizar db.create_all(), Alembic ni Flask-Migrate.
- No almacenar contraseñas, tokens ni secretos en el repositorio.

## Pruebas

- Implementar pruebas automatizadas para las reglas de negocio desarrolladas.
- Verificar casos exitosos y casos inválidos.
- Ejecutar las pruebas relacionadas con cada modificación.
- No afirmar que las pruebas pasaron si no fueron ejecutadas.
- Informar cualquier prueba fallida o impedimento técnico.

## Frontend

- Reutilizar componentes cuando exista una responsabilidad común.
- Mantener una estructura sencilla.
- Realizar paginación, búsqueda, filtrado y ordenamiento desde el servidor cuando corresponda.
- Contemplar estados de carga, error y ausencia de resultados.
- Conservar los datos de formularios cuando ocurra un error.
- No utilizar el frontend como mecanismo exclusivo de autorización.

## Autenticación y autorización

- Utilizar Auth0 como proveedor centralizado de identidad, roles y permisos.
- Ambos backends deben aceptar el mismo Access Token.
- Utilizar el decorador personalizado `@requires_auth()` cuando un endpoint requiera únicamente autenticación.
- Utilizar `@requires_auth("accion:recurso")` cuando un endpoint requiera permisos específicos.
- Los permisos requeridos deben verificarse utilizando el claim permissions del Access Token validado.
- Si el decorador recibe múltiples permisos, todos deben estar presentes.
- No implementar asignaciones locales de permisos a roles.
- No confiar en permisos o roles enviados desde el navegador.
- Los decoradores no deben acceder directamente al ORM.
- No utilizar ID Tokens para autorizar las API.
- Las reglas de propiedad deben implementarse en los servicios correspondientes.
- Los endpoints públicos no deben utilizar el decorador requires_auth.
- Mantener las respuestas HTTP 401 y 403 diferenciadas.
- No almacenar contraseñas, tokens, roles ni permisos en PostgreSQL.
- Priorizar implementaciones sencillas y fáciles de defender académicamente.
- Implementar pruebas de autenticación, permisos y propiedad según corresponda.

## Historias de usuario y GitHub Projects

- Las historias de usuario oficiales se encuentran registradas como issues en GitHub.
- GitHub es la fuente de verdad de las historias de usuario y sus criterios de aceptación.
- Utilizar GitHub CLI (`gh`) para consultar las historias de usuario relacionadas con la especificación actual.
- Antes de implementar una HU, recuperar y revisar su descripción completa, criterios de aceptación, reglas de negocio y dependencias.
- Utilizar `gh issue list` para localizar las historias y `gh issue view` para consultar su contenido.
- No asumir que el identificador de una HU coincide con el número del issue.
- Contrastar las historias de usuario con la especificación y el documento REGLAS.md.
- Si existen contradicciones entre estos documentos, informar antes de implementar el comportamiento afectado.
- No modificar, cerrar ni crear issues sin autorización explícita.
- Conservar los identificadores de las HU y números de issues para mantener la trazabilidad.
- Si no es posible consultar GitHub, informar de la limitación y no inventar requisitos.

## Control de versiones

- Mantener los cambios dentro del alcance de la especificación actual.
- No realizar commits, push o merge sin autorización explícita.
- No modificar archivos ajenos al objetivo actual.
- Preparar cambios pequeños y revisables.
- Conservar la trazabilidad con las HU correspondientes.

## Informe de implementación

Al finalizar cada tarea, informar:

1. Funcionalidades implementadas.
2. Archivos creados y modificados.
3. Decisiones técnicas realizadas.
4. Comandos ejecutados.
5. Resultados reales de las pruebas.
6. Criterios de aceptación cumplidos.
7. Problemas o aspectos pendientes.
