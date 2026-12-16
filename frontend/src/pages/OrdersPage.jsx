import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import CustomerPicker from '../components/CustomerPicker'
import Dialog from '../components/Dialog'
import OrderForm from '../components/OrderForm'
import OrderSummary from '../components/OrderSummary'
import OrderPayments from '../components/OrderPayments'
import OrderWorkflow from '../components/OrderWorkflow'
import OrderReversals from '../components/OrderReversals'
import StatusBadge from '../components/StatusBadge'
import { formatDateTime, fromDateTimeInput } from '../utils/dates'
import '../styles/ManagementPage.css'

export const orderStates = ['PENDING_REVIEW', 'REGISTERED', 'CONFIRMED', 'IN_MANUFACTURING', 'READY', 'DELIVERED', 'CANCELLED', 'REJECTED']

export default function OrdersPage() {
  const { permissions, getAccessToken } = useSession()
  const [customer, setCustomer] = useState(null)
  const [search, setSearch] = useState('')
  const [dates, setDates] = useState({ starts_at: '', ends_at: '' })
  const [query, setQuery] = useState({ search: '', customer_id: '', branch_id: '', status: '', order_type: '', origin: '', starts_at: '', ends_at: '', page: 1, limit: 20, sort_by: 'created_at', sort_order: 'desc' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [branches, setBranches] = useState([])
  const [attempt, setAttempt] = useState(0)
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState('')
  const [detail, setDetail] = useState(null)
  const detailRequest = useRef(null)
  const reviewRequest = useRef(null)
  const [rejecting, setRejecting] = useState(false)
  const [reviewError, setReviewError] = useState('')
  useEffect(() => () => { detailRequest.current?.abort(); reviewRequest.current?.abort() }, [])
  useEffect(() => {
    const timeout = setTimeout(() => setQuery(previous => previous.search === search.trim() ? previous : { ...previous, search: search.trim(), page: 1 }), 300)
    return () => clearTimeout(timeout)
  }, [search])
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '' }))
    if (query.search !== search.trim()) return () => controller.abort()
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const [data, catalog] = await Promise.all([flaskApi.getOrders(query, token, controller.signal), flaskApi.getBranches(token, controller.signal)])
        if (controller.signal.aborted) return
        setBranches(catalog)
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, status: 'success', error: '' })
      } catch (error) { if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message })) }
    }
    load()
    return () => controller.abort()
  }, [query, search, attempt, getAccessToken])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  async function loadOrder(id, editing = false) {
    detailRequest.current?.abort()
    const controller = new AbortController()
    detailRequest.current = controller
    setDetail({ id, editing, status: 'loading' })
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const item = await flaskApi.getOrder(id, token, controller.signal)
      if (!controller.signal.aborted) {
        if (editing) { setForm({ order: item, reviewing: editing === 'review' }); setDetail(null); setNotice('') }
        else setDetail({ id, status: 'success', item })
      }
    } catch (error) { if (!controller.signal.aborted) setDetail({ id, editing, status: 'error', error: error.message }) }
  }
  async function save(body, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    if (form.reviewing) await flaskApi.acceptOrder(form.order.id, body, token, signal)
    else if (form.order) await flaskApi.updateOrder(form.order.id, body, token, signal)
    else await flaskApi.createOrder(body, token, signal)
    if (!signal.aborted) { setForm(null); setDetail(null); setNotice('Pedido guardado.'); setAttempt(value => value + 1) }
  }
  function updateDetail(item) {
    setDetail(previous => previous?.id === item.id ? { ...previous, item } : previous)
    setAttempt(value => value + 1)
  }
  async function rejectRequest(id) {
    if (reviewRequest.current) return
    const controller = new AbortController()
    reviewRequest.current = controller
    setRejecting(true)
    setReviewError('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const item = await flaskApi.rejectOrder(id, token, controller.signal)
      if (!controller.signal.aborted) { updateDetail(item); setNotice('Solicitud rechazada sin movimientos de inventario.') }
    } catch (error) { if (!controller.signal.aborted) setReviewError(error.message) }
    finally { reviewRequest.current = null; if (!controller.signal.aborted) setRejecting(false) }
  }
  return <main className="management-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Atención y seguimiento</p><h1>Pedidos</h1><p className="management-page__description">Ventas, solicitudes y seguimiento de cada operación.</p></div>{permissions.includes('create:orders') && <Button disabled={Boolean(form) || result.status !== 'success'} onClick={() => { detailRequest.current?.abort(); setDetail(null); setForm({ order: null }); setNotice('') }}>Registrar pedido</Button>}</header>
    {notice && <p role="status" className="management-page__notice">{notice}</p>}
    {reviewError && <p role="alert">{reviewError}</p>}
    {form && <Dialog title={form.reviewing ? 'Revisión comercial' : 'Formulario de pedido'} onClose={() => setForm(null)}><OrderForm key={form.order?.id || 'new'} order={form.order} branches={branches} reviewing={form.reviewing} onSave={save} onCancel={() => setForm(null)} /></Dialog>}
    <section className="management-page__filters" aria-label="Filtros de pedidos">
      <label className="management-page__filter">Buscar pedido, cliente o teléfono<input className="management-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} /></label>
      <CustomerPicker label="Cliente del historial comercial" customer={customer} onChange={item => { setCustomer(item); filter('customer_id', item?.id || '') }} />
      <label className="management-page__filter">Sucursal<select className="management-page__input" value={query.branch_id} onChange={event => filter('branch_id', event.target.value)}><option value="">Todas</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
      <label className="management-page__filter">Estado<select className="management-page__input" value={query.status} onChange={event => filter('status', event.target.value)}><option value="">Todos</option>{orderStates.map(status => <option key={status}>{status}</option>)}</select></label>
      <label className="management-page__filter">Tipo<select className="management-page__input" value={query.order_type} onChange={event => filter('order_type', event.target.value)}><option value="">Todos</option><option value="DIRECT">Venta directa</option><option value="CUSTOM">Personalizado</option></select></label>
      <label className="management-page__filter">Origen<select className="management-page__input" value={query.origin} onChange={event => filter('origin', event.target.value)}><option value="">Todos</option><option value="IN_STORE">Presencial</option><option value="ONLINE">En línea</option></select></label>
      {[['starts_at', 'Desde (hora de Bolivia)'], ['ends_at', 'Hasta, excluido (hora de Bolivia)']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="datetime-local" value={dates[field]} onChange={event => { setDates(previous => ({ ...previous, [field]: event.target.value })); filter(field, fromDateTimeInput(event.target.value)) }} /></label>)}
      <label className="management-page__filter">Ordenar por<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}><option value="created_at">Fecha de registro</option><option value="id">Identificador</option><option value="estimated_delivery_date">Entrega estimada</option></select></label>
      <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="desc">Descendente</option><option value="asc">Ascendente</option></select></label>
      <label className="management-page__filter">Resultados por página<select className="management-page__input" value={query.limit} onChange={event => filter('limit', Number(event.target.value))}>{[10, 20, 50, 100].map(limit => <option key={limit}>{limit}</option>)}</select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando pedidos…</p>}
    {result.status === 'error' && <p className="management-page__error" role="alert">{result.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar pedidos</Button></p>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>No hay pedidos para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><caption>Pedidos registrados</caption><thead><tr>{['Pedido', 'Cliente', 'Sucursal', 'Tipo', 'Origen', 'Estado', 'Registro', 'Entrega estimada', 'Total', 'Pagado', 'Saldo', 'Acciones'].map(label => <th key={label} scope="col">{label}</th>)}</tr></thead><tbody>{result.items.map(item => <tr key={item.id}>
        <td>#{item.id}</td><td>{item.customer_name} · {item.customer_phone}</td><td>{item.branch_name}</td><td>{item.order_type}</td><td>{item.origin}</td><td><StatusBadge status={item.status} /></td><td>{formatDateTime(item.created_at)}</td><td>{item.estimated_delivery_date || 'Sin fecha'}</td><td>Bs {item.total}</td><td>{item.net_paid_amount === undefined ? '—' : `Bs ${item.net_paid_amount}`}</td><td>{item.status === 'CANCELLED' ? 'Sin saldo exigible' : item.pending_amount === undefined ? '—' : `Bs ${item.pending_amount}`}</td>
        <td><Button disabled={Boolean(form)} onClick={() => loadOrder(item.id)} aria-label={`Ver pedido ${item.id}`}>Ver detalle</Button>{permissions.includes('update:orders') && ['REGISTERED', 'CONFIRMED'].includes(item.status) && <Button disabled={Boolean(form)} onClick={() => loadOrder(item.id, true)} aria-label={`Editar pedido ${item.id}`}>Editar</Button>}</td>
      </tr>)}</tbody></table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="pedidos" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
    {detail && <Dialog title="Consulta del pedido" onClose={() => { detailRequest.current?.abort(); setDetail(null) }}><section aria-label="Detalle de pedido"><h2>Pedido #{detail.id}</h2>
      {detail.status === 'loading' && <p role="status">Cargando detalle…</p>}
      {detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => loadOrder(detail.id, detail.editing)}>Reintentar detalle</Button></p>}
      {detail.status === 'success' && <><p>{detail.item.customer_name} · {detail.item.branch_name} · {detail.item.status}</p><p>Registrado por: {detail.item.created_by_name}</p><p>Entrega estimada: {detail.item.estimated_delivery_date || 'Sin fecha'}</p><p>Descuento: {detail.item.promotion_id ? `Promoción #${detail.item.promotion_id}` : detail.item.discount_reason || 'Sin descuento'} · Responsable: {detail.item.discount_applied_by_id || 'No aplica'}</p><OrderSummary order={detail.item} />
        {detail.item.delivered_at && <p>Entregado: {formatDateTime(detail.item.delivered_at)}</p>}
        <div className="management-page__table-container"><table className="management-page__table"><thead><tr><th scope="col">Producto</th><th scope="col">Cantidad</th><th scope="col">Precio histórico</th><th scope="col">Importe</th><th scope="col">Prescripción</th>{permissions.includes('read:costs') && <th scope="col">Costo histórico</th>}</tr></thead><tbody>{detail.item.items.map(item => <tr key={item.id}><td>{item.product_name}{item.quantity === 0 ? ' (retirado)' : ''}</td><td>{item.quantity}</td><td>Bs {item.unit_price}</td><td>Bs {item.line_total}</td><td>{item.prescription_id ? `#${item.prescription_id}` : 'No aplica'}</td>{permissions.includes('read:costs') && <td>Bs {item.unit_cost}</td>}</tr>)}</tbody></table></div>
        {detail.item.status === 'PENDING_REVIEW' && permissions.includes('review:orders') && <section aria-label="Revisión de solicitud"><p>Revisa los productos, cantidades y condiciones antes de aceptar y reservar. También puedes rechazar la solicitud sin generar reservas.</p><div className="management-page__actions"><Button disabled={rejecting || Boolean(form)} onClick={() => loadOrder(detail.id, 'review')}>Revisar y aceptar solicitud</Button><Button variant="secondary" disabled={rejecting || Boolean(form)} onClick={() => rejectRequest(detail.id)}>{rejecting ? 'Rechazando…' : 'Rechazar solicitud'}</Button></div></section>}
        <OrderWorkflow key={`workflow-${detail.id}`} order={detail.item} onUpdated={updateDetail} />
        {(permissions.includes('cancel:orders') || permissions.includes('create:refunds')) && <OrderReversals key={`reversals-${detail.id}`} order={detail.item} onUpdated={updateDetail} />}
        {(permissions.includes('read:payments') || permissions.includes('create:payments')) && <OrderPayments key={`payments-${detail.id}`} order={detail.item} onUpdated={updateDetail} />}
      </>}
      <Button onClick={() => { detailRequest.current?.abort(); setDetail(null) }}>Cerrar detalle</Button>
    </section></Dialog>}
  </main>
}
