import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import OrdersPage from './OrdersPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), detail: vi.fn(), create: vi.fn(), update: vi.fn(), quote: vi.fn(), customers: vi.fn(), products: vi.fn(), branches: vi.fn(), prescriptions: vi.fn(), promotions: vi.fn(), cancellation: vi.fn(), cancel: vi.fn(), summary: vi.fn(), refund: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getOrders: (...args) => mocks.list(...args), getOrder: (...args) => mocks.detail(...args), createOrder: (...args) => mocks.create(...args), updateOrder: (...args) => mocks.update(...args), quoteOrder: (...args) => mocks.quote(...args),
  getCustomers: (...args) => mocks.customers(...args), getProducts: (...args) => mocks.products(...args), getBranches: (...args) => mocks.branches(...args), getOrderPrescriptions: (...args) => mocks.prescriptions(...args), getPromotions: (...args) => mocks.promotions(...args),
  getCancellationPreview: (...args) => mocks.cancellation(...args), cancelOrder: (...args) => mocks.cancel(...args), getRefundSummary: (...args) => mocks.summary(...args), registerRefund: (...args) => mocks.refund(...args),
} }))
const customer = { id: 7, full_name: 'Ana comercial', phone: '70012345' }
const product = { id: 10, name: 'Lente comercial', requires_prescription: true, requires_manufacturing: true, tracks_stock: true, sale_price: '200.00', availability: { available_quantity: 5 } }
const order = { id: 9, customer_id: 7, customer_name: customer.full_name, customer_phone: customer.phone, branch_id: 3, branch_name: 'Central', created_by_name: 'Recepcionista', status: 'REGISTERED', order_type: 'CUSTOM', origin: 'IN_STORE', created_at: '2026-12-15T12:00:00Z', estimated_delivery_date: '2026-12-22', minimum_deposit_percentage: '50.00', minimum_deposit: '200.00', subtotal: '400.00', total: '400.00', discount_amount: '0.00', discount_applied_by_id: null, promotion_id: null, discount_reason: null, items: [{ id: 11, product_id: 10, product_name: product.name, quantity: 2, unit_price: '200.00', line_total: '400.00', prescription_id: 8, requires_prescription: true }] }
const page = (items, pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:orders', 'create:orders', 'update:orders', 'apply:discounts'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.list.mockResolvedValue(page([order]))
  mocks.detail.mockResolvedValue(order)
  mocks.create.mockResolvedValue(order)
  mocks.update.mockResolvedValue(order)
  mocks.quote.mockResolvedValue(order)
  mocks.customers.mockResolvedValue(page([customer]))
  mocks.products.mockResolvedValue(page([product]))
  mocks.branches.mockResolvedValue([{ id: 3, name: 'Central' }])
  mocks.prescriptions.mockResolvedValue(page([{ id: 8, origin: 'INTERNAL', prescribed_at: '2026-12-15' }]))
  mocks.promotions.mockResolvedValue(page([{ id: 5, name: 'Promoción vigente' }]))
})
afterEach(() => { cleanup(); vi.useRealTimers() })

