import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { SessionProvider, useSession } from './SessionProvider'

const mocks = vi.hoisted(() => ({ auth0: {}, flask: vi.fn(), django: vi.fn() }))
vi.mock('@auth0/auth0-react', () => ({ useAuth0: () => mocks.auth0 }))
vi.mock('../api/flask', () => ({ flaskApi: { getMe: (...args) => mocks.flask(...args) } }))
vi.mock('../api/django', () => ({ djangoApi: { getMe: (...args) => mocks.django(...args) } }))

function Consumer() {
  const session = useSession()
  return <>
    <p role="status">{session.isLoading ? 'cargando' : 'listo'}</p>
    {session.profile && <p>{session.profile.full_name}</p>}
    {session.error && <p role="alert">{session.error}</p>}
    <p aria-label="Permisos de la sesión">{session.permissions.join(', ')}</p>
    <button onClick={session.signOut}>Salir</button>
    <button onClick={session.retryProfile}>Reintentar</button>
  </>
}

function show() {
  return render(<SessionProvider><Consumer /></SessionProvider>)
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.auth0 = {
    isLoading: false, isAuthenticated: true, user: { sub: 'user-a', 'https://api.optica-rio.com/roles': ['CUSTOMER'] },
    getAccessTokenSilently: vi.fn().mockResolvedValue('test-access-token'),
    logout: vi.fn().mockResolvedValue(undefined), loginWithRedirect: vi.fn(),
  }
  const profile = { id: 1, full_name: 'Persona A', roles: ['CUSTOMER'], permissions: [] }
  mocks.flask.mockResolvedValue(profile)
  mocks.django.mockResolvedValue(profile)
})
afterEach(cleanup)

it('envía exactamente el mismo Access Token a las dos API', async () => {
  show()
  await screen.findByText('Persona A')
  expect(mocks.auth0.getAccessTokenSilently).toHaveBeenCalledOnce()
  expect(mocks.flask.mock.calls[0][0]).toBe('test-access-token')
  expect(mocks.django.mock.calls[0][0]).toBe('test-access-token')
})

it('obtiene los permisos de la respuesta de las API y no del perfil del navegador', async () => {
  mocks.auth0.user.permissions = ['create:customers']
  const profile = { id: 1, full_name: 'Persona A', roles: ['CUSTOMER'], permissions: ['read:customers'] }
  mocks.flask.mockResolvedValue(profile)
  mocks.django.mockResolvedValue(profile)
  show()
  await screen.findByText('Persona A')
  expect(screen.getByLabelText('Permisos de la sesión').textContent).toBe('read:customers')
})

it('limpia el perfil al salir y utiliza el logout del SDK', async () => {
  show()
  await screen.findByText('Persona A')
  fireEvent.click(screen.getByRole('button', { name: 'Salir' }))
  expect(screen.queryByText('Persona A')).toBeNull()
  expect(mocks.auth0.logout).toHaveBeenCalledWith({ logoutParams: { returnTo: window.location.origin } })
})

it('una respuesta pendiente no restaura datos tras cerrar sesión', async () => {
  let finish
  mocks.flask.mockReturnValue(new Promise(resolve => { finish = resolve }))
  show()
  await waitFor(() => expect(mocks.flask).toHaveBeenCalledOnce())
  fireEvent.click(screen.getByRole('button', { name: 'Salir' }))
  expect(mocks.flask.mock.calls[0][1].aborted).toBe(true)
  await act(async () => finish({ id: 1, full_name: 'Persona A', roles: ['CUSTOMER'] }))
  expect(screen.queryByText('Persona A')).toBeNull()
})

it('si el token llega después del logout no consulta las API', async () => {
  let finish
  mocks.auth0.getAccessTokenSilently.mockReturnValue(new Promise(resolve => { finish = resolve }))
  show()
  fireEvent.click(screen.getByRole('button', { name: 'Salir' }))
  await act(async () => finish('old-access-token'))
  expect(mocks.flask).not.toHaveBeenCalled()
  expect(mocks.django).not.toHaveBeenCalled()
  expect(screen.queryByText('Persona A')).toBeNull()
})

it('al cambiar de usuario oculta el perfil anterior', async () => {
  const view = show()
  await screen.findByText('Persona A')
  mocks.flask.mockReturnValue(new Promise(() => {}))
  mocks.auth0 = { ...mocks.auth0, user: { sub: 'user-b' } }
  view.rerender(<SessionProvider><Consumer /></SessionProvider>)
  expect(screen.queryByText('Persona A')).toBeNull()
  expect(screen.getByRole('status').textContent).toBe('cargando')
})

it('no envía solicitudes privadas sin sesión', async () => {
  mocks.auth0.isAuthenticated = false
  show()
  expect(mocks.auth0.getAccessTokenSilently).not.toHaveBeenCalled()
  expect(mocks.flask).not.toHaveBeenCalled()
  expect(mocks.django).not.toHaveBeenCalled()
})

it('permite reintentar cuando falla una API', async () => {
  mocks.flask.mockRejectedValueOnce(new Error('offline'))
  show()
  await screen.findByRole('alert')
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
  expect(await screen.findByText('Persona A')).toBeTruthy()
})
