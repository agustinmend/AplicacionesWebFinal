# Documentación para la entrega y defensa

Corte documental: 16/12/2026. Este índice reúne la implementación y sus fuentes;
no sustituye evidencia externa ni certifica que todos los criterios estén completos.

| Requisito | Documento / evidencia | Situación |
|---|---|---|
| Casos de uso y demostración | [Guía para la defensa](defense/CASOS-DE-USO.md) | Guía del comportamiento implementado |
| Defensa de las reglas de negocio | [Funciones, líneas, ejemplos y pruebas](defense/REGLAS-EN-EL-CODIGO.md) | Las 13 reglas vigentes y sus limitaciones reales |
| Configuración y ejecución | [Entornos y despliegue](setup/entornos.md), [Auth0](setup/auth0.md) | Detalle trasladado desde el README principal |
| Tres entrevistas | [ENT-01](interviews/ENT-01.md), [ENT-02](interviews/ENT-02.md), [ENT-03](interviews/ENT-03.md) | Transcripciones existentes; fechas y consentimiento pendientes de acreditar |
| Reglas, validación, HTTP y prueba | [REGLAS.md](../REGLAS.md) y [reglas detalladas](rules) | Mantiene las brechas expresas; no se cambian reglas para declarar cumplimiento |
| Roles y permisos | [Roles](roles/ROLES.md) | Matriz confirmada por el autor, sin permisos locales derivados de roles |
| Decisiones y alternativas | [Auth0](adr/ADR-001-auth0-rbac.md), [reparto](adr/ADR-002-reparto-backends.md), [datos](adr/ADR-003-generacion-datos.md) | Una decisión por archivo |
| Arquitectura, comunicación y despliegue | [Arquitectura y diagramas](architecture/ARQUITECTURA.md) | Local verificado; URLs públicas configuradas, no acreditadas como operativas |
| Diagramas para el informe | [Componentes, despliegue, autenticación y BD](diagrams/README.md) | Fuentes Mermaid e imágenes SVG/PNG |
| Modelo y relaciones | [Modelo completo](models/MODELO-DATOS.md) | 15 tablas documentadas desde modelos Django |
| Endpoints, entradas, salidas y errores | [Contrato general](api/CONTRATO-API.md) y contratos enlazados | Inventario de rutas y contratos por módulo |
| Historias oficiales | [30 HU vigentes](requirements/HISTORIAS-USUARIO.md) | Copia consultada mediante GitHub CLI, con criterios y fuentes originales |
| Entrevista → HU → RN/rol → issue → API → prueba | [Matriz general](traceability/MATRIZ-GENERAL.md) | Enlaces a evidencia; no equivale a cierre de todos los criterios |
| GitHub Projects y fechas | [Planificación](traceability/MATRIZ-GENERAL.md#planificación-y-cierre) | Lectura bloqueada por falta de `read:project`; fechas no verificadas |
| Informe final y direcciones | [Informe de entrega](report/INFORME-FINAL.md) | Corte verificable y pendientes |
| Qué salió mal y lecciones | [Informe de problemas](report/INFORME-PROBLEMAS.md) | Causas verificadas separadas de hipótesis |
| Hallazgos anteriores | [Auditoría](audit/AUDITORIA-RUBRICA.md) y [plan](audit/PLAN-CORRECCIONES.md) | Históricos; no se declaran resueltos por esta documentación |

Para estudiar: comenzar por la guía de casos de uso, continuar con arquitectura,
roles y reglas, y terminar con el informe de problemas. Para entregar, completar
primero las evidencias personales y del despliegue marcadas como pendientes.