it('cancela desde el detalle y actualiza listado, estado y opciones sin devolver automáticamente', async () => {
  mocks.session.permissions.push('cancel:orders', 'create:refunds')
  const cancelled = { ...order, status: 'CANCELLED', pending_amount: '0.00', refunded_amount: '0.00' }
  const summary = { paid_amount: '0.00', refunded_amount: '0.00', maximum_refundable: '0.00' }
  mocks.cancellation.mockResolvedValue({ ...summary, status: 'REGISTERED', manufacturing_started: false, releasable_items: [] })
  mocks.cancel.mockImplementation(async () => { mocks.list.mockResolvedValue(page([cancelled])); return { order: cancelled, refund_summary: summary } })
  mocks.summary.mockResolvedValue(summary)
  render(<OrdersPage />)
  fireEvent.click(await screen.findByRole('button', { name: 'Ver pedido 9' }))
  fireEvent.click(await screen.findByText('Consultar cancelación'))
  fireEvent.click(await screen.findByText('Confirmar cancelación definitiva'))
  await screen.findByRole('cell', { name: 'CANCELLED' })
  expect(screen.getByRole('cell', { name: 'Sin saldo exigible' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Editar pedido 9' })).toBeNull()
  expect(screen.queryByText('Consultar cancelación')).toBeNull()
  expect(mocks.refund).not.toHaveBeenCalled()
  await screen.findByText('No hay importe disponible para nuevos reembolsos.')
})

async function openForm() {
  await screen.findByRole('button', { name: 'Ver pedido 9' })
  fireEvent.click(screen.getByRole('button', { name: 'Registrar pedido' }))
  const form = within(screen.getByRole('form'))
  await waitFor(() => expect(form.getByLabelText('Cliente del pedido').options.length).toBe(2))
  fireEvent.change(form.getByLabelText('Cliente del pedido'), { target: { value: '7' } })
  fireEvent.change(form.getByLabelText('Sucursal del pedido'), { target: { value: '3' } })
  await waitFor(() => expect(form.getByLabelText('Producto').options.length).toBe(2))
  fireEvent.change(form.getByLabelText('Producto'), { target: { value: '10' } })
  fireEvent.click(form.getByText('Agregar producto'))
  await waitFor(() => expect(form.getByLabelText('Prescripción de Lente comercial').options.length).toBe(2))
  fireEvent.change(form.getByLabelText('Prescripción de Lente comercial'), { target: { value: '8' } })
  return form
}

it('consulta pedidos con token, estados reales y totales del servidor', async () => {
  render(<OrdersPage />)
  expect(screen.getByText('Cargando pedidos…')).toBeTruthy()
  await screen.findByRole('button', { name: 'Ver pedido 9' })
  expect(mocks.list.mock.lastCall.slice(0, 2)).toEqual([expect.objectContaining({ page: 1, sort_order: 'desc' }), 'access-token'])
  expect(screen.getByRole('cell', { name: 'REGISTERED' })).toBeTruthy()
  expect(screen.queryByText('Pagar')).toBeNull()
})

it('filtra y pagina desde el servidor', async () => {
  mocks.list.mockImplementation(async query => page([order], { page: query.page, total: 40, total_pages: 2 }))
  render(<OrdersPage />)
  await screen.findByRole('button', { name: 'Ver pedido 9' })
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Paginación de pedidos' })).getByText('Siguiente'))
  await waitFor(() => expect(mocks.list.mock.lastCall[0].page).toBe(2))
  for (const [label, value, field] of [['Sucursal', '3', 'branch_id'], ['Estado', 'CONFIRMED', 'status'], ['Tipo', 'DIRECT', 'order_type'], ['Origen', 'IN_STORE', 'origin'], ['Ordenar por', 'id', 'sort_by'], ['Dirección', 'asc', 'sort_order'], ['Resultados por página', '50', 'limit']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ [field]: field === 'limit' ? 50 : value, page: 1 }))
  }
  fireEvent.change(screen.getByLabelText('Desde (hora de Bolivia)'), { target: { value: '2026-12-15T08:00' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0].starts_at).toBe('2026-12-15T08:00-04:00'))
})

it('reintenta consultas fallidas y distingue ausencia de pedidos', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(page([]))
  render(<OrdersPage />)
  await screen.findByText('Sin conexión.')
  fireEvent.click(screen.getByText('Reintentar pedidos'))
  await screen.findByText('No hay pedidos para esta consulta.')
})

it('ignora respuestas antiguas de búsquedas', async () => {
  let finish
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve })).mockResolvedValue(page([{ ...order, id: 12 }]))
  render(<OrdersPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const signal = mocks.list.mock.lastCall[2]
  vi.useFakeTimers()
  fireEvent.change(screen.getByLabelText('Buscar pedido, cliente o teléfono'), { target: { value: '12' } })
  expect(signal.aborted).toBe(true)
  await act(async () => { await vi.advanceTimersByTimeAsync(300) })
  await act(async () => finish(page([order])))
  expect(screen.queryByRole('button', { name: 'Ver pedido 9' })).toBeNull()
  expect(screen.getByRole('button', { name: 'Ver pedido 12' })).toBeTruthy()
})

