import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import OrderWorkflow from './OrderWorkflow'

const mocks = vi.hoisted(() => ({ session: {}, start: vi.fn(), complete: vi.fn(), deliver: vi.fn(), get: vi.fn(), updated: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: { startManufacturing: (...args) => mocks.start(...args), completeManufacturing: (...args) => mocks.complete(...args), deliverOrder: (...args) => mocks.deliver(...args), getOrder: (...args) => mocks.get(...args) } }))
const order = { id: 9, status: 'CONFIRMED', order_type: 'CUSTOM', total: '400.00', pending_amount: '200.00', net_paid_amount: '200.00', minimum_deposit: '200.00', manufacturing_cost: '0.00', items: [{ id: 11, product_name: 'Montura', quantity: 2, tracks_stock: true, reserved_quantity: 2 }] }
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { permissions: ['manufacture:orders', 'deliver:orders', 'read:costs'], getAccessToken: vi.fn().mockResolvedValue('token') }
  mocks.start.mockResolvedValue({ ...order, status: 'IN_MANUFACTURING' })
  mocks.complete.mockResolvedValue({ ...order, status: 'READY' })
  mocks.deliver.mockResolvedValue({ ...order, status: 'DELIVERED', delivered_at: '2026-12-15T12:00:00Z' })
  mocks.get.mockResolvedValue(order)
})
afterEach(cleanup)

it('requiere confirmación y selección explícita de materiales antes de iniciar', async () => {
  render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Iniciar fabricación'))
  expect(mocks.start).not.toHaveBeenCalled()
  fireEvent.change(screen.getByLabelText(/Unidades del detalle #11/), { target: { value: '1' } })
  fireEvent.change(screen.getByLabelText('Costo externo total de fabricación (Bs)'), { target: { value: '150' } })
  fireEvent.click(screen.getByText('Confirmar operación'))
  await screen.findByText('Operación registrada.')
  expect(mocks.start.mock.lastCall.slice(0, 3)).toEqual([9, { manufacturing_cost: '150', consumptions: [{ order_item_id: '11', quantity: '1' }] }, 'token'])
  expect(mocks.updated.mock.lastCall[0].status).toBe('IN_MANUFACTURING')
})

it('permite elaboración sin materiales internos sin consumir automáticamente accesorios', async () => {
  render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Iniciar fabricación'))
  fireEvent.click(screen.getByText('Confirmar operación'))
  await waitFor(() => expect(mocks.start).toHaveBeenCalledOnce())
  expect(mocks.start.mock.lastCall[1].consumptions).toEqual([])
})

it('finaliza fabricación sin exigir liquidar el saldo y sustituye el costo total', async () => {
  render(<OrderWorkflow order={{ ...order, status: 'IN_MANUFACTURING', manufacturing_cost: '150.00' }} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Finalizar fabricación'))
  fireEvent.change(screen.getByLabelText('Costo externo total de fabricación (Bs)'), { target: { value: '180' } })
  fireEvent.click(screen.getByText('Confirmar operación'))
  await waitFor(() => expect(mocks.complete).toHaveBeenCalledOnce())
  expect(mocks.complete.mock.lastCall[1]).toEqual({ manufacturing_cost: '180' })
})

it('requiere confirmación de entrega y reutiliza el endpoint para venta directa', async () => {
  render(<OrderWorkflow order={{ ...order, order_type: 'DIRECT', pending_amount: '0.00' }} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Finalizar venta directa'))
  expect(mocks.deliver).not.toHaveBeenCalled()
  fireEvent.click(screen.getByText('Confirmar operación'))
  await waitFor(() => expect(mocks.deliver).toHaveBeenCalledOnce())
  expect(mocks.deliver.mock.lastCall.slice(0, 2)).toEqual([9, 'token'])
})

it('muestra restricciones de anticipo, estado y saldo en vez de acciones imposibles', () => {
  render(<OrderWorkflow order={{ ...order, status: 'REGISTERED', net_paid_amount: '0.00' }} onUpdated={mocks.updated} />)
  expect(screen.getByText('Completa el anticipo mínimo para habilitar fabricación.')).toBeTruthy()
  expect(screen.queryByText('Iniciar fabricación')).toBeNull()
  expect(screen.queryByText('Entregar pedido')).toBeNull()
})

it('recepción no puede iniciar fabricación y usuario sin permisos no ve operaciones', () => {
  mocks.session.permissions = ['deliver:orders']
  const view = render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  expect(screen.queryByText('Iniciar fabricación')).toBeNull()
  mocks.session.permissions = []
  view.rerender(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  expect(screen.queryByRole('region')).toBeNull()
})

it('conserva selecciones y costos ante errores de negocio', async () => {
  mocks.start.mockRejectedValue(new ApiError('Reserva inconsistente.', 409))
  render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Iniciar fabricación'))
  fireEvent.change(screen.getByLabelText(/Unidades del detalle #11/), { target: { value: '1' } })
  fireEvent.change(screen.getByLabelText('Costo externo total de fabricación (Bs)'), { target: { value: '150' } })
  fireEvent.click(screen.getByText('Confirmar operación'))
  await screen.findByText('Reserva inconsistente.')
  expect(screen.getByLabelText('Costo externo total de fabricación (Bs)').value).toBe('150')
  expect(screen.getByLabelText(/Unidades del detalle #11/).value).toBe('1')
})

it('consulta el estado tras un resultado de red desconocido sin repetir fabricación', async () => {
  mocks.start.mockRejectedValue(new ApiError('Conexión interrumpida.', 0, 'NETWORK_ERROR'))
  render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Iniciar fabricación'))
  fireEvent.click(screen.getByText('Confirmar operación'))
  await screen.findByText('Estado actualizado. Revisa el pedido antes de ejecutar otra operación.')
  expect(mocks.get).toHaveBeenCalledOnce()
  expect(mocks.start).toHaveBeenCalledOnce()
})

it('evita operaciones simultáneas y aborta al desmontar', async () => {
  mocks.start.mockReturnValue(new Promise(() => {}))
  const view = render(<OrderWorkflow order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Iniciar fabricación'))
  fireEvent.submit(screen.getByRole('form'))
  fireEvent.submit(screen.getByRole('form'))
  await waitFor(() => expect(mocks.start).toHaveBeenCalledOnce())
  const signal = mocks.start.mock.lastCall[3]
  view.unmount()
  expect(signal.aborted).toBe(true)
})
