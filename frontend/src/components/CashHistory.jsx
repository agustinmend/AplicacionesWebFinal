import { useEffect, useState } from 'react'
import { djangoApi } from '../api/django'
import { useSession } from '../auth/SessionProvider'
import { formatDateTime } from '../utils/dates'
import Button from './Button'
import Pagination from './Pagination'

export const cashMovementLabels = { CASH_PAYMENT: 'Pago en efectivo', QR_PAYMENT: 'Pago QR', CASH_REFUND: 'Reembolso en efectivo', QR_REFUND: 'Reembolso QR', CASH_EXPENSE: 'Egreso de caja' }

export default function CashHistory({ branchId, day, version, onSelectClosing }) {
  const { getAccessToken } = useSession()
  const [view, setView] = useState('movements')
  const [query, setQuery] = useState({ starts_on: day, ends_on: day, search: '', movement_type: '', has_difference: '', page: 1, limit: 20, sort_by: 'created_at', sort_order: 'desc' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null })
  const [attempt, setAttempt] = useState(0)
  useEffect(() => { setQuery(previous => ({ ...previous, starts_on: day, ends_on: day, page: 1 })) }, [day, branchId])
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '' }))
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const { movement_type, has_difference, ...filters } = query
        const params = { ...filters, ...(branchId ? { branch_id: branchId } : {}), ...(view === 'movements' ? { movement_type } : { has_difference }) }
        const data = await (view === 'movements' ? djangoApi.getCashMovements(params, token, controller.signal) : djangoApi.getCashClosings(params, token, controller.signal))
        if (controller.signal.aborted) return
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, status: 'success' })
      } catch (error) { if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message })) }
    }
    load()
    return () => controller.abort()
  }, [branchId, query, view, version, attempt, getAccessToken])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  return <section aria-label="Historial de caja">
    <h2>Historial de caja</h2>
    <div className="management-page__filters">
      <label className="management-page__filter">Consultar<select className="management-page__input" value={view} onChange={event => { const next = event.target.value; setView(next); setQuery(previous => ({ ...previous, page: 1, sort_by: next === 'movements' ? 'created_at' : 'closing_date' })) }}><option value="movements">Movimientos económicos</option><option value="closings">Cierres históricos</option></select></label>
      <label className="management-page__filter">Buscar en historial<input className="management-page__input" type="search" value={query.search} onChange={event => filter('search', event.target.value)} /></label>
      {[['starts_on', 'Historial desde'], ['ends_on', 'Historial hasta']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="date" value={query[field]} onChange={event => filter(field, event.target.value)} /></label>)}
      {view === 'movements' ? <label className="management-page__filter">Tipo de movimiento<select className="management-page__input" value={query.movement_type} onChange={event => filter('movement_type', event.target.value)}><option value="">Todos</option>{Object.entries(cashMovementLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label> : <label className="management-page__filter">Diferencias<select className="management-page__input" value={query.has_difference} onChange={event => filter('has_difference', event.target.value)}><option value="">Todos los cierres</option><option value="true">Con diferencia</option><option value="false">Caja cuadrada</option></select></label>}
      <label className="management-page__filter">Orden del historial<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}>{(view === 'movements' ? [['created_at', 'Fecha y hora'], ['amount', 'Importe'], ['movement_type', 'Tipo']] : [['closing_date', 'Fecha de cierre'], ['created_at', 'Fecha de registro'], ['difference', 'Diferencia']]).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
      <label className="management-page__filter">Dirección del historial<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="desc">Descendente</option><option value="asc">Ascendente</option></select></label>
      <label className="management-page__filter">Resultados por página<select className="management-page__input" value={query.limit} onChange={event => filter('limit', event.target.value)}>{[10, 20, 50, 100].map(value => <option key={value}>{value}</option>)}</select></label>
    </div>
    {result.status === 'loading' && <p role="status">Cargando historial de caja…</p>}
    {result.status === 'error' && <p role="alert">{result.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar historial de caja</Button></p>}
    {result.status === 'success' && <>{result.items.length === 0 ? <p>No hay registros para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><caption>{view === 'movements' ? 'Movimientos económicos' : 'Cierres históricos'}</caption>
      <thead><tr>{(view === 'movements' ? ['Fecha', 'Sucursal', 'Tipo', 'Importe', 'Pedido / descripción'] : ['Fecha', 'Sucursal', 'Responsable', 'Esperado', 'Contado', 'Diferencia', 'Observaciones', 'Detalle']).map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
      <tbody>{result.items.map(item => view === 'movements' ? <tr key={`${item.movement_type}-${item.id}`}><td>{formatDateTime(item.created_at)}</td><td>{item.branch_name}</td><td><span className={`cash-page__movement cash-page__movement--${item.movement_type.endsWith('PAYMENT') ? 'income' : 'outgoing'}`}>{cashMovementLabels[item.movement_type]}</span></td><td>Bs {item.amount}</td><td>{item.order_id ? `Pedido #${item.order_id}` : item.description}</td></tr> : <tr key={item.id}><td>{item.closing_date}</td><td>{item.branch_name}</td><td>{item.closed_by_name}</td><td>Bs {item.expected_cash}</td><td>Bs {item.counted_amount}</td><td>Bs {item.difference}</td><td>{item.observations || 'Sin observaciones'}</td><td><Button onClick={() => onSelectClosing(item.id)}>Ver cierre #{item.id}</Button></td></tr>)}</tbody>
    </table></div>}<Pagination page={query.page} pagination={result.pagination} noun="registros de caja" onChange={page => setQuery(previous => ({ ...previous, page }))} /></>}
  </section>
}
