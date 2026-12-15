import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import ProfitsReportPage from './ProfitsReportPage'
import InventoryReportPage from './InventoryReportPage'
import FinancialReportPage from './FinancialReportPage'

const mocks = vi.hoisted(() => ({ session: {}, profits: vi.fn(), profitDetails: vi.fn(), inventory: vi.fn(), stock: vi.fn(), inventoryMovements: vi.fn(), financial: vi.fn(), financialDetails: vi.fn(), closing: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/django', () => ({ djangoApi: {
  getProfitsReport: (...args) => mocks.profits(...args), getProfitDetails: (...args) => mocks.profitDetails(...args),
  getInventoryReport: (...args) => mocks.inventory(...args), getInventoryReportDetails: (...args) => mocks.stock(...args), getInventoryReportMovements: (...args) => mocks.inventoryMovements(...args),
  getFinancialReport: (...args) => mocks.financial(...args), getFinancialDetails: (...args) => mocks.financialDetails(...args), getFinancialClosing: (...args) => mocks.closing(...args),
} }))
const branches = [{ id: 1, name: 'Central' }, { id: 2, name: 'Norte' }]
const group = { count: 9, net_revenue: '1000.00', discount_amount: '50.00', recognized_cost: '550.00', manufacturing_cost: '150.00', result: '300.00', profit_margin_percentage: '30.00' }
const profit = { branches, delivered: group, cancelled: { ...group, count: 1, result: '-50.00', maximum_refundable: '120.00', potential_refund_count: 1 }, active: { count: 1, commercial_total: '600.00', paid_amount: '150.00', refunded_amount: '0.00', net_revenue: '150.00' }, inventory_losses: { defect_cost: '60.00', loss_cost: '160.00', included_in_delivered_cost: '100.00', not_in_delivered_cost: '120.00' }, cash_expenses: '25.00' }
const order = { id: 9, branch_name: 'Central', order_type: 'CUSTOM', status: 'DELIVERED', reference_date: '2026-12-15T12:00:00Z', reference_basis: 'delivered_at', net_revenue: '900.00', recognized_cost: '350.00', manufacturing_cost: '100.00', result: '450.00', maximum_refundable: null }
const inventory = { branches, categories: [{ id: 3, name: 'Monturas' }], current: { products: 2, available_quantity: 5, reserved_quantity: 2, defective_quantity: 1, low_stock_products: 2, unavailable_products: 1, available_value: '4995.00', reserved_value: '1998.00', defective_value: '999.00' }, historical: { defect_quantity: 3, loss_quantity: 3, defect_cost: '60.00', loss_cost: '160.00' } }
const stock = { product_id: 4, product_name: 'Montura administrativa', is_active: true, category_name: 'Monturas', branch_name: 'Central', available_quantity: 5, reserved_quantity: 2, defective_quantity: 1, minimum_stock: 5, is_low_stock: true, missing_branch_count: 0 }
const inventoryMovement = { id: 1, product_id: 4, product_name: stock.product_name, branch_name: 'Central', movement_type: 'LOSS', quantity: 2, total_cost: '60.00', order_id: null, created_at: '2026-12-15T12:00:00Z' }
const financial = { branches, movements: { cash_income: '400.00', qr_income: '150.00', cash_refunds: '100.00', qr_refunds: '50.00', cash_expenses: '25.00', net_income: '400.00', net_cash: '275.00', net_qr: '100.00', total_net_flow: '375.00' }, closings: { count: 2, shortages: 1, surpluses: 1, balanced: 0, shortage_amount: '-20.00', surplus_amount: '20.00' } }
const closing = { id: 7, branch_name: 'Central', closing_date: '2026-12-15', closed_by_name: 'Recepcionista', observations: 'Faltante revisado', opening_amount: '200.00', cash_income: '1500.00', cash_refunds: '150.00', cash_expenses: '100.00', qr_income: '800.00', qr_refunds: '50.00', expected_cash: '1450.00', counted_amount: '1430.00', difference: '-20.00', net_cash: '1250.00', net_qr: '750.00', movements_changed: true }
const page = (items = [], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:profits', 'read:inventory-report', 'read:financial-report'], getAccessToken: vi.fn().mockResolvedValue('token') }
  mocks.profits.mockResolvedValue(profit)
  mocks.profitDetails.mockImplementation(async query => page([{ ...order, ...(query.group === 'ACTIVE' ? { status: 'CONFIRMED', result: null, recognized_cost: null, manufacturing_cost: null } : {}) }], { page: query.page, total: 40, total_pages: 2 }))
  mocks.inventory.mockResolvedValue(inventory)
  mocks.stock.mockResolvedValue(page([stock]))
  mocks.inventoryMovements.mockResolvedValue(page([inventoryMovement]))
  mocks.financial.mockResolvedValue(financial)
  mocks.financialDetails.mockImplementation(async query => page(query.view === 'closings' ? [closing] : [{ id: 1, branch_name: 'Central', movement_type: 'CASH_REFUND', order_id: 9, amount: '100.00', created_at: '2026-12-15T12:00:00Z' }]))
  mocks.closing.mockResolvedValue(closing)
})
afterEach(cleanup)

