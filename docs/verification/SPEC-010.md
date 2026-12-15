# SPEC-010 — Gestión y cierre de caja

## Inspección y dependencias

Se revisaron AGENTS.md, SPEC-010 completa, RN-17 y la estructura de Django,
autenticación, modelos compartidos y cliente React. GitHub CLI localizó y recuperó
HU-61 #61 completa: absorbe HU-60, depende de HU-56/HU-59 y tiene 15 criterios.
No se encontraron contradicciones de alcance con RN-17.

Se conservaron los 11 commits de SPEC-009 y se publicó exclusivamente
feature/cancellations-refunds. PR #87 hacia main, en borrador, sin aprobación,
merge ni cierre de issues: https://github.com/agustinmend/AplicacionesWebFinal/pull/87.
Refs #54/#59; cita los resultados anteriores reales de 876 pruebas, sin atribuir
una ejecución nueva a la preparación de ese PR. No incluye SPEC-010.

feature/cash-management parte de f2213d888b3f0b27fe19beb9826085595871bd4d,
último commit revisado de SPEC-009, todavía sin integrar. Orden:
#79 → #80 → #81 → #82 → #83 → #84 → #85 → #86 → #87 → SPEC-010.
Todos los PR hacia main. SPEC-010 solo tendrá commits locales, sin push ni PR.

## Decisiones de implementación

- Caja se implementa exclusivamente en Django/DRF/ORM, con API → servicios →
  repositorios → modelos. No se crean rutas de caja ni modelos SQLAlchemy en Flask.
- Crear solo cash_expenses (seis campos) y cash_closings (13 campos), con UNIQUE
  sucursal/fecha e índices justificados. No persistir esperado, diferencia ni neto QR.
- Consultar Payment compartido directamente, sin HTTP entre backends ni copias.
- Resumen: una sentencia ORM con subconsultas agregadas evita multiplicar pagos
  por egresos y obtiene los cinco totales desde una misma instantánea PostgreSQL.
  transaction.atomic coordina el registro; no se supone que por sí solo unifique
  instantáneas de varias consultas bajo READ COMMITTED.
- Movimientos: UNION ALL de pagos/reembolsos y egresos con filtros/paginación SQL.
- Intervalos diarios America/La_Paz, inicio inclusivo y siguiente día exclusivo.
- Efectivo esperado = inicial + ingresos CASH − egresos − reembolsos CASH.
  Diferencia = contado − esperado; neto QR = ingresos QR − reembolsos QR.
- Conservar diferencias y esperado negativos. No bloquear cierres por diferencias
  ni bloquear Flask por una jornada cerrada. Advertir al comparar el cierre histórico
  con totales actuales, sin reescribir el cierre ni permitir reapertura.
- Reutilizar requires_auth, read:cash, create:cash-expenses y create:cash-closings.
  Los responsables y fechas provienen del contexto/backend. React usa djangoApi.
- Verificar reglas, límites de fechas, privacidad, concurrencia, historial y el
  recorrido real Flask → PostgreSQL → Django. Registrar resultados al ejecutarlos.
