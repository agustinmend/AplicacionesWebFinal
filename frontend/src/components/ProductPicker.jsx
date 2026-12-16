import { useEffect, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from './Button'
import Pagination from './Pagination'
import './ProductPicker.css'

export default function ProductPicker({ value, onChange, initialProduct, disabled = false, onlyTracked = true, branchId = '', publicCatalog = false }) {
  const { getAccessToken } = useSession()
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState({ search: '', page: 1, limit: 20, tracks_stock: onlyTracked ? 'true' : '', is_active: 'true' })
  const [selected, setSelected] = useState(initialProduct || null)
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
        const token = publicCatalog ? null : await getAccessToken()
        if (controller.signal.aborted) return
        const params = { ...query, ...(branchId ? { branch_id: branchId } : {}) }
        const data = publicCatalog ? await flaskApi.getCatalogProducts(params, controller.signal) : await flaskApi.getProducts(params, token, controller.signal)
        if (!controller.signal.aborted) setResult({ ...data, status: 'success', error: '' })
      } catch (error) {
        if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message }))
      }
    }
    load()
    return () => controller.abort()
  }, [query, search, attempt, getAccessToken, branchId, publicCatalog])

  const options = selected && !result.items.some(product => product.id === selected.id) ? [selected, ...result.items] : result.items
  return <section className="product-picker" aria-label="Selección de producto">
    <label className="management-form__field">Buscar producto
      <input className="management-form__input" type="search" disabled={disabled} value={search} onChange={event => setSearch(event.target.value)} />
    </label>
    {publicCatalog && <p className="product-picker__hint">Busca por nombre o características y selecciona un producto de la lista.</p>}
    <label className="management-form__field">Producto
      <select className={`management-form__input product-picker__options${publicCatalog ? ' product-picker__options--expanded' : ''}`} size={publicCatalog ? 6 : undefined} disabled={disabled} value={value} onChange={event => {
        const id = event.target.value
        setSelected(options.find(product => String(product.id) === id) || null)
        onChange(id, options.find(product => String(product.id) === id) || null)
      }}><option value="">Selecciona un producto</option>{options.map(product => <option key={product.id} value={product.id}>{product.name}{publicCatalog ? ` · Bs ${product.sale_price}` : branchId && product.availability ? ` · Disponible: ${product.availability.available_quantity ?? 'No aplica'}` : ''}</option>)}</select>
    </label>
    {result.status === 'loading' && <p role="status">Buscando productos…</p>}
    {result.status === 'error' && <div className="management-form__error" role="alert">{result.error} <Button disabled={disabled} onClick={() => setAttempt(previous => previous + 1)}>Reintentar productos</Button></div>}
    {result.status === 'success' && <>
      {publicCatalog && <p className="product-picker__summary" role="status">{result.pagination.total} {result.pagination.total === 1 ? 'producto encontrado' : 'productos encontrados'}. Selecciona uno y pulsa «Agregar a solicitud».</p>}
      {result.items.length === 0 && <p>No hay productos para esta búsqueda.</p>}
      <Pagination page={query.page} pagination={result.pagination} noun="productos" onChange={page => { if (!disabled) setQuery(previous => ({ ...previous, page })) }} />
    </>}
  </section>
}
