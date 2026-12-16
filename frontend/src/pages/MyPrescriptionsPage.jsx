import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import usePortalList from '../hooks/usePortalList'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import PrescriptionMeasures from '../components/PrescriptionMeasures'
import '../styles/ManagementPage.css'
import './PortalPage.css'

export default function MyPrescriptionsPage() {
  const { getAccessToken } = useSession()
  const [query, setQuery] = useState({ date_from: '', date_to: '', origin: '', page: 1, limit: 20, sort_by: 'prescribed_at', sort_order: 'desc' })
  const result = usePortalList(flaskApi.getOwnPrescriptions, query)
  const [detail, setDetail] = useState(null)
  const pending = useRef(null)
  const detailPanel = useRef(null)
  const detailTrigger = useRef(null)
  useEffect(() => () => pending.current?.abort(), [])
  useEffect(() => {
    if (detail?.id) {
      detailPanel.current?.focus()
      detailPanel.current?.scrollIntoView?.({ block: 'start' })
    }
  }, [detail?.id])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  async function open(id) {
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setDetail({ id, status: 'loading' })
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const item = await flaskApi.getOwnPrescription(id, token, controller.signal)
      if (!controller.signal.aborted) setDetail({ id, status: 'success', item })
    } catch (error) { if (!controller.signal.aborted) setDetail({ id, status: 'error', error: error.message }) }
  }
  return <main className="management-page portal-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Mi espacio · Salud visual</p><h1>Mis graduaciones</h1><p className="management-page__description">Tus medidas registradas, en orden y a tu alcance.</p></div></header><p>Historial de solo lectura. Una graduación anterior no garantiza que siga siendo adecuada para fabricar nuevos lentes; la óptica revisará su pertinencia.</p>
    <section className="management-page__filters" aria-label="Filtros de mis graduaciones">
      {[['date_from', 'Desde'], ['date_to', 'Hasta']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="date" value={query[field]} onChange={event => filter(field, event.target.value)} /></label>)}
      <label className="management-page__filter">Origen<select className="management-page__input" value={query.origin} onChange={event => filter('origin', event.target.value)}><option value="">Todos</option><option value="INTERNAL">Interna</option><option value="EXTERNAL">Externa</option></select></label>
      <label className="management-page__filter">Orden cronológico<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="desc">Más recientes primero</option><option value="asc">Más antiguas primero</option></select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando mis graduaciones…</p>}{result.status === 'error' && <p role="alert">{result.error} <Button onClick={result.retry}>Reintentar graduaciones propias</Button></p>}
    {result.status === 'success' && <>{result.items.length === 0 && <p>No tienes graduaciones registradas.</p>}{result.items.map(item => <section key={item.id} aria-label={`Graduación propia ${item.id}`}><h2>Graduación #{item.id} · {item.prescribed_at}</h2><p>{item.origin === 'INTERNAL' ? 'Interna' : 'Externa'}{item.external_professional && ` · ${item.external_professional}`}</p><PrescriptionMeasures prescription={item} /><Button aria-expanded={detail?.id === item.id} aria-controls="own-prescription-detail" onClick={event => { detailTrigger.current = event.currentTarget; open(item.id) }}>Ver graduación #{item.id}</Button></section>)}
      <Pagination page={query.page} pagination={result.pagination} noun="mis graduaciones" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
    {detail && <section className="portal-page__detail" id="own-prescription-detail" aria-label="Detalle de graduación propia" ref={detailPanel} tabIndex={-1}>{detail.status === 'loading' && <p role="status">Consultando graduación…</p>}{detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => open(detail.id)}>Reintentar graduación</Button></p>}
      {detail.status === 'success' && <><h2>Graduación #{detail.id} · {detail.item.prescribed_at}</h2><PrescriptionMeasures prescription={detail.item} /><h3>Pedidos propios relacionados</h3>{detail.item.order_ids.length === 0 ? <p>No hay pedidos relacionados.</p> : <ul>{detail.item.order_ids.map(id => <li key={id}><Link to={`/mis-pedidos?order=${id}`}>Pedido #{id}</Link></li>)}</ul>}</>}
      <Button onClick={() => { pending.current?.abort(); setDetail(null); detailTrigger.current?.focus() }}>Cerrar graduación</Button>
    </section>}
  </main>
}