it('muestra utilidades del servidor y límites temporales con cancelados separados', async () => {
  render(<ProfitsReportPage />)
  expect(screen.getByText('Consultando reporte…')).toBeTruthy()
  await screen.findByRole('region', { name: 'Utilidad de entregados' })
  expect(within(screen.getByRole('region', { name: 'Utilidad de entregados' })).getByText('Bs 300.00')).toBeTruthy()
  expect(within(screen.getByRole('region', { name: 'Resultado separado de cancelados' })).getByText('Bs -50.00')).toBeTruthy()
  expect(screen.getByText(/El modelo no registra la fecha de cancelación/)).toBeTruthy()
  expect(mocks.profits.mock.lastCall[1]).toBe('token')
  expect(mocks.profitDetails.mock.lastCall[1]).toBe('token')
})

it('filtra y pagina operaciones en servidor sin sustituir indicadores por la página', async () => {
  render(<ProfitsReportPage />)
  await screen.findByRole('table')
  fireEvent.change(screen.getByLabelText('Sucursal del reporte'), { target: { value: '2' } })
  fireEvent.change(screen.getByLabelText('Período desde'), { target: { value: '2026-12-01' } })
  fireEvent.change(screen.getByLabelText('Buscar pedido o sucursal'), { target: { value: '9' } })
  await waitFor(() => expect(mocks.profitDetails.mock.lastCall[0]).toMatchObject({ branch_id: '2', date_from: '2026-12-01', search: '9', page: 1 }))
  await screen.findByRole('table')
  fireEvent.click(screen.getByText('Siguiente'))
  await waitFor(() => expect(mocks.profitDetails.mock.lastCall[0].page).toBe(2))
  await screen.findByRole('region', { name: 'Utilidad de entregados' })
  expect(within(screen.getByRole('region', { name: 'Utilidad de entregados' })).getByText('9')).toBeTruthy()
})

it('diferencia anticipos de utilidad realizada y cambia grupo de detalle', async () => {
  render(<ProfitsReportPage />)
  await screen.findByRole('table')
  fireEvent.change(screen.getByLabelText('Detalle de operaciones'), { target: { value: 'ACTIVE' } })
  await screen.findByText('Sin utilidad realizada')
  expect(mocks.profitDetails.mock.lastCall[0].group).toBe('ACTIVE')
  expect(screen.getByRole('region', { name: 'Anticipos netos de pedidos activos registrados en el período' })).toBeTruthy()
})

it('reintenta una consulta fallida sin mostrar datos de otro filtro', async () => {
  mocks.profits.mockRejectedValueOnce(new ApiError('Consulta no disponible.')).mockResolvedValue(profit)
  render(<ProfitsReportPage />)
  await screen.findByText('Consulta no disponible.')
  expect(screen.queryByRole('region', { name: 'Utilidad de entregados' })).toBeNull()
  fireEvent.click(screen.getByText('Reintentar reporte'))
  await screen.findByRole('region', { name: 'Utilidad de entregados' })
})

