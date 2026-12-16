import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import { toCents } from '../utils/money'
import Button from './Button'
import '../styles/ManagementForm.css'
import './OrderWorkflow.css'

export default function OrderWorkflow({ order, onUpdated }) {
  const { permissions, getAccessToken } = useSession()
  const [action, setAction] = useState(null)
  const [cost, setCost] = useState('')
  const [consumptions, setConsumptions] = useState({})
  const [busy, setBusy] = useState(false)
  const [needsRefresh, setNeedsRefresh] = useState(false)
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [notice, setNotice] = useState('')
  const pending = useRef(null)
  const refresh = useRef(null)
  useEffect(() => () => { pending.current?.abort(); refresh.current?.abort() }, [])
  useEffect(() => setAction(null), [order.status])
  const paid = toCents(order.net_paid_amount || '0')
  const deposit = toCents(order.minimum_deposit || '0')
  const pendingAmount = toCents(order.pending_amount || '0')
  const manufacture = permissions.includes('manufacture:orders')
  const deliver = permissions.includes('deliver:orders')
  const canStart = manufacture && order.order_type === 'CUSTOM' && order.status === 'CONFIRMED' && paid >= deposit
  const canComplete = manufacture && order.order_type === 'CUSTOM' && order.status === 'IN_MANUFACTURING'
  const deliveryState = order.order_type === 'CUSTOM' ? order.status === 'READY' : ['REGISTERED', 'CONFIRMED'].includes(order.status)
  const canDeliver = deliver && deliveryState && pendingAmount === 0n

  function open(mode) {
    setAction(mode)
    setCost(order.manufacturing_cost ?? '')
    setConsumptions({})
    setError('')
    setFields({})
    setNotice('')
  }
  async function checkState() {
    if (refresh.current) return
    const controller = new AbortController()
    refresh.current = controller
    setChecking(true)
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const updated = await flaskApi.getOrder(order.id, token, controller.signal)
      if (!controller.signal.aborted) { onUpdated(updated); setNeedsRefresh(false); setAction(null); setNotice('Estado actualizado. Revisa el pedido antes de ejecutar otra operación.') }
    } catch (error) { if (!controller.signal.aborted) setError(error.message) }
    finally { refresh.current = null; if (!controller.signal.aborted) setChecking(false) }
  }
  async function submit(event) {
    event.preventDefault()
    if (pending.current || needsRefresh) return
    const controller = new AbortController()
    pending.current = controller
    setBusy(true)
    setError('')
    setFields({})
    const body = cost.trim() === '' ? {} : { manufacturing_cost: cost }
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      let updated
      if (action === 'start') {
        body.consumptions = Object.entries(consumptions).filter(([, quantity]) => quantity.trim() !== '' && quantity !== '0').map(([order_item_id, quantity]) => ({ order_item_id, quantity }))
        updated = await flaskApi.startManufacturing(order.id, body, token, controller.signal)
      } else if (action === 'complete') updated = await flaskApi.completeManufacturing(order.id, body, token, controller.signal)
      else updated = await flaskApi.deliverOrder(order.id, token, controller.signal)
      if (!controller.signal.aborted) { onUpdated(updated); setAction(null); setNotice('Operación registrada.') }
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message)
        setFields(error.fields || {})
        if (error.code === 'NETWORK_ERROR' || error.code === 'INVALID_RESPONSE' || error.status >= 500) { setNeedsRefresh(true); await checkState() }
      }
    } finally { pending.current = null; if (!controller.signal.aborted) setBusy(false) }
  }
  if (!manufacture && !deliver) return null
  return <section className="order-workflow" aria-label="Fabricación y entrega">
    {notice && <p role="status">{notice}</p>}
    {error && <p role="alert" className="management-form__error">{error}</p>}
    {Object.entries(fields).map(([field, message]) => <p key={field} className="management-form__error">{field}: {message}</p>)}
    {needsRefresh && <p role="alert">El resultado no está confirmado. Consulta el estado antes de repetir una operación. <Button disabled={checking} onClick={checkState}>Consultar estado del pedido</Button></p>}
    {manufacture && order.order_type === 'CUSTOM' && order.status === 'REGISTERED' && <p>Completa el anticipo mínimo para habilitar fabricación.</p>}
    {deliver && order.order_type === 'CUSTOM' && ['REGISTERED', 'CONFIRMED', 'IN_MANUFACTURING'].includes(order.status) && <p>El pedido personalizado debe estar listo antes de entregarse.</p>}
    {deliver && pendingAmount > 0n && <p>Falta completar el pago para entregar o finalizar la venta.</p>}
    <div className="management-form__actions">
      {canStart && <Button disabled={busy || needsRefresh || Boolean(action)} onClick={() => open('start')}>Iniciar fabricación</Button>}
      {canComplete && <Button disabled={busy || needsRefresh || Boolean(action)} onClick={() => open('complete')}>Finalizar fabricación</Button>}
      {canDeliver && <Button disabled={busy || needsRefresh || Boolean(action)} onClick={() => open('deliver')}>{order.order_type === 'DIRECT' ? 'Finalizar venta directa' : 'Entregar pedido'}</Button>}
    </div>
    {action && <form className="management-form" aria-label="Confirmar operación del pedido" onSubmit={submit} noValidate>
      <h3>Confirmar {action === 'start' ? 'inicio de fabricación' : action === 'complete' ? 'finalización de fabricación' : 'entrega'}</h3>
      {action !== 'deliver' && <label className="management-form__field">Costo externo total de fabricación (Bs)<input className="management-form__input" type="number" step="0.01" min="0" disabled={busy} value={cost} onChange={event => setCost(event.target.value)} /></label>}
      {action !== 'deliver' && <p>Registra solo gastos externos no incluidos en el costo de los productos. El importe sustituye al total anterior.</p>}
      {action === 'start' && <fieldset className="order-workflow__materials" disabled={busy}><legend>Materiales que se consumirán ahora</legend><p>Selecciona las cantidades realmente utilizadas. Lo que dejes en cero permanecerá reservado hasta la entrega.</p>
        {order.items.filter(item => item.quantity > 0 && item.tracks_stock).map(item => <label className="management-form__field" key={item.id}>Unidades del detalle #{item.id}: {item.product_name} (reservadas: {item.reserved_quantity})<input className="management-form__input" type="number" min="0" max={item.reserved_quantity} step="1" value={consumptions[item.id] || ''} onChange={event => setConsumptions(previous => ({ ...previous, [item.id]: event.target.value }))} /></label>)}
      </fieldset>}
      {action === 'deliver' && <p>Confirma la entrega. Se registrará su fecha y la salida de unidades aún reservadas; los materiales ya consumidos no se descontarán nuevamente.</p>}
      <div className="management-form__actions"><Button type="submit" disabled={busy || needsRefresh}>{busy ? 'Registrando operación…' : 'Confirmar operación'}</Button><Button disabled={busy} onClick={() => setAction(null)}>Volver al pedido</Button></div>
    </form>}
  </section>
}
