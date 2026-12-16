import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import InventoryPage from './InventoryPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), branches: vi.fn(), categories: vi.fn(), products: vi.fn(), entry: vi.fn(), adjustment: vi.fn(), minimum: vi.fn(), movements: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getInventory: (...args) => mocks.list(...args), getBranches: (...args) => mocks.branches(...args), getCategories: (...args) => mocks.categories(...args),
  getProducts: (...args) => mocks.products(...args), createInventoryEntry: (...args) => mocks.entry(...args),
  createInventoryAdjustment: (...args) => mocks.adjustment(...args), updateMinimumStock: (...args) => mocks.minimum(...args), getInventoryMovements: (...args) => mocks.movements(...args),
} }))
const item = { id: 1, product_id: 10, product_name: 'Montura inventario', category_id: 1, category_name: 'Monturas', branch_id: 1, branch_name: 'Sucursal demo', available_quantity: 2, reserved_quantity: 1, defective_quantity: 3, minimum_stock: 5, is_low_stock: true }
const page = (items = [item], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:inventory', 'read:products', 'create:inventory-movements', 'update:inventory', 'read:costs'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.list.mockResolvedValue(page())
  mocks.branches.mockResolvedValue([{ id: 1, name: 'Sucursal demo' }])
  mocks.categories.mockResolvedValue([{ id: 1, name: 'Monturas' }])
  mocks.products.mockResolvedValue(page([{ id: 10, name: 'Montura inventario', tracks_stock: true }]))
  mocks.entry.mockResolvedValue({ inventory: item, movements: [] })
  mocks.adjustment.mockResolvedValue({ inventory: item, movements: [] })
  mocks.minimum.mockResolvedValue(item)
  mocks.movements.mockResolvedValue(page([{ id: 1, product_name: item.product_name, branch_name: item.branch_name, movement_type: 'DEFECT', quantity: 2, reason: 'Daño', performed_by_id: 7, unit_cost: '10.00', total_cost: '20.00', created_at: '2026-12-15T12:00:00Z' }]))
})
afterEach(() => { cleanup(); vi.useRealTimers() })

it('muestra cantidades separadas, condición de reposición y consulta autenticada', async () => {
  render(<InventoryPage />)
  expect(screen.getByText('Cargando inventario…')).toBeTruthy()
  await screen.findByText('Reponer')
  expect(screen.getByRole('columnheader', { name: 'Reservado' })).toBeTruthy()
  expect(screen.getByRole('columnheader', { name: 'Defectuoso' })).toBeTruthy()
  expect(mocks.list.mock.lastCall[1]).toBe('access-token')
})

it('recepción no tiene acciones de escritura ni consulta de costos históricos', async () => {
  mocks.session.permissions = ['read:inventory', 'read:products']
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  expect(screen.queryByRole('button', { name: 'Registrar entrada' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Configurar stock mínimo' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Consultar movimientos' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Ajustar Montura inventario' })).toBeNull()
})

it('filtra, pagina y ordena desde el servidor', async () => {
  mocks.list.mockImplementation(async query => page([item], { page: query.page, total: 40, total_pages: 2 }))
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
  await screen.findByText(/Página 2 de/)
  for (const [label, value, field] of [['Sucursal del inventario', '1', 'branch_id'], ['Categoría', '1', 'category_id'], ['Stock mínimo', 'true', 'low_stock'], ['Ordenar por', 'available_quantity', 'sort_by'], ['Dirección', 'desc', 'sort_order']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ [field]: value, page: 1 }))
  }
})

it('permite reintentar y distingue ausencia de existencias', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(page([]))
  render(<InventoryPage />)
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar inventario' }))
  await screen.findByText('No hay existencias registradas para estos filtros.')
})

it('ignora respuestas antiguas y aplica debounce a la búsqueda', async () => {
  let finishOld
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve })).mockResolvedValue(page([{ ...item, product_name: 'Nuevo resultado' }]))
  render(<InventoryPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const oldSignal = mocks.list.mock.lastCall[2]
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Nuevo' } })
  expect(oldSignal.aborted).toBe(true)
  await screen.findByText('Nuevo resultado')
  await act(async () => finishOld(page()))
  expect(screen.queryByText('Montura inventario')).toBeNull()
})

it('registra entradas con defectos conservando datos ante errores', async () => {
  mocks.entry.mockRejectedValueOnce(new ApiError('Cantidad inválida.', 422, 'BUSINESS_RULE_ERROR', { defective_quantity: 'Revisa defectuosos.' })).mockResolvedValue({ inventory: item, movements: [] })
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Entrada de Montura inventario' }))
  const form = within(screen.getByRole('form', { name: 'Registrar entrada' }))
  fireEvent.change(form.getByLabelText('Cantidad recibida'), { target: { value: '20' } })
  fireEvent.change(form.getByLabelText('Cantidad defectuosa recibida'), { target: { value: '3' } })
  fireEvent.change(form.getByLabelText('Costo unitario de la entrada (Bs)'), { target: { value: '45' } })
  fireEvent.click(form.getByRole('button', { name: 'Guardar operación' }))
  await screen.findByText('Revisa defectuosos.')
  expect(form.getByLabelText('Cantidad recibida').value).toBe('20')
  fireEvent.click(form.getByRole('button', { name: 'Guardar operación' }))
  await screen.findByText('Movimiento registrado.')
  expect(mocks.entry.mock.lastCall[0]).toEqual({ product_id: 10, branch_id: 1, quantity: '20', defective_quantity: '3', unit_cost: '45' })
})

