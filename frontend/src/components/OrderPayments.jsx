import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import { formatDateTime } from '../utils/dates'
import { formatCents, toCents } from '../utils/money'
import Button from './Button'
import Pagination from './Pagination'
import '../styles/ManagementForm.css'
import './OrderPayments.css'

export default function OrderPayments({ order, onUpdated }) {
  const { permissions, getAccessToken } = useSession()
  const canRead = permissions.includes('read:payments')
  const canPay = permissions.includes('create:payments') && ['REGISTERED', 'CONFIRMED', 'IN_MANUFACTURING', 'READY'].includes(order.status) && toCents(order.pending_amount || '0') > 0n
  const [history, setHistory] = useState({ status: 'loading', items: [], pagination: null, error: '' })
  const [page, setPage] = useState(1)
  const [attempt, setAttempt] = useState(0)
  const [values, setValues] = useState({ CASH: '', QR: '' })
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const [uncertain, setUncertain] = useState(false)
  const [checked, setChecked] = useState(false)
  const [checking, setChecking] = useState(false)
  const [notice, setNotice] = useState('')
  const pending = useRef(null)
  const refresh = useRef(null)
  useEffect(() => () => { pending.current?.abort(); refresh.current?.abort() }, [])
  useEffect(() => {
    if (!canRead) return
    const controller = new AbortController()
    setHistory(previous => ({ ...previous, status: 'loading', error: '' }))
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getPayments(order.id, { page, limit: 20 }, token, controller.signal)
        if (!controller.signal.aborted) setHistory({ ...data, status: 'success', error: '' })
      } catch (error) { if (!controller.signal.aborted) setHistory(previous => ({ ...previous, status: 'error', error: error.message })) }
    }
    load()
    return () => controller.abort()
  }, [order.id, order.paid_amount, order.refunded_amount, canRead, page, attempt, getAccessToken])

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
      if (!controller.signal.aborted) { onUpdated(updated); setChecked(true) }
    } catch (error) { if (!controller.signal.aborted) setError(`No se pudo consultar el estado: ${error.message}`) }
    finally { refresh.current = null; if (!controller.signal.aborted) { setChecking(false); setAttempt(value => value + 1) } }
  }
  async function submit(event) {
    event.preventDefault()
    if (pending.current || uncertain) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(true)
    setError('')
    setFields({})
    setNotice('')
    const body = { payments: Object.entries(values).filter(([, value]) => value.trim() !== '').map(([payment_method, amount]) => ({ payment_method, amount })) }
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const result = await flaskApi.registerPayments(order.id, body, token, controller.signal)
      if (!controller.signal.aborted) {
        onUpdated({ ...order, ...result.order })
        setValues({ CASH: '', QR: '' })
        setNotice('Pago registrado.')
        await checkCurrentState()
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message)
        setFields(error.fields || {})
        if (error.code === 'NETWORK_ERROR' || error.code === 'INVALID_RESPONSE' || error.status >= 500) {
          setUncertain(true)
          await checkCurrentState()
        }
      }
    } finally { pending.current = null; if (!controller.signal.aborted) setSaving(false) }
  }
  const cash = toCents(values.CASH)
  const qr = toCents(values.QR)
  const total = cash !== null && qr !== null ? cash + qr : null
  const balance = toCents(order.pending_amount || '0')
  return <section className="order-payments" aria-label="Pagos del pedido">
    {notice && <p role="status">{notice}</p>}
    {error && <p className="management-form__error" role="alert">{error}</p>}
    {Object.entries(fields).map(([field, message]) => <p key={field} className="management-form__error">{field}: {message}</p>)}
    {uncertain && <div role="alert" className="management-form__error">
      <p>El resultado del pago anterior no está confirmado. No se reenviará automáticamente.</p>
      <Button disabled={checking} onClick={checkCurrentState}>{checking ? 'Consultando estado…' : 'Consultar estado actualizado'}</Button>
      {checked && <><p>Estado consultado. Revisa el saldo, el historial disponible y el dinero recibido antes de registrar otro pago.</p><Button onClick={() => { setUncertain(false); setChecked(false); setError(''); setValues({ CASH: '', QR: '' }) }}>He revisado el estado</Button></>}
    </div>}
    {canPay && <form className="management-form" aria-label="Registrar pago" onSubmit={submit} noValidate>
      <h3>Registrar dinero recibido</h3><p>Saldo pendiente: Bs {order.pending_amount}</p>
      <p>Los pagos QR deben haberse comprobado externamente antes de registrarlos.</p>
      {[['CASH', 'Efectivo (Bs)'], ['QR', 'QR (Bs)']].map(([method, label]) => <label className="management-form__field" key={method}>{label}<input className="management-form__input" type="number" step="0.01" min="0.01" disabled={saving || uncertain} value={values[method]} onChange={event => setValues(previous => ({ ...previous, [method]: event.target.value }))} /></label>)}
      {total !== null && balance !== null ? <><p>Total a registrar: Bs {formatCents(total)}</p><p>{total <= balance ? `Saldo después del pago propuesto: Bs ${formatCents(balance - total)}` : 'El importe propuesto supera el saldo pendiente.'}</p></> : <p>Usa importes con hasta dos decimales para ver el resumen.</p>}
      <Button type="submit" disabled={saving || uncertain || checking}>{saving ? 'Registrando…' : 'Registrar pago recibido'}</Button>
    </form>}
    {canRead && <section aria-label="Historial de pagos"><h3>Historial de pagos</h3>
      {history.status === 'loading' && <p role="status">Cargando pagos…</p>}
      {history.status === 'error' && <p role="alert">{history.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar historial</Button></p>}
      {history.status === 'success' && <>{history.items.length === 0 ? <p>No hay pagos registrados.</p> : <div className="management-page__table-container"><table className="management-page__table"><thead><tr><th scope="col">Fecha</th><th scope="col">Transacción</th><th scope="col">Método</th><th scope="col">Importe</th></tr></thead><tbody>{history.items.map(payment => <tr key={payment.id}><td>{formatDateTime(payment.created_at)}</td><td><span className={`order-payments__type order-payments__type--${payment.transaction_type === 'REFUND' ? 'refund' : 'payment'}`}>{payment.transaction_type === 'REFUND' ? 'Reembolso' : 'Pago'}</span></td><td>{payment.payment_method === 'CASH' ? 'Efectivo' : 'QR'}</td><td>Bs {payment.amount}</td></tr>)}</tbody></table></div>}<Pagination page={page} pagination={history.pagination} noun="pagos" onChange={setPage} /></>}
    </section>}
  </section>
}
