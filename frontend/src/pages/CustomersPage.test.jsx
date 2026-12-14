import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import CustomersPage from './CustomersPage'

const mocks = vi.hoisted(() => ({ session: {}, list: vi.fn(), create: vi.fn(), update: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: {
  getCustomers: (...args) => mocks.list(...args),
  createCustomer: (...args) => mocks.create(...args),
  updateCustomer: (...args) => mocks.update(...args),
} }))

const customer = { id: 1, full_name: 'Ana Pérez', phone: '70012345', email: null, created_at: '2026-12-14T12:00:00Z' }
const page = (items = [customer], pagination = {}) => ({ items, pagination: { page: 1, limit: 20, total: items.length, total_pages: items.length ? 1 : 0, ...pagination } })

beforeEach(() => {
  vi.clearAllMocks()
  mocks.session = { permissions: ['read:customers', 'create:customers', 'update:customers'], getAccessToken: vi.fn().mockResolvedValue('test-access-token') }
  mocks.list.mockResolvedValue(page())
  mocks.create.mockResolvedValue(customer)
  mocks.update.mockResolvedValue(customer)
})

afterEach(() => { cleanup(); vi.useRealTimers() })

it('muestra carga y consulta el servidor con el Access Token', async () => {
  render(<CustomersPage />)
  expect(screen.getByText('Cargando clientes…')).toBeTruthy()
  await screen.findByText('Ana Pérez')
  expect(mocks.list).toHaveBeenCalledWith({ search: '', page: 1, limit: 20, sort_by: 'full_name', sort_order: 'asc' }, 'test-access-token', expect.any(AbortSignal))
  expect(screen.getByText('Sin correo')).toBeTruthy()
})

it('oculta modificaciones cuando solo existe read:customers', async () => {
  mocks.session.permissions = ['read:customers']
  render(<CustomersPage />)
  await screen.findByText('Ana Pérez')
  expect(screen.queryByRole('button', { name: 'Registrar cliente' })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Editar Ana Pérez' })).toBeNull()
})

it('distingue el listado vacío de una búsqueda sin resultados', async () => {
  mocks.list.mockResolvedValue(page([]))
  render(<CustomersPage />)
  await screen.findByText('No hay clientes registrados.')
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Inexistente' } })
  await screen.findByText('No se encontraron clientes para esta búsqueda.')
})

it('permite reintentar errores de conexión', async () => {
  mocks.list.mockRejectedValueOnce(new ApiError('No se pudo conectar.')).mockResolvedValue(page())
  render(<CustomersPage />)
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar consulta' }))
  await screen.findByText('Ana Pérez')
})

it('solicita paginación, ordenamiento y tamaño al servidor', async () => {
  mocks.list.mockImplementation(async query => page([customer], { page: query.page, limit: query.limit, total: 50, total_pages: Math.ceil(50 / query.limit) }))
  render(<CustomersPage />)
  await screen.findByText('Ana Pérez')
  fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
  await waitFor(() => expect(mocks.list.mock.lastCall[0].page).toBe(2))
  await screen.findByText(/Página 2 de/)
  fireEvent.change(screen.getByLabelText('Ordenar por'), { target: { value: 'created_at' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0]).toMatchObject({ page: 1, sort_by: 'created_at' }))
  fireEvent.change(screen.getByLabelText('Dirección'), { target: { value: 'desc' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0].sort_order).toBe('desc'))
  fireEvent.change(screen.getByLabelText('Resultados por página'), { target: { value: '50' } })
  await waitFor(() => expect(mocks.list.mock.lastCall[0].limit).toBe(50))
})

it('debounce evita búsquedas por cada tecla y reinicia la página', async () => {
  mocks.list.mockImplementation(async query => page([customer], { page: query.page, total: 40, total_pages: 2 }))
  render(<CustomersPage />)
  await screen.findByText('Ana Pérez')
  fireEvent.click(screen.getByRole('button', { name: 'Siguiente' }))
  await screen.findByText(/Página 2 de/)
  vi.useFakeTimers()
  const count = mocks.list.mock.calls.length
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'P' } })
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Pér' } })
  expect(mocks.list.mock.calls.length).toBe(count)
  await act(async () => { await vi.advanceTimersByTimeAsync(300) })
  expect(mocks.list.mock.calls.length).toBe(count + 1)
  expect(mocks.list.mock.lastCall[0]).toMatchObject({ search: 'Pér', page: 1 })
})

