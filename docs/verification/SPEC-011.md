# SPEC-011 — Reportes administrativos

## Inspección y control de versiones

Se revisaron AGENTS.md, SPEC-011 completa, RN-08/09/10/16/17, arquitectura Django,
modelos compartidos, decoradores, servicios/consultas de caja y cliente React.
GitHub CLI localizó y recuperó completas HU-68 #68, HU-69 #69 y HU-70 #70.
HU-70 absorbe HU-62 y conserva la numeración oficial de criterios sin CA-04.
No se encontraron contradicciones entre las historias y SPEC-011.

Se conservaron los 13 commits de SPEC-010 y se publicó solo feature/cash-management.
PR #88 hacia main, en borrador, sin aprobación, merge ni cierre de issues:
https://github.com/agustinmend/AplicacionesWebFinal/pull/88. Usa Refs #61 y cita las
953 pruebas anteriores reales, incluido el fallo intermitente previo de React y
su ejecución final con un trabajador; no se presenta como una ejecución nueva.

feature/administrative-reports parte de 19353cc33b8cbcdc1839486d0f265ef2ddf24306,
último commit revisado de SPEC-010 todavía sin integrar. Orden:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → #88 → SPEC-011.
Todos los PR a main. SPEC-011 solo tendrá commits locales, sin push ni PR.

## Decisiones de alcance

- Tres reportes en Django/DRF/ORM y tres páginas React con djangoApi. Sin tablas,
  campos, migraciones o dependencias nuevas; Flask conserva las operaciones.
- RN-16: entregados por delivered_at; pagos/reembolsos completos del pedido,
  costo de detalles activos y manufacturing_cost una sola vez. Descuento informativo,
  sin volver a restarlo de dinero ya cobrado.
- Cancelados por fecha de registro del pedido, claramente identificada; costo
  solo de EXIT propios desde reservas y manufacturing_cost. No inventar fecha
  de cancelación ni considerar reservas recuperadas como pérdida.
- Anticipos activos separados, por cohorte de registro; no son utilidad realizada.
- Movimientos DEFECT/LOSS históricos y egresos de caja separados, sin construir
  una utilidad contable artificial ni repetir costos incluidos en entregados.
- Inventario actual independiente del período histórico; faltantes de registros
  representan cero sin crear filas. Consolidado por producto y selección de sucursal
  para consultar sus cantidades concretas. La condición baja considera cada sucursal.
- Valoración referencial con costo actual, sin FIFO/promedio/lotes ni valoración
  histórica exacta. Historial completo de movimientos con filtros y paginación SQL.
- Resumen financiero reutiliza RN-17 y sus consultas. Cierres con valores históricos,
  faltantes/sobrantes separados y detalle autorizado con read:financial-report.
- Agregaciones independientes/subconsultas evitan multiplicar detalles y pagos.
  Los indicadores abarcan todos los registros filtrados; la página no modifica totales.
- Probar fórmulas, filtros, privacidad, no duplicación, períodos y recorrido real
  desde Flask; registrar resultados ejecutados y límites del modelo.
