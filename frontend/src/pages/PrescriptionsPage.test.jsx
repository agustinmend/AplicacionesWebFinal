import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import RequireAccess from '../auth/RequireAccess'
import PrescriptionsPage from './PrescriptionsPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), detail: vi.fn(), create: vi.fn(), customers: vi.fn(), branches: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getPrescriptions: (...args) => mocks.list(...args), getPrescription: (...args) => mocks.detail(...args),
  createPrescription: (...args) => mocks.create(...args), getCustomers: (...args) => mocks.customers(...args), getCatalogBranches: (...args) => mocks.branches(...args),
} }))
const customer = { id: 7, full_name: 'Ana Pérez', phone: '70012345' }
const prescription = { id: 9, customer_id: 7, customer_name: customer.full_name, customer_phone: customer.phone, registered_by_name: 'Optometrista', branch_name: 'Central', origin: 'INTERNAL', external_professional: null, prescribed_at: '2026-12-15', right_sphere: '-1.50', left_sphere: '0.00', right_axis: 0 }
const page = (items = [prescription], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { isAuthenticated: true, isLoading: false, permissions: ['read:prescriptions', 'create:prescriptions'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.list.mockResolvedValue(page())
  mocks.detail.mockResolvedValue(prescription)
  mocks.create.mockResolvedValue(prescription)
  mocks.customers.mockResolvedValue(page([customer]))
  mocks.branches.mockResolvedValue([{ id: 3, name: 'Central' }])
})
afterEach(() => { cleanup(); vi.useRealTimers() })

async function openForm() {
  await screen.findByText('2026-12-15')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar prescripción' }))
  await waitFor(() => expect(within(screen.getByRole('form')).getByLabelText('Cliente de la prescripción').options.length).toBe(2))
  const form = within(screen.getByRole('form'))
  fireEvent.change(form.getByLabelText('Cliente de la prescripción'), { target: { value: '7' } })
  fireEvent.change(form.getByLabelText('Sucursal del registro'), { target: { value: '3' } })
  fireEvent.change(form.getByLabelText('Fecha de prescripción'), { target: { value: '2026-12-15' } })
  return form
}

it('consulta con token y muestra fecha sin desplazamiento de zona horaria', async () => {
  render(<PrescriptionsPage />)
  expect(screen.getByText('Cargando graduaciones…')).toBeTruthy()
  await screen.findByText('2026-12-15')
  expect(mocks.list.mock.lastCall.slice(0, 2)).toEqual([expect.objectContaining({ sort_by: 'prescribed_at', sort_order: 'desc', page: 1 }), 'access-token'])
  expect(mocks.branches.mock.lastCall).toEqual([expect.any(AbortSignal)])
  expect(screen.getByLabelText('Sucursal').options.length).toBe(2)
  fireEvent.click(screen.getByRole('button', { name: 'Registrar prescripción' }))
  expect(screen.getByRole('dialog', { name: 'Nueva prescripción' })).toBeTruthy()
})

it('envía filtros, orden y paginación al servidor', async () => {
  mocks.list.mockImplementation(async query => page([prescription], { page: query.page, total: 40, total_pages: 2 }))
  render(<PrescriptionsPage />)
  await screen.findByText('2026-12-15')
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Paginación de graduaciones' })).getByText('Siguiente'))
  await screen.findByText(/Página 2 de/)
  for (const [label, value, field] of [['Sucursal', '3', 'branch_id'], ['Origen', 'EXTERNAL', 'origin'], ['Desde', '2026-12-01', 'date_from'], ['Hasta', '2026-12-15', 'date_to'], ['Ordenar por', 'customer_name', 'sort_by'], ['Dirección', 'asc', 'sort_order'], ['Resultados por página', '50', 'limit']]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
    await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ [field]: field === 'limit' ? 50 : value, page: 1 }))
  }
  fireEvent.change(screen.getByLabelText('Cliente del historial'), { target: { value: '7' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0].customer_id).toBe(7))
})

