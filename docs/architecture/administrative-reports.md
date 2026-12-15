# Tres vistas administrativas — SPEC-011

```mermaid
flowchart LR
    UI[React: Utilidades / Inventario / Finanzas] --> Client[djangoApi y api.js]
    Client --> API[Django DRF: requires_auth por reporte]
    API --> Service[Servicios: RN-16, filtros y RN-17 reutilizada]
    Service --> Repo[Django ORM: subconsultas, agregados y paginación]
    Repo --> Shared[(PostgreSQL content: datos compartidos)]
    Operational[Flask: operaciones comerciales e inventario] --> Shared
    Cash[Django: egresos y cierres de caja] --> Shared
```

Los modelos y migraciones existentes no cambian. Los reportes no escriben filas,
sincronizan tablas ni consultan Flask por HTTP. No se guardan estadísticas, balances,
snapshots de reportes, cachés complejas o vistas materializadas.

La API lee filtros, invoca servicios y serializa. core.services.reports define las
reglas y las expresiones económicas que deben ejecutarse en SQL. Los repositorios
obtienen componentes y agregaciones; no autorizan por rol ni realizan escrituras.
report_serializers concentra la conversión a JSON/Decimal/fechas de estos reportes.

Las consultas separan hechos de cardinalidad múltiple: pagos, detalles y movimientos
se agregan independientemente por pedido. Los costos históricos no dependen del
catálogo actual. La valoración física actual de inventario sí es una estimación con
el costo vigente, identificada como tal. Ninguna de esas lecturas agrega columnas.

La extensión de caja se limita a consultas por período y fórmulas aritméticas
reutilizables. Conserva la consulta diaria, su sentencia consistente y sus reglas.
Finanzas reutiliza también el historial y detalle de cierres con el permiso de reporte.

React tiene tres páginas específicas. useReport comparte únicamente la carga de
resumen/detalle, errores, reintento y cancelación de solicitudes. ReportFilters y
ReportIndicators reúnen responsabilidades comunes; tablas y componentes de caja se
reutilizan. No se incorporan bibliotecas de gráficos. Los importes proceden del backend.

Cada ruta está protegida por su permiso en React y por requires_auth en Django.
Los datos clínicos y privados de identidad no forman parte de las respuestas. Las
respuestas antiguas se ignoran y el desmontaje al cerrar sesión limpia información.
