import { useEffect, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import InventoryForm from '../components/InventoryForm'
import InventoryMovements from '../components/InventoryMovements'
import '../styles/ManagementPage.css'
import './InventoryPage.css'

export default function InventoryPage() {
  const { permissions, getAccessToken } = useSession()
  const canMove = permissions.includes('create:inventory-movements')
  const canConfigure = permissions.includes('update:inventory')
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', branch_id: '', category_id: '', low_stock: '', page: 1, limit: 20, sort_by: 'product_name', sort_order: 'asc' })
  const [result, setResult] = useState({ status: 'loading', items: [], branches: [], categories: [], pagination: null, error: '' })
  const [attempt, setAttempt] = useState(0)
  const [form, setForm] = useState(null)
  const [history, setHistory] = useState(null)
  const [notice, setNotice] = useState('')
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
        const [data, branches, categories] = await Promise.all([flaskApi.getInventory(query, token, controller.signal), flaskApi.getBranches(token, controller.signal), flaskApi.getCategories(token, controller.signal)])
        if (controller.signal.aborted) return
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, branches, categories, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message || 'No se pudo consultar inventario.' }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, search, attempt, getAccessToken])

  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  function open(mode, inventory = null) { setForm({ mode, inventory }); setHistory(null); setNotice('') }
  async function save(mode, body, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    if (mode === 'entry') await flaskApi.createInventoryEntry(body, token, signal)
    if (mode === 'adjustment') await flaskApi.createInventoryAdjustment(body, token, signal)
    if (mode === 'minimum') await flaskApi.updateMinimumStock(body, token, signal)
    if (signal.aborted) return
    setForm(null)
    setNotice(mode === 'minimum' ? 'Stock mínimo actualizado.' : 'Movimiento registrado.')
    setAttempt(previous => previous + 1)
  }

  return <main className="management-page inventory-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Existencias y movimientos</p><h1>Inventario</h1><p className="management-page__description">Consulta el stock y registra operaciones por sucursal.</p></div>
      <div className="management-form__actions">
        {canMove && <><Button disabled={Boolean(form) || result.status !== 'success'} onClick={() => open('entry')}>Registrar entrada</Button><Button disabled={Boolean(form) || result.status !== 'success'} onClick={() => { setHistory({ inventory: null }); setNotice('') }}>Consultar movimientos</Button></>}
        {canConfigure && <Button disabled={Boolean(form) || result.status !== 'success'} onClick={() => open('minimum')}>Configurar stock mínimo</Button>}
      </div>
    </header>
    {notice && <p className="management-page__notice" role="status">{notice}</p>}
    {form && <InventoryForm key={`${form.mode}-${form.inventory?.id || 'new'}`} mode={form.mode} inventory={form.inventory} branches={result.branches} onSave={save} onCancel={() => setForm(null)} />}
    {history && canMove && <InventoryMovements key={history.inventory?.id || 'all'} inventory={history.inventory} branches={result.branches} onClose={() => setHistory(null)} />}
    <section className="management-page__filters" aria-label="Filtros de inventario">
      <label className="management-page__filter">Buscar por producto<input className="management-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} /></label>
      <label className="management-page__filter">Sucursal del inventario<select className="management-page__input" value={query.branch_id} onChange={event => filter('branch_id', event.target.value)}><option value="">Todas</option>{result.branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
      <label className="management-page__filter">Categoría<select className="management-page__input" value={query.category_id} onChange={event => filter('category_id', event.target.value)}><option value="">Todas</option>{result.categories.map(category => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
      <label className="management-page__filter">Stock mínimo<select className="management-page__input" value={query.low_stock} onChange={event => filter('low_stock', event.target.value)}><option value="">Todos</option><option value="true">Requieren reposición</option><option value="false">Superan el mínimo</option></select></label>
      <label className="management-page__filter">Ordenar por<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}>
        <option value="product_name">Producto</option><option value="branch_name">Sucursal</option><option value="available_quantity">Disponible</option><option value="reserved_quantity">Reservado</option><option value="defective_quantity">Defectuoso</option><option value="minimum_stock">Stock mínimo</option>
      </select></label>
      <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="asc">Ascendente</option><option value="desc">Descendente</option></select></label>
      <label className="management-page__filter">Resultados por página<select className="management-page__input" value={query.limit} onChange={event => filter('limit', Number(event.target.value))}>{[10, 20, 50, 100].map(limit => <option key={limit} value={limit}>{limit}</option>)}</select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando inventario…</p>}
    {result.status === 'error' && <div className="management-page__error" role="alert">{result.error} <Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar inventario</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>No hay existencias registradas para estos filtros.</p> : <div className="management-page__table-container"><table className="management-page__table">
        <caption className="management-page__caption">Existencias por sucursal</caption>
        <thead><tr><th>Producto</th><th>Categoría</th><th>Sucursal</th><th>Disponible</th><th>Reservado</th><th>Defectuoso</th><th>Mínimo</th><th>Reposición</th>{(canMove || canConfigure) && <th>Acciones</th>}</tr></thead>
        <tbody>{result.items.map(item => <tr key={item.id} className={`inventory-page__row${item.is_low_stock ? ' inventory-page__row--low-stock' : ''}`}>
          <td>{item.product_name}</td><td>{item.category_name}</td><td>{item.branch_name}</td><td>{item.available_quantity}</td><td>{item.reserved_quantity}</td><td>{item.defective_quantity}</td><td>{item.minimum_stock}</td><td>{item.is_low_stock ? 'Reponer' : 'Suficiente'}</td>
          {(canMove || canConfigure) && <td>
            {canMove && <><Button disabled={Boolean(form)} onClick={() => open('entry', item)} aria-label={`Entrada de ${item.product_name}`}>Entrada</Button><Button disabled={Boolean(form)} onClick={() => open('adjustment', item)} aria-label={`Ajustar ${item.product_name}`}>Defecto o pérdida</Button><Button disabled={Boolean(form)} onClick={() => setHistory({ inventory: item })} aria-label={`Movimientos de ${item.product_name}`}>Movimientos</Button></>}
            {canConfigure && <Button disabled={Boolean(form)} onClick={() => open('minimum', item)} aria-label={`Mínimo de ${item.product_name}`}>Configurar mínimo</Button>}
          </td>}
        </tr>)}</tbody>
      </table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="existencias" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </main>
}
