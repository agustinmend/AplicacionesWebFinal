import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import Pagination from '../components/Pagination'
import ProductImage from '../components/ProductImage'
import { formatDateTime } from '../utils/dates'
import '../styles/ManagementPage.css'
import './CatalogPage.css'

export default function CatalogPage() {
  const session = useSession()
  const [query, setQuery] = useState({ search: '', category_id: '', branch_id: '', brand: '', material: '', color: '', size: '', page: 1, limit: 20, sort_by: 'name', sort_order: 'asc' })
  const [promotionPage, setPromotionPage] = useState(1)
  const [result, setResult] = useState({ status: 'loading', items: [], categories: [], branches: [] })
  const [attempt, setAttempt] = useState(0)
  const [detail, setDetail] = useState(null)
  const pendingDetail = useRef(null)
  useEffect(() => () => pendingDetail.current?.abort(), [])
  useEffect(() => {
    const controller = new AbortController()
    setResult(previous => ({ ...previous, status: 'loading' }))
    async function load() {
      try {
        const [products, promotions, categories, branches] = await Promise.all([
          flaskApi.getCatalogProducts(query, controller.signal), flaskApi.getCatalogPromotions({ page: promotionPage, limit: 10 }, controller.signal),
          flaskApi.getCatalogCategories(controller.signal), flaskApi.getCatalogBranches(controller.signal),
        ])
        if (!controller.signal.aborted) setResult({ ...products, promotions, categories, branches, status: 'success' })
      } catch (error) { if (!controller.signal.aborted) setResult(previous => ({ ...previous, status: 'error', error: error.message })) }
    }
    load()
    return () => controller.abort()
  }, [query, promotionPage, attempt])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  async function openProduct(id) {
    pendingDetail.current?.abort()
    const controller = new AbortController()
    pendingDetail.current = controller
    setDetail({ id, status: 'loading' })
    try {
      const product = await flaskApi.getCatalogProduct(id, controller.signal)
      if (!controller.signal.aborted) setDetail({ id, product, status: 'success' })
    } catch (error) { if (!controller.signal.aborted) setDetail({ id, status: 'error', error: error.message }) }
  }
  function productContent(product) {
    return <><ProductImage url={product.image_url} name={product.name} /><h3>{product.name}</h3><p>{product.category_name}</p>
      {product.description && <p>{product.description}</p>}<dl className="catalog-page__characteristics">{[['brand', 'Marca'], ['material', 'Material'], ['color', 'Color'], ['size', 'Tamaño']].filter(([field]) => product[field]).map(([field, label]) => <div key={field}><dt>{label}</dt><dd>{product[field]}</dd></div>)}</dl>
      <p className="catalog-page__price">Precio normal: Bs {product.sale_price}</p><ul>{product.availability.map(branch => <li key={branch.branch_id}>{branch.branch_name}: {branch.available === null ? 'Consulta las condiciones con la óptica' : branch.available ? 'Disponible' : 'Sin disponibilidad actual'}</li>)}</ul></>
  }
  return <main className="management-page catalog-page"><h1>Catálogo de Óptica Río</h1><p>Precios normales de venta. Las solicitudes requieren revisión de la óptica.</p>
    {session.permissions.includes('create:own-orders') ? <Link to="/solicitar-pedido">Solicitar un pedido</Link> : !session.isAuthenticated && <Button onClick={() => session.signIn('/catalogo')}>Iniciar sesión para solicitar</Button>}
    <section className="management-page__filters" aria-label="Filtros del catálogo">
      {[['search', 'Buscar en el catálogo'], ['brand', 'Marca'], ['material', 'Material'], ['color', 'Color'], ['size', 'Tamaño']].map(([field, label]) => <label key={field} className="management-page__filter">{label}<input className="management-page__input" type="search" value={query[field]} onChange={event => filter(field, event.target.value)} /></label>)}
      <label className="management-page__filter">Categoría<select className="management-page__input" value={query.category_id} onChange={event => filter('category_id', event.target.value)}><option value="">Todas</option>{result.categories.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label className="management-page__filter">Disponibilidad en sucursal<select className="management-page__input" value={query.branch_id} onChange={event => filter('branch_id', event.target.value)}><option value="">Todas</option>{result.branches.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label className="management-page__filter">Ordenar catálogo<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}><option value="name">Nombre</option><option value="sale_price">Precio normal</option></select></label>
      <label className="management-page__filter">Dirección<select className="management-page__input" value={query.sort_order} onChange={event => filter('sort_order', event.target.value)}><option value="asc">Ascendente</option><option value="desc">Descendente</option></select></label>
    </section>
    {result.status === 'loading' && <p role="status">Cargando catálogo…</p>}
    {result.status === 'error' && <p role="alert">{result.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar catálogo</Button></p>}
    {result.status === 'success' && <>{result.items.length === 0 && <p>No hay productos para esta búsqueda.</p>}<section className="catalog-page__grid" aria-label="Productos del catálogo">{result.items.map(product => <article key={product.id} className="catalog-page__product">{productContent(product)}<Button onClick={() => openProduct(product.id)}>Ver producto #{product.id}</Button></article>)}</section>
      <Pagination page={query.page} pagination={result.pagination} noun="productos del catálogo" onChange={page => setQuery(previous => ({ ...previous, page }))} />
      <section aria-label="Promociones informativas"><h2>Promociones vigentes</h2><p>Informativas: la óptica verifica las condiciones y aplica los descuentos autorizados. Los precios del catálogo no incluyen promociones.</p>
        {result.promotions.items.length === 0 && <p>No hay promociones vigentes.</p>}{result.promotions.items.map(item => <article className="catalog-page__promotion" key={item.id}><h3>{item.name}</h3>{item.description && <p>{item.description}</p>}<p>Desde {formatDateTime(item.starts_at)} hasta {formatDateTime(item.ends_at)}</p></article>)}
        <Pagination page={promotionPage} pagination={result.promotions.pagination} noun="promociones informativas" onChange={setPromotionPage} />
      </section></>}
    {detail && <section className="catalog-page__product" aria-label="Detalle público de producto">
      {detail.status === 'loading' && <p role="status">Consultando producto…</p>}{detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => openProduct(detail.id)}>Reintentar producto</Button></p>}{detail.status === 'success' && productContent(detail.product)}
      <Button onClick={() => { pendingDetail.current?.abort(); setDetail(null) }}>Cerrar producto</Button>
    </section>}
  </main>
}
