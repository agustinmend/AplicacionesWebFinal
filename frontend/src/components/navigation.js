export const personalLinks = [
  { path: '/mis-pedidos', label: 'Mis pedidos', permission: 'read:own-orders', icon: 'orders', description: 'Consulta el historial y el estado de tus pedidos.' },
  { path: '/mis-graduaciones', label: 'Mis graduaciones', permission: 'read:own-prescriptions', icon: 'eye', description: 'Revisa tus medidas y prescripciones registradas.' },
  { path: '/solicitar-pedido', label: 'Solicitar pedido', permission: 'create:own-orders', icon: 'glasses', description: 'Prepara una solicitud para que la óptica la revise.' },
]

export const workspaceGroups = [
  { title: 'Atención y operación', items: [
    { path: '/clientes', label: 'Clientes', permission: 'read:customers', icon: 'users', description: 'Consulta y actualiza los datos de los clientes.' },
    { path: '/pedidos', label: 'Pedidos', permission: 'read:orders', icon: 'orders', description: 'Ventas, solicitudes y seguimiento de pedidos.' },
    { path: '/productos', label: 'Productos', permission: 'read:products', icon: 'glasses', description: 'Productos, características y precios de venta.' },
    { path: '/inventario', label: 'Inventario', permission: 'read:inventory', icon: 'box', description: 'Existencias y movimientos por sucursal.' },
    { path: '/graduaciones', label: 'Graduaciones', permission: 'read:prescriptions', icon: 'eye', description: 'Prescripciones e historial de graduaciones.' },
    { path: '/promociones', label: 'Promociones', permission: 'read:promotions', icon: 'tag', description: 'Consulta y configura las promociones.' },
  ] },
  { title: 'Administración', items: [
    { path: '/caja', label: 'Caja', permission: 'read:cash', icon: 'cash', description: 'Movimientos y cierre diario de caja.' },
    { path: '/reportes/utilidades', label: 'Utilidades', permission: 'read:profits', icon: 'chart', description: 'Resultados comerciales de las operaciones.' },
    { path: '/reportes/inventario', label: 'Reporte de inventario', permission: 'read:inventory-report', icon: 'box', description: 'Resumen y valoración de existencias.' },
    { path: '/reportes/finanzas', label: 'Resumen financiero', permission: 'read:financial-report', icon: 'chart', description: 'Ingresos, egresos y cierres de caja.' },
    { path: '/politicas-comerciales', label: 'Políticas comerciales', permission: 'read:policies', icon: 'settings', description: 'Parámetros de precios, descuentos y anticipos.' },
  ] },
]
