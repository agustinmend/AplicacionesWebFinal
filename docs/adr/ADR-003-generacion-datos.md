# ADR-003 — Datos sintéticos reproducibles mediante Django

Estado: implementado y ejecutado localmente. Fecha de consolidación: 16/12/2026.

## Decisión

Usar `python manage.py seed_data` con cantidad, semilla, período, sucursales y
tamaño de lote configurables. Generar escenarios relacionados de pedidos,
reservas, pagos, ajustes, reembolsos y cierres, y validar coherencia antes de
confirmar. La semilla permite repetir el escenario sobre una base preparada;
no significa sobrescribir una carga existente ni duplicar la misma carga.

Las inserciones por lotes reducen memoria y viajes a PostgreSQL. `Decimal`
conserva exactitud monetaria. El generador y sus comprobaciones pertenecen a capas
separadas; no cambia reglas operativas ni llama a las API por cada fila.
Las identidades confirmadas conservan sus asociaciones; no se crean cuentas,
roles, contraseñas ni permisos masivos en Auth0.

## Alternativas descartadas

- Llamar HTTP por cada registro: demasiado lento y dependiente de tokens externos.
- Filas aleatorias independientes: rompen relaciones y saldos aunque alcancen volumen.
- Crear 100.000 usuarios en Auth0 o 100.000 políticas: no representa el dominio
  aprobado y genera obligaciones externas sin justificación.
- Cargar todo en memoria: inadecuado para la EC2 limitada.
- Borrar y regenerar automáticamente: perdería datos existentes sin autorización.

## Evidencia y límites

Procedimiento y comandos exactos: [generación](../setup/data-seeding.md).
Mediciones: [SPEC-013](../verification/SPEC-013.md) y el apartado local del README.
La carga posterior en `optica_rio` terminó en 257,14 segundos, con pico RSS medido
de 244,9 MiB; esas métricas son locales y no representan EC2.

No todas las tablas tienen 100.000 filas: usuarios, categorías, políticas y
sucursales son excepciones explícitas del modelo/especificación. La aceptación
académica de esas excepciones debe acreditarse; no se afirma cumplir literalmente
«100.000 por tabla» añadiendo filas de referencia sin sentido.
