import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import CashPage from './CashPage'

const mocks = vi.hoisted(() => ({ session: {}, movements: vi.fn(), expenses: vi.fn(), expense: vi.fn(), summary: vi.fn(), closings: vi.fn(), closing: vi.fn(), detail: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/django', () => ({ djangoApi: {
  getCashMovements: (...args) => mocks.movements(...args), getCashExpenses: (...args) => mocks.expenses(...args), registerCashExpense: (...args) => mocks.expense(...args),
  getCashSummary: (...args) => mocks.summary(...args), getCashClosings: (...args) => mocks.closings(...args), registerCashClosing: (...args) => mocks.closing(...args), getCashClosing: (...args) => mocks.detail(...args),
} }))
const summary = { branch_id: 1, branch_name: 'Central', date: '2026-12-15', opening_amount: '200.00', cash_income: '1500.00', cash_expenses: '100.00', cash_refunds: '150.00', qr_income: '800.00', qr_refunds: '50.00', expected_cash: '1450.00', counted_amount: '1430.00', difference: '-20.00', net_cash: '1250.00', net_qr: '750.00', closing: null, movements_changed: false }
const closing = { ...summary, id: 7, closing_date: '2026-12-15', closed_by_name: 'Recepcionista', observations: 'Faltante revisado', created_at: '2026-12-15T20:00:00Z' }
const movement = { id: 2, movement_type: 'CASH_PAYMENT', amount: '1500.00', branch_name: 'Central', order_id: 9, description: null, created_at: '2026-12-15T18:00:00Z' }
const page = (items = [], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination }, branches: [{ id: 1, name: 'Central' }, { id: 2, name: 'Norte' }] })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:cash', 'create:cash-expenses', 'create:cash-closings'], getAccessToken: vi.fn().mockResolvedValue('token') }
  mocks.movements.mockResolvedValue(page([movement]))
  mocks.summary.mockResolvedValue(summary)
  mocks.expenses.mockResolvedValue(page([{ id: 4, description: 'Transporte', amount: '10.00', created_at: '2026-12-15T20:00:00Z' }]))
  mocks.expense.mockResolvedValue({ id: 4 })
  mocks.closings.mockResolvedValue(page([closing]))
  mocks.closing.mockImplementation(async () => { mocks.summary.mockResolvedValue({ ...summary, closing }); return closing })
  mocks.detail.mockResolvedValue({ ...closing, current_summary: summary, movements_changed: false })
})
afterEach(cleanup)

async function selectBranch() {
  await screen.findByRole('option', { name: 'Central' })
  fireEvent.change(screen.getByLabelText('Sucursal de caja'), { target: { value: '1' } })
  await screen.findByRole('region', { name: 'Resumen de caja' })
}

async function prepareClosing() {
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Efectivo inicial (Bs)'), { target: { value: '200' } })
  fireEvent.change(screen.getByLabelText('Efectivo contado (Bs)'), { target: { value: '1430' } })
  fireEvent.change(await screen.findByLabelText('Observaciones del cierre'), { target: { value: 'Faltante revisado' } })
  await waitFor(() => expect(screen.getByText('Revisar cierre').disabled).toBe(false))
}

it('consulta sucursales e historial mediante Django y espera selección antes de resumir', async () => {
  render(<CashPage />)
  await screen.findByRole('option', { name: 'Central' })
  expect(mocks.summary).not.toHaveBeenCalled()
  expect(mocks.movements.mock.lastCall[1]).toBe('token')
  expect(screen.getByText('Selecciona una sucursal para consultar el resumen y registrar operaciones.')).toBeTruthy()
})

it('presenta resumen del servidor, efectivo y QR separados y diferencia negativa', async () => {
  render(<CashPage />)
  await selectBranch()
  const region = within(screen.getByRole('region', { name: 'Resumen de caja' }))
  expect(region.getByText('Faltante: Bs -20.00')).toBeTruthy()
  expect(region.getByText('Bs 1450.00')).toBeTruthy()
  expect(region.getByText('Bs 750.00')).toBeTruthy()
  expect(mocks.summary.mock.lastCall.slice(0, 2)).toEqual([expect.objectContaining({ branch_id: '1', opening_amount: '0.00' }), 'token'])
})

