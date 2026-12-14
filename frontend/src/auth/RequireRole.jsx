import { useLocation } from 'react-router-dom'
import { useSession } from './SessionProvider'

export default function RequireRole({ role, children }) {
  const session = useSession()
  const location = useLocation()

  if (session.isLoading) {
    return <main className="auth-state"><p className="auth-state__message" role="status">Cargando sesión…</p></main>
  }
  if (!session.isAuthenticated) {
    return <main className="auth-state">
      <h1 className="auth-state__title">Inicia sesión para continuar</h1>
      <button className="auth-state__button" onClick={() => session.signIn(location.pathname)}>Iniciar sesión</button>
    </main>
  }
  if (session.error) {
    return <main className="auth-state">
      <p className="auth-state__message" role="alert">{session.error}</p>
      <button className="auth-state__button" onClick={session.retryProfile}>Reintentar perfil</button>
    </main>
  }
  if (!session.roles.includes(role)) {
    return <main className="auth-state">
      <h1 className="auth-state__title">Acceso denegado</h1>
      <p className="auth-state__message">Tu cuenta no tiene acceso a esta interfaz.</p>
    </main>
  }
  return children
}
