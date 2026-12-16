# Guía de casos de uso para la defensa

## Cómo explicar el sistema

Óptica Río organiza la atención, los productos y el seguimiento de compras de una
óptica. React muestra la interfaz; Flask atiende la operación y el portal; Django
atiende caja y reportes y administra todas las migraciones. Ambos usan la misma
base PostgreSQL. Auth0 identifica al usuario y entrega un Access Token que ambas
API validan. El rol organiza la navegación; los permisos autorizan las operaciones.

No todos los botones corresponden a todos los roles. ADMIN no hereda permisos
clínicos ni registra ventas o cobros por el simple hecho de ser administrador.
Consultar la [matriz de roles](../roles/ROLES.md) para la distribución exacta.

## Preparar la demostración

1. Abrir `http://localhost` con Docker iniciado. Nginx es la entrada; no utilizar
   directamente los puertos de Flask, Django o Vite.
2. Usar las cuentas existentes en Auth0. No crear usuarios ni conceder roles
   desde PostgreSQL. No mostrar contraseñas, tokens o el archivo `.env` al exponer.
3. Elegir una sucursal con existencias del producto que se demostrará. Los datos
   sintéticos están identificados como DEMO; no son transacciones reales.
4. Usar un cliente que tenga prescripción si se demostrarán lentes graduados.
   Para el portal, la identidad debe estar asociada mediante `customers.user_id`.
5. Ensayar con operaciones de demostración identificables. Los pedidos, pagos,
   fabricación y cierres escriben datos; no pulsarlos solo para explorar.

## Optometrista: consultar y registrar una graduación

Objetivo: conservar medidas internas o externas de un cliente. Permisos:
`read:customers`, `read:prescriptions` y `create:prescriptions`, según la operación.

1. Entrar en **Graduaciones**. El historial general aparece en una tabla.
2. En **Buscar cliente**, escribir un nombre o teléfono y seleccionar el cliente
   en la lista visible **Cliente del historial**. Filtrar sucursal, origen o fechas
   cuando sea necesario. Cada filtro consulta al servidor; no carga todo el historial.
3. Pulsar **Ver medidas**: se abre el detalle en una ventana, sin desplazarse por
   la página. Es una consulta; no modifica medidas históricas.
4. Pulsar **Registrar prescripción**. En la ventana, seleccionar cliente y
   sucursal; indicar origen, fecha y las medidas de los ojos derecho e izquierdo.
5. Si es externa, registrar el profesional cuando se conozca. Un campo vacío
   significa «sin dato»; cero es una medida válida en los campos que lo permiten.
6. Guardar. El servidor valida referencias y medidas y toma al responsable del
   token autenticado. El nuevo registro aparece en el historial.

Resultado: una prescripción conservada con su origen, fecha y responsable.
No se gestionan diagnósticos, consultas clínicas completas ni vigencia automática.

## Recepcionista: venta directa y pedido personalizado

Objetivo: registrar una operación comercial con precios del servidor y reservas.

1. Entrar en **Clientes** y buscar al cliente. Si no existe, registrarlo con los
   datos requeridos. No vincular cuentas Auth0 desde ese formulario.
2. En **Pedidos**, pulsar **Registrar pedido**. Seleccionar cliente y sucursal.
3. Buscar y seleccionar productos; pulsar **Agregar producto** y ajustar cantidades.
   «Disponible» corresponde a esa sucursal. Cantidad uno también falla si no hay
   existencias disponibles. Las cantidades repetidas de un producto se suman.
4. Seleccionar una prescripción del mismo cliente cuando el producto la requiera.
   Recepción consulta su referencia comercial, sin obtener las medidas clínicas.
5. Elegir **Sin descuento**, o una modalidad para la que tenga permiso. Recepción
   está sujeta a los límites configurados; el permiso de revisión no concede descuentos.
6. Pulsar **Cotizar pedido** para comprobar importes y disponibilidad. La cotización
   no reserva unidades. Si falla, corregir la cantidad, sucursal o producto y volver
   a cotizar. El mensaje señala el producto y las cantidades implicadas.
7. Pulsar **Guardar pedido**. La API vuelve a validar todo y reserva de forma
   transaccional. La pantalla no decide precios, costos, tipo ni estado definitivo.

Una venta DIRECT no requiere fabricación. Un pedido CUSTOM sí la requiere; el
tipo se determina por los productos. Guardar no equivale a haber cobrado o entregado.

## Cliente: solicitar un pedido en línea

1. Consultar el **Catálogo** sin iniciar sesión. Los precios son normales;
   las promociones se muestran solo como información.
2. Iniciar sesión como CUSTOMER. **Mis graduaciones** muestra solo las propias;
   **Mis pedidos** muestra sus solicitudes y compras.
3. En **Solicitar pedido**, elegir sucursal, buscar y seleccionar productos de la
   lista y pulsar **Agregar a solicitud**. Indicar cantidad y graduación propia
   cuando corresponda. No puede establecer descuentos ni precios.
