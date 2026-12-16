import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import CatalogPage from './CatalogPage'
import MyPrescriptionsPage from './MyPrescriptionsPage'
import MyOrdersPage from './MyOrdersPage'
import OrderRequestPage from './OrderRequestPage'
import OrdersPage from './OrdersPage'
import RequireAccess from '../auth/RequireAccess'
import { ApiError } from '../api/ApiError'

const mocks = vi.hoisted(() => ({ session: {}, api: Object.fromEntries([
  'getCatalogProducts', 'getCatalogProduct', 'getCatalogPromotions', 'getCatalogCategories', 'getCatalogBranches',
  'getOwnPrescriptions', 'getOwnPrescription', 'getOwnOrders', 'getOwnOrder', 'createOwnOrder',
  'getOrders', 'getOrder', 'getBranches', 'getProducts', 'getOrderPrescriptions', 'getPromotions', 'acceptOrder', 'rejectOrder', 'quoteOrderReview',
].map(name => [name, vi.fn()])) }))
vi.mock('../api/flask', () => ({ flaskApi: mocks.api }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))

const product = { id: 10, name: 'Montura pública', category_name: 'Monturas', sale_price: '200.00', brand: 'Marca', material: 'Titanio', color: 'Azul', size: 'M', requires_prescription: false, availability: [{ branch_id: 3, branch_name: 'Central', available: true }] }
const prescription = { id: 8, prescribed_at: '2026-12-15', origin: 'EXTERNAL', external_professional: 'Profesional externo', right_sphere: '-1.50', left_axis: 0, order_ids: [9] }
const order = { id: 9, customer_id: 7, customer_name: 'Cliente comercial', customer_phone: '70000000', branch_id: 3, branch_name: 'Central', origin: 'ONLINE', status: 'PENDING_REVIEW', order_type: 'DIRECT', created_at: '2026-12-15T12:00:00Z', total: '400.00', subtotal: '400.00', discount_amount: '0.00', paid_amount: '0.00', refunded_amount: '0.00', net_paid_amount: '0.00', paid_percentage: '0.00', pending_amount: '400.00', items: [{ id: 11, product_id: 10, product_name: product.name, quantity: 2, unit_price: '200.00', line_total: '400.00', prescription_id: null, requires_prescription: false }] }
const page = (items, extra = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...extra } })
function mount(component, path = '/') { return render(<MemoryRouter initialEntries={[path]}>{component}</MemoryRouter>) }

beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, roles: ['CUSTOMER'], permissions: ['read:own-orders', 'read:own-prescriptions', 'create:own-orders'], getAccessToken: vi.fn().mockResolvedValue('same-access-token'), signIn: vi.fn() }
  mocks.api.getCatalogProducts.mockResolvedValue(page([product]))
  mocks.api.getCatalogProduct.mockResolvedValue(product)
  mocks.api.getCatalogCategories.mockResolvedValue([{ id: 1, name: 'Monturas' }])
  mocks.api.getCatalogBranches.mockResolvedValue([{ id: 3, name: 'Central' }])
  mocks.api.getCatalogPromotions.mockResolvedValue(page([{ id: 4, name: 'Promoción informativa', description: 'Consultar condiciones en la óptica', starts_at: '2026-12-01T12:00:00Z', ends_at: '2026-12-31T12:00:00Z' }]))
  mocks.api.getOwnPrescriptions.mockResolvedValue(page([prescription]))
  mocks.api.getOwnPrescription.mockResolvedValue(prescription)
  mocks.api.getOwnOrders.mockResolvedValue(page([order]))
  mocks.api.getOwnOrder.mockResolvedValue(order)
  mocks.api.createOwnOrder.mockResolvedValue(order)
  mocks.api.getOrders.mockResolvedValue(page([order]))
  mocks.api.getOrder.mockResolvedValue(order)
  mocks.api.getBranches.mockResolvedValue([{ id: 3, name: 'Central' }])
  mocks.api.getProducts.mockResolvedValue(page([product]))
  mocks.api.getOrderPrescriptions.mockResolvedValue(page([prescription]))
  mocks.api.getPromotions.mockResolvedValue(page([]))
  mocks.api.acceptOrder.mockResolvedValue({ ...order, status: 'REGISTERED' })
  mocks.api.rejectOrder.mockResolvedValue({ ...order, status: 'REJECTED', pending_amount: '0.00' })
  mocks.api.quoteOrderReview.mockResolvedValue(order)
})
afterEach(cleanup)

