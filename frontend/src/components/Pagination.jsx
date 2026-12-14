import Button from './Button'

export default function Pagination({ page, pagination, onChange, noun }) {
  return <nav className="management-page__pagination" aria-label={`Paginación de ${noun}`}>
    <Button disabled={page <= 1} onClick={() => onChange(page - 1)}>Anterior</Button>
    <span className="management-page__page">Página {page} de {pagination.total_pages || 1} · {pagination.total} {noun}</span>
    <Button disabled={page >= pagination.total_pages} onClick={() => onChange(page + 1)}>Siguiente</Button>
  </nav>
}
