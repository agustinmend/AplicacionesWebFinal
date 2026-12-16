# Óptica Río

Proyecto académico de Aplicaciones Web I para gestionar la operación de una óptica,
con catálogo público y portal del cliente.

| Componente | Responsabilidad |
|---|---|
| React + Vite | Interfaz, navegación y formularios |
| Flask + SQLAlchemy | Clientes, productos, promociones, inventario, graduaciones, pedidos, pagos, fabricación y portal |
| Django + DRF | Caja, cierres, reportes administrativos y todas las migraciones |
| PostgreSQL | Base compartida, esquema `content` |
| Auth0 | Identidad compartida y permisos RBAC |
| Nginx | Entrada y reverse proxy; HTTPS en producción |

## Iniciar en desarrollo

Requisitos: Docker Desktop con contenedores Linux y el puerto 80 disponible.
En la primera instalación, copiar `.env.example` a `.env` y completar sus valores.
Si ya existe `.env`, conservarlo.

```bash
docker compose up --build -d --wait
docker compose ps
```

Abrir **[http://localhost](http://localhost)**. Ambas API se acceden mediante Nginx:
`/flask/api` y `/django/api`. Los datos se conservan en el volumen PostgreSQL.

[Configuración local y despliegue HTTPS](docs/setup/entornos.md) ·
[Configurar Auth0](docs/setup/auth0.md) ·
[Generar datos de demostración](docs/setup/data-seeding.md).

## Diagramas

Cada diagrama dispone de [fuente Mermaid, SVG y PNG](docs/diagrams/README.md).

<details open>
<summary>Componentes del sistema</summary>

![Componentes del sistema](docs/diagrams/componentes.svg)

</details>

<details>
<summary>Despliegue de producción y desarrollo</summary>

![Despliegue de producción](docs/diagrams/despliegue-produccion.svg)

![Despliegue de desarrollo](docs/diagrams/despliegue-desarrollo.svg)

Los dominios mostrados proceden de la configuración. Su presencia en el diagrama
no acredita que el despliegue público esté activo.

</details>

<details>
<summary>Autenticación: Google, GitHub y usuario/contraseña</summary>

![Autenticación con Google](docs/diagrams/autenticacion-google.svg)

![Autenticación con GitHub](docs/diagrams/autenticacion-github.svg)

![Autenticación con usuario y contraseña](docs/diagrams/autenticacion-usuario-contrasena.svg)

![Autorización compartida](docs/diagrams/autorizacion-compartida.svg)

</details>

<details>
<summary>Base de datos: relaciones y modelo completo</summary>

![Relaciones de la base de datos](docs/diagrams/modelo-relaciones.svg)

[Modelo completo: 15 tablas y 131 campos](docs/diagrams/modelo-datos.svg) ·
[Diccionario de datos](docs/models/MODELO-DATOS.md).

</details>

## Documentación

| Tema | Enlace |
|---|---|
| Documentación completa | [Índice de entrega](docs/README.md) |
| Funcionamiento y defensa | [Casos de uso por rol](docs/defense/CASOS-DE-USO.md), [reglas en el código con líneas y ejemplos](docs/defense/REGLAS-EN-EL-CODIGO.md) |
| Entrevistas | [Propietario/profesional](docs/interviews/ENT-01.md), [recepción](docs/interviews/ENT-02.md), [cliente](docs/interviews/ENT-03.md) |
| Reglas y roles | [Reglas de negocio](REGLAS.md), [matriz de permisos](docs/roles/ROLES.md) |
| Decisiones técnicas | [Auth0](docs/adr/ADR-001-auth0-rbac.md), [reparto de backends](docs/adr/ADR-002-reparto-backends.md), [generación de datos](docs/adr/ADR-003-generacion-datos.md) |
| Especificaciones técnicas | [Arquitectura](docs/architecture/ARQUITECTURA.md), [modelo de datos](docs/models/MODELO-DATOS.md), [contrato API](docs/api/CONTRATO-API.md) |
| Requisitos y planificación | [Especificaciones](docs/specs), [historias oficiales](docs/requirements/HISTORIAS-USUARIO.md), [tablero GitHub Projects](https://github.com/users/agustinmend/projects/3) |
| Trazabilidad | [Entrevista → HU → regla/rol → issue → API → prueba](docs/traceability/MATRIZ-GENERAL.md) |
| Resultados y pendientes | [Informe de entrega](docs/report/INFORME-FINAL.md), [problemas y aprendizajes](docs/report/INFORME-PROBLEMAS.md), [auditoría](docs/audit/AUDITORIA-RUBRICA.md) |
| Evidencias de pruebas | [Informes por especificación](docs/verification) |
