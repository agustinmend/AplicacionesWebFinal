import Button from './Button'
import './ReportIndicators.css'

export default function ReportFilters({ query, onChange, branches, children }) {
  return <section className="management-page__filters" aria-label="Filtros del reporte">
    <label className="management-page__filter">Sucursal del reporte<select className="management-page__input" value={query.branch_id} onChange={event => onChange('branch_id', event.target.value)}><option value="">Todas las sucursales</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
    {[['date_from', 'Período desde'], ['date_to', 'Período hasta']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="date" value={query[field]} onChange={event => onChange(field, event.target.value)} /></label>)}
    {children}
    <label className="management-page__filter">Resultados por página<select className="management-page__input" value={query.limit} onChange={event => onChange('limit', event.target.value)}>{[10, 20, 50, 100].map(value => <option key={value}>{value}</option>)}</select></label>
    <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => onChange('sort_order', event.target.value)}><option value="desc">Descendente</option><option value="asc">Ascendente</option></select></label>
  </section>
}

export function ReportState({ result }) {
  return <>{result.status === 'loading' && <p role="status">Consultando reporte…</p>}{result.status === 'error' && <p role="alert">{result.error} <Button onClick={result.retry}>Reintentar reporte</Button></p>}</>
}
