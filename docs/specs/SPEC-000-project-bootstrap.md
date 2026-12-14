# SPEC-000 — Inicialización del proyecto Óptica Río

## 1. Objetivo

Construir la infraestructura técnica inicial del sistema web de Óptica Río, dejando los componentes correctamente configurados, comunicados y preparados para la implementación incremental de las historias de usuario.

Esta etapa no contempla la implementación de funcionalidades de negocio.

## 2. Stack tecnológico

| Componente | Tecnología |
|---|---|
| Frontend | React con Vite y JavaScript |
| Backend operativo | Flask |
| Backend administrativo y económico | Django con Django REST Framework |
| Base de datos | PostgreSQL |
| ORM de Flask | SQLAlchemy |
| ORM de Django | Django ORM |
| Autenticación prevista | Auth0 |
| Contenedores | Docker |
| Orquestación local | Docker Compose |
| Pruebas backend | Pytest |
| Control de versiones | Git y GitHub |

Seleccionar versiones estables y compatibles entre las dependencias. Fijar sus versiones para garantizar la reproducibilidad del entorno.

## 3. Arquitectura general

El sistema estará compuesto por un frontend React, dos backends independientes y una base de datos PostgreSQL compartida.

### Flask

Será responsable del dominio operativo:

- Clientes.
- Productos y precios.
- Políticas comerciales.
- Promociones.
- Inventario.
- Prescripciones.
- Ventas y pedidos.
- Fabricación.
- Pagos y reembolsos.

### Django

Será responsable del dominio administrativo y económico:

- Egresos de caja.
- Cierres de caja.
- Rendimiento comercial.
- Resumen de inventario.
- Resumen financiero.
- Administración mediante Django Admin.
- Migraciones de la base de datos.

### React

Será responsable de la presentación del sistema.

Consumirá las API de Flask y Django mediante clientes HTTP independientes.

### PostgreSQL

Ambos backends compartirán una única base de datos utilizando el esquema `content`.

Django será el único responsable de crear y modificar las tablas mediante migraciones.

Flask utilizará SQLAlchemy para acceder a las tablas existentes. No deberá utilizar Alembic, Flask-Migrate ni `db.create_all()`.

## 4. Arquitectura por capas

Ambos backends deberán organizarse utilizando una arquitectura de tres capas.

### Presentación

Responsabilidades:

- Recibir solicitudes HTTP.
- Interpretar los datos de entrada.
- Invocar servicios.
- Devolver respuestas HTTP.
- Traducir excepciones a respuestas de error.

No deberá acceder directamente al ORM ni implementar reglas de negocio.

### Servicios

Responsabilidades:

- Implementar casos de uso.
- Centralizar las reglas de negocio.
- Ejecutar validaciones de negocio.
- Coordinar repositorios y operaciones transaccionales.

Los servicios no deberán depender de objetos de petición o respuesta HTTP.

### Acceso a datos

Responsabilidades:

- Consultar y persistir información.
- Encapsular el acceso al ORM.
- Definir los modelos de persistencia.

Los repositorios no deberán implementar reglas de negocio.

Las dependencias deberán mantener la siguiente dirección:

API → Servicios → Repositorios → Modelos.

## 5. Estructura inicial del repositorio

```text
optica-rio/
├── backend-flask/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── models/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── extensions.py
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── wsgi.py
├── backend-django/
│   ├── config/
│   ├── core/
│   │   ├── api/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── migrations/
│   │   ├── models.py
│   │   └── apps.py
│   ├── tests/
│   ├── manage.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── package-lock.json
│   └── Dockerfile
├── docs/
│   ├── specs/
│   ├── adr/
│   ├── diagrams/
│   └── interviews/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── AGENTS.md
└── README.md
```

La estructura podrá ajustarse cuando exista una necesidad técnica justificada, evitando introducir capas o abstracciones adicionales sin utilidad concreta.

## 6. Requisitos de Flask

