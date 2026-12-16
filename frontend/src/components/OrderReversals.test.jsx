import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import OrderReversals from './OrderReversals'
import OrderSummary from './OrderSummary'

const mocks = vi.hoisted(() => ({ session: {}, preview: vi.fn(), cancel: vi.fn(), summary: vi.fn(), refund: vi.fn(), order: vi.fn(), updated: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getCancellationPreview: (...args) => mocks.preview(...args), cancelOrder: (...args) => mocks.cancel(...args),
  getRefundSummary: (...args) => mocks.summary(...args), registerRefund: (...args) => mocks.refund(...args), getOrder: (...args) => mocks.order(...args),
} }))
const order = { id: 9, status: 'IN_MANUFACTURING', order_type: 'CUSTOM', total: '800.00', subtotal: '800.00', discount_amount: '0.00', paid_amount: '500.00', refunded_amount: '0.00', net_paid_amount: '500.00', pending_amount: '300.00', items: [] }
const summary = { order_id: 9, status: 'CANCELLED', paid_amount: '500.00', refunded_amount: '0.00', consumed_material_cost: '180.00', maximum_refundable: '320.00' }
const preview = { ...summary, status: 'IN_MANUFACTURING', manufacturing_started: true, releasable_items: [{ order_item_id: 11, product_name: 'Accesorio reutilizable', quantity: 2 }] }
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { permissions: ['cancel:orders', 'create:refunds', 'read:costs'], getAccessToken: vi.fn().mockResolvedValue('token') }
  mocks.preview.mockResolvedValue(preview)
  mocks.summary.mockResolvedValue(summary)
  mocks.cancel.mockResolvedValue({ order: { ...order, status: 'CANCELLED', pending_amount: '0.00' }, refund_summary: summary })
  mocks.refund.mockResolvedValue({ order: { ...order, status: 'CANCELLED', refunded_amount: '200.00' }, refund_summary: { ...summary, refunded_amount: '200.00', maximum_refundable: '120.00' } })
  mocks.order.mockResolvedValue({ ...order, status: 'CANCELLED', pending_amount: '0.00' })
})
afterEach(cleanup)

async function openPreview() {
  fireEvent.click(screen.getByText('Consultar cancelación'))
  await screen.findByText('Confirmar cancelación definitiva')
}

it('consulta consecuencias con token y exige confirmación explícita sin devolver dinero', async () => {
  render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  expect(mocks.preview).not.toHaveBeenCalled()
  await openPreview()
  expect(mocks.preview.mock.lastCall.slice(0, 2)).toEqual([9, 'token'])
  expect(screen.getByText('Accesorio reutilizable: 2')).toBeTruthy()
  expect(screen.getByText(/La fabricación ya comenzó/)).toBeTruthy()
  expect(screen.getByText('Bs 180.00')).toBeTruthy()
  expect(mocks.cancel).not.toHaveBeenCalled()
  fireEvent.click(screen.getByText('Confirmar cancelación definitiva'))
  await screen.findByText('Pedido cancelado. La devolución de dinero se registra por separado.')
  expect(mocks.cancel.mock.lastCall.slice(0, 2)).toEqual([9, 'token'])
  expect(mocks.updated.mock.lastCall[0].status).toBe('CANCELLED')
  expect(mocks.refund).not.toHaveBeenCalled()
})

it('permite volver sin cancelar y contempla ausencia de reservas', async () => {
  mocks.preview.mockResolvedValue({ ...preview, manufacturing_started: false, releasable_items: [] })
  render(<OrderReversals order={{ ...order, status: 'REGISTERED' }} onUpdated={mocks.updated} />)
  await openPreview()
  expect(screen.getByText('No quedan unidades reservadas utilizables.')).toBeTruthy()
  expect(screen.getByText(/La fabricación no ha comenzado/)).toBeTruthy()
  fireEvent.click(screen.getByText('Volver sin cancelar'))
  expect(screen.queryByText('Confirmar cancelación definitiva')).toBeNull()
  expect(mocks.cancel).not.toHaveBeenCalled()
})

it('recepción y clientes sin permisos no consultan ni cancelan ni reembolsan', () => {
  mocks.session.permissions = ['read:orders', 'create:payments']
  render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  expect(screen.queryByText('Consultar cancelación')).toBeNull()
  expect(screen.queryByRole('form')).toBeNull()
  expect(mocks.preview).not.toHaveBeenCalled()
  expect(mocks.summary).not.toHaveBeenCalled()
})

