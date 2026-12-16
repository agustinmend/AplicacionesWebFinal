import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from './Button'
import '../styles/ManagementForm.css'
import './OrderReversals.css'

export default function OrderReversals({ order, onUpdated }) {
  const { permissions, getAccessToken } = useSession()
  const canCancel = permissions.includes('cancel:orders') && ['REGISTERED', 'CONFIRMED', 'IN_MANUFACTURING', 'READY'].includes(order.status)
  const canRefund = permissions.includes('create:refunds') && order.status === 'CANCELLED'
  const [preview, setPreview] = useState({ status: 'idle' })
  const [summary, setSummary] = useState({ status: 'idle' })
  const [attempt, setAttempt] = useState(0)
  const [values, setValues] = useState({ amount: '', payment_method: 'CASH' })
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [notice, setNotice] = useState('')
  const [saving, setSaving] = useState('')
  const [uncertain, setUncertain] = useState('')
  const [checking, setChecking] = useState(false)
  const [checked, setChecked] = useState(false)
  const pending = useRef(null)
  const previewRequest = useRef(null)
  const refresh = useRef(null)
  useEffect(() => () => { pending.current?.abort(); previewRequest.current?.abort(); refresh.current?.abort() }, [])
  useEffect(() => {
    if (!canCancel) { previewRequest.current?.abort(); setPreview({ status: 'idle' }) }
  }, [canCancel])
  useEffect(() => {
    if (!canRefund) { setSummary({ status: 'idle' }); return }
    const controller = new AbortController()
    setSummary({ status: 'loading' })
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getRefundSummary(order.id, token, controller.signal)
        if (!controller.signal.aborted) setSummary({ status: 'success', data })
      } catch (error) { if (!controller.signal.aborted) setSummary({ status: 'error', error: error.message }) }
    }
    load()
    return () => controller.abort()
  }, [order.id, order.refunded_amount, canRefund, attempt, getAccessToken])

  async function loadPreview() {
    previewRequest.current?.abort()
    const controller = new AbortController()
    previewRequest.current = controller
    setPreview({ status: 'loading' })
    setError('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const data = await flaskApi.getCancellationPreview(order.id, token, controller.signal)
      if (!controller.signal.aborted) setPreview({ status: 'success', data })
    } catch (error) { if (!controller.signal.aborted) setPreview({ status: 'error', error: error.message }) }
  }

  async function checkCurrentState() {
    if (refresh.current) return
    const controller = new AbortController()
    refresh.current = controller
    setChecking(true)
    setChecked(false)
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const updated = await flaskApi.getOrder(order.id, token, controller.signal)
      if (controller.signal.aborted) return
      onUpdated(updated)
      if (updated.status === 'CANCELLED' && permissions.includes('create:refunds')) {
        const data = await flaskApi.getRefundSummary(order.id, token, controller.signal)
        if (controller.signal.aborted) return
        setSummary({ status: 'success', data })
      }
      setChecked(true)
    } catch (error) { if (!controller.signal.aborted) setError(`No se pudo consultar el estado: ${error.message}`) }
    finally { refresh.current = null; if (!controller.signal.aborted) setChecking(false) }
  }

  async function execute(action) {
    if (pending.current || uncertain) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(action)
    setError('')
    setFields({})
    setNotice('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const result = action === 'cancel'
        ? await flaskApi.cancelOrder(order.id, token, controller.signal)
        : await flaskApi.registerRefund(order.id, values, token, controller.signal)
      if (controller.signal.aborted) return
      onUpdated(result.order)
      if (action === 'cancel') {
        setPreview({ status: 'idle' })
        setNotice('Pedido cancelado. La devolución de dinero se registra por separado.')
      } else {
        setSummary({ status: 'success', data: result.refund_summary })
        setValues(previous => ({ ...previous, amount: '' }))
        setNotice('Reembolso registrado.')
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message)
        setFields(error.fields || {})
        if (error.code === 'NETWORK_ERROR' || error.code === 'INVALID_RESPONSE' || error.status >= 500) {
          setUncertain(action)
          await checkCurrentState()
        } else if (action === 'refund') setAttempt(value => value + 1)
        else { setPreview({ status: 'idle' }); await checkCurrentState() }
      }
    } finally { pending.current = null; if (!controller.signal.aborted) setSaving('') }
  }

  function amounts(data) {
    return <dl className="order-form__summary">
      <dt>Dinero recibido</dt><dd>Bs {data.paid_amount}</dd>
      {permissions.includes('read:costs') && data.consumed_material_cost !== undefined && <><dt>Deducción por materiales consumidos</dt><dd>Bs {data.consumed_material_cost}</dd></>}
      <dt>Reembolsos anteriores</dt><dd>Bs {data.refunded_amount}</dd>
      <dt>Máximo reembolsable restante</dt><dd>Bs {data.maximum_refundable}</dd>
    </dl>
  }

  return <section className="order-reversals" aria-label="Cancelaciones y reembolsos">
    {notice && <p role="status">{notice}</p>}
    {error && <p className="management-form__error" role="alert">{error}</p>}
    {Object.entries(fields).map(([field, message]) => <p key={field} className="management-form__error">{field}: {message}</p>)}
    {uncertain && <div className="management-form__error" role="alert">
      <p>El resultado de la operación anterior no está confirmado. No se reenviará automáticamente.</p>
      <Button disabled={checking} onClick={checkCurrentState}>{checking ? 'Consultando estado…' : 'Consultar estado actualizado'}</Button>
      {checked && <><p>Revisa el estado del pedido, los reembolsos y el dinero devuelto antes de continuar.</p><Button onClick={() => { setUncertain(''); setChecked(false); setError(''); setPreview({ status: 'idle' }); setValues(previous => ({ ...previous, amount: '' })) }}>He revisado el estado</Button></>}
    </div>}
    {canCancel && <section aria-label="Cancelar pedido">
      <h3>Cancelar pedido</h3>
      {preview.status === 'loading' && <p role="status">Consultando consecuencias de cancelación…</p>}
      {preview.status === 'error' && <p role="alert">{preview.error}</p>}
      {preview.status !== 'success' && <Button disabled={Boolean(saving) || Boolean(uncertain) || preview.status === 'loading'} onClick={loadPreview}>{preview.status === 'error' ? 'Reintentar consulta de cancelación' : 'Consultar cancelación'}</Button>}
      {preview.status === 'success' && <div className="order-reversals__confirmation">
        <h4>Cancelar definitivamente el pedido #{order.id}</h4>
        <p>Estado actual: {preview.data.status}. {preview.data.manufacturing_started ? 'La fabricación ya comenzó.' : 'La fabricación no ha comenzado.'}</p>
        {amounts(preview.data)}
        <p>Unidades que se liberarán:</p>
        {preview.data.releasable_items.length === 0 ? <p>No quedan unidades reservadas utilizables.</p> : <ul>{preview.data.releasable_items.map(item => <li key={item.order_item_id}>{item.product_name}: {item.quantity}</li>)}</ul>}
        <p>La cancelación es definitiva. Los materiales consumidos no vuelven al inventario. Esta acción no devuelve dinero.</p>
        <div className="management-form__actions">
          <Button disabled={Boolean(saving) || Boolean(uncertain) || checking} onClick={() => execute('cancel')}>{saving === 'cancel' ? 'Cancelando…' : 'Confirmar cancelación definitiva'}</Button>
          <Button disabled={Boolean(saving)} onClick={() => setPreview({ status: 'idle' })}>Volver sin cancelar</Button>
        </div>
      </div>}
    </section>}
    {canRefund && <section aria-label="Reembolsos del pedido">
      <h3>Devolución de dinero</h3>
      {summary.status === 'loading' && <p role="status">Consultando importe reembolsable…</p>}
      {summary.status === 'error' && <p role="alert">{summary.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar resumen de reembolso</Button></p>}
      {summary.status === 'success' && <>
        {amounts(summary.data)}
        {summary.data.maximum_refundable === '0.00' ? <p>No hay importe disponible para nuevos reembolsos.</p> : <form className="management-form" aria-label="Registrar reembolso" noValidate onSubmit={event => { event.preventDefault(); execute('refund') }}>
          <p>Registra únicamente el dinero efectivamente devuelto. El máximo es un límite, no una devolución automática.</p>
          <label className="management-form__field">Importe a devolver (Bs)<input className="management-form__input" type="number" step="0.01" min="0.01" max={summary.data.maximum_refundable} value={values.amount} disabled={Boolean(saving) || Boolean(uncertain)} onChange={event => setValues(previous => ({ ...previous, amount: event.target.value }))} /></label>
          <label className="management-form__field">Método de devolución<select className="management-form__input" value={values.payment_method} disabled={Boolean(saving) || Boolean(uncertain)} onChange={event => setValues(previous => ({ ...previous, payment_method: event.target.value }))}><option value="CASH">Efectivo</option><option value="QR">QR</option></select></label>
          <Button type="submit" disabled={Boolean(saving) || Boolean(uncertain) || checking}>{saving === 'refund' ? 'Registrando reembolso…' : 'Registrar dinero devuelto'}</Button>
        </form>}
      </>}
    </section>}
  </section>
}
