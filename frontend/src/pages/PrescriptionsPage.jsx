import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import CustomerPicker from '../components/CustomerPicker'
import Dialog from '../components/Dialog'
import PrescriptionForm, { eyes, eyeFields } from '../components/PrescriptionForm'
import '../styles/ManagementPage.css'

export default function PrescriptionsPage() {
  const { permissions, getAccessToken } = useSession()
  const [customer, setCustomer] = useState(null)
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', customer_id: '', branch_id: '', origin: '', date_from: '', date_to: '', page: 1, limit: 20, sort_by: 'prescribed_at', sort_order: 'desc' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [branches, setBranches] = useState([])
  const [attempt, setAttempt] = useState(0)
  const [form, setForm] = useState(false)
  const [notice, setNotice] = useState('')
  const [detail, setDetail] = useState(null)
  const detailRequest = useRef(null)
  useEffect(() => () => detailRequest.current?.abort(), [])
  useEffect(() => {
    const timer = setTimeout(() => setQuery(previous => previous.search === search.trim() ? previous : { ...previous, search: search.trim(), page: 1 }), 300)
    return () => clearTimeout(timer)
  }, [search])
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '' }))
    if (query.search !== search.trim()) return () => controller.abort()
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const [data, catalog] = await Promise.all([flaskApi.getPrescriptions(query, token, controller.signal), flaskApi.getCatalogBranches(controller.signal)])
        if (controller.signal.aborted) return
        setBranches(catalog)
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, search, attempt, getAccessToken])
  function changeQuery(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  async function save(body, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    await flaskApi.createPrescription(body, token, signal)
    if (!signal.aborted) { setNotice('Prescripción registrada.'); setForm(false); setAttempt(previous => previous + 1) }
  }
  async function showDetail(id) {
    detailRequest.current?.abort()
    const controller = new AbortController()
    detailRequest.current = controller
    setDetail({ id, status: 'loading' })
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const item = await flaskApi.getPrescription(id, token, controller.signal)
      if (!controller.signal.aborted) setDetail({ id, status: 'success', item })
    } catch (error) {
      if (!controller.signal.aborted) setDetail({ id, status: 'error', error: error.message })
    }
  }
  return <main className="management-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Área clínica</p><h1>Graduaciones</h1><p className="management-page__description">Prescripciones internas, externas y medidas históricas de cada cliente.</p></div>{permissions.includes('create:prescriptions') && <Button disabled={form || result.status !== 'success'} onClick={() => { setForm(true); setNotice('') }}>Registrar prescripción</Button>}</header>
    {notice && <p className="management-page__notice" role="status">{notice}</p>}
    {form && <Dialog title="Nueva prescripción" onClose={() => setForm(false)}><PrescriptionForm initialCustomer={customer} branches={branches} onSave={save} onCancel={() => setForm(false)} /></Dialog>}
    <section aria-label="Filtros de graduaciones" className="management-page__filters">
      <CustomerPicker label="Cliente del historial" customer={customer} onChange={item => { setCustomer(item); changeQuery('customer_id', item?.id || '') }} />
      <label className="management-page__filter">Buscar nombre o teléfono<input className="management-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} /></label>
      <label className="management-page__filter">Sucursal<select className="management-page__input" value={query.branch_id} onChange={event => changeQuery('branch_id', event.target.value)}><option value="">Todas</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
      <label className="management-page__filter">Origen<select className="management-page__input" value={query.origin} onChange={event => changeQuery('origin', event.target.value)}><option value="">Todos</option><option value="INTERNAL">Interna</option><option value="EXTERNAL">Externa</option></select></label>
      {[['date_from', 'Desde'], ['date_to', 'Hasta']].map(([field, label]) => <label className="management-page__filter" key={field}>{label}<input className="management-page__input" type="date" value={query[field]} onChange={event => changeQuery(field, event.target.value)} /></label>)}
      <label className="management-page__filter">Ordenar por<select className="management-page__input" value={query.sort_by} onChange={event => changeQuery('sort_by', event.target.value)}><option value="prescribed_at">Fecha</option><option value="customer_name">Cliente</option><option value="origin">Origen</option><option value="id">Registro</option></select></label>
      <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => changeQuery('sort_order', event.target.value)}><option value="desc">Descendente</option><option value="asc">Ascendente</option></select></label>
      <label className="management-page__filter">Resultados por página<select className="management-page__input" value={query.limit} onChange={event => changeQuery('limit', Number(event.target.value))}>{[10, 20, 50, 100].map(limit => <option key={limit}>{limit}</option>)}</select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando graduaciones…</p>}
    {result.status === 'error' && <div className="management-page__error" role="alert">{result.error} <Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar consulta</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>No hay graduaciones para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><caption>Historial de prescripciones</caption>
        <thead><tr>{['Fecha', 'Cliente', 'Origen', 'Profesional externo', 'Registrado por', 'Sucursal', 'Detalle'].map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
        <tbody>{result.items.map(item => <tr key={item.id}><td>{item.prescribed_at}</td><td>{item.customer_name} · {item.customer_phone}</td><td>{item.origin === 'INTERNAL' ? 'Interna' : 'Externa'}</td><td>{item.external_professional || 'Sin dato'}</td><td>{item.registered_by_name}</td><td>{item.branch_name}</td><td><Button onClick={() => showDetail(item.id)} aria-label={`Ver medidas ${item.id}`}>Ver medidas</Button></td></tr>)}</tbody>
      </table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="graduaciones" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
    {detail && <Dialog title="Medidas registradas" onClose={() => { detailRequest.current?.abort(); setDetail(null) }}><section aria-label="Detalle de prescripción">
      <h2>Medidas de la prescripción #{detail.id}</h2>
      {detail.status === 'loading' && <p role="status">Cargando medidas…</p>}
      {detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => showDetail(detail.id)}>Reintentar detalle</Button></p>}
      {detail.status === 'success' && <><p>{detail.item.customer_name} · {detail.item.prescribed_at} · {detail.item.origin === 'INTERNAL' ? 'Interna' : 'Externa'}</p><p>Registrado por: {detail.item.registered_by_name} · Sucursal: {detail.item.branch_name}</p><p>Profesional externo: {detail.item.external_professional || 'Sin dato'}</p>
        <div className="management-page__table-container"><table className="management-page__table"><thead><tr><th scope="col">Medición</th>{eyes.map(([eye, label]) => <th scope="col" key={eye}>{label}</th>)}</tr></thead><tbody>{eyeFields.map(([field, label]) => <tr key={field}><th scope="row">{label}</th>{eyes.map(([eye]) => <td key={eye}>{detail.item[`${eye}_${field}`] ?? 'Sin dato'}</td>)}</tr>)}</tbody></table></div></>}
      <Button onClick={() => { detailRequest.current?.abort(); setDetail(null) }}>Cerrar detalle</Button>
    </section></Dialog>}
  </main>
}