- Inicializar Flask utilizando el patrón Application Factory.
- Configurar SQLAlchemy.
- Configurar la conexión a PostgreSQL mediante variables de entorno.
- Configurar el acceso al esquema `content`.
- Utilizar Blueprints para organizar los endpoints.
- Preparar la estructura de servicios y repositorios.
- Configurar el manejo centralizado de errores.
- Preparar Pytest para las pruebas automatizadas.
- Exponer un endpoint de salud en `/api/health`.

El endpoint de salud deberá permitir comprobar que la aplicación está funcionando.

No implementar todavía modelos de dominio, CRUD ni reglas de negocio.

## 7. Requisitos de Django

- Inicializar un proyecto Django.
- Configurar Django REST Framework.
- Crear una aplicación inicial denominada `core`.
- Configurar PostgreSQL mediante variables de entorno.
- Configurar el esquema `content`.
- Configurar Django Admin.
- Preparar la estructura de presentación, servicios y repositorios.
- Preparar el manejo centralizado de errores de la API.
- Configurar Pytest.
- Exponer un endpoint de salud en `/api/health`.
- Ejecutar correctamente las migraciones iniciales propias de Django.

Django será el único responsable de las futuras migraciones del dominio.

No crear todavía modelos de negocio ni implementar funcionalidades administrativas.

## 8. Requisitos de React

- Inicializar React mediante Vite utilizando JavaScript.
- Configurar React Router para la futura navegación.
- Preparar clientes HTTP independientes para Flask y Django.
- Configurar las URL de las API mediante variables de entorno.
- Eliminar los componentes y estilos de demostración de Vite.
- Crear una página inicial sencilla identificada como Óptica Río.
- Mostrar el estado de conexión con ambos backends.
- Contemplar estados de carga, conexión exitosa y error.
- Permitir reintentar la comprobación cuando falle una conexión.

No implementar todavía autenticación, dashboards, formularios de negocio ni interfaces correspondientes a los roles.

## 9. Docker Compose

Configurar cuatro servicios:

| Servicio | Responsabilidad |
|---|---|
| frontend | Aplicación React |
| flask | Backend operativo |
| django | Backend administrativo |
| postgres | Base de datos compartida |

### Puertos locales propuestos

| Servicio | Puerto |
|---|---|
| React | 5173 |
| Flask | 8001 |
| Django | 8000 |
| PostgreSQL | 5432 interno |

### Requisitos

- Todos los servicios deberán iniciarse mediante un único comando de Docker Compose.
- PostgreSQL deberá utilizar un volumen persistente.
- PostgreSQL deberá contar con una comprobación de salud.
- Los backends deberán esperar a que PostgreSQL esté disponible.
- El esquema `content` deberá existir antes de ejecutar las migraciones.
- Django deberá ejecutar sus migraciones iniciales.
- La comunicación entre contenedores utilizará los nombres de los servicios.
- Las solicitudes realizadas desde el navegador deberán utilizar URL accesibles desde el equipo anfitrión.
- Configurar CORS para permitir las solicitudes del frontend durante el desarrollo local.
- Evitar configuraciones que dependan de rutas absolutas de un equipo particular.

El comando principal de inicialización será:

```bash
docker compose up --build
```

## 10. Variables de entorno

Crear un archivo `.env.example` que documente las variables necesarias para configurar:

- Nombre de la base de datos.
- Usuario de PostgreSQL.
- Contraseña de PostgreSQL.
- Host y puerto de PostgreSQL.
- Clave secreta de Flask.
- Clave secreta de Django.
- Modo de desarrollo.
- Orígenes permitidos.
- URL pública de Flask.
- URL pública de Django.

No incluir credenciales reales.

El archivo `.env` deberá estar excluido del control de versiones.

Auth0 será integrado en una especificación posterior.

## 11. Base de datos prevista

El modelo de dominio definitivo estará compuesto por las siguientes 15 tablas:

1. users
2. customers
3. branches
4. commercial_policies
5. product_categories
6. products
7. promotions
8. inventory
9. inventory_movements
10. prescriptions
11. orders
12. order_items
13. payments
14. cash_expenses
15. cash_closings

