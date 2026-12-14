import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import RequireAccess from './RequireAccess'

const mocks = vi.hoisted(() => ({ session: {} }))
vi.mock('./SessionProvider', () => ({ useSession: () => mocks.session }))

afterEach(cleanup)
beforeEach(() => {
  mocks.session = { isLoading: false, isAuthenticated: true, roles: ['CUSTOMER'], permissions: [], error: null, signIn: vi.fn(), retryProfile: vi.fn() }
})

function show(role = 'CUSTOMER') {
  render(<MemoryRouter initialEntries={['/cliente']}><RequireAccess role={role}><p>Contenido privado</p></RequireAccess></MemoryRouter>)
}

it('espera la sesión antes de mostrar datos privados', () => {
  mocks.session.isLoading = true
  show()
  expect(screen.getByRole('status').textContent).toContain('Cargando')
  expect(screen.queryByText('Contenido privado')).toBeNull()
})

it('solicita iniciar sesión y conserva la ruta de retorno', () => {
  mocks.session.isAuthenticated = false
  show()
  fireEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))
  expect(mocks.session.signIn).toHaveBeenCalledWith('/cliente')
})

it.each([{ roles: [] }, { roles: ['RECEPTIONIST'] }, { roles: ['ADMIN'] }])('rechaza un usuario sin el rol solicitado: $roles', ({ roles }) => {
  mocks.session.roles = roles
  show()
  expect(screen.getByText('Acceso denegado')).toBeTruthy()
  expect(screen.queryByText('Contenido privado')).toBeNull()
})

it('admite varios roles sin dar al administrador accesos implícitos', () => {
  mocks.session.roles = ['CUSTOMER', 'RECEPTIONIST']
  show('RECEPTIONIST')
  expect(screen.getByText('Contenido privado')).toBeTruthy()
})

it('permite reintentar ante un error de perfil', () => {
  mocks.session.error = 'No se pudo consultar tu perfil.'
  show()
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar perfil' }))
  expect(mocks.session.retryProfile).toHaveBeenCalledOnce()
  expect(screen.queryByText('Contenido privado')).toBeNull()
})

it.each(['CUSTOMER', 'ADMIN'])('el rol %s no concede read:customers por sí solo', role => {
  mocks.session.roles = [role]
  render(<MemoryRouter><RequireAccess permission="read:customers"><p>Listado de clientes</p></RequireAccess></MemoryRouter>)
  expect(screen.queryByText('Listado de clientes')).toBeNull()
  expect(screen.getByText('Acceso denegado')).toBeTruthy()
})

it('permite la consulta con el permiso devuelto por el backend', () => {
  mocks.session.permissions = ['read:customers']
  render(<MemoryRouter><RequireAccess permission="read:customers"><p>Listado de clientes</p></RequireAccess></MemoryRouter>)
  expect(screen.getByText('Listado de clientes')).toBeTruthy()
})
