import { Link } from 'react-router-dom'
import Brand from './Brand'
import './SiteFooter.css'

export default function SiteFooter() {
  return <footer className="site-footer">
    <div className="site-footer__main"><div><Brand /><p className="site-footer__description">Tu catálogo, tus pedidos y tus graduaciones.<br />Un mismo espacio para tu salud visual.</p></div>
      <nav className="site-footer__links" aria-label="Navegación del pie de página"><Link to="/">Inicio</Link><Link to="/catalogo">Catálogo de productos</Link></nav>
      <p className="site-footer__signature">Una mirada<br /><span>muy tuya.</span></p>
    </div>
    <div className="site-footer__bottom"><span>© {new Date().getFullYear()} Óptica Río</span><span>Salud visual</span></div>
  </footer>
}