4. Enviar. Se crea ONLINE / PENDING_REVIEW, sin reservas, pagos ni fabricación.
5. Consultar **Mis pedidos** para conocer si se aceptó o rechazó. Un pedido propio
   anterior puede servir de referencia, con productos activos y precios actuales.

La pertenencia se comprueba en el backend a partir del `sub` autenticado. Cambiar
un identificador en la dirección no permite consultar datos de otro cliente.

## Personal: aceptar o rechazar una solicitud

1. En **Pedidos**, filtrar origen **En línea** y estado **PENDING_REVIEW**.
2. Abrir **Ver detalle**. El personal con `review:orders` ve las dos acciones separadas.
3. Para aceptar: **Revisar y aceptar solicitud**, verificar cantidades, sucursal,
   prescripciones y condiciones; cotizar y **Aceptar solicitud y reservar**.
4. La API revalida stock y reglas y cambia a REGISTERED junto con sus reservas
   en una sola transacción. Una cotización anterior no garantiza stock futuro.
5. Para rechazar: **Rechazar solicitud**. Se conserva el historial como REJECTED,
   sin movimientos de inventario ni devolución de un pago inexistente.

No aceptar ni rechazar repetidamente la misma solicitud. Si Auth0 devuelve 503
antes de validar el token, la operación comercial no llega a ejecutarse. Ante un
error de red con resultado desconocido, consultar el pedido antes de repetir acciones.

## Cobro, fabricación y entrega

1. Recepción abre el pedido registrado y registra únicamente dinero realmente
   recibido, en efectivo o QR. La verificación del QR ocurre fuera del sistema.
2. El servidor recalcula abonos y saldo; alcanzar el anticipo histórico mínimo
   permite confirmar el pedido. No se acepta un sobrepago.
3. Para CUSTOM, ADMIN autorizado inicia fabricación cuando se cumplen las
   condiciones y la finaliza al estar listo. No se inventa un laboratorio completo.
4. Recepción entrega o finaliza la venta con pago completo y condiciones de
   estado satisfechas. El servidor genera las salidas correspondientes.
5. Una cancelación o reembolso corresponde al personal con sus permisos
   específicos y conserva el historial. No se elimina un pedido para «deshacerlo».

```mermaid
stateDiagram-v2
    [*] --> PENDING_REVIEW: solicitud en línea
    [*] --> REGISTERED: registro presencial
    PENDING_REVIEW --> REJECTED: rechazar
    PENDING_REVIEW --> REGISTERED: aceptar y reservar
    REGISTERED --> CONFIRMED: anticipo mínimo
    CONFIRMED --> IN_MANUFACTURING: iniciar CUSTOM
    IN_MANUFACTURING --> READY: finalizar fabricación
    READY --> DELIVERED: entregar con pago completo
    CONFIRMED --> DELIVERED: finalizar DIRECT pagado
```

Esquema orientativo del recorrido principal. Las condiciones exactas y las
cancelaciones están en [estados de pedidos](../states/orders.md) y [REGLAS.md](../../REGLAS.md).

## Administrador: catálogo, inventario, políticas y reportes

El administrador prepara productos, precios mediante Strategy, promociones,
políticas e inventario. Una entrada suma existencias; DEFECT y LOSS registran
ajustes con historial. Se consulta el stock disponible de cada sucursal, separado
del reservado. Cambiar políticas no reescribe los porcentajes históricos de pedidos.

Las tres vistas administrativas consumen Django: utilidades, inventario y resumen
financiero. Los ingresos de caja y la utilidad no son el mismo concepto: la caja
atiende cobros/egresos de la jornada; la utilidad utiliza la lógica comercial
documentada. ADMIN consulta; la recepción autorizada registra egresos y cierres.

## Preguntas frecuentes para responder al docente

| Pregunta | Respuesta breve |
|---|---|
| ¿Por qué dos backends? | Reparto explícito: operación en Flask; control económico en Django; ambos por capas y una base común. |
| ¿Por qué migra Django lo de Flask? | Hay una sola autoridad sobre el esquema, que evita migraciones incompatibles. |
| ¿Qué es Strategy aquí? | Un diccionario selecciona la función de precio por porcentaje, ganancia fija o precio manual. |
| ¿Qué garantiza una transacción? | Pedido y reservas se confirman juntos o se revierten juntos. Los bloqueos controlan operaciones concurrentes. |
| ¿Rol y permiso son lo mismo? | El rol agrupa permisos en Auth0 y organiza la interfaz; cada API exige permisos concretos del Access Token. |
| ¿Un administrador ve graduaciones? | Solo si Auth0 le concede el permiso clínico; ADMIN no lo concede por sí solo. |
| ¿Qué son los datos masivos? | Escenarios sintéticos reproducibles por semilla, con relaciones y validaciones; no se crean usuarios masivos en Auth0. |
| ¿Está todo verificado en producción? | No. Separar las pruebas locales de la evidencia HTTPS/EC2 y de los ensayos manuales pendientes. |