it('registra sin enviar precios, costos, estados o totales y recarga el listado', async () => {
  render(<OrdersPage />)
  const form = await openForm()
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '2' } })
  fireEvent.click(form.getByText('Guardar pedido'))
  await screen.findByText('Pedido guardado.')
  expect(mocks.create.mock.lastCall.slice(0, 2)).toEqual([{ customer_id: 7, branch_id: '3', estimated_delivery_date: '', items: [{ product_id: 10, quantity: '2', prescription_id: '8' }], discount: { mode: 'NONE' } }, 'access-token'])
  expect(mocks.list.mock.calls.length).toBeGreaterThan(1)
  expect(mocks.products.mock.lastCall[0]).toMatchObject({ branch_id: '3', tracks_stock: '', is_active: 'true', limit: 20 })
  expect(mocks.prescriptions.mock.lastCall[0]).toMatchObject({ customer_id: 7, page: 1 })
})

it('conserva el formulario ante errores de stock o descuento', async () => {
  mocks.create.mockRejectedValueOnce(new ApiError('Stock insuficiente.', 409)).mockResolvedValue(order)
  render(<OrdersPage />)
  const form = await openForm()
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '6' } })
  fireEvent.click(form.getByText('Guardar pedido'))
  await screen.findByText('Stock insuficiente.')
  expect(form.getByLabelText('Cantidad de Lente comercial').value).toBe('6')
  expect(form.getByLabelText('Cliente del pedido').value).toBe('7')
})

it('cotiza en backend e invalida cotizaciones ante cambios', async () => {
  render(<OrdersPage />)
  const form = await openForm()
  fireEvent.click(form.getByText('Cotizar pedido'))
  await screen.findByRole('region', { name: 'Resumen comercial' })
  expect(screen.getByText('Anticipo mínimo (50.00 %)')).toBeTruthy()
  expect(mocks.quote.mock.lastCall[0]).not.toHaveProperty('total')
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '3' } })
  expect(screen.queryByRole('region', { name: 'Resumen comercial' })).toBeNull()
})

it('aborta una cotización antigua e impide que reaparezca al responder', async () => {
  let finish
  mocks.quote.mockReturnValue(new Promise(resolve => { finish = resolve }))
  render(<OrdersPage />)
  const form = await openForm()
  fireEvent.click(form.getByText('Cotizar pedido'))
  await waitFor(() => expect(mocks.quote).toHaveBeenCalledOnce())
  const signal = mocks.quote.mock.lastCall[2]
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '3' } })
  expect(signal.aborted).toBe(true)
  await act(async () => finish(order))
  expect(screen.queryByRole('region', { name: 'Resumen comercial' })).toBeNull()
})

it('elige promoción vigente o negociado sin combinarlos', async () => {
  render(<OrdersPage />)
  const form = await openForm()
  fireEvent.change(form.getByLabelText('Modalidad de descuento'), { target: { value: 'PROMOTION' } })
  await screen.findByRole('option', { name: 'Promoción vigente' })
  fireEvent.change(form.getByLabelText('Promoción vigente'), { target: { value: '5' } })
  fireEvent.click(form.getByText('Cotizar pedido'))
  await waitFor(() => expect(mocks.quote.mock.lastCall[0].discount).toEqual({ mode: 'PROMOTION', promotion_id: '5' }))
  expect(mocks.promotions.mock.lastCall[0].is_current).toBe('true')
  fireEvent.change(form.getByLabelText('Modalidad de descuento'), { target: { value: 'NEGOTIATED' } })
  fireEvent.change(form.getByLabelText('Importe negociado (Bs)'), { target: { value: '20' } })
  fireEvent.change(form.getByLabelText('Motivo del descuento'), { target: { value: 'Acuerdo' } })
  fireEvent.click(form.getByText('Guardar pedido'))
  await screen.findByText('Pedido guardado.')
  expect(mocks.create.mock.lastCall[0].discount).toEqual({ mode: 'NEGOTIATED', amount: '20', reason: 'Acuerdo' })
})