it('oculta cancelación en estados terminales y solicitudes pendientes', () => {
  const view = render(<OrderReversals order={{ ...order, status: 'DELIVERED' }} onUpdated={mocks.updated} />)
  expect(screen.queryByText('Consultar cancelación')).toBeNull()
  view.rerender(<OrderReversals order={{ ...order, status: 'PENDING_REVIEW' }} onUpdated={mocks.updated} />)
  expect(screen.queryByText('Consultar cancelación')).toBeNull()
})

it('reintenta una consulta previa fallida sin enviar cancelaciones', async () => {
  mocks.preview.mockRejectedValueOnce(new ApiError('Consulta no disponible.')).mockResolvedValue(preview)
  render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Consultar cancelación'))
  await screen.findByText('Consulta no disponible.')
  fireEvent.click(screen.getByText('Reintentar consulta de cancelación'))
  await screen.findByText('Confirmar cancelación definitiva')
  expect(mocks.cancel).not.toHaveBeenCalled()
})

it('no presenta costos internos sin read:costs aunque la respuesta los contenga', async () => {
  mocks.session.permissions = ['cancel:orders', 'create:refunds']
  render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  await openPreview()
  expect(screen.queryByText('Deducción por materiales consumidos')).toBeNull()
  expect(screen.queryByText('Bs 180.00')).toBeNull()
  expect(screen.getByText('Bs 320.00')).toBeTruthy()
})

it('registra un reembolso parcial QR con solo método e importe y actualiza el detalle', async () => {
  render(<OrderReversals order={{ ...order, status: 'CANCELLED' }} onUpdated={mocks.updated} />)
  await screen.findByRole('form', { name: 'Registrar reembolso' })
  fireEvent.change(screen.getByLabelText('Importe a devolver (Bs)'), { target: { value: '200' } })
  fireEvent.change(screen.getByLabelText('Método de devolución'), { target: { value: 'QR' } })
  fireEvent.click(screen.getByText('Registrar dinero devuelto'))
  await screen.findByText('Reembolso registrado.')
  expect(mocks.refund.mock.lastCall.slice(0, 3)).toEqual([9, { amount: '200', payment_method: 'QR' }, 'token'])
  expect(mocks.updated.mock.lastCall[0].refunded_amount).toBe('200.00')
  expect(screen.getByLabelText('Importe a devolver (Bs)').value).toBe('')
  expect(screen.getByText('Bs 120.00')).toBeTruthy()
})

it('conserva datos y muestra validación al exceder el máximo', async () => {
  mocks.refund.mockRejectedValue(new ApiError('Supera el máximo.', 422, 'BUSINESS_RULE_ERROR', { amount: 'Límite actualizado.' }))
  render(<OrderReversals order={{ ...order, status: 'CANCELLED' }} onUpdated={mocks.updated} />)
  await screen.findByRole('form')
  fireEvent.change(screen.getByLabelText('Importe a devolver (Bs)'), { target: { value: '400' } })
  fireEvent.change(screen.getByLabelText('Método de devolución'), { target: { value: 'QR' } })
  fireEvent.click(screen.getByText('Registrar dinero devuelto'))
  await screen.findByText('Supera el máximo.')
  await screen.findByRole('form')
  expect(screen.getByLabelText('Importe a devolver (Bs)').value).toBe('400')
  expect(screen.getByLabelText('Método de devolución').value).toBe('QR')
  expect(screen.getByText('amount: Límite actualizado.')).toBeTruthy()
})

it('oculta nuevos reembolsos con límite cero y reintenta la lectura fallida', async () => {
  mocks.summary.mockRejectedValueOnce(new ApiError('Resumen no disponible.')).mockResolvedValue({ ...summary, maximum_refundable: '0.00' })
  render(<OrderReversals order={{ ...order, status: 'CANCELLED' }} onUpdated={mocks.updated} />)
  await screen.findByText('Resumen no disponible.')
  fireEvent.click(screen.getByText('Reintentar resumen de reembolso'))
  await screen.findByText('No hay importe disponible para nuevos reembolsos.')
  expect(screen.queryByRole('form')).toBeNull()
})

