import ConnectionStatus from '../components/ConnectionStatus'
import { flaskApi } from '../api/flask'
import { djangoApi } from '../api/django'

export default function HomePage() {
  return (
    <main>
      <header>
        <p className="eyebrow">Entorno de desarrollo</p>
        <h1>Óptica Río</h1>
        <p>Infraestructura inicial del proyecto.</p>
      </header>
      <section className="connections" aria-label="Estado de los servicios">
        <ConnectionStatus name="Flask" description="API operativa" client={flaskApi} />
        <ConnectionStatus name="Django" description="API administrativa" client={djangoApi} />
      </section>
    </main>
  )
}