it('registra egreso con solo sucursal importe y descripción y refresca las consultas', async () => {
  render(<CashPage />)
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Importe del egreso (Bs)'), { target: { value: '10' } })
  fireEvent.change(screen.getByLabelText('Descripción del egreso'), { target: { value: 'Transporte' } })
  const reads = mocks.summary.mock.calls.length
  fireEvent.submit(screen.getByRole('form', { name: 'Registrar egreso' }))
  await screen.findByText('Egreso registrado con la fecha actual.')
  expect(mocks.expense.mock.lastCall.slice(0, 2)).toEqual([{ branch_id: '1', amount: '10', description: 'Transporte' }, 'token'])
  expect(screen.getByLabelText('Importe del egreso (Bs)').value).toBe('')
  await waitFor(() => expect(mocks.summary.mock.calls.length).toBeGreaterThan(reads))
})

it('conserva egreso y errores cuando el backend rechaza los datos', async () => {
  mocks.expense.mockRejectedValue(new ApiError('Importe inválido.', 400, 'VALIDATION_ERROR', { amount: 'Debe ser positivo.' }))
  render(<CashPage />)
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Importe del egreso (Bs)'), { target: { value: '-10' } })
  fireEvent.change(screen.getByLabelText('Descripción del egreso'), { target: { value: 'Transporte' } })
  fireEvent.submit(screen.getByRole('form', { name: 'Registrar egreso' }))
  await screen.findByText('Importe inválido.')
  expect(screen.getByLabelText('Importe del egreso (Bs)').value).toBe('-10')
  expect(screen.getByLabelText('Descripción del egreso').value).toBe('Transporte')
  expect(screen.getByText('amount: Debe ser positivo.')).toBeTruthy()
})

it('permite confirmar cierre con faltante y no envía importes agregados', async () => {
  render(<CashPage />)
  await prepareClosing()
  fireEvent.click(screen.getByText('Revisar cierre'))
  expect(mocks.closing).not.toHaveBeenCalled()
  fireEvent.click(screen.getByText('Confirmar cierre definitivo'))
  await screen.findByText('Cierre registrado. Sus importes quedarán conservados.')
  expect(mocks.closing.mock.lastCall.slice(0, 2)).toEqual([{ branch_id: '1', closing_date: screen.getByLabelText('Jornada de caja').value, opening_amount: '200', counted_amount: '1430', observations: 'Faltante revisado' }, 'token'])
  await screen.findByText('Esta sucursal y jornada ya tienen un cierre. No se puede editar ni reabrir.')
  expect(screen.queryByText('Revisar cierre')).toBeNull()
})

it('descarta confirmación anterior al cambiar efectivo contado', async () => {
  render(<CashPage />)
  await prepareClosing()
  fireEvent.click(screen.getByText('Revisar cierre'))
  fireEvent.change(screen.getByLabelText('Efectivo contado (Bs)'), { target: { value: '1470' } })
  expect(screen.queryByText('Confirmar cierre definitivo')).toBeNull()
  expect(mocks.closing).not.toHaveBeenCalled()
})

it('conserva datos del cierre rechazado y permite volver a consultar', async () => {
  mocks.closing.mockRejectedValue(new ApiError('Fecha no permitida.', 400))
  render(<CashPage />)
  await prepareClosing()
  fireEvent.click(screen.getByText('Revisar cierre'))
  fireEvent.click(screen.getByText('Confirmar cierre definitivo'))
  await screen.findByText('Fecha no permitida.')
  expect(screen.getByLabelText('Efectivo contado (Bs)').value).toBe('1430')
  expect((await screen.findByLabelText('Observaciones del cierre')).value).toBe('Faltante revisado')
})

it('muestra cierre histórico y advierte sobre movimientos posteriores sin ofrecer otro cierre', async () => {
  mocks.summary.mockResolvedValue({ ...summary, closing, movements_changed: true })
  render(<CashPage />)
  await selectBranch()
  expect(screen.getByRole('region', { name: 'Cierre histórico de la jornada' })).toBeTruthy()
  expect(screen.getByText('Hay movimientos posteriores al cierre. El cierre guardado conserva sus importes originales.')).toBeTruthy()
  expect(screen.queryByText('Revisar cierre')).toBeNull()
  expect(screen.getByRole('form', { name: 'Registrar egreso' })).toBeTruthy()
})