it('permite catálogo público sin token con precio normal y promoción informativa', async () => {
  mocks.session.isAuthenticated = false
  mocks.session.permissions = []
  mount(<CatalogPage />)
  expect(screen.getByRole('status').textContent).toContain('Cargando catálogo')
  await screen.findByText('Precio normal: Bs 200.00')
  expect(screen.getByText('Consultar condiciones en la óptica')).toBeTruthy()
  expect(screen.getByText('Central: Disponible')).toBeTruthy()
  expect(mocks.session.getAccessToken).not.toHaveBeenCalled()
  expect(screen.queryByLabelText('Modalidad de descuento')).toBeNull()
  fireEvent.click(screen.getByText('Iniciar sesión para solicitar'))
  expect(mocks.session.signIn).toHaveBeenCalledWith('/catalogo')
  fireEvent.click(screen.getByText('Ver producto #10'))
  expect(await screen.findByRole('region', { name: 'Detalle público de producto' })).toBeTruthy()
  await waitFor(() => expect(mocks.api.getCatalogProduct).toHaveBeenCalledWith(10, expect.any(AbortSignal)))
})

it('envía filtros y paginación del catálogo al servidor', async () => {
  mocks.api.getCatalogProducts.mockImplementation(async query => page([product], { page: query.page, total: 40, total_pages: 2 }))
  mount(<CatalogPage />)
  await screen.findByText('Precio normal: Bs 200.00')
  for (const [label, field, value] of [['Buscar en el catálogo', 'search', 'montura'], ['Material', 'material', 'Titanio'], ['Color', 'color', 'Azul'], ['Categoría', 'category_id', '1'], ['Disponibilidad en sucursal', 'branch_id', '3'], ['Ordenar catálogo', 'sort_by', 'sale_price']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.api.getCatalogProducts.mock.lastCall[0]).toMatchObject({ [field]: value, page: 1 }))
  }
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Paginación de productos del catálogo' })).getByText('Siguiente'))
  await waitFor(() => expect(mocks.api.getCatalogProducts.mock.lastCall[0].page).toBe(2))
})

it('reintenta catálogo y muestra vacíos de productos y promociones', async () => {
  mocks.api.getCatalogProducts.mockRejectedValueOnce(new Error('Sin conexión')).mockResolvedValue(page([]))
  mocks.api.getCatalogPromotions.mockResolvedValue(page([]))
  mount(<CatalogPage />)
  await screen.findByText('Sin conexión')
  fireEvent.click(screen.getByText('Reintentar catálogo'))
  await screen.findByText('No hay productos para esta búsqueda.')
  expect(screen.getByText('No hay promociones vigentes.')).toBeTruthy()
})

it('descarta respuestas antiguas del catálogo', async () => {
  let finish
  mocks.api.getCatalogProducts.mockImplementationOnce(() => new Promise(resolve => { finish = resolve })).mockResolvedValue(page([{ ...product, name: 'Producto actual' }]))
  mount(<CatalogPage />)
  await waitFor(() => expect(finish).toBeTypeOf('function'))
  fireEvent.change(screen.getByLabelText('Buscar en el catálogo'), { target: { value: 'actual' } })
  await screen.findByText('Producto actual')
  await act(async () => finish(page([{ ...product, name: 'Respuesta antigua' }])))
  expect(screen.queryByText('Respuesta antigua')).toBeNull()
})

it('muestra medidas propias de solo lectura y pedidos relacionados', async () => {
  mount(<MyPrescriptionsPage />)
  await screen.findByText('-1.50')
  expect(screen.getByText('0')).toBeTruthy()
  expect(screen.queryByText('Guardar prescripción')).toBeNull()
  fireEvent.click(screen.getByText('Ver graduación #8'))
  const detail = await screen.findByRole('region', { name: 'Detalle de graduación propia' })
  await waitFor(() => expect(within(detail).getByRole('link', { name: 'Pedido #9' }).getAttribute('href')).toBe('/mis-pedidos?order=9'))
  expect(mocks.api.getOwnPrescription.mock.lastCall.slice(0, 2)).toEqual([8, 'same-access-token'])
  expect(document.activeElement).toBe(detail)
  fireEvent.click(within(detail).getByText('Cerrar graduación'))
  expect(screen.queryByRole('region', { name: 'Detalle de graduación propia' })).toBeNull()
  expect(document.activeElement).toBe(screen.getByText('Ver graduación #8'))
})

