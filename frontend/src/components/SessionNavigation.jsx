import { NavLink } from 'react-router-dom'
import { useRef } from 'react'
import { useSession } from '../auth/SessionProvider'
import { rolePages } from '../auth/roles'
import { personalLinks, workspaceGroups } from './navigation'
import Brand from './Brand'
import Button from './Button'
import Icon from './Icon'
import './SessionNavigation.css'

export default function SessionNavigation({ workspace = false, menuOpen = false, menuButton, onToggleMenu }) {
  const session = useSession()
  const profileMenu = useRef(null)
  const staffPage = rolePages.find(page => page.role !== 'CUSTOMER' && session.roles.includes(page.role))
  const firstWorkLink = workspaceGroups.flatMap(group => group.items).find(item => session.permissions.includes(item.permission))
  const workPath = staffPage?.path || firstWorkLink?.path
  const linkClass = ({ isActive }) => `session-navigation__link${isActive ? ' session-navigation__link--active' : ''}`
  function closeProfile() {
    profileMenu.current.open = false
    profileMenu.current.querySelector('summary').focus()
  }

  return <header className={`session-navigation${workspace ? ' session-navigation--workspace' : ''}`}>
    <div className="session-navigation__identity">
      {workspace && <button ref={menuButton} type="button" className="session-navigation__menu" onClick={onToggleMenu} aria-expanded={menuOpen} aria-controls="navegacion-personal" aria-label={menuOpen ? 'Cerrar navegación del personal' : 'Abrir navegación del personal'}><Icon name={menuOpen ? 'close' : 'menu'} /></button>}
      <Brand />
    </div>
    <nav className="session-navigation__links" aria-label="Navegación principal">
      <NavLink className={linkClass} to="/" end>Inicio</NavLink>
      <NavLink className={linkClass} to="/catalogo">Catálogo</NavLink>
      {personalLinks.filter(item => session.permissions.includes(item.permission)).map(item => <NavLink className={linkClass} key={item.path} to={item.path}>{item.label}</NavLink>)}
      {!workspace && workPath && <NavLink className={linkClass} to={workPath}>Área de trabajo</NavLink>}
    </nav>
    <div className="session-navigation__account">
      {session.isLoading && <p className="session-navigation__message" role="status">Cargando sesión…</p>}
      {session.profile && <details className="session-navigation__profile" ref={profileMenu} onKeyDown={event => { if (event.key === 'Escape') closeProfile() }}>
        <summary className="session-navigation__profile-toggle" aria-label={`Mi cuenta: ${session.profile.full_name}`}><Icon name="user" /><span className="session-navigation__name">{session.profile.full_name}</span></summary>
        <div className="session-navigation__profile-menu"><p className="session-navigation__profile-label">Mi cuenta</p>
          {rolePages.filter(page => session.roles.includes(page.role)).map(page => <NavLink className="session-navigation__profile-link" to={page.path} key={page.role} onClick={closeProfile}>{page.title}</NavLink>)}
        </div>
      </details>}
      {(session.isAuthenticated || session.signingOut
        ? <Button variant="quiet" size="small" onClick={session.signOut}><Icon name="logout" /><span>Cerrar sesión</span></Button>
        : !session.isLoading && <Button onClick={() => session.signIn()}><Icon name="user" />Iniciar sesión</Button>)}
      {session.error && <p className="session-navigation__error" role="alert">{session.error}</p>}
      {session.isAuthenticated && session.error && <Button variant="secondary" size="small" onClick={session.retryProfile}>Reintentar perfil</Button>}
    </div>
  </header>
}