it('oculta formularios sin permisos de escritura y protege la página con read:cash', async () => {
  mocks.session.permissions = ['read:cash']
  const view = render(<MemoryRouter><RequireAccess permission="read:cash"><CashPage /></RequireAccess></MemoryRouter>)
  await selectBranch()
  expect(screen.queryByRole('form')).toBeNull()
  mocks.session.permissions = ['read:orders']
  view.rerender(<MemoryRouter><RequireAccess permission="read:cash"><CashPage /></RequireAccess></MemoryRouter>)
  expect(screen.getByText('Acceso denegado')).toBeTruthy()
  expect(screen.queryByRole('region', { name: 'Resumen de caja' })).toBeNull()
})

it('envía búsqueda filtros orden y paginación de movimientos al servidor', async () => {
  mocks.movements.mockImplementation(async query => page([movement], { page: query.page || 1, total: 40, total_pages: 2 }))
  render(<CashPage />)
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Tipo de movimiento'), { target: { value: 'CASH_REFUND' } })
  fireEvent.change(screen.getByLabelText('Buscar en historial'), { target: { value: '9' } })
  fireEvent.change(screen.getByLabelText('Orden del historial'), { target: { value: 'amount' } })
  await waitFor(() => expect(mocks.movements.mock.lastCall[0]).toMatchObject({ movement_type: 'CASH_REFUND', search: '9', sort_by: 'amount', branch_id: '1' }))
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Paginación de registros de caja' })).getByText('Siguiente'))
  await waitFor(() => expect(mocks.movements.mock.lastCall[0].page).toBe(2))
})

it('consulta cierres filtrados y su detalle histórico con Django', async () => {
  mocks.detail.mockResolvedValue({ ...closing, current_summary: summary, movements_changed: true })
  render(<CashPage />)
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Consultar'), { target: { value: 'closings' } })
  fireEvent.change(screen.getByLabelText('Diferencias'), { target: { value: 'true' } })
  fireEvent.click(await screen.findByText('Ver cierre #7'))
  await screen.findByText('Los movimientos actuales difieren del cierre histórico.')
  expect(mocks.detail.mock.lastCall.slice(0, 2)).toEqual([7, 'token'])
  expect(mocks.closings.mock.lastCall[0].has_difference).toBe('true')
  expect(screen.getByRole('region', { name: 'Importes históricos del cierre' })).toBeTruthy()
  fireEvent.click(screen.getByText('Cerrar detalle de caja'))
  expect(screen.queryByRole('region', { name: 'Detalle de cierre' })).toBeNull()
})

it('reintenta errores de lectura y distingue ausencia de registros', async () => {
  mocks.summary.mockRejectedValueOnce(new ApiError('Resumen no disponible.')).mockResolvedValue(summary)
  mocks.movements.mockResolvedValue(page())
  render(<CashPage />)
  await screen.findByText('No hay registros para esta consulta.')
  await screen.findByRole('option', { name: 'Central' })
  fireEvent.change(screen.getByLabelText('Sucursal de caja'), { target: { value: '1' } })
  await screen.findByText('Resumen no disponible.')
  fireEvent.click(screen.getByText('Reintentar resumen'))
  await screen.findByRole('region', { name: 'Resumen de caja' })
})

it('consulta egresos tras respuesta desconocida y no los repite automáticamente', async () => {
  mocks.expense.mockRejectedValue(new ApiError('Respuesta perdida.', 0, 'NETWORK_ERROR'))
  render(<CashPage />)
  await selectBranch()
  fireEvent.change(screen.getByLabelText('Importe del egreso (Bs)'), { target: { value: '10' } })
  fireEvent.change(screen.getByLabelText('Descripción del egreso'), { target: { value: 'Transporte' } })
  fireEvent.submit(screen.getByRole('form', { name: 'Registrar egreso' }))
  await screen.findByText('He revisado los registros')
  expect(mocks.expenses).toHaveBeenCalledOnce()
  expect(mocks.expense).toHaveBeenCalledOnce()
  expect(screen.getByLabelText('Importe del egreso (Bs)').value).toBe('10')
  expect(within(screen.getByRole('form', { name: 'Registrar egreso' })).getByRole('button').disabled).toBe(true)
  fireEvent.click(screen.getByText('He revisado los registros'))
  expect(screen.getByLabelText('Importe del egreso (Bs)').value).toBe('')
  expect(mocks.expense).toHaveBeenCalledOnce()
})