it('consulta filtros cronológicos de graduaciones desde el servidor', async () => {
  mount(<MyPrescriptionsPage />)
  await screen.findByText('-1.50')
  fireEvent.change(screen.getByLabelText('Orden cronológico'), { target: { value: 'asc' } })
  await waitFor(() => expect(mocks.api.getOwnPrescriptions.mock.lastCall[0]).toMatchObject({ sort_order: 'asc', page: 1 }))
  fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2026-12-01' } })
  await waitFor(() => expect(mocks.api.getOwnPrescriptions.mock.lastCall[0].date_from).toBe('2026-12-01'))
})

it('muestra ausencia de graduaciones y permite reintentar errores', async () => {
  mocks.api.getOwnPrescriptions.mockRejectedValueOnce(new Error('Cliente sin asociar')).mockResolvedValue(page([]))
  mount(<MyPrescriptionsPage />)
  await screen.findByText('Cliente sin asociar')
  fireEvent.click(screen.getByText('Reintentar graduaciones propias'))
  await screen.findByText('No tienes graduaciones registradas.')
})

it('muestra seguimiento propio listo para recoger y detalle con medidas', async () => {
  mocks.api.getOwnOrders.mockResolvedValue(page([{ ...order, status: 'READY' }]))
  mocks.api.getOwnOrder.mockResolvedValue({ ...order, status: 'READY', items: [{ ...order.items[0], prescription }] })
  mount(<MyOrdersPage />)
  await screen.findByText('Listo para recoger')
  fireEvent.click(screen.getByText('Ver mi pedido #9'))
  await screen.findByText('Mi pedido #9 · Central')
  expect(screen.getByText('-1.50')).toBeTruthy()
  expect(screen.getByText('Entrega estimada: Sin fecha confirmada')).toBeTruthy()
  expect(screen.getByRole('link', { name: 'Usar productos y graduaciones como referencia' }).getAttribute('href')).toBe('/solicitar-pedido?reference=9')
})

it.each(['CANCELLED', 'REJECTED'])('no presenta saldo exigible para %s', async status => {
  mocks.api.getOwnOrders.mockResolvedValue(page([{ ...order, status, pending_amount: '0.00' }]))
  mount(<MyOrdersPage />)
  await screen.findByText('Sin saldo exigible')
})

it('filtra pedidos propios y responde a errores de pertenencia', async () => {
  mocks.api.getOwnOrder.mockRejectedValue(new ApiError('Pedido no encontrado.', 404))
  mount(<MyOrdersPage />, '/mis-pedidos?order=999')
  await screen.findByText('Pedido no encontrado.')
  fireEvent.change(screen.getByLabelText('Estado'), { target: { value: 'REJECTED' } })
  await waitFor(() => expect(mocks.api.getOwnOrders.mock.lastCall[0]).toMatchObject({ status: 'REJECTED', page: 1 }))
  expect(screen.queryByText('Mi pedido #999')).toBeNull()
})

async function prepareRequest() {
  mount(<OrderRequestPage />)
  await waitFor(() => expect(screen.getByLabelText('Sucursal de la solicitud').options.length).toBe(2))
  fireEvent.change(screen.getByLabelText('Sucursal de la solicitud'), { target: { value: '3' } })
  await waitFor(() => expect(screen.getByLabelText('Producto').options.length).toBe(2))
  fireEvent.change(screen.getByLabelText('Producto'), { target: { value: '10' } })
  fireEvent.click(screen.getByText('Agregar a solicitud'))
  return within(screen.getByRole('form', { name: 'Solicitud de pedido' }))
}

