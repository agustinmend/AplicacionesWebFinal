# Frontend — identidad visual de Óptica Río

Rediseño del 16/12/2026 en **refactor/frontend-ui**, a partir de **2d91b3f**. Se conservan los incrementos y documentos anteriores. No se modifica main, no se publica la rama y no se crea PR.

## Alcance

Cambios de presentación y experiencia de uso en los 18 componentes de página existentes: portada, catálogo, cuatro espacios por rol mediante RolePage, clientes, productos, políticas, promociones, inventario, graduaciones, pedidos, caja, los tres reportes, pedidos/graduaciones propios, solicitud en línea y página no encontrada. Los estados de acceso también comparten la identidad visual.

Se conservan rutas, guards, permisos, campos, acciones, filtros, cálculos, estados, carga de datos y contratos API. No se incorporan funciones comerciales ni correcciones de reglas de la auditoría anterior. El rediseño original conservó Flask, Django, base de datos, migraciones, infraestructura y variables. La corrección posterior del acceso local y población de la base habitual se documenta al final.

La referencia comercial fue [Ópticas Pauker](https://opticaspauker.com/): encabezado claro, jerarquía de navegación, espacio para imágenes y grilla de productos. No se copiaron imágenes, marcas, productos, precios, servicios ni promociones de ese sitio. El único recurso de marca añadido es el PNG original aportado por el usuario, sin modificar sus bytes.

## Sistema visual

Variables centralizadas en [tokens.css](src/styles/tokens.css); normalización y foco en [base.css](src/styles/base.css).

| Uso | Color |
|---|---|
| Marca | #d0021b |
| Marca al interactuar | #ad0016 |
| Texto principal | #202124 / #34363b |
| Texto secundario | #696b73 |
| Superficie | #ffffff |
| Fondo general | #f5f5f4 |
| Fondo editorial | #f2efeb |
| Éxito | #226347 sobre #edf6f0 |
| Advertencia | #875611 sobre #fff7e7 |
| Error | #b32632 sobre #fff0f0 |
| Información | #315e82 sobre #eef4fa |
| Foco visible | #245fa5 |

Tipografía de sistema Segoe UI/Helvetica Neue/Arial para trabajo y lectura; Georgia para títulos comerciales. No hay fuentes descargadas ni dependencias adicionales. Los tokens reúnen espaciado, radios, tamaños de controles, bordes y dos sombras discretas. Sin degradados ni animaciones decorativas; se respeta prefers-reduced-motion.

La comprobación de contraste de las combinaciones principales dio: marca/blanco 5,67:1; texto/blanco 12,09:1; secundario/fondo 4,87:1; éxito 6,47:1; advertencia 5,85:1; error 5,86:1; información 6,21:1. No sustituye una evaluación completa de accesibilidad.

## Organización y componentes

- AppLayout organiza la superficie comercial y la de trabajo. La sidebar reúne exactamente los permisos de navegación anteriores. navigation.js contiene etiquetas y enlaces de presentación, sin asignar permisos a roles.
- SessionNavigation conserva inicio/cierre de sesión, error y reintento de perfil. Muestra enlaces propios por permiso, acceso al área de trabajo y espacios de los roles existentes.
- Brand reutiliza el logo; Icon reúne SVG sencillos, sin biblioteca de iconos.
- Button conserva handlers, type y disabled; permite variantes visuales secundarias y discretas.
- Pagination mantiene página, límites y callbacks anteriores. Se presenta como un bloque BEM propio.
- ProductImage mantiene imágenes del backend, carga diferida y manejo de error. Si falta imagen, muestra una indicación explícita; el icono no representa un producto comercial inventado.
- StatusBadge agrega únicamente un tono visual a estados ya recibidos. No determina transiciones ni reemplaza autorizaciones.
- SiteFooter contiene marca y enlaces existentes, sin teléfonos, direcciones, testimonios o promesas comerciales inventadas.
- ManagementPage/ManagementForm comparten tablas, filtros, mensajes y campos. Los estilos particulares permanecen junto a cada página/componente; no se concentra todo en una hoja.
- API, hooks, contextos de autenticación, RequireAccess y roles originales permanecen sin cambios.

BEM en todos los estilos: cada bloque mantiene sus elementos y modificadores, como product-card__media, app-layout__link--active y status-badge--warning. Verificación estática: **30 archivos CSS, 183 nombres de clase, sin nombres fuera de la convención comprobada**. Sin estilos inline añadidos ni framework CSS.

## Presentación y accesibilidad

Catálogo: filtros principales, opciones adicionales desplegables, grilla de cuatro/tres/dos/una columnas según espacio, imágenes proporcionadas por API, características, precios normales, disponibilidad desplegable, promociones informativas y detalle. No se calcula un descuento promocional en la interfaz.

Personal: sidebar por permisos, acción principal diferenciada, tablas legibles, formularios y selectores consistentes, indicadores con cifras completas y etiquetas de estado. No se ocultaron columnas ni acciones para obtener el diseño móvil: las tablas se desplazan dentro de su contenedor.

Cliente: encabezados comerciales, historial propio, medidas, seguimiento y solicitud con todos los campos y comportamientos anteriores.

Se conserva el foco visible. Hay enlace para saltar al contenido; menú del personal con aria-expanded/aria-controls; Escape cierra menús y devuelve el foco. El menú de cuenta conserva un nombre accesible incluso cuando el nombre visual se oculta en móvil. El detalle del catálogo recibe el foco y lo devuelve al botón original al cerrarse. Carga/error/vacío/éxito y formularios rechazados conservan los comportamientos existentes.

## Pruebas ejecutadas

```bash
docker compose exec -T frontend npm test -- --maxWorkers=1
docker compose exec -T frontend npm run build
```

Resultado final: **230 pruebas aprobadas en 20 archivos, 0 fallidas, en 33,31 s**. Son las 220 existentes conservadas y 10 nuevas de navegación, roles, múltiples roles, permisos visibles, menú, foco e inicio/cierre de sesión en AppLayout.test.jsx.

Compilación correcta: 130 módulos, 2,81 s; JS 711,46 kB (gzip 196,70 kB), CSS 37,82 kB (gzip 6,88 kB), logo 102 kB. Persiste la advertencia previa de Vite sobre un chunk mayor de 500 kB; no se cambió el umbral ni se añadieron dependencias para ocultarla.

Pruebas de roles usan escenarios controlados de contexto de sesión; **no constituyen inicios de sesión reales en Auth0**. El recorrido visual privado con cuentas reales de ADMIN, RECEPTIONIST, OPTOMETRIST y CUSTOMER queda para revisión manual. No se cambiaron las pruebas existentes ni la política de Auth0.

## Comprobación en Chrome

Se capturó la portada anterior y se comparó con el resultado. Se inspeccionó también la referencia pública. El navegador integrado falló al iniciar por un error de recursos del entorno; se utilizó Chrome instalado, sin ventana y con perfil temporal independiente.

Se revisaron portada y catálogo, estados vacíos y catálogo con datos, a 1440×1050, 768×1024 y 390×844 según las capturas. No hubo desbordamiento horizontal de página en las mediciones ni errores de consola/carga de recursos en las páginas comprobadas.

El catálogo habitual local estaba vacío. Para revisar tarjetas sin inventar datos se levantaron temporalmente el mismo código Flask y Vite con la base de ensayo **optica_seed_full_v2**, mediante una URL de PostgreSQL con default_transaction_read_only=on. No se ejecutaron migraciones, generación ni escrituras. No se guardaron esas variables en archivos ni se cambió Compose.

El recorrido sobre esa API existente comprobó:

1. Veinte tarjetas provenientes del backend.
2. Tab al enlace de salto y Enter al contenido principal.
3. Apertura de filtros adicionales con teclado.
4. Búsqueda de un producto realmente devuelto por API.
5. Ausencia de resultados y recuperación al limpiar la búsqueda.
6. Paso a la página 2 con Enter.
7. Apertura del detalle con teclado y foco en su región.
8. Cierre del detalle con retorno al botón original.

Durante ese recorrido solo se observaron métodos GET y cero errores de consola. El script externo de revisión necesitó corregir un selector y el envío de Enter antes de completar el recorrido; no se modificó la aplicación para eludir una prueba fallida.

Las herramientas/capturas temporales se guardaron fuera del repositorio. Los servicios de vista previa se detuvieron después de la revisión; los servicios habituales siguen disponibles. La aplicación habitual conserva sus fuentes de datos: no se le cambió la base para mostrar el diseño.

## Comprobaciones de alcance

Se compararon rutas y props de RequireAccess con 2d91b3f, y los 14 permisos de navegación con SessionNavigation anterior. En la revisión original se comprobó que transporte API, hooks, configuración de Auth0, backends e infraestructura no tenían diferencias; el ajuste posterior del puerto local se registra abajo. El hash del logo coincide con el adjunto original. fetch sigue exclusivamente en api/api.js.

No se verificó el despliegue remoto ni se ejecutaron operaciones comerciales reales. No se afirma haber recorrido manualmente todas las pantallas privadas; su comportamiento está cubierto por las suites existentes y la nueva navegación, y requiere revisión visual con cuentas reales.

## Archivos del rediseño original

Inventario completo de 62 archivos de frontend creados/modificados respecto de la base, incluida esta guía:

- [README.md](README.md)
- [src/App.jsx](src/App.jsx)
- [src/assets/optica-rio-logo.png](src/assets/optica-rio-logo.png)
- [src/auth/AuthState.css](src/auth/AuthState.css)
- [src/components/AppLayout.css](src/components/AppLayout.css)
- [src/components/AppLayout.jsx](src/components/AppLayout.jsx)
- [src/components/AppLayout.test.jsx](src/components/AppLayout.test.jsx)
- [src/components/Brand.css](src/components/Brand.css)
- [src/components/Brand.jsx](src/components/Brand.jsx)
- [src/components/Button.css](src/components/Button.css)
- [src/components/Button.jsx](src/components/Button.jsx)
- [src/components/CashSummary.css](src/components/CashSummary.css)
- [src/components/ConnectionStatus.css](src/components/ConnectionStatus.css)
- [src/components/Icon.jsx](src/components/Icon.jsx)
- [src/components/OrderForm.css](src/components/OrderForm.css)
- [src/components/OrderPayments.css](src/components/OrderPayments.css)
- [src/components/OrderReversals.css](src/components/OrderReversals.css)
- [src/components/OrderWorkflow.css](src/components/OrderWorkflow.css)
- [src/components/Pagination.css](src/components/Pagination.css)
- [src/components/Pagination.jsx](src/components/Pagination.jsx)
- [src/components/PrescriptionForm.css](src/components/PrescriptionForm.css)
- [src/components/ProductCard.css](src/components/ProductCard.css)
- [src/components/ProductForm.css](src/components/ProductForm.css)
- [src/components/ProductImage.css](src/components/ProductImage.css)
- [src/components/ProductImage.jsx](src/components/ProductImage.jsx)
- [src/components/ReportIndicators.css](src/components/ReportIndicators.css)
- [src/components/SessionNavigation.css](src/components/SessionNavigation.css)
- [src/components/SessionNavigation.jsx](src/components/SessionNavigation.jsx)
- [src/components/SiteFooter.css](src/components/SiteFooter.css)
- [src/components/SiteFooter.jsx](src/components/SiteFooter.jsx)
- [src/components/StatusBadge.css](src/components/StatusBadge.css)
- [src/components/StatusBadge.jsx](src/components/StatusBadge.jsx)
- [src/components/navigation.js](src/components/navigation.js)
- [src/pages/CashPage.css](src/pages/CashPage.css)
- [src/pages/CashPage.jsx](src/pages/CashPage.jsx)
- [src/pages/CatalogPage.css](src/pages/CatalogPage.css)
- [src/pages/CatalogPage.jsx](src/pages/CatalogPage.jsx)
- [src/pages/CommercialPoliciesPage.jsx](src/pages/CommercialPoliciesPage.jsx)
- [src/pages/CustomersPage.jsx](src/pages/CustomersPage.jsx)
- [src/pages/FinancialReportPage.jsx](src/pages/FinancialReportPage.jsx)
- [src/pages/HomePage.css](src/pages/HomePage.css)
- [src/pages/HomePage.jsx](src/pages/HomePage.jsx)
- [src/pages/InventoryPage.css](src/pages/InventoryPage.css)
- [src/pages/InventoryPage.jsx](src/pages/InventoryPage.jsx)
- [src/pages/InventoryReportPage.jsx](src/pages/InventoryReportPage.jsx)
- [src/pages/MyOrdersPage.jsx](src/pages/MyOrdersPage.jsx)
- [src/pages/MyPrescriptionsPage.jsx](src/pages/MyPrescriptionsPage.jsx)
- [src/pages/NotFoundPage.css](src/pages/NotFoundPage.css)
- [src/pages/NotFoundPage.jsx](src/pages/NotFoundPage.jsx)
- [src/pages/OrderRequestPage.jsx](src/pages/OrderRequestPage.jsx)
- [src/pages/OrdersPage.jsx](src/pages/OrdersPage.jsx)
- [src/pages/PortalPage.css](src/pages/PortalPage.css)
- [src/pages/PrescriptionsPage.jsx](src/pages/PrescriptionsPage.jsx)
- [src/pages/ProductsPage.jsx](src/pages/ProductsPage.jsx)
- [src/pages/ProfitsReportPage.jsx](src/pages/ProfitsReportPage.jsx)
- [src/pages/PromotionsPage.jsx](src/pages/PromotionsPage.jsx)
- [src/pages/RolePage.css](src/pages/RolePage.css)
- [src/pages/RolePage.jsx](src/pages/RolePage.jsx)
- [src/styles/ManagementForm.css](src/styles/ManagementForm.css)
- [src/styles/ManagementPage.css](src/styles/ManagementPage.css)
- [src/styles/base.css](src/styles/base.css)
- [src/styles/tokens.css](src/styles/tokens.css)

## Corrección del acceso local y población de la base habitual

Por solicitud posterior del usuario, Nginx publica el puerto 80: http://127.0.0.1 y http://localhost. Las URL locales de React usan /flask/api y /django/api; CORS y CSRF contemplan ambos orígenes sin 8088. La portada deja de mostrar el estado de los servicios y de consultar su salud.

Los dos backends conservan **optica_rio**. Se ejecutó allí el comando seed_data existente, sin cambiar de base ni copiar la de ensayo. No se modificó el generador ni se borraron datos. Los nueve usuarios previos conservaron exactamente id, auth0_sub, nombre y correo, comprobado mediante huella antes/después.

Comando ejecutado en PowerShell:

```powershell
docker compose run --rm --no-deps -T --env POSTGRES_DB=optica_rio --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000 --branches 100 --start-date 2023-01-01 --end-date 2026-12-01
```

Resultado: 110000 productos, 100000 clientes y 100000 pedidos en optica_rio, confirmados desde Flask y Django. También se generaron sus registros relacionados y pasaron las validaciones de coherencia del comando. Tiempo: 257,14 s; RSS máximo: 244,9 MiB. Hay 101 sucursales en total: 100 generadas y una previa.

El catálogo público por Nginx devuelve HTTP 200, 20 productos por página y 104736 resultados activos, tanto en 127.0.0.1 como en localhost. Los demás productos conservan el estado de inactividad previsto por la generación.

Verificación posterior: 230 pruebas frontend aprobadas en 39,71 s; build correcto (128 módulos, 3,14 s); nginx -t correcto; frontend, ambas API, Nginx y PostgreSQL sanos. Se conservó la advertencia de Vite por tamaño del bundle. El cambio de origen requiere autorizar las URL sin 8088 en Auth0 si todavía no lo están; no se alteró el tenant.

La corrección posterior también modifica frontend/index.html para usar el logo como icono de pestaña y eliminar el 404 de favicon. La portada y el catálogo en el puerto 80 se comprobaron en Chrome sin errores de consola. Los archivos locales de configuración privados siguen ignorados por Git.
