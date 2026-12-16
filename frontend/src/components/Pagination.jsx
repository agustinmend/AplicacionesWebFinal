import Button from './Button'
import './Pagination.css'

export default function Pagination({ page, pagination, onChange, noun }) {
  return <nav className="pagination" aria-label={`Paginación de ${noun}`}>
    <Button variant="secondary" disabled={page <= 1} onClick={() => onChange(page - 1)}>Anterior</Button>
    <span className="pagination__summary">Página {page} de {pagination.total_pages || 1} · {pagination.total} {noun}</span>
    <Button variant="secondary" disabled={page >= pagination.total_pages} onClick={() => onChange(page + 1)}>Siguiente</Button>
  </nav>
}