it('un único formulario de ajustes ofrece solo defecto y pérdida', async () => {
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Ajustar Montura inventario' }))
  const form = within(screen.getByRole('form', { name: 'Registrar defecto o pérdida' }))
  expect([...form.getByLabelText('Tipo de ajuste').options].map(option => option.value)).toEqual(['DEFECT', 'LOSS'])
  fireEvent.change(form.getByLabelText('Tipo de ajuste'), { target: { value: 'LOSS' } })
  fireEvent.change(form.getByLabelText('Cantidad afectada'), { target: { value: '2' } })
  fireEvent.change(form.getByLabelText('Motivo'), { target: { value: 'Pérdida de unidades' } })
  fireEvent.click(form.getByRole('button', { name: 'Guardar operación' }))
  await screen.findByText('Movimiento registrado.')
  expect(mocks.adjustment.mock.lastCall[0]).toEqual({ product_id: 10, branch_id: 1, quantity: '2', movement_type: 'LOSS', reason: 'Pérdida de unidades' })
})

it('configura el mínimo sin enviar cantidades reales ni movimientos', async () => {
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Mínimo de Montura inventario' }))
  const form = within(screen.getByRole('form', { name: 'Configurar stock mínimo' }))
  fireEvent.change(form.getByLabelText('Stock mínimo'), { target: { value: '8' } })
  fireEvent.click(form.getByRole('button', { name: 'Guardar operación' }))
  await screen.findByText('Stock mínimo actualizado.')
  expect(mocks.minimum.mock.lastCall[0]).toEqual({ product_id: 10, branch_id: 1, minimum_stock: '8' })
  expect(mocks.entry).not.toHaveBeenCalled()
})

it('muestra movimientos sin costos cuando falta read:costs y filtra el período', async () => {
  mocks.session.permissions = ['read:inventory', 'read:products', 'create:inventory-movements']
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Movimientos de Montura inventario' }))
  const panel = within(screen.getByRole('region', { name: 'Historial de movimientos' }))
  await panel.findByText('Daño')
  expect(panel.queryByRole('columnheader', { name: 'Costo unitario (Bs)' })).toBeNull()
  expect(panel.queryByText('10.00')).toBeNull()
  fireEvent.change(panel.getByLabelText('Tipo de movimiento'), { target: { value: 'LOSS' } })
  await waitFor(() => expect(mocks.movements.mock.lastCall[0].movement_type).toBe('LOSS'))
  fireEvent.change(panel.getByLabelText('Desde (hora de Bolivia)'), { target: { value: '2026-12-15T08:00' } })
  await waitFor(() => expect(mocks.movements.mock.lastCall[0].starts_at).toBe('2026-12-15T08:00-04:00'))
})

it('evita envíos simultáneos y cancela peticiones al desmontar', async () => {
  mocks.entry.mockReturnValue(new Promise(() => {}))
  const view = render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Entrada de Montura inventario' }))
  const form = screen.getByRole('form', { name: 'Registrar entrada' })
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.entry).toHaveBeenCalledOnce())
  const signal = mocks.entry.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('retira inventario privado al cerrar sesión', async () => {
  const content = () => <MemoryRouter><RequireAccess permission="read:inventory"><InventoryPage /></RequireAccess></MemoryRouter>
  const view = render(content())
  await screen.findByText('Reponer')
  mocks.session = { ...mocks.session, isAuthenticated: false, permissions: [] }
  view.rerender(content())
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByText('Montura inventario')).toBeNull()
})

it('busca y pagina productos desde el servidor sin cargar el catálogo completo', async () => {
  mocks.products.mockImplementation(async query => page([{ id: 10, name: 'Montura inventario' }], { page: query.page, total: 40, total_pages: 2 }))
  render(<InventoryPage />)
  await screen.findByText('Reponer')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar entrada' }))
  const picker = within(screen.getByRole('region', { name: 'Selección de producto' }))
  await waitFor(() => expect(mocks.products.mock.lastCall[0]).toMatchObject({ tracks_stock: 'true', limit: 20 }))
  fireEvent.click(picker.getByRole('button', { name: 'Siguiente' }))
  await waitFor(() => expect(mocks.products.mock.lastCall[0].page).toBe(2))
  fireEvent.change(picker.getByRole('searchbox'), { target: { value: 'Titanio' } })
  await waitFor(() => expect(mocks.products.mock.lastCall[0]).toMatchObject({ search: 'Titanio', page: 1 }))
})