it('reintenta los errores y muestra historial vacío', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(page([]))
  render(<PrescriptionsPage />)
  await screen.findByText('Sin conexión.')
  fireEvent.click(screen.getByText('Reintentar consulta'))
  await screen.findByText('No hay graduaciones para esta consulta.')
})

it('aborta búsquedas anteriores y evita reemplazos tardíos', async () => {
  let finish
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finish = resolve })).mockResolvedValue(page([{ ...prescription, customer_name: 'Otro cliente' }]))
  render(<PrescriptionsPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const signal = mocks.list.mock.lastCall[2]
  vi.useFakeTimers()
  fireEvent.change(screen.getByLabelText('Buscar nombre o teléfono'), { target: { value: 'Otro' } })
  expect(signal.aborted).toBe(true)
  await act(async () => { await vi.advanceTimersByTimeAsync(300) })
  expect(mocks.list.mock.lastCall[0].search).toBe('Otro')
  await act(async () => finish(page()))
  expect(screen.queryByRole('cell', { name: 'Ana Pérez · 70012345' })).toBeNull()
  expect(screen.getByText('Otro cliente · 70012345')).toBeTruthy()
})

it('pagina clientes y conserva la selección fuera de página', async () => {
  mocks.customers.mockImplementation(async query => page(query.page === 1 ? [customer] : [{ id: 8, full_name: 'Otro', phone: '70000000' }], { page: query.page, total: 40, total_pages: 2 }))
  render(<PrescriptionsPage />)
  await screen.findByRole('option', { name: 'Ana Pérez · 70012345' })
  fireEvent.change(screen.getByLabelText('Cliente del historial'), { target: { value: '7' } })
  fireEvent.click(within(screen.getByRole('navigation', { name: 'Paginación de clientes' })).getByText('Siguiente'))
  await screen.findByRole('option', { name: 'Otro · 70000000' })
  expect(screen.getByLabelText('Cliente del historial').value).toBe('7')
  expect(mocks.customers.mock.lastCall[0].page).toBe(2)
  fireEvent.change(screen.getByLabelText('Buscar: Cliente del historial'), { target: { value: '700' } })
  await waitFor(() => expect(mocks.customers.mock.lastCall[0]).toMatchObject({ search: '700', page: 1 }))
})

it('reintenta el catálogo de clientes', async () => {
  mocks.customers.mockRejectedValueOnce(new ApiError('Catálogo no disponible.')).mockResolvedValue(page([customer]))
  render(<PrescriptionsPage />)
  await screen.findByText('Catálogo no disponible.')
  fireEvent.click(screen.getByText('Reintentar clientes'))
  await screen.findByRole('option', { name: 'Ana Pérez · 70012345' })
})

it('registra interna conservando negativos, cero y nulos y actualiza historial', async () => {
  render(<PrescriptionsPage />)
  const form = await openForm()
  fireEvent.change(within(form.getByRole('group', { name: 'Ojo derecho' })).getByLabelText('Esfera'), { target: { value: '-1.50' } })
  fireEvent.change(within(form.getByRole('group', { name: 'Ojo izquierdo' })).getByLabelText('Esfera'), { target: { value: '0' } })
  fireEvent.click(form.getByText('Guardar prescripción'))
  await screen.findByText('Prescripción registrada.')
  expect(mocks.create.mock.lastCall.slice(0, 2)).toEqual([expect.objectContaining({ customer_id: 7, branch_id: '3', origin: 'INTERNAL', prescribed_at: '2026-12-15', right_sphere: '-1.50', left_sphere: '0', right_axis: null, external_professional: null }), 'access-token'])
  expect(mocks.create.mock.lastCall[0]).not.toHaveProperty('registered_by_id')
  expect(mocks.list.mock.calls.length).toBeGreaterThan(1)
})

