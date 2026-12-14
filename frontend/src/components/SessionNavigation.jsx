import { Link } from 'react-router-dom'
import { useSession } from '../auth/SessionProvider'
import { rolePages } from '../auth/roles'

export default function SessionNavigation() {
  const session = useSession()
  return <header className="session-navigation">
    <nav className="session-navigation__links" aria-label="Navegación principal">
      <Link className="session-navigation__link" to="/">Inicio</Link>
      {rolePages.filter(page => session.roles.includes(page.role)).map(page => (
        <Link className="session-navigation__link" key={page.role} to={page.path}>{page.title}</Link>
      ))}
    </nav>
    <div className="session-navigation__account">
      {session.isLoading && <p className="session-navigation__message" role="status">Cargando sesión…</p>}
      {session.profile && <span className="session-navigation__name">{session.profile.full_name}</span>}
      {(session.isAuthenticated || session.signingOut
        ? <button className="session-navigation__button" onClick={session.signOut}>Cerrar sesión</button>
        : !session.isLoading && <button className="session-navigation__button" onClick={() => session.signIn()}>Iniciar sesión</button>)}
      {session.error && <p className="session-navigation__error" role="alert">{session.error}</p>}
      {session.isAuthenticated && session.error && (
        <button className="session-navigation__button" onClick={session.retryProfile}>Reintentar perfil</button>
      )}
    </div>
  </header>
}
