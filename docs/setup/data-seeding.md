# Generación reproducible — SPEC-013

El comando Django `seed_data` construye escenarios de demostración y los valida
antes de confirmar la transacción. No llama a Auth0 ni a las API por cada fila.
No agrega tablas, columnas, migraciones, dependencias o ejecuciones automáticas
al arranque. Utiliza random.Random y Decimal de la biblioteca estándar.

## Identidades confirmadas

Se dejó preparado en este equipo `.seed-identities.json` con los seis auth0_sub
facilitados por el usuario. Ese archivo está ignorado por Git y Docker. El correo
GitHub quedó null porque no está confirmado. No se almacenaron contraseñas o tokens.
Para preparar el archivo en otro equipo, copiar `.seed-identities.example.json` y
reemplazar todos los marcadores con identidades confirmadas del mismo tenant.

Las claves admin, receptionist y optometrist únicamente seleccionan los actores de
los datos sintéticos; no asignan roles o permisos y no autorizan ninguna API.
La base conserva solo la proyección User con auth0_sub/nombre/email. Si ya existe,
no se modifica su nombre/email. No se crean cuentas externas ni usuarios masivos.

Las tres cuentas de clientes mantienen su Customer asociado si ya lo tienen. Si
todavía no tienen asociación, se vinculan explícitamente a los tres primeros
clientes sintéticos. El resto conserva user_id nulo. Si el cliente existente nació
después de --end-date, se rechaza la carga: no se cambia su fecha ni su asociación.

No versionar el archivo real ni agregar roles, permisos o secretos a sus entradas.
En Linux se puede proteger con chmod 600 .seed-identities.json. El montaje de los
ejemplos es de solo lectura y desaparece al terminar el contenedor efímero.

## Parámetros

| Parámetro | Valor por defecto y comportamiento |
|---|---|
| --count | 100000 nuevas filas base; se redondea hacia arriba al múltiplo de 16 para cubrir todos los escenarios |
| --seed | 42; orden y valores sintéticos deterministas |
| --batch-size | 1000, entre 1 y 5000; limita los bloques e inserciones |
| --branches | 100 sucursales sintéticas adicionales; usar 4 para ensayos pequeños |
| --start-date | Cuatro años de 365 días antes del fin; acepta YYYY-MM-DD |
| --end-date | Hoy en America/La_Paz; no permite futuro |
| --identities | /tmp/seed-identities.json dentro del contenedor |
| --validate-only | Solo consulta/verifica una carga existente; no inserta usuarios ni datos |

Cada carga ocupa un espacio de nombres `[DEMO-013 SEMILLA]` en campos de texto ya
existentes. Se conservan los datos reales, categorías y política única. Si se
detecta cualquier carga previa se verifica sin añadir filas; una semilla/cantidad
incompatible o una carga alterada produce error. No se ofrece --reset ni borrado.

Se bloquea otra ejecución simultánea del generador mediante un advisory lock de
PostgreSQL. Toda la carga y su validación son una transacción. Las FK se comprueban
inmediatamente para no acumular millones de comprobaciones diferidas en memoria.
Si hay un error, PostgreSQL revierte las inserciones; pueden quedar huecos de IDs,
como en cualquier secuencia de PostgreSQL. No se necesita restaurar datos reales.

## Orden y escenarios

1. Leer identidades, política y categorías. Conservar usuarios y asociaciones.
2. Crear sucursales de demostración y clientes sintéticos.
3. Crear productos, promociones, existencias y entradas/defectos/pérdidas iniciales.
4. Por lotes, crear prescripciones, pedidos, detalles, reservas, consumos,
   liberaciones, pagos y reembolsos según los ocho estados existentes.
5. Reconciliar cada inventario con sus movimientos; incluir cero y stock bajo.
6. Crear egresos y cierres únicos por sucursal/fecha con sus transacciones reales.
7. Verificar mínimos, FKs, saldos, propietarios, cronología y finanzas antes del commit.

Los pedidos tienen dos detalles. DIRECT y CUSTOM conservan precio/costo unitarios
y el porcentaje de anticipo de la política vigente al generar. Los CUSTOM incluyen
lentes con receta del cliente; hay prescripciones internas/externas y clientes con
varias o ninguna. Las solicitudes pendientes y rechazadas no tienen cobros,
descuentos ni reservas. Otros pedidos ONLINE representan solicitudes ya revisadas.

