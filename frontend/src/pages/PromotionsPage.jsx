import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import StatusBadge from '../components/StatusBadge'
import Pagination from '../components/Pagination'
import PromotionForm from '../components/PromotionForm'
import { formatDateTime } from '../utils/dates'
import '../styles/ManagementPage.css'

export default function PromotionsPage() {
  const { permissions, getAccessToken } = useSession()
  const canManage = permissions.includes('create:promotions') || permissions.includes('update:promotions')
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', page: 1, limit: 20, sort_by: 'name', sort_order: 'asc', discount_type: '', is_active: '', is_current: '' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [attempt, setAttempt] = useState(0)
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState('')
  const [changingStatus, setChangingStatus] = useState(false)
  const statusRequest = useRef(null)

  useEffect(() => () => statusRequest.current?.abort(), [])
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
        const data = await flaskApi.getPromotions(query, token, controller.signal)
        if (controller.signal.aborted) return
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message || 'No se pudo consultar promociones.' }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, attempt, getAccessToken, search])

  function changeQuery(name, value) {
    setQuery(previous => ({ ...previous, [name]: value, page: 1 }))
  }

  async function save(values, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    if (form.promotion) await flaskApi.updatePromotion(form.promotion.id, values, token, signal)
    else await flaskApi.createPromotion(values, token, signal)
    if (signal.aborted) return
    setNotice(form.promotion ? 'Promoción actualizada.' : 'Promoción registrada.')
    setForm(null)
    setAttempt(previous => previous + 1)
  }

  async function changeStatus(promotion) {
    if (statusRequest.current) return
    const controller = new AbortController()
    statusRequest.current = controller
    setChangingStatus(true)
    setNotice('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      await flaskApi.updatePromotionStatus(promotion.id, !promotion.is_active, token, controller.signal)
      if (!controller.signal.aborted) {
        setNotice(promotion.is_active ? 'Promoción deshabilitada.' : 'Promoción habilitada.')
        setAttempt(previous => previous + 1)
      }
    } catch (error) {
      if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message }))
    } finally {
      statusRequest.current = null
      if (!controller.signal.aborted) setChangingStatus(false)
    }
  }

  return <main className="management-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Condiciones comerciales</p><h1>Promociones</h1><p className="management-page__description">Consulta descuentos, fechas y condiciones de vigencia.</p></div>
      {permissions.includes('create:promotions') && <Button disabled={Boolean(form) || changingStatus} onClick={() => { setForm({ promotion: null }); setNotice('') }}>Registrar promoción</Button>}
    </header>
    {notice && <p className="management-page__notice" role="status">{notice}</p>}
    {form && <PromotionForm key={form.promotion?.id || 'new'} promotion={form.promotion} onSave={save} onCancel={() => setForm(null)} />}
    <section className="management-page__filters" aria-label="Filtros de promociones">
      <label className="management-page__filter">Buscar por nombre
        <input className="management-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} />
      </label>
      <label className="management-page__filter">Tipo de descuento
        <select className="management-page__input" value={query.discount_type} onChange={event => changeQuery('discount_type', event.target.value)}>
          <option value="">Todos</option><option value="PERCENTAGE">Porcentaje</option><option value="FIXED">Importe fijo</option>
        </select>
      </label>
      {canManage && <>
        <label className="management-page__filter">Habilitación
          <select className="management-page__input" value={query.is_active} onChange={event => changeQuery('is_active', event.target.value)}>
            <option value="">Todas</option><option value="true">Habilitadas</option><option value="false">Deshabilitadas</option>
          </select>
        </label>
        <label className="management-page__filter">Vigencia
          <select className="management-page__input" value={query.is_current} onChange={event => changeQuery('is_current', event.target.value)}>
            <option value="">Todas</option><option value="true">Vigentes</option><option value="false">No vigentes</option>
          </select>
        </label>
      </>}
      <label className="management-page__filter">Ordenar por
        <select className="management-page__input" value={query.sort_by} onChange={event => changeQuery('sort_by', event.target.value)}>
          <option value="name">Nombre</option><option value="starts_at">Fecha de inicio</option><option value="ends_at">Fecha de finalización</option>
        </select>
      </label>
      <label className="management-page__filter">Dirección
        <select className="management-page__input" value={query.sort_order} onChange={event => changeQuery('sort_order', event.target.value)}>
          <option value="asc">Ascendente</option><option value="desc">Descendente</option>
        </select>
      </label>
      <label className="management-page__filter">Resultados por página
        <select className="management-page__input" value={query.limit} onChange={event => changeQuery('limit', Number(event.target.value))}>
          {[10, 20, 50, 100].map(limit => <option key={limit} value={limit}>{limit}</option>)}
        </select>
      </label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando promociones…</p>}
    {result.status === 'error' && <div className="management-page__error" role="alert"><p>{result.error}</p><Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar consulta</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>{query.search || query.discount_type || query.is_active || query.is_current ? 'No se encontraron promociones con estos filtros.' : 'No hay promociones disponibles.'}</p>
        : <div className="management-page__table-container"><table className="management-page__table">
          <caption className="management-page__caption">Promociones comerciales · hora de Bolivia</caption>
          <thead><tr><th scope="col">Nombre</th><th scope="col">Tipo</th><th scope="col">Descuento</th><th scope="col">Inicio</th><th scope="col">Fin</th><th scope="col">Vigencia</th>{permissions.includes('update:promotions') && <th scope="col">Acciones</th>}</tr></thead>
          <tbody>{result.items.map(promotion => <tr key={promotion.id}>
            <td>{promotion.name}</td><td>{promotion.discount_type === 'PERCENTAGE' ? 'Porcentaje' : 'Importe fijo'}</td>
            <td>{promotion.discount_type === 'PERCENTAGE' ? `${promotion.discount_value} %` : `Bs ${promotion.discount_value}`}</td>
            <td>{formatDateTime(promotion.starts_at)}</td><td>{formatDateTime(promotion.ends_at)}</td>
            <td><StatusBadge tone={promotion.is_current ? 'success' : promotion.is_active ? 'warning' : 'neutral'}>{promotion.is_current ? 'Vigente' : promotion.is_active ? 'No vigente' : 'Deshabilitada'}</StatusBadge></td>
            {permissions.includes('update:promotions') && <td>
              <Button disabled={Boolean(form) || changingStatus} onClick={() => { setForm({ promotion }); setNotice('') }} aria-label={`Editar ${promotion.name}`}>Editar</Button>
              <Button disabled={Boolean(form) || changingStatus} onClick={() => changeStatus(promotion)} aria-label={`${promotion.is_active ? 'Deshabilitar' : 'Habilitar'} ${promotion.name}`}>{promotion.is_active ? 'Deshabilitar' : 'Habilitar'}</Button>
            </td>}
          </tr>)}</tbody>
        </table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="promociones" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </main>
}
