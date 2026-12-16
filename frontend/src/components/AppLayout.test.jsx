import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import AppLayout from './AppLayout'
import RolePage from '../pages/RolePage'

const mocks = vi.hoisted(() => ({ session: {} }))
vi.mock('../auth/SessionProvider', () => ({ useSession: () => mocks.session }))

beforeEach(() => {
  mocks.session = { isAuthenticated: true, isLoading: false, profile: { full_name: 'Persona de prueba' }, roles: [], permissions: [], signIn: vi.fn(), signOut: vi.fn(), retryProfile: vi.fn(), getAccessToken: vi.fn() }
})
afterEach(cleanup)

function mount(path, title = 'Espacio personal') {
  return render(<MemoryRouter initialEntries={[path]}><AppLayout><RolePage title={title} /></AppLayout></MemoryRouter>)
}

it.each([
  ['ADMIN', '/administrador', 'Administrador', ['read:customers', 'read:orders', 'read:products', 'read:inventory', 'read:promotions', 'read:policies', 'read:cash', 'read:profits', 'read:inventory-report', 'read:financial-report'], ['Clientes', 'Pedidos', 'Productos', 'Inventario', 'Promociones', 'Políticas comerciales', 'Caja', 'Utilidades', 'Reporte de inventario', 'Resumen financiero']],
  ['RECEPTIONIST', '/recepcionista', 'Recepcionista', ['read:customers', 'read:products', 'read:inventory', 'read:orders'], ['Clientes', 'Productos', 'Inventario', 'Pedidos']],
  ['OPTOMETRIST', '/optometrista', 'Optometrista', ['read:prescriptions'], ['Graduaciones']],
])('conserva la navegación del escenario %s sin conceder permisos adicionales', (role, path, title, permissions, links) => {
  mocks.session.roles = [role]
  mocks.session.permissions = permissions
  mount(path, title)
  expect(screen.getByRole('heading', { level: 1, name: title })).toBeTruthy()
  const sidebar = within(screen.getByRole('navigation', { name: 'Navegación del personal' }))
  for (const name of links) expect(sidebar.getByRole('link', { name, exact: true })).toBeTruthy()
  expect(sidebar.getAllByRole('link')).toHaveLength(links.length + 1)
  expect(sidebar.getByRole('link', { name: title })).toBeTruthy()
  if (role === 'ADMIN') expect(sidebar.queryByRole('link', { name: 'Graduaciones', exact: true })).toBeNull()
  expect(mocks.session.getAccessToken).not.toHaveBeenCalled()
})

it('mantiene las tres opciones propias y el espacio CUSTOMER sin sidebar del personal', () => {
  mocks.session.roles = ['CUSTOMER']
  mocks.session.permissions = ['read:own-orders', 'read:own-prescriptions', 'create:own-orders']
  mount('/cliente', 'Cliente')
  const navigation = within(screen.getByRole('navigation', { name: 'Navegación principal' }))
  expect(navigation.getByRole('link', { name: 'Mis pedidos' }).getAttribute('href')).toBe('/mis-pedidos')
  expect(navigation.getByRole('link', { name: 'Mis graduaciones' }).getAttribute('href')).toBe('/mis-graduaciones')
  expect(navigation.getByRole('link', { name: 'Solicitar pedido' }).getAttribute('href')).toBe('/solicitar-pedido')
  expect(screen.queryByRole('navigation', { name: 'Navegación del personal' })).toBeNull()
  expect(navigation.queryByRole('link', { name: 'Área de trabajo' })).toBeNull()
})

it('conserva múltiples roles y sus opciones propias dentro del área de trabajo', () => {
  mocks.session.roles = ['ADMIN', 'CUSTOMER']
  mocks.session.permissions = ['read:orders', 'read:own-orders']
  mount('/pedidos')
  const sidebar = within(screen.getByRole('navigation', { name: 'Navegación del personal' }))
  expect(sidebar.getByRole('link', { name: 'Administrador' }).getAttribute('href')).toBe('/administrador')
  expect(sidebar.getByRole('link', { name: 'Cliente', exact: true }).getAttribute('href')).toBe('/cliente')
  expect(sidebar.getByRole('link', { name: 'Pedidos', exact: true }).getAttribute('aria-current')).toBe('page')
  expect(within(screen.getByRole('navigation', { name: 'Navegación principal' })).getByRole('link', { name: 'Mis pedidos' })).toBeTruthy()
})

it('abre la navegación móvil y permite cerrarla con Escape devolviendo el foco', () => {
  mocks.session.roles = ['RECEPTIONIST']
  mocks.session.permissions = ['read:orders']
  mount('/pedidos')
  fireEvent.click(screen.getByRole('button', { name: 'Abrir navegación del personal' }))
  const button = screen.getByRole('button', { name: 'Cerrar navegación del personal' })
  expect(button.getAttribute('aria-expanded')).toBe('true')
  fireEvent.keyDown(window, { key: 'Escape' })
  expect(screen.getByRole('button', { name: 'Abrir navegación del personal' }).getAttribute('aria-expanded')).toBe('false')
  expect(document.activeElement).toBe(button)
})

it('mantiene acceso al área de trabajo desde el catálogo y el cierre de sesión', () => {
  mocks.session.roles = ['RECEPTIONIST']
  mocks.session.permissions = ['read:orders']
  mount('/catalogo')
  expect(screen.getByRole('link', { name: 'Área de trabajo' }).getAttribute('href')).toBe('/recepcionista')
  fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))
  expect(mocks.session.signOut).toHaveBeenCalledOnce()
})

it('presenta navegación pública e inicio de sesión sin consultar datos privados', () => {
  mocks.session.isAuthenticated = false
  mocks.session.profile = null
  render(<MemoryRouter><AppLayout><main><h1>Contenido público</h1></main></AppLayout></MemoryRouter>)
  const navigation = within(screen.getByRole('navigation', { name: 'Navegación principal' }))
  expect(navigation.getAllByRole('link').map(link => link.getAttribute('href'))).toEqual(['/', '/catalogo'])
  fireEvent.click(screen.getByRole('button', { name: 'Iniciar sesión' }))
  expect(mocks.session.signIn).toHaveBeenCalledOnce()
  expect(mocks.session.getAccessToken).not.toHaveBeenCalled()
  expect(screen.queryByRole('complementary')).toBeNull()
  expect(screen.getByRole('link', { name: 'Saltar al contenido' }).getAttribute('href')).toBe('#contenido-principal')
})

it('conserva el mensaje y el reintento de perfil cuando falla la sesión', () => {
  mocks.session.error = 'Perfil temporalmente no disponible'
  mount('/cliente')
  expect(screen.getByRole('alert').textContent).toContain('Perfil temporalmente no disponible')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar perfil' }))
  expect(mocks.session.retryProfile).toHaveBeenCalledOnce()
})

it('cierra el menú de cuenta con Escape o al seleccionar un espacio y conserva el foco', () => {
  mocks.session.roles = ['ADMIN']
  mocks.session.permissions = ['read:orders']
  mount('/administrador')
  const toggle = screen.getByLabelText('Mi cuenta: Persona de prueba')
  const menu = toggle.closest('details')
  fireEvent.click(toggle)
  expect(menu.open).toBe(true)
  fireEvent.keyDown(menu, { key: 'Escape' })
  expect(menu.open).toBe(false)
  expect(document.activeElement).toBe(toggle)
  fireEvent.click(toggle)
  fireEvent.click(within(menu).getByRole('link', { name: 'Administrador' }))
  expect(menu.open).toBe(false)
  expect(document.activeElement).toBe(toggle)
})
