# ADR-002 — Reparto entre Flask y Django

Estado: implementado, distribución confirmada por el autor. Fecha de consolidación:
16/12/2026; no se presenta como fecha original de la decisión.

## Contexto y decisión

La rúbrica exige ambos frameworks, React y PostgreSQL. Las entrevistas ENT-01 y
ENT-02 describen operación comercial y control de caja; ENT-03 requiere catálogo
y recursos propios. Flask implementa clientes, productos, promociones, inventario,
prescripciones, pedidos, pagos, fabricación, catálogo y portal. Django implementa
caja, cierres y los reportes de utilidades, inventario y finanzas.

Ambos conservan API → servicios → repositorios → modelos. Los servicios contienen
reglas y transacciones; las rutas no operan directamente con el ORM. Django crea
todas las tablas mediante migraciones; SQLAlchemy las mapea sin `create_all`.
Comparten `content` en PostgreSQL y aceptan un mismo Access Token de Auth0.

## Alternativas descartadas

- Implementar todo con un framework: incumple el objetivo académico.
- Duplicar funcionalidades en ambos: duplica reglas y produce resultados distintos.
- Separar bases de datos: obliga a sincronizar clientes, pedidos y movimientos y
  dificulta la consistencia requerida para este proyecto.
- Dar migraciones a ambos: complica la propiedad del esquema y su evolución.
- Poner el portal en Django por ser otro sitio: contradice la distribución acordada.

## Consecuencias y evidencia

La base compartida acopla a ambos al modelo; las migraciones se ejecutan antes
del arranque. Django consulta operación para reportar sin reimplementar sus reglas.
No es una arquitectura de microservicios independientes. Evidencia: AGENTS.md,
los modelos de ambos backends, `docker-compose.yml` y los contratos por módulo.