it('mantiene bloqueo si falla también la consulta del resultado y permite reintentar solo lectura', async () => {
  mocks.expense.mockRejectedValue(new ApiError('Sin conexión.', 0, 'NETWORK_ERROR'))
  mocks.expenses.mockRejectedValueOnce(new ApiError('Lectura fallida.')).mockResolvedValue(page())
  render(<CashPage />)
  await selectBranch()
  fireEvent.submit(screen.getByRole('form', { name: 'Registrar egreso' }))
  await screen.findByText('No se pudo consultar el estado: Lectura fallida.')
  expect(screen.queryByText('He revisado los registros')).toBeNull()
  fireEvent.click(screen.getByText('Consultar estado actualizado'))
  await screen.findByText('He revisado los registros')
  expect(mocks.expense).toHaveBeenCalledOnce()
})

it('consulta cierre tras resultado desconocido y evita un segundo registro', async () => {
  mocks.closing.mockImplementation(async () => { mocks.summary.mockResolvedValue({ ...summary, closing }); throw new ApiError('Respuesta perdida.', 0, 'NETWORK_ERROR') })
  render(<CashPage />)
  await prepareClosing()
  fireEvent.click(screen.getByText('Revisar cierre'))
  fireEvent.click(screen.getByText('Confirmar cierre definitivo'))
  await screen.findByText('He revisado los registros')
  await screen.findByText('Esta sucursal y jornada ya tienen un cierre. No se puede editar ni reabrir.')
  expect(mocks.closing).toHaveBeenCalledOnce()
  expect(screen.queryByText('Revisar cierre')).toBeNull()
})

it('evita envíos simultáneos y aborta al cerrar sesión', async () => {
  mocks.expense.mockReturnValue(new Promise(() => {}))
  const view = render(<MemoryRouter><RequireAccess permission="read:cash"><CashPage /></RequireAccess></MemoryRouter>)
  await selectBranch()
  const form = screen.getByRole('form', { name: 'Registrar egreso' })
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.expense).toHaveBeenCalledOnce())
  const signal = mocks.expense.mock.lastCall[2]
  mocks.session.isAuthenticated = false
  view.rerender(<MemoryRouter><RequireAccess permission="read:cash"><CashPage /></RequireAccess></MemoryRouter>)
  expect(signal.aborted).toBe(true)
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByRole('region', { name: 'Resumen de caja' })).toBeNull()
})

it('ignora un resumen antiguo de otra sucursal', async () => {
  let finish
  mocks.summary.mockImplementationOnce(() => new Promise(resolve => { finish = resolve })).mockResolvedValue({ ...summary, branch_id: 2, expected_cash: '10.00' })
  render(<CashPage />)
  await screen.findByRole('option', { name: 'Central' })
  fireEvent.change(screen.getByLabelText('Sucursal de caja'), { target: { value: '1' } })
  await waitFor(() => expect(mocks.summary).toHaveBeenCalledOnce())
  const signal = mocks.summary.mock.lastCall[2]
  fireEvent.change(screen.getByLabelText('Sucursal de caja'), { target: { value: '2' } })
  await screen.findByText('Bs 10.00')
  await act(async () => finish(summary))
  expect(signal.aborted).toBe(true)
  expect(within(screen.getByRole('region', { name: 'Resumen de caja' })).queryByText('Bs 1450.00')).toBeNull()
})

it('muestra esperado negativo sin convertirlo a cero', async () => {
  mocks.summary.mockResolvedValue({ ...summary, expected_cash: '-300.00', difference: '300.00' })
  render(<CashPage />)
  await selectBranch()
  expect(screen.getByText('El efectivo esperado es negativo. Revisa los movimientos de la jornada.')).toBeTruthy()
  expect(screen.getByText('Sobrante: Bs 300.00')).toBeTruthy()
})
