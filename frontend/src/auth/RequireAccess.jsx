import { useLocation } from 'react-router-dom'
import { useSession } from './SessionProvider'
import Button from '../components/Button'
import './AuthState.css'

export default function RequireAccess({ role, permission, children }) {
  const session = useSession()
  const location = useLocation()

  if (session.isLoading) {
    return <main className="auth-state"><p className="auth-state__message" role="status">Cargando sesión…</p></main>
  }
  if (!session.isAuthenticated) {
    return <main className="auth-state">
      <h1 className="auth-state__title">Inicia sesión para continuar</h1>
      <Button onClick={() => session.signIn(location.pathname)}>Iniciar sesión</Button>
    </main>
  }
  if (session.error) {
    return <main className="auth-state">
      <p className="auth-state__message" role="alert">{session.error}</p>
      <Button onClick={session.retryProfile}>Reintentar perfil</Button>
    </main>
  }
  if ((role && !session.roles.includes(role)) || (permission && !session.permissions.includes(permission))) {
    return <main className="auth-state">
      <h1 className="auth-state__title">Acceso denegado</h1>
      <p className="auth-state__message">Tu cuenta no tiene acceso a esta interfaz.</p>
    </main>
  }
  return children
}
