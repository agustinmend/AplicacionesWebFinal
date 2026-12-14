import { useEffect, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import CustomerForm from '../components/CustomerForm'
import './CustomersPage.css'

export default function CustomersPage() {
  const { permissions, getAccessToken } = useSession()
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', page: 1, limit: 20, sort_by: 'full_name', sort_order: 'asc' })
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState('')

  useEffect(() => {
    const timeout = setTimeout(() => {
      setQuery(previous => previous.search === search.trim() ? previous : { ...previous, search: search.trim(), page: 1 })
    }, 300)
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
        const data = await flaskApi.getCustomers(query, token, controller.signal)
        if (controller.signal.aborted) return
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) {
          setQuery(previous => ({ ...previous, page: lastPage }))
          return
        }
        setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message || 'No se pudo consultar clientes.' }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, attempt, getAccessToken, search])

  async function save(values, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    if (form.customer) await flaskApi.updateCustomer(form.customer.id, values, token, signal)
    else await flaskApi.createCustomer(values, token, signal)
    if (signal.aborted) return
    setNotice(form.customer ? 'Cliente actualizado.' : 'Cliente registrado.')
    setForm(null)
    setAttempt(value => value + 1)
  }

  function changeQuery(name, value) {
    setQuery(previous => ({ ...previous, [name]: value, page: 1 }))
  }

  return <main className="customers-page">
    <header className="customers-page__header">
      <h1 className="customers-page__title">Clientes</h1>
      {permissions.includes('create:customers') && <Button disabled={Boolean(form)} onClick={() => { setForm({ customer: null }); setNotice('') }}>Registrar cliente</Button>}
    </header>
    {notice && <p className="customers-page__notice" role="status">{notice}</p>}
    {form && <CustomerForm key={form.customer?.id || 'new'} customer={form.customer} onSave={save} onCancel={() => setForm(null)} />}
    <section className="customers-page__filters" aria-label="Filtros de clientes">
      <label className="customers-page__filter">Buscar por nombre, apellido o teléfono
        <input className="customers-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} />
      </label>
      <label className="customers-page__filter">Ordenar por
        <select className="customers-page__input" value={query.sort_by} onChange={event => changeQuery('sort_by', event.target.value)}>
          <option value="full_name">Nombre</option><option value="id">Identificador</option><option value="created_at">Fecha de registro</option>
        </select>
      </label>
      <label className="customers-page__filter">Dirección
        <select className="customers-page__input" value={query.sort_order} onChange={event => changeQuery('sort_order', event.target.value)}>
          <option value="asc">Ascendente</option><option value="desc">Descendente</option>
        </select>
      </label>
      <label className="customers-page__filter">Resultados por página
        <select className="customers-page__input" value={query.limit} onChange={event => changeQuery('limit', Number(event.target.value))}>
          {[10, 20, 50, 100].map(limit => <option key={limit} value={limit}>{limit}</option>)}
        </select>
      </label>
    </section>
    {result.status === 'loading' && <p className="customers-page__message" role="status">Cargando clientes…</p>}
    {result.status === 'error' && <div className="customers-page__error" role="alert">
      <p className="customers-page__message">{result.error}</p><Button onClick={() => setAttempt(value => value + 1)}>Reintentar consulta</Button>
    </div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p className="customers-page__message">{query.search ? 'No se encontraron clientes para esta búsqueda.' : 'No hay clientes registrados.'}</p>
        : <div className="customers-page__table-container">
          <table className="customers-page__table">
            <caption className="customers-page__caption">Clientes registrados</caption>
            <thead><tr><th scope="col">Nombre completo</th><th scope="col">Teléfono</th><th scope="col">Correo electrónico</th><th scope="col">Acciones</th></tr></thead>
            <tbody>{result.items.map(customer => <tr key={customer.id}>
              <td>{customer.full_name}</td><td>{customer.phone}</td><td>{customer.email || 'Sin correo'}</td>
              <td>{permissions.includes('update:customers') && <Button disabled={Boolean(form)} onClick={() => { setForm({ customer }); setNotice('') }} aria-label={`Editar ${customer.full_name}`}>Editar</Button>}</td>
            </tr>)}</tbody>
          </table>
        </div>}
      <nav className="customers-page__pagination" aria-label="Paginación de clientes">
        <Button disabled={query.page <= 1} onClick={() => setQuery(previous => ({ ...previous, page: previous.page - 1 }))}>Anterior</Button>
        <span className="customers-page__page">Página {query.page} de {result.pagination.total_pages || 1} · {result.pagination.total} clientes</span>
        <Button disabled={query.page >= result.pagination.total_pages} onClick={() => setQuery(previous => ({ ...previous, page: previous.page + 1 }))}>Siguiente</Button>
      </nav>
    </>}
  </main>
}