it('ignora respuestas antiguas de los filtros', async () => {
  let finish
  mocks.profits.mockImplementationOnce(() => new Promise(resolve => { finish = resolve })).mockResolvedValue({ ...profit, delivered: { ...group, result: '25.00' } })
  render(<ProfitsReportPage />)
  await waitFor(() => expect(mocks.profits).toHaveBeenCalledOnce())
  const signal = mocks.profits.mock.lastCall[2]
  fireEvent.change(screen.getByLabelText('Período desde'), { target: { value: '2026-01-01' } })
  await screen.findByRole('region', { name: 'Utilidad de entregados' })
  await act(async () => finish(profit))
  expect(signal.aborted).toBe(true)
  expect(within(screen.getByRole('region', { name: 'Utilidad de entregados' })).getByText('Bs 25.00')).toBeTruthy()
  expect(within(screen.getByRole('region', { name: 'Utilidad de entregados' })).queryByText('Bs 300.00')).toBeNull()
})

it('presenta inventario actual y valoración referencial separada del historial', async () => {
  render(<InventoryReportPage />)
  await screen.findByRole('table')
  expect(screen.getByRole('region', { name: 'Valoración referencial con costos actuales' })).toBeTruthy()
  expect(screen.getByText(/Las existencias son actuales/)).toBeTruthy()
  expect(screen.getByText('Requiere reposición')).toBeTruthy()
  expect(screen.queryByRole('form')).toBeNull()
  fireEvent.change(screen.getByLabelText('Categoría'), { target: { value: '3' } })
  fireEvent.change(screen.getByLabelText('Condición actual'), { target: { value: 'LOW_STOCK' } })
  await waitFor(() => expect(mocks.stock.mock.lastCall[0]).toMatchObject({ category_id: '3', stock_condition: 'LOW_STOCK' }))
})

it('consulta historial del producto y permite filtrar tipos de movimiento', async () => {
  render(<InventoryReportPage />)
  fireEvent.click(await screen.findByText('Ver movimientos de Montura administrativa'))
  await screen.findByRole('cell', { name: 'LOSS' })
  expect(mocks.inventoryMovements.mock.lastCall[0]).toMatchObject({ product_id: '4', sort_by: 'created_at', page: 1 })
  fireEvent.change(screen.getByLabelText('Tipo de movimiento histórico'), { target: { value: 'DEFECT' } })
  await waitFor(() => expect(mocks.inventoryMovements.mock.lastCall[0].movement_type).toBe('DEFECT'))
})

it('muestra flujo y diferencias sin compensar faltantes con sobrantes', async () => {
  render(<FinancialReportPage />)
  await screen.findByRole('table')
  const region = within(screen.getByRole('region', { name: 'Cierres históricos del período' }))
  expect(region.getByText('Bs -20.00')).toBeTruthy()
  expect(region.getByText('Bs 20.00')).toBeTruthy()
  expect(screen.getByText(/El flujo monetario no equivale a utilidad/)).toBeTruthy()
  expect(within(screen.getByRole('region', { name: 'Movimientos del período y sucursales seleccionados' })).getByText('Bs 375.00')).toBeTruthy()
})

it('consulta cierres y sus valores originales sin exigir permiso de caja', async () => {
  mocks.session.permissions = ['read:financial-report']
  render(<FinancialReportPage />)
  await screen.findByRole('table')
  fireEvent.change(screen.getByLabelText('Detalle financiero'), { target: { value: 'closings' } })
  fireEvent.change(screen.getByLabelText('Diferencias del detalle'), { target: { value: 'true' } })
  fireEvent.click(await screen.findByText('Consultar cierre #7'))
  await screen.findByRole('region', { name: 'Valores originales del cierre' })
  expect(mocks.closing.mock.lastCall.slice(0, 2)).toEqual([7, 'token'])
  expect(screen.getByText('Responsable: Recepcionista · Observaciones: Faltante revisado')).toBeTruthy()
  expect(screen.getByText('Existen movimientos posteriores; se muestran los valores originales conservados.')).toBeTruthy()
  fireEvent.click(screen.getByText('Cerrar consulta histórica'))
  expect(screen.queryByRole('region', { name: 'Cierre financiero seleccionado' })).toBeNull()
})

