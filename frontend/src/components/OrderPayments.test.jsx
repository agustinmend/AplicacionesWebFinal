import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import OrderPayments from './OrderPayments'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), register: vi.fn(), order: vi.fn(), updated: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: { getPayments: (...args) => mocks.list(...args), registerPayments: (...args) => mocks.register(...args), getOrder: (...args) => mocks.order(...args) } }))
const order = { id: 9, status: 'REGISTERED', pending_amount: '400.00', paid_amount: '0.00', net_paid_amount: '0.00', items: [] }
const payment = { id: 1, order_id: 9, transaction_type: 'PAYMENT', payment_method: 'CASH', amount: '100.00', created_at: '2026-12-15T12:00:00Z' }
const page = (items = [], pagination = {}) => ({ order, items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { permissions: ['read:payments', 'create:payments'], getAccessToken: vi.fn().mockResolvedValue('token') }
  mocks.list.mockResolvedValue(page())
  mocks.register.mockResolvedValue({ order: { ...order, paid_amount: '100.00', pending_amount: '300.00' }, payments: [payment] })
  mocks.order.mockResolvedValue({ ...order, paid_amount: '100.00', pending_amount: '300.00' })
})
afterEach(cleanup)

it('carga y pagina historial desde el servidor con token', async () => {
  mocks.list.mockImplementation(async (_id, query) => page([{ ...payment, id: query.page, amount: query.page === 1 ? '100.00' : '200.00' }], { page: query.page, total: 30, total_pages: 2 }))
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  expect(screen.getByText('Cargando pagos…')).toBeTruthy()
  await screen.findByText('Bs 100.00')
  fireEvent.click(screen.getByText('Siguiente'))
  await screen.findByText('Bs 200.00')
  expect(mocks.list.mock.lastCall.slice(0, 3)).toEqual([9, { page: 2, limit: 20 }, 'token'])
})

it('reintenta historial y muestra vacío sin inventar pagos', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Historial sin conexión.')).mockResolvedValue(page())
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  await screen.findByText('Historial sin conexión.')
  fireEvent.click(screen.getByText('Reintentar historial'))
  await screen.findByText('No hay pagos registrados.')
})

it('oculta historial sin permiso y permite registrar dinero recibido', () => {
  mocks.session.permissions = ['create:payments']
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  expect(screen.queryByRole('region', { name: 'Historial de pagos' })).toBeNull()
  expect(screen.getByRole('form', { name: 'Registrar pago' })).toBeTruthy()
  expect(mocks.list).not.toHaveBeenCalled()
})

it('registra componentes mixtos y muestra resumen exacto en centavos', async () => {
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  fireEvent.change(screen.getByLabelText('Efectivo (Bs)'), { target: { value: '0.10' } })
  fireEvent.change(screen.getByLabelText('QR (Bs)'), { target: { value: '0.20' } })
  expect(screen.getByText('Total a registrar: Bs 0.30')).toBeTruthy()
  expect(screen.getByText('Saldo después del pago propuesto: Bs 399.70')).toBeTruthy()
  fireEvent.click(screen.getByText('Registrar pago recibido'))
  await screen.findByText('Pago registrado.')
  expect(mocks.register.mock.lastCall.slice(0, 3)).toEqual([9, { payments: [{ payment_method: 'CASH', amount: '0.10' }, { payment_method: 'QR', amount: '0.20' }] }, 'token'])
  await waitFor(() => expect(mocks.updated.mock.lastCall[0].pending_amount).toBe('300.00'))
  expect(screen.getByLabelText('Efectivo (Bs)').value).toBe('')
})

it('conserva importes y errores de validación al rechazar el backend', async () => {
  mocks.register.mockRejectedValue(new ApiError('Sobrepago.', 422, 'BUSINESS_RULE_ERROR', { amount: 'Supera el saldo.' }))
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  fireEvent.change(screen.getByLabelText('Efectivo (Bs)'), { target: { value: '500' } })
  fireEvent.click(screen.getByText('Registrar pago recibido'))
  await screen.findByText('Sobrepago.')
  expect(screen.getByLabelText('Efectivo (Bs)').value).toBe('500')
  expect(screen.getByText('amount: Supera el saldo.')).toBeTruthy()
  expect(mocks.order).not.toHaveBeenCalled()
})

it('consulta el estado tras fallo de red y no reenvía automáticamente el pago', async () => {
  mocks.register.mockRejectedValue(new ApiError('Conexión interrumpida.', 0, 'NETWORK_ERROR'))
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  fireEvent.change(screen.getByLabelText('QR (Bs)'), { target: { value: '100' } })
  fireEvent.click(screen.getByText('Registrar pago recibido'))
  await screen.findByText(/Estado consultado/)
  expect(mocks.order).toHaveBeenCalledOnce()
  expect(mocks.register).toHaveBeenCalledOnce()
  expect(screen.getByText('Registrar pago recibido').disabled).toBe(true)
  expect(screen.getByLabelText('QR (Bs)').value).toBe('100')
  fireEvent.click(screen.getByText('He revisado el estado'))
  expect(mocks.register).toHaveBeenCalledOnce()
  expect(screen.getByLabelText('QR (Bs)').value).toBe('')
})

it('mantiene bloqueo de reenvío si tampoco se pudo consultar el estado', async () => {
  mocks.register.mockRejectedValue(new ApiError('Sin conexión.', 0, 'NETWORK_ERROR'))
  mocks.order.mockRejectedValueOnce(new ApiError('Lectura fallida.')).mockResolvedValue(order)
  render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  fireEvent.submit(screen.getByRole('form'))
  await screen.findByText('No se pudo consultar el estado: Lectura fallida.')
  expect(screen.queryByText('He revisado el estado')).toBeNull()
  fireEvent.click(screen.getByText('Consultar estado actualizado'))
  await screen.findByText('He revisado el estado')
  expect(mocks.register).toHaveBeenCalledOnce()
})

it('evita envíos simultáneos y aborta al desmontar', async () => {
  mocks.register.mockReturnValue(new Promise(() => {}))
  const view = render(<OrderPayments order={order} onUpdated={mocks.updated} />)
  fireEvent.submit(screen.getByRole('form'))
  fireEvent.submit(screen.getByRole('form'))
  await waitFor(() => expect(mocks.register).toHaveBeenCalledOnce())
  const signal = mocks.register.mock.lastCall[3]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('no registra pagos en pedidos entregados ni saldados', () => {
  render(<OrderPayments order={{ ...order, status: 'DELIVERED', pending_amount: '0.00' }} onUpdated={mocks.updated} />)
  expect(screen.queryByRole('form')).toBeNull()
})

it('actualiza el historial al recibir un reembolso y distingue su tipo sin habilitar pagos', async () => {
  const view = render(<OrderPayments order={{ ...order, status: 'CANCELLED', refunded_amount: '0.00' }} onUpdated={mocks.updated} />)
  await screen.findByText('No hay pagos registrados.')
  mocks.list.mockResolvedValue(page([{ ...payment, transaction_type: 'REFUND' }]))
  view.rerender(<OrderPayments order={{ ...order, status: 'CANCELLED', refunded_amount: '100.00' }} onUpdated={mocks.updated} />)
  const refund = await screen.findByText('Reembolso')
  expect(refund.className).toContain('order-payments__type--refund')
  expect(mocks.list).toHaveBeenCalledTimes(2)
  expect(screen.queryByRole('form')).toBeNull()
})
