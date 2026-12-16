import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import usePortalList from '../hooks/usePortalList'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import OrderSummary from '../components/OrderSummary'
import PrescriptionMeasures from '../components/PrescriptionMeasures'
import StatusBadge from '../components/StatusBadge'
import { formatDateTime, fromDateTimeInput } from '../utils/dates'
import '../styles/ManagementPage.css'
import './PortalPage.css'

const states = ['PENDING_REVIEW', 'REGISTERED', 'CONFIRMED', 'IN_MANUFACTURING', 'READY', 'DELIVERED', 'CANCELLED', 'REJECTED']

export default function MyOrdersPage() {
  const { permissions, getAccessToken } = useSession()
  const [params, setParams] = useSearchParams()
  const [query, setQuery] = useState({ search: '', status: '', starts_at: '', ends_at: '', page: 1, limit: 20, sort_by: 'created_at', sort_order: 'desc' })
  const [dates, setDates] = useState({ starts_at: '', ends_at: '' })
  const result = usePortalList(flaskApi.getOwnOrders, query)
  const [detail, setDetail] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const pending = useRef(null)
  const selected = params.get('order')
  useEffect(() => {
    pending.current?.abort()
    if (!selected) { setDetail(null); return }
    const controller = new AbortController()
    pending.current = controller
    setDetail({ status: 'loading' })
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const item = await flaskApi.getOwnOrder(selected, token, controller.signal)
        if (!controller.signal.aborted) setDetail({ status: 'success', item })
      } catch (error) { if (!controller.signal.aborted) setDetail({ status: 'error', error: error.message }) }
    }
    load()
    return () => controller.abort()
  }, [selected, attempt, getAccessToken])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  return <main className="management-page portal-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Mi espacio · Óptica Río</p><h1>Mis pedidos</h1><p className="management-page__description">Consulta tus compras, solicitudes y su estado actual.</p></div>{permissions.includes('create:own-orders') && <Link className="portal-page__action" to="/solicitar-pedido">Solicitar otro pedido</Link>}</header>
    <section className="management-page__filters" aria-label="Filtros de mis pedidos">
      <label className="management-page__filter">Buscar pedido<input className="management-page__input" type="search" value={query.search} onChange={event => filter('search', event.target.value)} /></label>
      <label className="management-page__filter">Estado<select className="management-page__input" value={query.status} onChange={event => filter('status', event.target.value)}><option value="">Todos</option>{states.map(state => <option key={state}>{state}</option>)}</select></label>
      {[['starts_at', 'Desde'], ['ends_at', 'Hasta (exclusivo)']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="datetime-local" value={dates[field]} onChange={event => { setDates(previous => ({ ...previous, [field]: event.target.value })); filter(field, fromDateTimeInput(event.target.value) || '') }} /></label>)}
      <label className="management-page__filter">Ordenar mis pedidos<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}><option value="created_at">Registro</option><option value="id">Identificador</option><option value="estimated_delivery_date">Entrega estimada</option></select></label>
      <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="desc">Descendente</option><option value="asc">Ascendente</option></select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando mis pedidos…</p>}{result.status === 'error' && <p role="alert">{result.error} <Button onClick={result.retry}>Reintentar pedidos propios</Button></p>}
    {result.status === 'success' && <>{result.items.length === 0 ? <p>No tienes pedidos registrados.</p> : <div className="management-page__table-container"><table className="management-page__table"><thead><tr>{['Pedido', 'Registro', 'Sucursal', 'Estado', 'Total', 'Neto abonado', 'Saldo', 'Detalle'].map(label => <th key={label} scope="col">{label}</th>)}</tr></thead><tbody>{result.items.map(item => <tr key={item.id}><td>#{item.id}</td><td>{formatDateTime(item.created_at)}</td><td>{item.branch_name}</td><td><StatusBadge status={item.status}>{item.status === 'READY' ? 'Listo para recoger' : item.status}</StatusBadge></td><td>Bs {item.total}</td><td>Bs {item.net_paid_amount}</td><td>{['CANCELLED', 'REJECTED'].includes(item.status) ? 'Sin saldo exigible' : item.status === 'PENDING_REVIEW' ? 'Importe preliminar, pendiente de revisión' : `Bs ${item.pending_amount}`}</td><td><Button onClick={() => setParams({ order: item.id })}>Ver mi pedido #{item.id}</Button></td></tr>)}</tbody></table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="mis pedidos" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
    {detail && <section aria-label="Detalle de mi pedido">{detail.status === 'loading' && <p role="status">Consultando mi pedido…</p>}{detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar mi pedido</Button></p>}
      {detail.status === 'success' && <><h2>Mi pedido #{detail.item.id} · {detail.item.branch_name}</h2><p>Estado: {detail.item.status === 'READY' ? 'Listo para recoger' : detail.item.status}</p>{detail.item.status === 'PENDING_REVIEW' && <p>Solicitud pendiente de revisión: los precios son preliminares. Aún no reserva productos ni autoriza fabricación.</p>}<p>Entrega estimada: {detail.item.estimated_delivery_date || 'Sin fecha confirmada'}</p>{detail.item.delivered_at && <p>Entrega efectiva: {formatDateTime(detail.item.delivered_at)}</p>}
        <OrderSummary order={detail.item} />{detail.item.items.map((item, index) => <section key={index}><h3>{item.product_name}</h3><p>{[item.brand, item.material, item.color, item.size].filter(Boolean).join(' · ')}</p><p>{item.quantity} × Bs {item.unit_price} = Bs {item.line_total}</p>{item.prescription && <PrescriptionMeasures prescription={item.prescription} />}</section>)}
        <p>Los precios conservan el valor registrado. Las características descriptivas corresponden al catálogo actual.</p>
        {permissions.includes('create:own-orders') && <Link to={`/solicitar-pedido?reference=${detail.item.id}`}>Usar productos y graduaciones como referencia</Link>}
      </>}
      <Button onClick={() => { pending.current?.abort(); setDetail(null); setParams({}) }}>Cerrar mi pedido</Button>
    </section>}
  </main>
}