it('reutiliza el formulario de edición y conserva identificadores de detalles', async () => {
  render(<OrdersPage />)
  await screen.findByRole('button', { name: 'Editar pedido 9' })
  fireEvent.click(screen.getByRole('button', { name: 'Editar pedido 9' }))
  await screen.findByRole('form', { name: 'Editar pedido #9' })
  expect(screen.getByRole('dialog', { name: 'Formulario de pedido' })).toBeTruthy()
  const form = within(screen.getByRole('form'))
  fireEvent.click(form.getByText('Cotizar pedido'))
  await waitFor(() => expect(mocks.quote.mock.lastCall[0].order_id).toBe(9))
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '1' } })
  fireEvent.click(form.getByText('Guardar pedido'))
  await screen.findByText('Pedido guardado.')
  expect(mocks.update.mock.lastCall[0]).toBe(9)
  expect(mocks.update.mock.lastCall[1].items[0]).toEqual({ id: 11, product_id: 10, quantity: '1', prescription_id: 8 })
})

it('permite corregir una cantidad y volver a cotizar después de un error de stock', async () => {
  mocks.quote.mockRejectedValueOnce(new ApiError('Stock insuficiente')).mockResolvedValue(order)
  render(<OrdersPage />)
  fireEvent.click(await screen.findByRole('button', { name: 'Editar pedido 9' }))
  const form = within(await screen.findByRole('form', { name: 'Editar pedido #9' }))
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '1000' } })
  fireEvent.click(form.getByText('Cotizar pedido'))
  await screen.findByText('Stock insuficiente')
  fireEvent.change(form.getByLabelText('Cantidad de Lente comercial'), { target: { value: '1' } })
  expect(screen.queryByText('Stock insuficiente')).toBeNull()
  fireEvent.click(form.getByText('Cotizar pedido'))
  await waitFor(() => expect(mocks.quote).toHaveBeenCalledTimes(2))
  expect(mocks.quote.mock.lastCall[0].items[0].quantity).toBe('1')
  expect(screen.queryByText('Stock insuficiente')).toBeNull()
})

it('muestra detalle comercial con reintento sin datos clínicos ni costos', async () => {
  mocks.detail.mockRejectedValueOnce(new ApiError('Detalle no disponible.')).mockResolvedValue(order)
  render(<OrdersPage />)
  await screen.findByRole('button', { name: 'Ver pedido 9' })
  fireEvent.click(screen.getByRole('button', { name: 'Ver pedido 9' }))
  await screen.findByText('Detalle no disponible.')
  fireEvent.click(screen.getByText('Reintentar detalle'))
  await screen.findByText('Registrado por: Recepcionista')
  const detail = within(screen.getByRole('region', { name: 'Detalle de pedido' }))
  expect(detail.getByText('#8')).toBeTruthy()
  expect(detail.queryByText('Costo histórico')).toBeNull()
  expect(detail.queryByText('Esfera')).toBeNull()
})

it('ofrece edición solo con permiso y antes de fabricación', async () => {
  mocks.list.mockResolvedValue(page([{ ...order, status: 'IN_MANUFACTURING' }]))
  render(<OrdersPage />)
  await screen.findByRole('button', { name: 'Ver pedido 9' })
  expect(screen.queryByRole('button', { name: 'Editar pedido 9' })).toBeNull()
})

it('sin permiso de descuento solo permite modalidad NONE', async () => {
  mocks.session.permissions = ['read:orders', 'create:orders']
  render(<OrdersPage />)
  const form = await openForm()
  expect(form.getByLabelText('Modalidad de descuento').options.length).toBe(1)
})

it('evita envíos simultáneos y aborta al desmontar', async () => {
  mocks.create.mockReturnValue(new Promise(() => {}))
  const view = render(<OrdersPage />)
  await openForm()
  fireEvent.submit(screen.getByRole('form'))
  fireEvent.submit(screen.getByRole('form'))
  await waitFor(() => expect(mocks.create).toHaveBeenCalledOnce())
  const signal = mocks.create.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('retira formulario y datos al cerrar sesión', async () => {
  const content = () => <MemoryRouter><RequireAccess permission="read:orders"><OrdersPage /></RequireAccess></MemoryRouter>
  const view = render(content())
  await openForm()
  mocks.session = { ...mocks.session, isAuthenticated: false, permissions: [] }
  view.rerender(content())
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByRole('form')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Ver pedido 9' })).toBeNull()
})
