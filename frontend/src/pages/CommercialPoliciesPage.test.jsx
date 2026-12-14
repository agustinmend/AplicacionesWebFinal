import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { ApiError } from '../api/ApiError'
import CommercialPoliciesPage from './CommercialPoliciesPage'

const mocks = vi.hoisted(() => ({ session: {}, get: vi.fn(), update: vi.fn() }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))
vi.mock('../api/flask', () => ({ flaskApi: { getPolicies: (...args) => mocks.get(...args), updatePolicies: (...args) => mocks.update(...args) } }))
const policy = { id: 1, default_markup_percentage: '30.00', receptionist_sale_limit: '1000.00', receptionist_max_discount: '20.00', minimum_deposit_percentage: '50.00', updated_by_id: null, updated_at: '2026-12-14T12:00:00Z' }
beforeEach(() => {
  vi.resetAllMocks()
  mocks.session = { permissions: ['read:policies', 'update:policies'], getAccessToken: vi.fn().mockResolvedValue('access-token') }
  mocks.get.mockResolvedValue(policy)
  mocks.update.mockResolvedValue({ ...policy, default_markup_percentage: '40.00', updated_by_id: 7 })
})
afterEach(cleanup)

it('consulta los cuatro parámetros en un solo formulario y guarda con auditoría del servidor', async () => {
  render(<CommercialPoliciesPage />)
  expect(screen.getByRole('status').textContent).toContain('Cargando')
  await screen.findByText('Configuración inicial')
  fireEvent.change(screen.getByLabelText('Porcentaje de ganancia predeterminado (%)'), { target: { value: '40' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar políticas' }))
  await screen.findByText('Políticas comerciales actualizadas.')
  expect(screen.getByText('Responsable: usuario 7')).toBeTruthy()
  expect(mocks.update.mock.lastCall.slice(0, 2)).toEqual([{ default_markup_percentage: '40', receptionist_sale_limit: '1000.00', receptionist_max_discount: '20.00', minimum_deposit_percentage: '50.00' }, 'access-token'])
})

it('conserva datos ante errores y no duplica envíos pendientes', async () => {
  mocks.update.mockRejectedValueOnce(new ApiError('Datos inválidos.', 400, 'VALIDATION_ERROR', { minimum_deposit_percentage: 'Anticipo inválido.' })).mockReturnValue(new Promise(() => {}))
  const view = render(<CommercialPoliciesPage />)
  await screen.findByText('Configuración inicial')
  fireEvent.change(screen.getByLabelText('Anticipo mínimo (%)'), { target: { value: '101' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar políticas' }))
  await screen.findByText('Anticipo inválido.')
  expect(screen.getByLabelText('Anticipo mínimo (%)').value).toBe('101')
  const form = screen.getByRole('button', { name: 'Guardar políticas' }).closest('form')
  fireEvent.submit(form)
  fireEvent.submit(form)
  await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(2))
  const signal = mocks.update.mock.lastCall[2]
  view.unmount()
  expect(signal.aborted).toBe(true)
})

it('respeta la consulta sin permiso de escritura', async () => {
  mocks.session.permissions = ['read:policies']
  render(<CommercialPoliciesPage />)
  await screen.findByText('Configuración inicial')
  expect(screen.getByLabelText('Anticipo mínimo (%)').disabled).toBe(true)
  expect(screen.queryByRole('button', { name: 'Guardar políticas' })).toBeNull()
  expect(screen.queryByRole('button', { name: /crear|eliminar/i })).toBeNull()
})

it('permite reintentar una consulta fallida', async () => {
  mocks.get.mockRejectedValueOnce(new ApiError('Sin conexión.')).mockResolvedValue(policy)
  render(<CommercialPoliciesPage />)
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar consulta' }))
  await screen.findByText('Configuración inicial')
})