Estas tablas se implementarán incrementalmente conforme a las especificaciones de las historias de usuario.

No generar todos los modelos, migraciones de dominio ni datos sintéticos durante esta etapa.

## 12. Manejo de errores

Preparar un mecanismo centralizado de manejo de excepciones para ambos backends.

Utilizar una estructura JSON consistente para los errores de las API.

Por ejemplo:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Descripción del error"
  }
}
```

Preparar el manejo de errores HTTP comunes sin introducir excepciones específicas de reglas de negocio que todavía no se implementaron.

No exponer trazas internas ni información sensible en las respuestas de producción.

## 13. Pruebas automatizadas

Crear pruebas iniciales que permitan comprobar:

- Inicialización correcta de Flask.
- Respuesta exitosa del endpoint de salud de Flask.
- Respuesta exitosa del endpoint de salud de Django.
- Funcionamiento del manejo de rutas inexistentes en ambas API.
- Acceso a PostgreSQL desde ambos backends mediante comprobaciones de integración.
- Ejecución correcta de las migraciones iniciales de Django.

Las pruebas deberán poder ejecutarse de forma reproducible.

## 14. Documentación

El README deberá incluir:

- Descripción breve del proyecto.
- Stack tecnológico.
- Arquitectura general.
- Responsabilidades de Flask y Django.
- Estructura del repositorio.
- Requisitos para ejecutar el proyecto.
- Configuración de variables de entorno.
- Comando de inicialización mediante Docker Compose.
- URL de acceso al frontend y ambos backends.
- Instrucciones para ejecutar las pruebas.
- Responsabilidad exclusiva de Django sobre las migraciones.

## 15. Restricciones

- No implementar historias de usuario.
- No implementar reglas de negocio.
- No crear datos sintéticos.
- No implementar autenticación todavía.
- No crear modelos de dominio prematuramente.
- No incorporar microservicios adicionales.
- No incorporar Redis, Celery ni sistemas de mensajería.
- No incorporar frameworks de interfaz innecesarios.
- No introducir patrones de diseño sin una necesidad concreta.
- No implementar restricciones de escritura por backend a nivel de PostgreSQL.
- No realizar el despliegue en producción durante esta etapa.
- No modificar los documentos de entrevistas ni las reglas de negocio existentes.

## 16. Criterios de aceptación

- [ ] CA-01: Flask, Django, React y PostgreSQL cuentan con una configuración inicial funcional.
- [ ] CA-02: Los cuatro servicios se levantan mediante Docker Compose.
- [ ] CA-03: Ambos backends pueden acceder a PostgreSQL.
- [ ] CA-04: El esquema `content` se encuentra disponible.
- [ ] CA-05: Las migraciones iniciales de Django se ejecutan correctamente.
- [ ] CA-06: Flask no crea tablas mediante SQLAlchemy.
- [ ] CA-07: Ambos backends cuentan con una estructura preparada para la arquitectura por capas.
- [ ] CA-08: Los endpoints de salud responden correctamente.
- [ ] CA-09: React puede comunicarse con ambos backends.
- [ ] CA-10: React contempla estados de carga, éxito, error y reintento.
- [ ] CA-11: Las pruebas iniciales se ejecutan correctamente.
- [ ] CA-12: No se almacenan credenciales reales en el repositorio.
- [ ] CA-13: El README permite reproducir el entorno.
- [ ] CA-14: La base de datos utiliza almacenamiento persistente.
- [ ] CA-15: No se han implementado funcionalidades fuera del alcance.

## 17. Definición de terminado

La especificación se considerará terminada cuando:

- Se cumplan todos los criterios de aceptación.
- Los servicios se encuentren funcionando.
- Las pruebas automatizadas hayan sido ejecutadas.
- La documentación se encuentre actualizada.
- El código esté organizado y no contenga dependencias innecesarias.
- Los cambios estén preparados para revisión mediante Pull Request.

## 18. Entregable

Proyecto base funcional de Óptica Río, preparado para comenzar la implementación incremental de las historias de usuario.