import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import ProductForm from '../components/ProductForm'
import ProductImage from '../components/ProductImage'
import StatusBadge from '../components/StatusBadge'
import '../styles/ManagementPage.css'

export default function ProductsPage() {
  const { permissions, getAccessToken } = useSession()
  const canManage = permissions.includes('create:products') || permissions.includes('update:products')
  const canReadCosts = permissions.includes('read:costs')
  const canReadInventory = permissions.includes('read:inventory')
  const [branches, setBranches] = useState([])
  const [branchId, setBranchId] = useState('')
  const [branchError, setBranchError] = useState('')
  const [branchAttempt, setBranchAttempt] = useState(0)
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', page: 1, limit: 20, sort_by: 'name', sort_order: 'asc', category_id: '', is_active: '' })
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ status: 'loading', items: [], categories: [], pagination: null, error: '' })
  const [form, setForm] = useState(null)
  const [notice, setNotice] = useState('')
  const [changingStatus, setChangingStatus] = useState(false)
  const statusRequest = useRef(null)

  useEffect(() => () => statusRequest.current?.abort(), [])
  useEffect(() => {
    if (!canReadInventory) return
    const controller = new AbortController()
    async function loadBranches() {
      setBranchError('')
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getBranches(token, controller.signal)
        if (!controller.signal.aborted) setBranches(data)
      } catch (error) {
        if (!controller.signal.aborted) setBranchError(error.message || 'No se pudo consultar sucursales.')
      }
    }
    loadBranches()
    return () => controller.abort()
  }, [canReadInventory, branchAttempt, getAccessToken])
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
        const [data, categories] = await Promise.all([
          flaskApi.getProducts(branchId ? { ...query, branch_id: branchId } : query, token, controller.signal), flaskApi.getCategories(token, controller.signal),
        ])
        if (controller.signal.aborted) return
        const lastPage = Math.max(1, data.pagination.total_pages)
        if (query.page > lastPage) { setQuery(previous => ({ ...previous, page: lastPage })); return }
        setResult({ ...data, categories, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message || 'No se pudo consultar productos.' }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, attempt, getAccessToken, search, branchId])

  function changeQuery(name, value) {
    setQuery(previous => ({ ...previous, [name]: value, page: 1 }))
  }

  async function save(values, signal) {
    const token = await getAccessToken()
    if (signal.aborted) return
    if (form.product) await flaskApi.updateProduct(form.product.id, values, token, signal)
    else await flaskApi.createProduct(values, token, signal)
    if (signal.aborted) return
    setForm(null)
    setNotice(form.product ? 'Producto actualizado.' : 'Producto registrado.')
    setAttempt(previous => previous + 1)
  }

  async function changeStatus(product) {
    if (statusRequest.current) return
    const controller = new AbortController()
    statusRequest.current = controller
    setChangingStatus(true)
    setNotice('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      await flaskApi.updateProductStatus(product.id, !product.is_active, token, controller.signal)
      if (!controller.signal.aborted) {
        setNotice(product.is_active ? 'Producto desactivado.' : 'Producto reactivado.')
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
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Catálogo y precios</p><h1>Productos</h1><p className="management-page__description">Productos, características y disponibilidad por sucursal.</p></div>
      {permissions.includes('create:products') && permissions.includes('update:prices') && <Button disabled={Boolean(form) || result.status !== 'success' || changingStatus} onClick={() => { setForm({ product: null }); setNotice('') }}>Registrar producto</Button>}
    </header>
    {notice && <p className="management-page__notice" role="status">{notice}</p>}
    {branchError && <div className="management-page__error" role="alert">{branchError} <Button onClick={() => setBranchAttempt(previous => previous + 1)}>Reintentar sucursales</Button></div>}
    {form && <ProductForm key={form.product?.id || 'new'} product={form.product} categories={result.categories} onSave={save} onCancel={() => setForm(null)} />}
    <section className="management-page__filters" aria-label="Filtros de productos">
      {canReadInventory && <label className="management-page__filter">Sucursal para disponibilidad
        <select className="management-page__input" value={branchId} onChange={event => { setBranchId(event.target.value); setQuery(previous => ({ ...previous, page: 1 })) }}>
          <option value="">Selecciona una sucursal</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}
        </select>
      </label>}
      <label className="management-page__filter">Buscar por nombre, marca o material
        <input className="management-page__input" type="search" value={search} onChange={event => setSearch(event.target.value)} />
      </label>
      <label className="management-page__filter">Categoría
        <select className="management-page__input" value={query.category_id} onChange={event => changeQuery('category_id', event.target.value)}>
          <option value="">Todas</option>{result.categories.map(category => <option key={category.id} value={category.id}>{category.name}</option>)}
        </select>
      </label>
      {canManage && <label className="management-page__filter">Estado
        <select className="management-page__input" value={query.is_active} onChange={event => changeQuery('is_active', event.target.value)}>
          <option value="">Todos</option><option value="true">Activos</option><option value="false">Inactivos</option>
        </select>
      </label>}
      <label className="management-page__filter">Ordenar por
        <select className="management-page__input" value={query.sort_by} onChange={event => changeQuery('sort_by', event.target.value)}>
          <option value="name">Nombre</option><option value="sale_price">Precio de venta</option><option value="updated_at">Última actualización</option>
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
    {result.status === 'loading' && <p role="status">Cargando productos…</p>}
    {result.status === 'error' && <div className="management-page__error" role="alert"><p>{result.error}</p><Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar consulta</Button></div>}
    {result.status === 'success' && <>
      {result.items.length === 0 ? <p>{query.search || query.category_id || query.is_active ? 'No se encontraron productos con estos filtros.' : 'No hay productos registrados.'}</p>
        : <div className="management-page__table-container"><table className="management-page__table">
          <caption className="management-page__caption">Catálogo de productos</caption>
          <thead><tr><th scope="col">Imagen</th><th scope="col">Producto</th><th scope="col">Categoría y características</th><th scope="col">Precio (Bs)</th>{canReadInventory && <th scope="col">Disponibilidad</th>}{canReadCosts && <th scope="col">Costo interno (Bs)</th>}{canManage && <th scope="col">Estado</th>}{permissions.includes('update:products') && <th scope="col">Acciones</th>}</tr></thead>
          <tbody>{result.items.map(product => <tr key={product.id}>
            <td><ProductImage url={product.image_url} name={product.name} /></td><td>{product.name}</td>
            <td>{[product.category_name, product.brand, product.material, product.color, product.size].filter(Boolean).join(' · ')}</td>
            <td>{product.sale_price}</td>{canReadInventory && <td>{!product.tracks_stock ? 'No aplica' : product.availability ? product.availability.available_quantity : 'Selecciona una sucursal'}</td>}{canReadCosts && <td>{product.cost}</td>}{canManage && <td><StatusBadge tone={product.is_active ? 'success' : 'neutral'}>{product.is_active ? 'Activo' : 'Inactivo'}</StatusBadge></td>}
            {permissions.includes('update:products') && <td>
              <Button disabled={Boolean(form) || changingStatus} onClick={() => { setForm({ product }); setNotice('') }} aria-label={`Editar ${product.name}`}>Editar</Button>
              <Button disabled={Boolean(form) || changingStatus} onClick={() => changeStatus(product)} aria-label={`${product.is_active ? 'Desactivar' : 'Reactivar'} ${product.name}`}>{product.is_active ? 'Desactivar' : 'Reactivar'}</Button>
            </td>}
          </tr>)}</tbody>
        </table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="productos" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </main>
}