it('una respuesta antigua no sobrescribe una búsqueda reciente', async () => {
  let finishOld
  mocks.list.mockImplementationOnce(() => new Promise(resolve => { finishOld = resolve })).mockResolvedValue(page([{ ...customer, id: 2, full_name: 'Nuevo resultado' }]))
  render(<CustomersPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const oldSignal = mocks.list.mock.calls[0][2]
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'Nuevo' } })
  expect(oldSignal.aborted).toBe(true)
  await screen.findByText('Nuevo resultado')
  await act(async () => finishOld(page()))
  expect(screen.queryByText('Ana Pérez')).toBeNull()
  expect(screen.getByText('Nuevo resultado')).toBeTruthy()
})

it('conserva el formulario y muestra errores por campo, luego registra y refresca', async () => {
  mocks.list.mockResolvedValueOnce(page([])).mockResolvedValue(page())
  mocks.create.mockRejectedValueOnce(new ApiError('Datos inválidos.', 400, 'VALIDATION_ERROR', { phone: 'Revisa el teléfono.' })).mockResolvedValue(customer)
  render(<CustomersPage />)
  await screen.findByText('No hay clientes registrados.')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar cliente' }))
  fireEvent.change(screen.getByLabelText('Nombre completo'), { target: { value: 'Ana Pérez' } })
  fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '70012345' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cliente' }))
  await screen.findByText('Revisa el teléfono.')
  expect(screen.getByLabelText('Nombre completo').value).toBe('Ana Pérez')
  expect(screen.getByLabelText('Teléfono').value).toBe('70012345')
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cliente' }))
  await screen.findByText('Cliente registrado.')
  await screen.findByText('Ana Pérez')
  expect(mocks.create.mock.lastCall.slice(0, 2)).toEqual([{ full_name: 'Ana Pérez', phone: '70012345', email: '' }, 'test-access-token'])
})

it('reutiliza el formulario para editar y refresca la vista', async () => {
  const updated = { ...customer, phone: '70054321' }
  mocks.list.mockResolvedValueOnce(page()).mockResolvedValue(page([updated]))
  render(<CustomersPage />)
  await screen.findByText('Ana Pérez')
  fireEvent.click(screen.getByRole('button', { name: 'Editar Ana Pérez' }))
  expect(screen.getByLabelText('Nombre completo').value).toBe('Ana Pérez')
  fireEvent.change(screen.getByLabelText('Teléfono'), { target: { value: '70054321' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar cliente' }))
  await screen.findByText('Cliente actualizado.')
  await screen.findByText('70054321')
  expect(mocks.update).toHaveBeenCalledWith(1, { full_name: 'Ana Pérez', phone: '70054321', email: '' }, 'test-access-token', expect.any(AbortSignal))
})

it('impide envíos simultáneos del formulario', async () => {
  let finish
  mocks.create.mockImplementation(() => new Promise(resolve => { finish = resolve }))
  render(<CustomersPage />)
  await screen.findByText('Ana Pérez')
  fireEvent.click(screen.getByRole('button', { name: 'Registrar cliente' }))
  const form = screen.getByRole('form', { name: 'Registrar cliente' })
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.create).toHaveBeenCalledOnce())
  expect(screen.getByRole('button', { name: 'Guardando…' }).disabled).toBe(true)
  await act(async () => finish(customer))
})

it('cancela solicitudes al salir de la página', async () => {
  mocks.list.mockImplementation(() => new Promise(() => {}))
  const rendered = render(<CustomersPage />)
  await waitFor(() => expect(mocks.list).toHaveBeenCalledOnce())
  const signal = mocks.list.mock.lastCall[2]
  rendered.unmount()
  expect(signal.aborted).toBe(true)
})
