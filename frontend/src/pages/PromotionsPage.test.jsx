import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import PromotionsPage from './PromotionsPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), create: vi.fn(), update: vi.fn(), status: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getPromotions: (...args) => mocks.list(...args), createPromotion: (...args) => mocks.create(...args),
  updatePromotion: (...args) => mocks.update(...args), updatePromotionStatus: (...args) => mocks.status(...args),
} }))
const promotion = { id: 1, name: 'Navidad', discount_type: 'PERCENTAGE', discount_value: '10.00', starts_at: '2026-12-20T12:00:00Z', ends_at: '2026-12-21T12:00:00Z', is_active: true, is_current: true, created_by_id: 5 }
const page = (items = [promotion], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })

beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:promotions', 'create:promotions', 'update:promotions'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.list.mockResolvedValue(page())
  mocks.create.mockResolvedValue(promotion)
  mocks.update.mockResolvedValue(promotion)
  mocks.status.mockResolvedValue({ ...promotion, is_active: false, is_current: false })
})
afterEach(() => { cleanup(); vi.useRealTimers() })

it('consulta con token, muestra vigencia del servidor y formatos de ambos descuentos', async () => {
  mocks.list.mockResolvedValue(page([promotion, { ...promotion, id: 2, name: 'Monto fijo', discount_type: 'FIXED', discount_value: '75.00', is_current: false }]))
  render(<PromotionsPage />)
  expect(screen.getByRole('status').textContent).toContain('Cargando')
  await screen.findByText('Navidad')
  expect(screen.getByText('10.00 %')).toBeTruthy()
  expect(screen.getByText('Bs 75.00')).toBeTruthy()
  expect(screen.getByText('Vigente')).toBeTruthy()
  expect(screen.getByText('No vigente')).toBeTruthy()
  expect(mocks.list.mock.lastCall[1]).toBe('access-token')
})

it('recepción consulta sin acciones ni filtros de gestión', async () => {
  mocks.session.permissions = ['read:promotions']
  render(<PromotionsPage />)
  await screen.findByText('Navidad')
  expect(screen.queryByRole('button', { name: 'Registrar promoción' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Editar Navidad' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Deshabilitar Navidad' })).toBeNull()
  expect(screen.queryByLabelText('Habilitación')).toBeNull()
  expect(screen.queryByLabelText('Vigencia')).toBeNull()
})

it('envía filtros, orden y paginación al servidor y reinicia la página', async () => {
  mocks.list.mockImplementation(async query => page([promotion], { page: query.page, total: 40, total_pages: 2 }))
  render(<PromotionsPage />)
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
  await screen.findByText(/Página 2 de/)
  for (const [label, value, field] of [['Tipo de descuento', 'FIXED', 'discount_type'], ['Habilitación', 'false', 'is_active'], ['Vigencia', 'true', 'is_current'], ['Ordenar por', 'starts_at', 'sort_by'], ['Dirección', 'desc', 'sort_order'], ['Resultados por página', '50', 'limit']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ [field]: field === 'limit' ? 50 : value, page: 1 }))
  }
})

it('distingue lista vacía, ausencia de coincidencias y permite reintentar', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(page([]))
  render(<PromotionsPage />)
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar consulta' }))
  await screen.findByText('No hay promociones disponibles.')
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Sin coincidencias' } })
  await screen.findByText('No se encontraron promociones con estos filtros.')
})

it('el debounce consulta una sola vez y una respuesta antigua no reemplaza la nueva', async () => {
  let finishOld
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve })).mockResolvedValue(page([{ ...promotion, name: 'Nueva promoción' }]))
  render(<PromotionsPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const oldSignal = mocks.list.mock.lastCall[2]
  vi.useFakeTimers()
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'N' } })
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Nueva' } })
  expect(oldSignal.aborted).toBe(true)
  expect(mocks.list).toHaveBeenCalledOnce()
  await act(async () => { await vi.advanceTimersByTimeAsync(300) })
  expect(mocks.list).toHaveBeenCalledTimes(2)
  await act(async () => finishOld(page()))
  expect(screen.queryByText('Navidad')).toBeNull()
  expect(screen.getByText('Nueva promoción')).toBeTruthy()
})

