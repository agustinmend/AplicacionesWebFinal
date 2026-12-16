import ConnectionStatus from '../components/ConnectionStatus'
import { Link } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { djangoApi } from '../api/django'
import Icon from '../components/Icon'
import logo from '../assets/optica-rio-logo.png'
import './HomePage.css'

export default function HomePage() {
  return (
    <main className="home-page">
      <section className="home-page__hero" aria-label="Bienvenido a Óptica Río">
        <header className="home-page__header">
          <p className="home-page__eyebrow">Óptica Río · Salud visual</p>
          <h1 className="home-page__title">Una mirada<br /><span>muy tuya.</span></h1>
          <p className="home-page__description">Descubre nuestro catálogo y encuentra un mismo espacio para tus pedidos y tu historial de graduaciones.</p>
          <Link className="home-page__cta" to="/catalogo">Consultar catálogo público <Icon name="arrow" /></Link>
          <p className="home-page__caption">Explora los productos y sus precios de venta.</p>
        </header>
        <div className="home-page__identity"><img className="home-page__logo" src={logo} alt="Óptica Río, salud visual" /><span className="home-page__identity-caption">Tu salud visual, en un mismo lugar.</span></div>
      </section>
      <section className="home-page__journey" aria-label="Tu espacio en Óptica Río">
        {[
          { path: '/catalogo', icon: 'glasses', title: 'Explora el catálogo', description: 'Consulta productos, características y disponibilidad.' },
          { path: '/mis-pedidos', icon: 'orders', title: 'Sigue tus pedidos', description: 'Accede a tu cuenta para revisar su estado e historial.' },
          { path: '/mis-graduaciones', icon: 'eye', title: 'Tus graduaciones', description: 'Consulta tus medidas registradas desde tu espacio personal.' },
        ].map(item => <Link className="home-page__journey-link" to={item.path} key={item.path}><Icon className="home-page__journey-icon" name={item.icon} /><div><h2>{item.title}</h2><p>{item.description}</p></div><Icon className="home-page__journey-arrow" name="chevron" /></Link>)}
      </section>
      <details className="home-page__technical"><summary>Estado de conexión de los servicios</summary><section className="home-page__connections" aria-label="Estado de los servicios">
        <ConnectionStatus name="Flask" description="API operativa" client={flaskApi} />
        <ConnectionStatus name="Django" description="API administrativa" client={djangoApi} />
      </section></details>
    </main>
  )
}