it('muestra los resultados de búsqueda públicos en la solicitud sin permisos del personal', async () => {
  mocks.api.getCatalogProducts.mockImplementation(async query => page(query.search === 'Titanio' ? [{ ...product, id: 12, name: 'Montura de titanio' }] : [product]))
  mount(<OrderRequestPage />)
  await screen.findByRole('option', { name: 'Montura pública · Bs 200.00' })
  fireEvent.change(screen.getByLabelText('Sucursal de la solicitud'), { target: { value: '3' } })
  fireEvent.change(screen.getByLabelText('Buscar producto'), { target: { value: 'Titanio' } })
  await screen.findByRole('option', { name: 'Montura de titanio · Bs 200.00' })
  expect(screen.queryByRole('option', { name: 'Montura pública · Bs 200.00' })).toBeNull()
  expect(screen.getByLabelText('Producto').size).toBe(6)
  expect(screen.getByText(/1 producto encontrado/)).toBeTruthy()
  expect(mocks.api.getCatalogProducts.mock.lastCall[0]).toMatchObject({ search: 'Titanio', page: 1, branch_id: '3' })
  expect(mocks.api.getProducts).not.toHaveBeenCalled()
  fireEvent.change(screen.getByLabelText('Producto'), { target: { value: '12' } })
  fireEvent.click(screen.getByText('Agregar a solicitud'))
  expect(screen.getByLabelText('Cantidad de Montura de titanio').value).toBe('1')
})

it('muestra el estado vacío al buscar un producto que no existe en la solicitud', async () => {
  mocks.api.getCatalogProducts.mockImplementation(async query => page(query.search ? [] : [product]))
  mount(<OrderRequestPage />)
  await screen.findByRole('option', { name: 'Montura pública · Bs 200.00' })
  fireEvent.change(screen.getByLabelText('Buscar producto'), { target: { value: 'Inexistente' } })
  await screen.findByText('No hay productos para esta búsqueda.')
  expect(screen.getByText(/0 productos encontrados/)).toBeTruthy()
  expect(screen.getByText('Agregar a solicitud').disabled).toBe(true)
})

it('envía solo sucursal productos cantidades y prescripción, conservando el formulario tras error', async () => {
  mocks.api.createOwnOrder.mockRejectedValue(new Error('Producto no disponible'))
  const form = await prepareRequest()
  fireEvent.change(form.getByLabelText('Cantidad de Montura pública'), { target: { value: '3' } })
  expect(screen.queryByLabelText('Modalidad de descuento')).toBeNull()
  fireEvent.click(form.getByText('Enviar solicitud'))
  await screen.findByText('Producto no disponible')
  expect(form.getByLabelText('Cantidad de Montura pública').value).toBe('3')
  expect(mocks.api.createOwnOrder.mock.lastCall.slice(0, 2)).toEqual([{ branch_id: '3', items: [{ product_id: 10, quantity: '3', prescription_id: null }] }, 'same-access-token'])
  expect(form.getByText(/Importe preliminar sin descuentos: Bs 600.00/)).toBeTruthy()
})

it('reutiliza referencia propia con precio vigente y cantidades editables sin copiar descuentos ni pagos', async () => {
  mocks.api.getOwnOrder.mockResolvedValue({ ...order, discount_amount: '50.00', paid_amount: '100.00' })
  mocks.api.getCatalogProduct.mockResolvedValue({ ...product, sale_price: '250.00' })
  mocks.api.createOwnOrder.mockRejectedValue(new Error('Revisión pendiente'))
  mount(<OrderRequestPage />, '/solicitar-pedido?reference=9')
  const quantity = await screen.findByLabelText('Cantidad de Montura pública')
  expect(quantity.value).toBe('2')
  expect(screen.getByText('Precio normal vigente consultado: Bs 250.00')).toBeTruthy()
  fireEvent.change(quantity, { target: { value: '1' } })
  fireEvent.click(screen.getByText('Enviar solicitud'))
  await screen.findByText('Revisión pendiente')
  expect(mocks.api.createOwnOrder.mock.lastCall[0]).toEqual({ branch_id: '3', items: [{ product_id: 10, quantity: '1', prescription_id: null }] })
})

it('no muestra una referencia ajena y permite reintentar la preparación', async () => {
  mocks.api.getOwnOrder.mockRejectedValueOnce(new Error('Pedido no encontrado.')).mockResolvedValue(order)
  mount(<OrderRequestPage />, '/solicitar-pedido?reference=999')
  await screen.findByText(/No se pudo preparar la referencia/)
  expect(screen.queryByLabelText('Cantidad de Montura pública')).toBeNull()
  fireEvent.click(screen.getByText('Reintentar preparación'))
  await screen.findByLabelText('Cantidad de Montura pública')
})