it('registra con fechas de Bolivia y conserva el formulario si el backend rechaza datos', async () => {
  mocks.create.mockRejectedValueOnce(new ApiError('Datos inválidos.', 400, 'VALIDATION_ERROR', { discount_value: 'Descuento inválido.' })).mockResolvedValue(promotion)
  render(<PromotionsPage />)
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar promoción' }))
  const form = within(screen.getByRole('form', { name: 'Registrar promoción' }))
  fireEvent.change(form.getByLabelText('Nombre'), { target: { value: 'Nueva promoción' } })
  fireEvent.change(form.getByLabelText('Tipo de descuento'), { target: { value: 'FIXED' } })
  fireEvent.change(form.getByLabelText('Descuento fijo (Bs)'), { target: { value: '75' } })
  fireEvent.change(form.getByLabelText('Inicio (hora de Bolivia)'), { target: { value: '2026-12-20T08:00:00' } })
  fireEvent.change(form.getByLabelText('Fin (hora de Bolivia)'), { target: { value: '2026-12-21T08:00:00' } })
  fireEvent.click(form.getByRole('button', { name: 'Guardar promoción' }))
  await screen.findByText('Descuento inválido.')
  expect(form.getByLabelText('Nombre').value).toBe('Nueva promoción')
  expect(form.getByLabelText('Descuento fijo (Bs)').value).toBe('75')
  fireEvent.click(form.getByRole('button', { name: 'Guardar promoción' }))
  await screen.findByText('Promoción registrada.')
  const body = mocks.create.mock.lastCall[0]
  expect(body).toMatchObject({ name: 'Nueva promoción', discount_type: 'FIXED', discount_value: '75', is_active: true })
  expect(new Date(body.starts_at).toISOString()).toBe('2026-12-20T12:00:00.000Z')
  expect(body).not.toHaveProperty('created_by_id')
})

it('reutiliza el formulario al editar y conserva la precisión de fechas no modificadas', async () => {
  mocks.list.mockResolvedValue(page([{ ...promotion, starts_at: '2026-12-20T12:00:00.123456Z' }]))
  render(<PromotionsPage />)
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Navidad' }))
  const form = within(screen.getByRole('form', { name: 'Editar promoción' }))
  expect(form.getByLabelText('Inicio (hora de Bolivia)').value).toContain('2026-12-20T08:00')
  fireEvent.change(form.getByLabelText('Nombre'), { target: { value: 'Nombre editado' } })
  fireEvent.click(form.getByRole('button', { name: 'Guardar promoción' }))
  await screen.findByText('Promoción actualizada.')
  expect(mocks.update.mock.lastCall[0]).toBe(1)
  expect(mocks.update.mock.lastCall[1].starts_at).toBe('2026-12-20T12:00:00.123456Z')
  expect(mocks.update.mock.lastCall[1]).not.toHaveProperty('created_by_id')
})

it('habilita y deshabilita mediante PATCH y actualiza el listado', async () => {
  mocks.list.mockResolvedValueOnce(page()).mockResolvedValue(page([{ ...promotion, is_active: false, is_current: false }]))
  render(<PromotionsPage />)
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Deshabilitar Navidad' }))
  await screen.findByText('Promoción deshabilitada.')
  expect(mocks.status.mock.lastCall.slice(0, 3)).toEqual([1, false, 'access-token'])
  fireEvent.click(await screen.findByRole('button', { name: 'Habilitar Navidad' }))
  await screen.findByText('Promoción habilitada.')
  expect(mocks.status.mock.lastCall[1]).toBe(true)
})

it('evita envíos simultáneos y aborta un guardado al desmontar', async () => {
  mocks.create.mockReturnValue(new Promise(() => {}))
  const view = render(<PromotionsPage />)
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar promoción' }))
  const form = screen.getByRole('form', { name: 'Registrar promoción' })
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.create).toHaveBeenCalledOnce())
  const signal = mocks.create.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('retira los datos y el formulario privados cuando se cierra sesión', async () => {
  const content = () => <MemoryRouter><RequireAccess permission="read:promotions"><PromotionsPage /></RequireAccess></MemoryRouter>
  const view = render(content())
  await screen.findByText('Navidad')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Navidad' }))
  mocks.session = { ...mocks.session, isAuthenticated: false, permissions: [] }
  view.rerender(content())
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByText('Navidad')).toBeNull()
  expect(screen.queryByRole('form')).toBeNull()
})