it('consulta estado tras cancelación desconocida sin reenviarla', async () => {
  mocks.cancel.mockRejectedValue(new ApiError('Conexión interrumpida.', 0, 'NETWORK_ERROR'))
  render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  await openPreview()
  fireEvent.click(screen.getByText('Confirmar cancelación definitiva'))
  await screen.findByText('He revisado el estado')
  expect(mocks.order).toHaveBeenCalledOnce()
  expect(mocks.cancel).toHaveBeenCalledOnce()
  expect(screen.getByText('Confirmar cancelación definitiva').disabled).toBe(true)
  expect(mocks.refund).not.toHaveBeenCalled()
})

it('conserva y bloquea reembolso desconocido hasta consultar estado y revisar', async () => {
  mocks.refund.mockRejectedValue(new ApiError('Respuesta perdida.', 0, 'NETWORK_ERROR'))
  mocks.order.mockRejectedValueOnce(new ApiError('Lectura fallida.')).mockResolvedValue({ ...order, status: 'CANCELLED' })
  render(<OrderReversals order={{ ...order, status: 'CANCELLED' }} onUpdated={mocks.updated} />)
  await screen.findByRole('form')
  fireEvent.change(screen.getByLabelText('Importe a devolver (Bs)'), { target: { value: '200' } })
  fireEvent.click(screen.getByText('Registrar dinero devuelto'))
  await screen.findByText('No se pudo consultar el estado: Lectura fallida.')
  expect(screen.getByLabelText('Importe a devolver (Bs)').value).toBe('200')
  expect(screen.getByText('Registrar dinero devuelto').disabled).toBe(true)
  expect(screen.queryByText('He revisado el estado')).toBeNull()
  fireEvent.click(screen.getByText('Consultar estado actualizado'))
  await screen.findByText('He revisado el estado')
  fireEvent.click(screen.getByText('He revisado el estado'))
  expect(mocks.refund).toHaveBeenCalledOnce()
  expect(screen.getByLabelText('Importe a devolver (Bs)').value).toBe('')
})

it('impide reembolsos simultáneos y aborta la solicitud al cerrar el detalle', async () => {
  mocks.refund.mockReturnValue(new Promise(() => {}))
  const view = render(<OrderReversals order={{ ...order, status: 'CANCELLED' }} onUpdated={mocks.updated} />)
  const form = await screen.findByRole('form')
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.refund).toHaveBeenCalledOnce())
  const signal = mocks.refund.mock.lastCall[3]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('impide cancelaciones simultáneas durante su confirmación', async () => {
  mocks.cancel.mockReturnValue(new Promise(() => {}))
  const view = render(<OrderReversals order={order} onUpdated={mocks.updated} />)
  await openPreview()
  const button = screen.getByText('Confirmar cancelación definitiva')
  fireEvent.click(button)
  fireEvent.click(button)
  await waitFor(() => expect(mocks.cancel).toHaveBeenCalledOnce())
  const signal = mocks.cancel.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('ignora una respuesta previa de otro pedido tras desmontar el componente', async () => {
  let finish
  mocks.preview.mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  const view = render(<OrderReversals key="9" order={order} onUpdated={mocks.updated} />)
  fireEvent.click(screen.getByText('Consultar cancelación'))
  await waitFor(() => expect(mocks.preview).toHaveBeenCalledOnce())
  const signal = mocks.preview.mock.lastCall[2]
  view.rerender(<OrderReversals key="10" order={{ ...order, id: 10 }} onUpdated={mocks.updated} />)
  expect(signal.aborted).toBe(true)
  await act(async () => finish(preview))
  expect(screen.queryByText('Cancelar definitivamente el pedido #9')).toBeNull()
  expect(screen.queryByText('Confirmar cancelación definitiva')).toBeNull()
})

it('muestra importes históricos sin presentar deuda ni anticipo por completar al cancelar', () => {
  render(<OrderSummary order={{ ...order, status: 'CANCELLED', refunded_amount: '200.00' }} />)
  expect(screen.getByText('Finalizada por cancelación, sin saldo exigible.')).toBeTruthy()
  expect(screen.queryByText('Saldo pendiente')).toBeNull()
  expect(screen.getByText('Importe reembolsado')).toBeTruthy()
})
