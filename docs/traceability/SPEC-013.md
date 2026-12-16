# Trazabilidad de SPEC-013

La especificación es infraestructura de datos académicos, sin crear o cerrar HU.
Los identificadores y reglas existentes permanecen intactos.

| Criterio | Implementación / evidencia | Estado |
|---|---|---|
| Comando, cantidad, semilla y lotes | management/commands/seed_data.py; bulk_create/bulk_update | Verificado |
| Período histórico y seis cuentas confirmadas | JSON local ignorado; parámetros de fecha | Verificado localmente |
| 100000 filas por tabla obligatoria | SQL en optica_seed_full_v2; informe SPEC-013 | Verificado |
| Excepciones de volumen | 101 sucursales totales, 6 usuarios, 6 categorías, 1 política | Documentadas |
| Coherencia de precios y descuentos RN-01/02/03 | Política actual, Decimal, promoción histórica exclusiva, actor de descuento configurado | Verificado |
| Anticipo, entrega y reembolso RN-04/05/06 | Snapshot de anticipo, pagos, consumos y máximo reembolsable | Verificado |
| Estados y cronología RN-07/12 | Ocho estados, recetas propias, operaciones no futuras | Verificado |
| Inventario RN-08/09/10 | ENTRY/RESERVE/RELEASE/EXIT/DEFECT/LOSS, balance cronológico y mínimos | Verificado |
| Caja y reportes RN-16/17 | day_bounds/calculate_balance, transacciones reales por día/sucursal y API de reportes | Verificado localmente |
| Preservar cuentas y asociaciones | get_or_create sin actualizar metadatos; no reemplazar asociaciones | Verificado con pruebas |
| No borrar ni duplicar cargas | Transacción global, lock y detección de espacio de nombres | Verificado |
| Recursos adecuados y memoria acotada | Lotes/cursores; 240,2 MiB RSS en la carga completa local | Medido localmente |
| Uso en módulos y pertenencia | tests/integration/test_seed_data.py con dos identidades | Verificado vía API |
| Compose de desarrollo y producción | Cargas de 64 filas base en ambos | Verificado localmente |
| Ejecutar en EC2 | Fuera de la ejecución autorizada actual | Pendiente |
| Revisión de interfaz con login real | No realizada en este incremento | Pendiente |

PR previo: [#91](https://github.com/agustinmend/AplicacionesWebFinal/pull/91), hacia main.
La rama feature/mass-data-seeding depende de integrar sus predecesores y ese PR.
Su futuro PR tendrá main como destino; no se creó ni se subió esta rama.

Detalles de cantidades, comandos, pruebas fallidas/corregidas y mediciones en
[la evidencia](../verification/SPEC-013.md) y [la guía](../setup/data-seeding.md).
