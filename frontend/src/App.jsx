import { Route, Routes } from 'react-router-dom'
import HomePage from './pages/HomePage'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="*" element={
        <main className="not-found-page">
          <h1 className="not-found-page__title">Página no encontrada</h1>
          <a className="not-found-page__link" href="/">Volver al inicio</a>
        </main>
      } />
    </Routes>
  )
}
