import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import usePortalList from '../hooks/usePortalList'
import Button from '../components/Button'
import ProductPicker from '../components/ProductPicker'
import Pagination from '../components/Pagination'
import { formatCents, toCents } from '../utils/money'
import '../styles/ManagementPage.css'
import '../styles/ManagementForm.css'
import '../components/OrderForm.css'
import './PortalPage.css'

export default function OrderRequestPage() {
  const { getAccessToken } = useSession()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const reference = params.get('reference')
  const [branchId, setBranchId] = useState('')
  const [branches, setBranches] = useState([])
  const [items, setItems] = useState([])
  const [product, setProduct] = useState(null)
  const [query, setQuery] = useState({ page: 1, limit: 20, sort_by: 'prescribed_at', sort_order: 'desc' })
  const prescriptions = usePortalList(flaskApi.getOwnPrescriptions, query)
  const [loading, setLoading] = useState(true)
  const [initialError, setInitialError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const pending = useRef(null)
  useEffect(() => () => pending.current?.abort(), [])
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setInitialError('')
    async function load() {
      try {
        const catalog = await flaskApi.getCatalogBranches(controller.signal)
        if (controller.signal.aborted) return
        setBranches(catalog)
        if (reference) {
          const token = await getAccessToken()
          if (controller.signal.aborted) return
          const order = await flaskApi.getOwnOrder(reference, token, controller.signal)
          if (controller.signal.aborted) return
          const products = await Promise.all(order.items.map(item => flaskApi.getCatalogProduct(item.product_id, controller.signal)))
          if (controller.signal.aborted) return
          setBranchId(String(order.branch_id))
          setItems(order.items.map((item, index) => ({ ...products[index], product_id: item.product_id, product_name: products[index].name, quantity: String(item.quantity), prescription_id: item.prescription_id || '' })))
        }
      } catch (error) { if (!controller.signal.aborted) setInitialError(error.message) }
      finally { if (!controller.signal.aborted) setLoading(false) }
    }
    load()
    return () => controller.abort()
  }, [reference, attempt, getAccessToken])
  function changeItem(index, field, value) { setItems(previous => previous.map((item, position) => position === index ? { ...item, [field]: value } : item)) }
  const validQuantities = items.every(item => Number.isSafeInteger(Number(item.quantity)) && Number(item.quantity) > 0 && String(Number(item.quantity)) === String(item.quantity).trim())
  const preliminary = validQuantities ? formatCents(items.reduce((total, item) => total + toCents(item.sale_price) * BigInt(item.quantity), 0n)) : null
  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(true)
    setError('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const order = await flaskApi.createOwnOrder({ branch_id: branchId, items: items.map(item => ({ product_id: item.product_id, quantity: item.quantity, prescription_id: item.prescription_id || null })) }, token, controller.signal)
      if (!controller.signal.aborted) navigate(`/mis-pedidos?order=${order.id}`)
    } catch (error) { if (!controller.signal.aborted) setError(error.message) }
    finally { if (pending.current === controller) pending.current = null; if (!controller.signal.aborted) setSaving(false) }
  }
  return <main className="management-page portal-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Mi espacio · Una nueva solicitud</p><h1>Solicitar pedido en línea</h1></div></header><p>La óptica revisará disponibilidad, graduaciones y condiciones comerciales. Enviar no reserva productos, registra pagos ni inicia fabricación.</p>
    {loading && <p role="status">Preparando solicitud…</p>}{initialError && <p role="alert">No se pudo preparar la referencia o las sucursales: {initialError} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar preparación</Button></p>}
    <form className="management-form order-form" onSubmit={submit} noValidate aria-label="Solicitud de pedido">
      {error && <p role="alert">{error}</p>}
      <fieldset className="order-form__item" disabled={saving || loading || Boolean(initialError)}><legend>Productos solicitados</legend>
        <label className="management-form__field">Sucursal de la solicitud<select className="management-form__input" value={branchId} onChange={event => { setBranchId(event.target.value); setProduct(null) }}><option value="">Selecciona una sucursal</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
        <ProductPicker publicCatalog onlyTracked={false} branchId={branchId} value={product?.id || ''} onChange={(_id, item) => setProduct(item)} disabled={saving || loading} />
        <Button disabled={!product || saving} onClick={() => { setItems(previous => [...previous, { ...product, product_id: product.id, product_name: product.name, quantity: '1', prescription_id: '' }]); setProduct(null) }}>Agregar a solicitud</Button>
        {items.length === 0 && <p>Selecciona al menos un producto.</p>}
        {items.map((item, index) => <section className="order-form__item" key={index}><h2>{item.product_name}</h2><p>Precio normal vigente consultado: Bs {item.sale_price}</p>
          <p>{[item.brand, item.material, item.color, item.size].filter(Boolean).join(' · ')}</p>
          <label className="management-form__field">Cantidad de {item.product_name}<input className="management-form__input" type="number" min="1" step="1" value={item.quantity} onChange={event => changeItem(index, 'quantity', event.target.value)} /></label>
          {(item.requires_prescription || item.prescription_id) && <label className="management-form__field">Mi graduación para {item.product_name}<select className="management-form__input" value={item.prescription_id} onChange={event => changeItem(index, 'prescription_id', event.target.value)}><option value="">Selecciona una graduación propia</option>
            {item.prescription_id && !prescriptions.items.some(row => String(row.id) === String(item.prescription_id)) && <option value={item.prescription_id}>Graduación propia #{item.prescription_id} de referencia</option>}
            {prescriptions.items.map(row => <option key={row.id} value={row.id}>#{row.id} · {row.prescribed_at} · {row.origin}</option>)}
          </select></label>}
          <Button onClick={() => setItems(previous => previous.filter((_row, position) => index !== position))}>Retirar producto {index + 1}</Button>
        </section>)}
        <p>Importe preliminar sin descuentos: {preliminary === null ? 'Revisa las cantidades' : `Bs ${preliminary}`}. El servidor vuelve a consultar precios al enviar y la óptica los confirma al aceptar.</p>
        <Button type="submit" disabled={saving || items.length === 0 || !branchId}>{saving ? 'Enviando…' : 'Enviar solicitud'}</Button>
      </fieldset>
      <section aria-label="Mis graduaciones disponibles"><h2>Graduaciones propias disponibles</h2><p>Su uso será revisado por el personal; no se aplica una expiración automática.</p>
        {prescriptions.status === 'loading' && <p role="status">Consultando mis graduaciones…</p>}{prescriptions.status === 'error' && <p role="alert">{prescriptions.error} <Button disabled={saving} onClick={prescriptions.retry}>Reintentar mis graduaciones</Button></p>}
        {prescriptions.status === 'success' && <>{prescriptions.items.length === 0 && <p>No tienes graduaciones registradas.</p>}<Pagination page={query.page} pagination={prescriptions.pagination} noun="graduaciones para solicitud" onChange={page => { if (!saving) setQuery(previous => ({ ...previous, page })) }} /></>}
      </section>
    </form>
  </main>
}