it('bloquea doble envío mientras la solicitud está pendiente', async () => {
  mocks.api.createOwnOrder.mockImplementation(() => new Promise(() => {}))
  const form = await prepareRequest()
  fireEvent.submit(form.getByRole('button', { name: 'Enviar solicitud' }).closest('form'))
  fireEvent.submit(form.getByRole('button', { name: 'Enviando…' }).closest('form'))
  await waitFor(() => expect(mocks.api.createOwnOrder).toHaveBeenCalledTimes(1))
})

it('permite seleccionar una graduación propia en una solicitud personalizada', async () => {
  mocks.api.getCatalogProducts.mockResolvedValue(page([{ ...product, requires_prescription: true }]))
  mocks.api.createOwnOrder.mockRejectedValue(new Error('Solicitud por revisar'))
  const form = await prepareRequest()
  fireEvent.change(form.getByLabelText('Mi graduación para Montura pública'), { target: { value: '8' } })
  fireEvent.click(form.getByText('Enviar solicitud'))
  await screen.findByText('Solicitud por revisar')
  expect(mocks.api.createOwnOrder.mock.lastCall[0].items[0].prescription_id).toBe('8')
})

it.each(['1e3', '1.5', '-1'])('mantiene el formulario al escribir una cantidad inválida %s', async quantity => {
  const form = await prepareRequest()
  fireEvent.change(form.getByLabelText('Cantidad de Montura pública'), { target: { value: quantity } })
  expect(form.getByText(/Importe preliminar sin descuentos: Revisa las cantidades/)).toBeTruthy()
  expect(mocks.api.createOwnOrder).not.toHaveBeenCalled()
})

it.each([
  ['read:own-orders', <MyOrdersPage />], ['read:own-prescriptions', <MyPrescriptionsPage />], ['create:own-orders', <OrderRequestPage />],
])('protege la interfaz de %s', async (permission, component) => {
  mocks.session.permissions = []
  mount(<RequireAccess permission={permission}>{component}</RequireAccess>)
  expect(screen.getByText('Acceso denegado')).toBeTruthy()
  expect(mocks.api.getOwnOrders).not.toHaveBeenCalled()
})

it('limpia información privada al cerrar sesión y descarta respuestas pendientes', async () => {
  const view = mount(<RequireAccess permission="read:own-orders"><MyOrdersPage /></RequireAccess>)
  await screen.findByText('Ver mi pedido #9')
  mocks.session.isAuthenticated = false
  view.rerender(<MemoryRouter><RequireAccess permission="read:own-orders"><MyOrdersPage /></RequireAccess></MemoryRouter>)
  expect(screen.queryByText('Ver mi pedido #9')).toBeNull()
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
})

it('integra revisión autorizada en pedidos sin conceder selección de descuentos', async () => {
  mocks.session.permissions = ['read:orders', 'review:orders']
  mount(<OrdersPage />)
  fireEvent.click(await screen.findByText('Ver detalle'))
  fireEvent.click(await screen.findByText('Revisar y aceptar solicitud'))
  await screen.findByText('Revisar solicitud #9')
  expect(screen.queryByLabelText('Cliente del pedido')).toBeNull()
  expect(screen.queryByRole('option', { name: 'Promoción' })).toBeNull()
  fireEvent.click(screen.getByText('Cotizar pedido'))
  await waitFor(() => expect(mocks.api.quoteOrderReview).toHaveBeenCalled())
  fireEvent.click(screen.getByText('Aceptar solicitud y reservar'))
  await waitFor(() => expect(mocks.api.acceptOrder).toHaveBeenCalledWith(9, expect.objectContaining({ customer_id: 7, discount: { mode: 'NONE' } }), 'same-access-token', expect.any(AbortSignal)))
})

it('rechaza desde el módulo de pedidos y conserva el resultado', async () => {
  mocks.session.permissions = ['read:orders', 'review:orders']
  mount(<OrdersPage />)
  fireEvent.click(await screen.findByText('Ver detalle'))
  fireEvent.click(await screen.findByText('Rechazar solicitud'))
  await screen.findByText('Solicitud rechazada sin movimientos de inventario.')
  expect(mocks.api.rejectOrder.mock.lastCall.slice(0, 2)).toEqual([9, 'same-access-token'])
  expect(screen.queryByText('Revisar y aceptar solicitud')).toBeNull()
})
