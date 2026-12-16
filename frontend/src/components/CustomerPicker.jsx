import { useEffect, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from './Button'
import Pagination from './Pagination'

export default function CustomerPicker({ customer, onChange, label = 'Cliente', disabled = false }) {
  const { getAccessToken } = useSession()
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', page: 1, limit: 20, sort_by: 'full_name', sort_order: 'asc' })
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const timer = setTimeout(() => setQuery(previous => previous.search === search.trim() ? previous : { ...previous, search: search.trim(), page: 1 }), 300)
    return () => clearTimeout(timer)
  }, [search])
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading', error: '' }))
    if (search.trim() !== query.search) return () => controller.abort()
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getCustomers(query, token, controller.signal)
        if (!controller.signal.aborted) setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, search, attempt, getAccessToken])

  const options = customer && !result.items.some(item => item.id === customer.id) ? [customer, ...result.items] : result.items
  return <section aria-label={`Selección: ${label}`}>
    <label className="management-form__field">Buscar: {label}
      <input className="management-form__input" type="search" disabled={disabled} value={search} onChange={event => setSearch(event.target.value)} />
    </label>
    <label className="management-form__field">{label}
      <select className="management-form__input" size={5} disabled={disabled} value={customer?.id || ''} onChange={event => onChange(options.find(item => String(item.id) === event.target.value) || null)}>
        <option value="">Selecciona un cliente</option>{options.map(item => <option key={item.id} value={item.id}>{item.full_name} · {item.phone}</option>)}
      </select>
    </label>
    {result.status === 'loading' && <p role="status">Buscando clientes…</p>}
    {result.status === 'error' && <div className="management-form__error" role="alert">{result.error} <Button disabled={disabled} onClick={() => setAttempt(value => value + 1)}>Reintentar clientes</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 && <p>No hay clientes para esta búsqueda.</p>}
      <Pagination page={query.page} pagination={result.pagination} noun="clientes" onChange={page => { if (!disabled) setQuery(previous => ({ ...previous, page })) }} />
    </>}
  </section>
}
