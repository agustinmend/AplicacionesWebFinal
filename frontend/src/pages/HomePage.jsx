import ConnectionStatus from '../components/ConnectionStatus'
import { Link } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { djangoApi } from '../api/django'
import './HomePage.css'

export default function HomePage() {
  return (
    <main className="home-page">
      <header className="home-page__header">
        <p className="home-page__eyebrow">Entorno de desarrollo</p>
        <h1 className="home-page__title">Óptica Río</h1>
        <Link to="/catalogo">Consultar catálogo público</Link>
        <p className="home-page__description">Infraestructura inicial del proyecto.</p>
      </header>
      <section className="home-page__connections" aria-label="Estado de los servicios">
        <ConnectionStatus name="Flask" description="API operativa" client={flaskApi} />
        <ConnectionStatus name="Django" description="API administrativa" client={djangoApi} />
      </section>
    </main>
  )
}
