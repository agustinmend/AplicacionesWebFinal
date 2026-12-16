# Informe de entrega — Óptica Río

Corte del 16/12/2026 en `refactor/frontend-ui`. Estado de implementación y
verificación local; no certifica integración a main ni despliegue público.

## Implementación y documentación

El proyecto mantiene React, Flask/SQLAlchemy, Django/DRF, PostgreSQL `content`,
Auth0 y Docker Compose. Las 15 tablas del dominio se crean mediante migraciones
Django. Flask implementa operación y portal; Django, caja y las tres vistas
administrativas. Los precios usan Strategy por funciones y los importes `Decimal`.
Las operaciones comerciales conservan reglas, permisos y transacciones existentes.

La [guía de casos de uso](../defense/CASOS-DE-USO.md) explica los recorridos por
rol. El [índice](../README.md) conecta todos los requisitos documentales con sus
archivos. Las [30 historias oficiales](../requirements/HISTORIAS-USUARIO.md)
conservan criterios y fuentes de GitHub. La [matriz general](../traceability/MATRIZ-GENERAL.md)
conecta entrevista, HU, regla/rol, issue, API y prueba. Los contratos por módulo
contienen los campos de entrada/salida y las restricciones; el inventario general
se contrastó con los decoradores Flask.

En esta corrección se resolvió la dependencia indebida de inventario al abrir el
área clínica, se reorganizaron selectores/formularios y acciones y se abren los
formularios y detalles de Graduaciones/Pedidos en diálogos. El error de cotización
se limpia al editar y el stock conflictivo se identifica. La lectura JWKS reintenta
una conexión fallida una vez; no se relaja la autorización.

## Pruebas realmente ejecutadas en este corte

| Verificación | Resultado |
|---|---|
| Flask con pruebas del host y base aislada | 630 aprobadas, 45,41 s |
| Django con pruebas del host y base de pruebas propia | 222 aprobadas, 8,18 s |
| React | 233 aprobadas, 13,58 s |
| JWKS real desde Flask | HTTP 200, dos claves, 1,49 s en esa medición |
| JWKS real desde Django | HTTP 200, dos claves |
| Compilación Vite | Aprobada, 3,70 s; aviso de bundle superior a 500 kB |
| Django system check | Sin problemas |
| Docker Compose | Cinco servicios saludables; solo Nginx publica 80 |
| Chrome, 1440 y 390 píxeles | Diálogos clínicos/comerciales sin desbordamiento horizontal; acciones separadas |
| Contrato general Flask | 58 combinaciones método/ruta, contrastadas con url_map sin faltantes ni sobrantes |

Estas suites incluyen casos de permisos, propiedad, reglas, errores, concurrencia
y recuperación descritos en sus archivos. No equivalen a un ensayo manual de
cada cuenta Auth0 ni a una medición de rendimiento en EC2. Los resultados
históricos de integración y generación están en sus informes; no se contabilizan
como reejecutados en este corte si no se hizo.

La comprobación visual utilizó identidades y filas sintéticas solo en una pestaña
aislada; las sucursales clínicas procedieron del catálogo local real (101 opciones
más «Todas»). No se usaron credenciales reales ni se registraron operaciones
comerciales desde ese navegador. Los enlaces locales de los documentos nuevos,
README y REGLAS se comprobaron sin referencias rotas.

Comandos: `docker compose exec -T frontend npm test`; contenedores efímeros de
Flask/Django con sus directorios `tests` montados. Flask recibió conexión a
`optica_audit_flask_20261216`; Django creó su base de pruebas. No ejecutar las
fixtures Flask contra la base de demostración. El README y los informes de
verificación contienen las instrucciones del entorno y las pruebas anteriores.

## Datos y direcciones

La carga autorizada local en `optica_rio` conserva nueve usuarios y sus asociaciones.
El informe previo registra 100.000 clientes, 110.000 productos, 100.000 promociones,
100.000 inventarios, 374.481 movimientos, 100.000 prescripciones, 100.000 pedidos,
200.000 detalles, 187.500 pagos, 100.000 egresos y 100.000 cierres. No se regeneraron
datos durante esta corrección. Tablas de referencia y usuarios no alcanzan
100.000: se requiere aceptación de esas excepciones, no presentar otra cosa.

Local: **http://localhost**, API Flask **/flask/api**, API Django **/django/api**.
Los nombres públicos configurados y el diagrama de despliegue están en
[arquitectura](../architecture/ARQUITECTURA.md). Su disponibilidad pública y
certificados actuales quedan pendientes de evidencia del despliegue real.

## Pendientes que requieren al autor o verificación adicional

- Completar fechas, identificación y enlaces a audios/consentimiento en las
  tres fichas de entrevista, según indicó el autor.
- Habilitar lectura de GitHub Projects, verificar campos de inicio/límite y
  vínculos reales con PR. No se modificaron ni cerraron issues o PR.
- Confirmar DNS/HTTPS/renovación y direcciones activas de EC2; medir allí recursos
  y rendimiento. La configuración y los datos locales no acreditan esa parte.
- Ensayar la presentación con las cuatro cuentas y los tres métodos de ingreso,
  revisando asociaciones y permisos reales sin divulgar tokens ni contraseñas.
- Atender los incumplimientos pendientes del informe de auditoría. Esta entrega
  no afirma que toda la rúbrica esté satisfecha por tener suites aprobadas.

El [informe de problemas](INFORME-PROBLEMAS.md) explica incidentes, causas,
soluciones y qué se haría distinto.

## Archivos de este incremento

- Interfaz: `PrescriptionsPage.jsx`, `OrdersPage.jsx`, `CustomerPicker.jsx`,
  `PrescriptionForm.jsx`, `OrderForm.jsx` y sus estilos; componente nuevo
  `Dialog.jsx` / `Dialog.css`; `ManagementPage.css` y pruebas de ambas pantallas.
- Backend: `common/auth/tokens.py`, `services/inventory.py` de Flask y pruebas
  `test_auth.py` de ambos backends y `test_customer_portal.py` de Flask.
- Documentación: README, REGLAS, índice documental, tres fichas de entrevista,
  matriz de roles, ADR-001 actualizado, ADR-002/003, arquitectura y diagramas,
  modelo completo, contrato general, 30 historias, matriz general, guía de casos
  de uso y ambos informes de entrega/problemas.

No se agregaron dependencias, tablas ni migraciones, ni se modificaron datos
comerciales existentes, cuentas Auth0 o estados de GitHub. Los commits permanecen
locales para revisión; no se realizó push, PR ni merge.
