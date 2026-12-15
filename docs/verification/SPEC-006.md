# SPEC-006 — Prescripciones — 15/12/2026

## Base, PR y orden de integración

Rama local feature/prescription-management, creada desde 84783ad, último commit
revisado de inventario. [PR #83 de SPEC-005](https://github.com/agustinmend/AplicacionesWebFinal/pull/83)
con destino main, en borrador y sin aprobación ni merge. El archivo proporcionado
SPEC-006 quedó fuera de su push y PR. No se creó otro commit de inventario porque
la implementación ya estaba guardada y validada.

Antes de publicarlo se recuperaron #24/#28/#30 y se repitieron 73 pruebas Flask,
11 Django y 24 React: 108 aprobadas. La descripción referencia también HU-05 #5 y
la evidencia completa de 536 pruebas registrada para SPEC-005.

Esta rama conserva las dependencias no integradas. Orden de integración previsto:
SPEC-001 (#79), SPEC-002 (#80), SPEC-003 (#81), SPEC-004 (#82), SPEC-005 (#83) y
después SPEC-006. Todos los PR tienen o tendrán main como destino. No se publica
esta rama ni se crea su PR antes de la revisión del usuario.

## Inspección previa y decisiones de alcance

Se revisaron AGENTS.md, SPEC-006 completa, REGLAS.md/RN-12 y las implementaciones
de clientes, sucursales, autenticación, serialización y paginación. GitHub CLI
recuperó completas HU-32 #32, HU-33 #33 y HU-37 #37, sin comentarios. No se editaron
ni cerraron issues. HU-37 conserva su dependencia HU-13 consignada en GitHub;
no se infirió una funcionalidad de promociones para las prescripciones.

Se implementarán solo los 17 campos aprobados y los tres endpoints previstos.
Las mediciones son opcionales individualmente, pero debe existir al menos una
medición no nula; cero cuenta como medición. No se presume que ambos ojos deban
tener un campo clínico concreto obligatorio no especificado. Ejes 0..180 y
distancia pupilar positiva son las condiciones expresas. Los límites de
DECIMAL(5,2) son de almacenamiento, no una certificación de adecuación clínica.

Los catálogos existentes se reutilizan mediante read:customers y read:inventory;
las operaciones clínicas usan únicamente read:prescriptions/create:prescriptions.
Estos permisos se asignan manualmente en Auth0, sin concesiones por nombres de rol.
No habrá tablas de consultas, diagnósticos, expiración ni pedidos.
