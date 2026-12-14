import { Link } from 'react-router-dom'
import './NotFoundPage.css'

export default function NotFoundPage() {
  return <main className="not-found-page">
    <h1 className="not-found-page__title">Página no encontrada</h1>
    <Link className="not-found-page__link" to="/">Volver al inicio</Link>
  </main>
}