La fabricación consume materiales reservados. Entregar no consume dos veces esos
materiales; cancelar libera únicamente lo recuperable. RN-06 limita la devolución
al importe recibido menos materiales consumidos, sin descontar fabricación externa.
No hay importes negativos, crédito ficticio ni reembolsos superiores a lo permitido.

Los precios se construyen con Decimal y el margen de la política, sin modificarla.
Las promociones aplicadas eran válidas al crear el pedido y no se acumulan con
descuentos negociados. Las informativas vigentes/futuras usan el día de ejecución,
aunque se elija un período histórico. Solo dos quedan vigentes y tres futuras;
el resto se distribuye históricamente e incluye promociones deshabilitadas.

Los cierres reutilizan calculate_balance y day_bounds del servicio de caja.
Incluyen diferencias cero, -5 y +5, sin introducir una restricción general sobre
las diferencias permitidas por RN-17. La validación compara sus componentes con
las transacciones en America/La_Paz, sin usar la fecha del pedido como fecha del pago.

## Cantidades y excepciones

Para --count 100000 se crean 100000 clientes, promociones, inventarios,
prescripciones, pedidos, egresos y cierres; 200000 detalles y al menos 100000 pagos
y movimientos. El conteo real se imprime por tabla al terminar.

Hay un 10% adicional de productos de servicio sin stock: 110000 productos en total.
Se crean 100 sucursales **sintéticas**, además de las existentes, para aislar su caja
y no incorporar transacciones ficticias a sucursales reales. La migración inicial
conserva su sucursal demo: una base nueva acaba con 101 sucursales.

Los cierres completan jornadas enteras en todas las sucursales sintéticas, de modo
que una carga pequeña puede producir más cierres que --count. Se requieren al
menos ceil(cantidad / sucursales) días: 100000/100 = 1000 jornadas. Un período corto
se rechaza antes de escribir, sin inventar fechas futuras.

Se conservan las categorías existentes y una sola política; se utilizan seis
usuarios de demostración, además de cualquier usuario preexistente. No se generan
100000 usuarios ni políticas para aparentar cumplir la rúbrica.

## Ejecución mediante Compose

Primero usar una base de prueba nueva; no apuntar a EC2 en esta revisión. En esta
sesión se crearon bases locales nuevas y se aplicaron las migraciones existentes,
sin vaciar ni sobrescribir bases anteriores. Los nombres se conservaron para revisión.
Para seleccionar una base de prueba ya creada y migrada:

```bash
docker compose run --rm --no-deps --env POSTGRES_DB=NOMBRE_BD_PRUEBA --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 64 --seed 42 --batch-size 17 --branches 4 --start-date 2023-01-01 --end-date 2026-12-01
```

Sobre la base elegida en .env, después de revisar el destino:

```bash
docker compose run --rm migrate
docker compose run --rm --no-deps --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000
```

Producción, **solo cuando se autorice** y sobre la base de .env.prod:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml build django
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm migrate
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps --user 0 --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000
```

El usuario root se limita al comando efímero para leer el archivo con permisos 600.
No modifica los usuarios de ejecución de las API. No se monta código fuente.
La compatibilidad se probó con el Compose/imagen de producción y una base local
aislada de 64 filas base, sin conectarse a EC2.

Para revalidar el volumen local completo sin insertar:

```bash
docker compose run --rm --no-deps --env POSTGRES_DB=optica_seed_full_v2 --volume "${PWD}/.seed-identities.json:/tmp/seed-identities.json:ro" django python manage.py seed_data --count 100000 --seed 42 --batch-size 1000 --start-date 2023-01-01 --end-date 2026-12-01 --validate-only
```

## Reproducibilidad y límites

Usar la misma semilla, fechas, archivo de identidades, política, categorías y estado
inicial. Las promociones informativas dependen también del día de ejecución. La
prueba automatizada compara valores, relaciones y fechas con la misma condición
inicial; no depende de los IDs de secuencias consumidas por intentos revertidos.

Los cursores de validación leen 1000 filas a la vez. Los lotes de generación solo
mantienen el bloque actual y sus relaciones próximas; no cargan el conjunto entero.
Los resultados medidos están en [SPEC-013](../verification/SPEC-013.md). El tiempo
local no garantiza el mismo rendimiento en la EC2 de 2 vCPU/4 GB. Comprobar espacio
para datos, índices, WAL e imágenes, además del saldo del laboratorio, antes de usarla.