it('reintenta el detalle histórico fallido conservando los indicadores', async () => {
  mocks.closing.mockRejectedValueOnce(new ApiError('Detalle no disponible.')).mockResolvedValue(closing)
  render(<FinancialReportPage />)
  await screen.findByRole('table')
  fireEvent.change(screen.getByLabelText('Detalle financiero'), { target: { value: 'closings' } })
  fireEvent.click(await screen.findByText('Consultar cierre #7'))
  await screen.findByText('Detalle no disponible.')
  fireEvent.click(screen.getByText('Reintentar cierre histórico'))
  await screen.findByRole('region', { name: 'Valores originales del cierre' })
})

it('descarta un detalle de cierre pendiente al cambiar de sucursal', async () => {
  let finish
  mocks.closing.mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  render(<FinancialReportPage />)
  await screen.findByRole('table')
  fireEvent.change(screen.getByLabelText('Detalle financiero'), { target: { value: 'closings' } })
  fireEvent.click(await screen.findByText('Consultar cierre #7'))
  await waitFor(() => expect(mocks.closing).toHaveBeenCalledOnce())
  const signal = mocks.closing.mock.lastCall[2]
  fireEvent.change(screen.getByLabelText('Sucursal del reporte'), { target: { value: '2' } })
  await act(async () => finish(closing))
  expect(signal.aborted).toBe(true)
  expect(screen.queryByRole('region', { name: 'Cierre financiero seleccionado' })).toBeNull()
})

it.each([[ProfitsReportPage, 'profitDetails', 'No hay operaciones para esta consulta.'], [InventoryReportPage, 'stock', 'No hay registros de inventario para esta consulta.'], [FinancialReportPage, 'financialDetails', 'No hay registros financieros para esta consulta.']])('distingue ausencia de detalle sin inventar filas', async (Page, method, message) => {
  mocks[method].mockResolvedValue(page())
  render(<Page />)
  await screen.findByText(message)
  expect(screen.queryByRole('table')).toBeNull()
})

it.each([[ProfitsReportPage, 'read:profits'], [InventoryReportPage, 'read:inventory-report'], [FinancialReportPage, 'read:financial-report']])('protege cada vista mediante su permiso específico', (Page, permission) => {
  mocks.session.permissions = ['read:inventory', 'read:orders', 'read:cash']
  render(<MemoryRouter><RequireAccess permission={permission}><Page /></RequireAccess></MemoryRouter>)
  expect(screen.getByText('Acceso denegado')).toBeTruthy()
  expect(mocks.profits).not.toHaveBeenCalled()
  expect(mocks.inventory).not.toHaveBeenCalled()
  expect(mocks.financial).not.toHaveBeenCalled()
})

it('aborta consultas y elimina información privada al cerrar sesión', async () => {
  mocks.profitDetails.mockReturnValue(new Promise(() => {}))
  const view = render(<MemoryRouter><RequireAccess permission="read:profits"><ProfitsReportPage /></RequireAccess></MemoryRouter>)
  await waitFor(() => expect(mocks.profitDetails).toHaveBeenCalledOnce())
  const signal = mocks.profitDetails.mock.lastCall[2]
  mocks.session.isAuthenticated = false
  view.rerender(<MemoryRouter><RequireAccess permission="read:profits"><ProfitsReportPage /></RequireAccess></MemoryRouter>)
  expect(signal.aborted).toBe(true)
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByRole('region', { name: 'Utilidad de entregados' })).toBeNull()
})
