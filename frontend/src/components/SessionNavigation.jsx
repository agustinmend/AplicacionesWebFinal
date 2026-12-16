import { Link } from 'react-router-dom'
import { useSession } from '../auth/SessionProvider'
import { rolePages } from '../auth/roles'
import Button from './Button'
import './SessionNavigation.css'

export default function SessionNavigation() {
  const session = useSession()
  return <header className="session-navigation">
    <nav className="session-navigation__links" aria-label="Navegación principal">
      <Link className="session-navigation__link" to="/">Inicio</Link>
      <Link className="session-navigation__link" to="/catalogo">Catálogo</Link>
      {session.permissions.includes('read:own-prescriptions') && <Link className="session-navigation__link" to="/mis-graduaciones">Mis graduaciones</Link>}
      {session.permissions.includes('read:own-orders') && <Link className="session-navigation__link" to="/mis-pedidos">Mis pedidos</Link>}
      {session.permissions.includes('create:own-orders') && <Link className="session-navigation__link" to="/solicitar-pedido">Solicitar pedido</Link>}
      {session.permissions.includes('read:orders') && <Link className="session-navigation__link" to="/pedidos">Pedidos</Link>}
      {session.permissions.includes('read:cash') && <Link className="session-navigation__link" to="/caja">Caja</Link>}
      {session.permissions.includes('read:profits') && <Link className="session-navigation__link" to="/reportes/utilidades">Utilidades</Link>}
      {session.permissions.includes('read:inventory-report') && <Link className="session-navigation__link" to="/reportes/inventario">Reporte de inventario</Link>}
      {session.permissions.includes('read:financial-report') && <Link className="session-navigation__link" to="/reportes/finanzas">Resumen financiero</Link>}
      {session.permissions.includes('read:prescriptions') && <Link className="session-navigation__link" to="/graduaciones">Graduaciones</Link>}
      {session.permissions.includes('read:customers') && <Link className="session-navigation__link" to="/clientes">Clientes</Link>}
      {session.permissions.includes('read:products') && <Link className="session-navigation__link" to="/productos">Productos</Link>}
      {session.permissions.includes('read:policies') && <Link className="session-navigation__link" to="/politicas-comerciales">Políticas comerciales</Link>}
      {session.permissions.includes('read:promotions') && <Link className="session-navigation__link" to="/promociones">Promociones</Link>}
      {session.permissions.includes('read:inventory') && <Link className="session-navigation__link" to="/inventario">Inventario</Link>}
      {rolePages.filter(page => session.roles.includes(page.role)).map(page => (
        <Link className="session-navigation__link" key={page.role} to={page.path}>{page.title}</Link>
      ))}
    </nav>
    <div className="session-navigation__account">
      {session.isLoading && <p className="session-navigation__message" role="status">Cargando sesión…</p>}
      {session.profile && <span className="session-navigation__name">{session.profile.full_name}</span>}
      {(session.isAuthenticated || session.signingOut
        ? <Button onClick={session.signOut}>Cerrar sesión</Button>
        : !session.isLoading && <Button onClick={() => session.signIn()}>Iniciar sesión</Button>)}
      {session.error && <p className="session-navigation__error" role="alert">{session.error}</p>}
      {session.isAuthenticated && session.error && (
        <Button onClick={session.retryProfile}>Reintentar perfil</Button>
      )}
    </div>
  </header>
}
