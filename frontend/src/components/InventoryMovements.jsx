import { useEffect, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import { formatDateTime, fromDateTimeInput } from '../utils/dates'
import Button from './Button'
import Pagination from './Pagination'
import ProductPicker from './ProductPicker'

export default function InventoryMovements({ branches, inventory, onClose }) {
  const { permissions, getAccessToken } = useSession()
  const [query, setQuery] = useState({ product_id: inventory?.product_id || '', branch_id: inventory?.branch_id || '', movement_type: '', starts_at: '', ends_at: '', page: 1, limit: 20, sort_by: 'created_at', sort_order: 'desc' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [attempt, setAttempt] = useState(0)
  const canReadCosts = permissions.includes('read:costs')
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '' }))
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getInventoryMovements({ ...query, starts_at: fromDateTimeInput(query.starts_at), ends_at: fromDateTimeInput(query.ends_at) }, token, controller.signal)
        if (!controller.signal.aborted) setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, attempt, getAccessToken])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }

  return <section className="management-form" aria-label="Historial de movimientos">
    <h2>Movimientos de inventario</h2><Button onClick={onClose}>Cerrar movimientos</Button>
    <ProductPicker value={query.product_id} initialProduct={inventory ? { id: inventory.product_id, name: inventory.product_name } : null} onChange={value => filter('product_id', value)} />
    <div className="management-page__filters">
      <label className="management-page__filter">Sucursal de movimientos<select className="management-page__input" value={query.branch_id} onChange={event => filter('branch_id', event.target.value)}><option value="">Todas</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
      <label className="management-page__filter">Tipo de movimiento<select className="management-page__input" value={query.movement_type} onChange={event => filter('movement_type', event.target.value)}><option value="">Todos</option><option value="ENTRY">Entrada</option><option value="DEFECT">Defecto</option><option value="LOSS">Pérdida</option></select></label>
      {[['starts_at', 'Desde (hora de Bolivia)'], ['ends_at', 'Hasta (exclusivo, hora de Bolivia)']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="datetime-local" step="1" value={query[field]} onChange={event => filter(field, event.target.value)} /></label>)}
      <label className="management-page__filter">Orden de movimientos<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="desc">Más recientes</option><option value="asc">Más antiguos</option></select></label>
    </div>
    {result.status === 'loading' && <p role="status">Cargando movimientos…</p>}
    {result.status === 'error' && <div className="management-page__error" role="alert">{result.error} <Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar movimientos</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>No hay movimientos para estos filtros.</p> : <div className="management-page__table-container"><table className="management-page__table">
        <caption className="management-page__caption">Historial · hora de Bolivia</caption>
        <thead><tr><th>Producto</th><th>Sucursal</th><th>Tipo</th><th>Cantidad</th><th>Motivo</th><th>Fecha</th><th>Responsable</th>{canReadCosts && <><th>Costo unitario (Bs)</th><th>Costo total (Bs)</th></>}</tr></thead>
        <tbody>{result.items.map(item => <tr key={item.id}><td>{item.product_name}</td><td>{item.branch_name}</td><td>{item.movement_type}</td><td>{item.quantity}</td><td>{item.reason || 'Sin motivo adicional'}</td><td>{formatDateTime(item.created_at)}</td><td>{item.performed_by_id}</td>{canReadCosts && <><td>{item.unit_cost}</td><td>{item.total_cost}</td></>}</tr>)}</tbody>
      </table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="movimientos" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </section>
}
