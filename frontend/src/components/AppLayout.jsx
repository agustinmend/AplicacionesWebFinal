import { useEffect, useRef, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import { useSession } from '../auth/SessionProvider'
import { rolePages } from '../auth/roles'
import { workspaceGroups } from './navigation'
import SessionNavigation from './SessionNavigation'
import SiteFooter from './SiteFooter'
import Icon from './Icon'
import './AppLayout.css'

export default function AppLayout({ children }) {
  const session = useSession()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const menuButton = useRef(null)
  const groups = workspaceGroups.map(group => ({ ...group, items: group.items.filter(item => session.permissions.includes(item.permission)) })).filter(group => group.items.length)
  const staffPages = rolePages.filter(page => page.role !== 'CUSTOMER')
  const workspacePath = workspaceGroups.some(group => group.items.some(item => item.path === location.pathname)) || staffPages.some(page => page.path === location.pathname)
  const workspace = session.isAuthenticated && workspacePath && (groups.length > 0 || staffPages.some(page => session.roles.includes(page.role)))

  useEffect(() => { setMenuOpen(false) }, [location.pathname])
  useEffect(() => {
    if (!menuOpen) return
    function close(event) {
      if (event.key === 'Escape') { setMenuOpen(false); menuButton.current?.focus() }
    }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [menuOpen])

  return <div className={`app-layout${workspace ? ' app-layout--workspace' : ''}`}>
    <a className="app-layout__skip" href="#contenido-principal">Saltar al contenido</a>
    <SessionNavigation workspace={workspace} menuOpen={menuOpen} menuButton={menuButton} onToggleMenu={() => setMenuOpen(value => !value)} />
    <div className="app-layout__body">
      {workspace && <aside className={`app-layout__sidebar${menuOpen ? ' app-layout__sidebar--open' : ''}`} id="navegacion-personal">
        <p className="app-layout__sidebar-heading">Espacio de trabajo</p>
        <nav className="app-layout__navigation" aria-label="Navegación del personal">
          {groups.map(group => <section className="app-layout__group" key={group.title}>
            <h2 className="app-layout__group-title">{group.title}</h2>
            {group.items.map(item => <NavLink className={({ isActive }) => `app-layout__link${isActive ? ' app-layout__link--active' : ''}`} key={item.path} to={item.path} onClick={() => setMenuOpen(false)}><Icon name={item.icon} /><span>{item.label}</span></NavLink>)}
          </section>)}
          <section className="app-layout__group"><h2 className="app-layout__group-title">Mis espacios</h2>
            {rolePages.filter(page => session.roles.includes(page.role)).map(page => <NavLink className={({ isActive }) => `app-layout__link${isActive ? ' app-layout__link--active' : ''}`} to={page.path} key={page.role} onClick={() => setMenuOpen(false)}><Icon name="user" /><span>{page.title}</span></NavLink>)}
          </section>
        </nav>
        <p className="app-layout__sidebar-note">Óptica Río<span>Salud visual</span></p>
      </aside>}
      <div className="app-layout__content" id="contenido-principal" tabIndex={-1}>{children}</div>
    </div>
    {!workspace && <SiteFooter />}
  </div>
}
