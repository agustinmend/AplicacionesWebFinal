import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from './Button'
import CustomerPicker from './CustomerPicker'
import ProductPicker from './ProductPicker'
import Pagination from './Pagination'
import OrderSummary from './OrderSummary'
import '../styles/ManagementForm.css'
import './OrderForm.css'

export default function OrderForm({ order, branches, onSave, onCancel, reviewing = false }) {
  const { permissions, getAccessToken } = useSession()
  const [customer, setCustomer] = useState(order ? { id: order.customer_id, full_name: order.customer_name, phone: order.customer_phone } : null)
  const [values, setValues] = useState({ branch_id: order?.branch_id || '', estimated_delivery_date: order?.estimated_delivery_date || '' })
  const [items, setItems] = useState(order?.items.filter(item => item.quantity > 0) || [])
  const [product, setProduct] = useState(null)
  const [discount, setDiscount] = useState(order?.promotion_id ? { mode: 'PROMOTION', promotion_id: order.promotion_id, amount: '', reason: '' } : order?.discount_applied_by_id ? { mode: 'NEGOTIATED', promotion_id: '', amount: order.discount_amount, reason: order.discount_reason || '' } : { mode: 'NONE', promotion_id: '', amount: '', reason: '' })
  const [references, setReferences] = useState({ status: 'idle', items: [], pagination: null, error: '' })
  const [referencePage, setReferencePage] = useState(1)
  const [promotions, setPromotions] = useState({ status: 'idle', items: [], pagination: null, error: '' })
  const [promotionQuery, setPromotionQuery] = useState({ search: '', page: 1, limit: 20, is_current: 'true' })
  const [promotionSearch, setPromotionSearch] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [quote, setQuote] = useState(null)
  const [quoting, setQuoting] = useState(false)
  const [saving, setSaving] = useState(false)
  const saveRequest = useRef(null)
  const quoteRequest = useRef(null)
  const needsPrescription = items.some(item => item.requires_prescription || item.prescription_id)
  useEffect(() => () => { saveRequest.current?.abort(); quoteRequest.current?.abort() }, [])
  useEffect(() => {
    const timeout = setTimeout(() => setPromotionQuery(previous => previous.search === promotionSearch.trim() ? previous : { ...previous, search: promotionSearch.trim(), page: 1 }), 300)
    return () => clearTimeout(timeout)
  }, [promotionSearch])
  useEffect(() => {
    if (!customer || !needsPrescription) { setReferences({ status: 'idle', items: [], pagination: null, error: '' }); return }
    const controller = new AbortController()
    setReferences({ status: 'loading', items: [], pagination: null, error: '' })
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getOrderPrescriptions({ customer_id: customer.id, page: referencePage, limit: 20 }, token, controller.signal)
        if (!controller.signal.aborted) setReferences({ ...data, status: 'success', error: '' })
      } catch (error) { if (!controller.signal.aborted) setReferences({ status: 'error', items: [], pagination: null, error: error.message }) }
    }
    load()
    return () => controller.abort()
  }, [customer, needsPrescription, referencePage, attempt, getAccessToken])
  useEffect(() => {
    if (discount.mode !== 'PROMOTION') return
    const controller = new AbortController()
    setPromotions({ status: 'loading', items: [], pagination: null, error: '' })
    if (promotionQuery.search !== promotionSearch.trim()) return () => controller.abort()
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getPromotions(promotionQuery, token, controller.signal)
        if (!controller.signal.aborted) setPromotions({ ...data, status: 'success', error: '' })
      } catch (error) { if (!controller.signal.aborted) setPromotions({ status: 'error', items: [], pagination: null, error: error.message }) }
    }
    load()
    return () => controller.abort()
  }, [discount.mode, promotionQuery, promotionSearch, attempt, getAccessToken])

  function invalidateQuote() {
    quoteRequest.current?.abort()
    quoteRequest.current = null
    setQuoting(false)
    setQuote(null)
    setError('')
    setFields({})
  }
  function change(field, value) { invalidateQuote(); setValues(previous => ({ ...previous, [field]: value })); if (field === 'branch_id') setProduct(null) }
  function changeItem(index, field, value) { invalidateQuote(); setItems(previous => previous.map((item, position) => position === index ? { ...item, [field]: value } : item)) }
  function changeDiscount(field, value) { invalidateQuote(); setDiscount(previous => ({ ...previous, [field]: value })) }
  function body() {
    const selectedDiscount = discount.mode === 'PROMOTION' ? { mode: 'PROMOTION', promotion_id: discount.promotion_id } : discount.mode === 'NEGOTIATED' ? { mode: 'NEGOTIATED', amount: discount.amount, reason: discount.reason } : { mode: 'NONE' }
    return { customer_id: customer?.id || '', ...values, items: items.map(item => ({ ...(item.id ? { id: item.id } : {}), product_id: item.product_id, quantity: item.quantity, prescription_id: item.prescription_id || null })), discount: selectedDiscount }
  }
  async function calculate() {
    if (quoteRequest.current || saveRequest.current) return
    const controller = new AbortController()
    quoteRequest.current = controller
    setQuoting(true)
    setQuote(null)
    setError('')
    setFields({})
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const data = reviewing ? await flaskApi.quoteOrderReview(order.id, body(), token, controller.signal) : await flaskApi.quoteOrder({ ...body(), ...(order ? { order_id: order.id } : {}) }, token, controller.signal)
      if (!controller.signal.aborted) setQuote(data)
    } catch (error) { if (!controller.signal.aborted) { setError(error.message); setFields(error.fields || {}) } }
    finally { if (quoteRequest.current === controller) quoteRequest.current = null; if (!controller.signal.aborted) setQuoting(false) }
  }
  async function submit(event) {
    event.preventDefault()
    if (saveRequest.current) return
    invalidateQuote()
    const controller = new AbortController()
    saveRequest.current = controller
    setSaving(true)
    setError('')
    setFields({})
    try { await onSave(body(), controller.signal) }
    catch (error) { if (!controller.signal.aborted) { setError(error.message); setFields(error.fields || {}) } }
    finally { saveRequest.current = null; if (!controller.signal.aborted) setSaving(false) }
  }
  return <form className="management-form order-form" noValidate onSubmit={submit} aria-labelledby="order-form-title" aria-busy={saving || quoting}>
    <h2 className="management-form__title" id="order-form-title">{reviewing ? `Revisar solicitud #${order.id}` : order ? `Editar pedido #${order.id}` : 'Registrar pedido'}</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    {Object.entries(fields).map(([field, message]) => <p key={field} className="management-form__error">{field}: {message}</p>)}
    {reviewing ? <p>Cliente de la solicitud: {customer.full_name} · {customer.phone}</p> : <CustomerPicker label="Cliente del pedido" customer={customer} disabled={saving} onChange={item => { invalidateQuote(); setCustomer(item); setReferencePage(1); setItems(previous => previous.map(row => ({ ...row, prescription_id: null }))) }} />}
    <label className="management-form__field">Sucursal del pedido<select className="management-form__input" disabled={saving} value={values.branch_id} onChange={event => change('branch_id', event.target.value)}><option value="">Selecciona una sucursal</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
    <label className="management-form__field">Fecha estimada de entrega<input className="management-form__input" type="date" disabled={saving} value={values.estimated_delivery_date} onChange={event => change('estimated_delivery_date', event.target.value)} /></label>
    <h3>Productos</h3>
    <ProductPicker key={values.branch_id} value={product?.id || ''} onChange={(_id, selected) => setProduct(selected)} onlyTracked={false} branchId={values.branch_id} disabled={saving} />
    {!values.branch_id && <p>Selecciona una sucursal para consultar existencias.</p>}
    <Button disabled={saving || !product} onClick={() => { invalidateQuote(); setItems(previous => [...previous, { product_id: product.id, product_name: product.name, quantity: '1', prescription_id: null, requires_prescription: product.requires_prescription }]); setProduct(null) }}>Agregar producto</Button>
    {items.length === 0 && <p>Agrega al menos un producto al pedido.</p>}
    <div className="order-form__items">{items.map((item, index) => <fieldset className="order-form__item" key={item.id || `new-${index}`} disabled={saving}>
      <legend>{item.product_name}</legend>
      <label className="management-form__field">Cantidad de {item.product_name}<input className="management-form__input" type="number" min="1" step="1" value={item.quantity} onChange={event => changeItem(index, 'quantity', event.target.value)} /></label>
      {(item.requires_prescription || item.prescription_id) && <label className="management-form__field">Prescripción de {item.product_name}<select className="management-form__input" value={item.prescription_id || ''} onChange={event => changeItem(index, 'prescription_id', event.target.value)}><option value="">Selecciona una prescripción</option>
        {item.prescription_id && !references.items.some(reference => String(reference.id) === String(item.prescription_id)) && <option value={item.prescription_id}>Prescripción #{item.prescription_id} seleccionada</option>}
        {references.items.map(reference => <option key={reference.id} value={reference.id}>#{reference.id} · {reference.prescribed_at} · {reference.origin === 'INTERNAL' ? 'Interna' : 'Externa'}</option>)}
      </select></label>}
      <Button onClick={() => { invalidateQuote(); setItems(previous => previous.filter((_item, position) => position !== index)) }} aria-label={`Retirar detalle ${index + 1}`}>Retirar</Button>
    </fieldset>)}</div>
    {needsPrescription && <section aria-label="Referencias de prescripciones">
      {references.status === 'loading' && <p role="status">Cargando referencias…</p>}
      {references.status === 'error' && <p role="alert">{references.error} <Button disabled={saving} onClick={() => setAttempt(value => value + 1)}>Reintentar prescripciones</Button></p>}
      {references.status === 'success' && <>{references.items.length === 0 && <p>El cliente no tiene prescripciones registradas.</p>}<Pagination page={referencePage} pagination={references.pagination} noun="prescripciones" onChange={page => { if (!saving) setReferencePage(page) }} /></>}
    </section>}
    <h3>Descuento</h3>
    <label className="management-form__field">Modalidad de descuento<select className="management-form__input" disabled={saving} value={discount.mode} onChange={event => changeDiscount('mode', event.target.value)}><option value="NONE">Sin descuento</option>{permissions.includes('apply:discounts') && <option value="PROMOTION">Promoción</option>}{(permissions.includes('apply:discounts') || permissions.includes('apply:special-discounts')) && <option value="NEGOTIATED">Negociado</option>}{discount.mode !== 'NONE' && !permissions.includes('apply:discounts') && !(discount.mode === 'NEGOTIATED' && permissions.includes('apply:special-discounts')) && <option disabled value={discount.mode}>Descuento guardado (requiere permiso)</option>}</select></label>
    {discount.mode === 'PROMOTION' && <section aria-label="Promoción del pedido">
      <label className="management-form__field">Buscar promoción<input className="management-form__input" type="search" disabled={saving} value={promotionSearch} onChange={event => setPromotionSearch(event.target.value)} /></label>
      <label className="management-form__field">Promoción vigente<select className="management-form__input" disabled={saving} value={discount.promotion_id} onChange={event => changeDiscount('promotion_id', event.target.value)}><option value="">Selecciona una promoción</option>
        {discount.promotion_id && !promotions.items.some(item => String(item.id) === String(discount.promotion_id)) && <option disabled value={discount.promotion_id}>Promoción #{discount.promotion_id} guardada; requiere revalidación</option>}
        {promotions.items.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      {promotions.status === 'loading' && <p role="status">Cargando promociones…</p>}
      {promotions.status === 'error' && <p role="alert">{promotions.error} <Button disabled={saving} onClick={() => setAttempt(value => value + 1)}>Reintentar promociones</Button></p>}
      {promotions.status === 'success' && <>{promotions.items.length === 0 && <p>No hay promociones vigentes para esta búsqueda.</p>}<Pagination page={promotionQuery.page} pagination={promotions.pagination} noun="promociones" onChange={page => { if (!saving) setPromotionQuery(previous => ({ ...previous, page })) }} /></>}
    </section>}
    {discount.mode === 'NEGOTIATED' && <><label className="management-form__field">Importe negociado (Bs)<input className="management-form__input" type="number" min="0.01" step="0.01" disabled={saving} value={discount.amount} onChange={event => changeDiscount('amount', event.target.value)} /></label><label className="management-form__field">Motivo del descuento<textarea className="management-form__input" disabled={saving} value={discount.reason} onChange={event => changeDiscount('reason', event.target.value)} /></label></>}
    <div className="management-form__actions"><Button disabled={saving || quoting} onClick={calculate}>{quoting ? 'Cotizando…' : 'Cotizar pedido'}</Button><Button type="submit" disabled={saving}>{saving ? 'Guardando…' : reviewing ? 'Aceptar solicitud y reservar' : 'Guardar pedido'}</Button><Button disabled={saving} onClick={onCancel}>Cancelar</Button></div>
    {quote && <><p>La disponibilidad se verificará nuevamente al guardar.</p><OrderSummary order={quote} /><ul>{quote.items.filter(item => item.quantity > 0).map((item, index) => <li key={index}>{item.product_name}: {item.quantity} × Bs {item.unit_price} = Bs {item.line_total}</li>)}</ul></>}
  </form>
}