it('usa el mismo formulario externo con profesional opcional', async () => {
  render(<PrescriptionsPage />)
  const form = await openForm()
  fireEvent.change(form.getByLabelText('Origen de la prescripción'), { target: { value: 'EXTERNAL' } })
  fireEvent.change(form.getByLabelText('Profesional externo (opcional)'), { target: { value: ' Dra. Externa ' } })
  fireEvent.change(within(form.getByRole('group', { name: 'Ojo derecho' })).getByLabelText('Eje'), { target: { value: '0' } })
  fireEvent.click(form.getByText('Guardar prescripción'))
  await screen.findByText('Prescripción registrada.')
  expect(mocks.create.mock.lastCall[0]).toMatchObject({ origin: 'EXTERNAL', external_professional: 'Dra. Externa', right_axis: '0', right_sphere: null })
})

it('conserva datos y presenta errores del servicio al fallar un registro', async () => {
  mocks.create.mockRejectedValueOnce(new ApiError('Medición inválida.', 400, 'VALIDATION_ERROR', { right_axis: 'El eje debe estar entre 0 y 180.' })).mockResolvedValue(prescription)
  render(<PrescriptionsPage />)
  const form = await openForm()
  const axis = within(form.getByRole('group', { name: 'Ojo derecho' })).getByLabelText('Eje')
  fireEvent.change(axis, { target: { value: '181' } })
  fireEvent.click(form.getByText('Guardar prescripción'))
  await screen.findByText('El eje debe estar entre 0 y 180.')
  expect(axis.value).toBe('181')
  expect(form.getByLabelText('Cliente de la prescripción').value).toBe('7')
  fireEvent.change(axis, { target: { value: '180' } })
  fireEvent.click(form.getByText('Guardar prescripción'))
  await screen.findByText('Prescripción registrada.')
})

it('evita envíos simultáneos y aborta al desmontar', async () => {
  mocks.create.mockReturnValue(new Promise(() => {}))
  const view = render(<PrescriptionsPage />)
  await openForm()
  fireEvent.submit(screen.getByRole('form'))
  fireEvent.submit(screen.getByRole('form'))
  await waitFor(() => expect(mocks.create).toHaveBeenCalledOnce())
  const signal = mocks.create.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('consulta detalle con reintento y distingue cero de ausencia', async () => {
  mocks.detail.mockRejectedValueOnce(new ApiError('Fallo del detalle.')).mockResolvedValue(prescription)
  render(<PrescriptionsPage />)
  await screen.findByText('2026-12-15')
  fireEvent.click(screen.getByText('Ver medidas'))
  await screen.findByText('Fallo del detalle.')
  fireEvent.click(screen.getByText('Reintentar detalle'))
  await screen.findByText('-1.50')
  expect(screen.getByText('0.00')).toBeTruthy()
  expect(screen.getByText('0')).toBeTruthy()
  expect(screen.getAllByText('Sin dato').length).toBeGreaterThan(1)
  expect(mocks.detail.mock.lastCall.slice(0, 2)).toEqual([9, 'access-token'])
  fireEvent.click(screen.getByText('Cerrar detalle'))
  expect(screen.queryByText('-1.50')).toBeNull()
})

it('no ofrece registro con permiso exclusivo de lectura', async () => {
  mocks.session.permissions = ['read:prescriptions']
  render(<PrescriptionsPage />)
  await screen.findByText('2026-12-15')
  expect(screen.queryByRole('button', { name: 'Registrar prescripción' })).toBeNull()
})

it('elimina datos clínicos y formulario al cerrar sesión', async () => {
  const content = () => <MemoryRouter><RequireAccess permission="read:prescriptions"><PrescriptionsPage /></RequireAccess></MemoryRouter>
  const view = render(content())
  await openForm()
  mocks.session = { ...mocks.session, isAuthenticated: false, permissions: [] }
  view.rerender(content())
  expect(screen.getByText('Inicia sesión para continuar')).toBeTruthy()
  expect(screen.queryByText('Ana Pérez · 70012345')).toBeNull()
  expect(screen.queryByRole('form')).toBeNull()
})
