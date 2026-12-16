import { useEffect, useRef, useState } from 'react'
import { djangoApi } from '../api/django'
import { useSession } from '../auth/SessionProvider'
import { formatDateTime, toDateTimeInput } from '../utils/dates'
import Button from '../components/Button'
import CashSummary from '../components/CashSummary'
import CashHistory from '../components/CashHistory'
import '../styles/ManagementPage.css'
import '../styles/ManagementForm.css'
import './CashPage.css'

export default function CashPage() {
  const { permissions, getAccessToken } = useSession()
  const today = toDateTimeInput(new Date().toISOString()).slice(0, 10)
  const [branches, setBranches] = useState({ status: 'loading', items: [] })
  const [branchId, setBranchId] = useState('')
  const [day, setDay] = useState(today)
  const [values, setValues] = useState({ opening_amount: '0.00', counted_amount: '', observations: '' })
  const [expense, setExpense] = useState({ amount: '', description: '' })
  const [summary, setSummary] = useState({ status: 'idle' })
  const [detail, setDetail] = useState(null)
  const [version, setVersion] = useState(0)
  const [attempt, setAttempt] = useState(0)
  const [confirmation, setConfirmation] = useState(false)
  const [saving, setSaving] = useState('')
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [notice, setNotice] = useState('')
  const [uncertain, setUncertain] = useState('')
  const [checked, setChecked] = useState(false)
  const [checking, setChecking] = useState(false)
  const [recentExpenses, setRecentExpenses] = useState([])
  const pending = useRef(null)
  const detailRequest = useRef(null)
  const refresh = useRef(null)
  const summaryKey = JSON.stringify([branchId, day, values.opening_amount, values.counted_amount])
  useEffect(() => () => { pending.current?.abort(); detailRequest.current?.abort(); refresh.current?.abort() }, [])
  useEffect(() => { setConfirmation(false) }, [summaryKey])
  useEffect(() => {
    const controller = new AbortController()
    setBranches(previous => ({ ...previous, status: 'loading' }))
    async function load() {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await djangoApi.getCashMovements({ starts_on: today, ends_on: today, limit: 1 }, token, controller.signal)
        if (!controller.signal.aborted) setBranches({ status: 'success', items: data.branches })
      } catch (error) { if (!controller.signal.aborted) setBranches({ status: 'error', items: [], error: error.message }) }
    }
    load()
    return () => controller.abort()
  }, [attempt, today, getAccessToken])
  useEffect(() => {
    if (!branchId) { setSummary({ status: 'idle' }); return }
    const controller = new AbortController()
    setSummary({ status: 'loading' })
    const timeout = setTimeout(async () => {
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const params = { branch_id: branchId, date: day, opening_amount: values.opening_amount, ...(values.counted_amount !== '' ? { counted_amount: values.counted_amount } : {}) }
        const data = await djangoApi.getCashSummary(params, token, controller.signal)
        if (!controller.signal.aborted) setSummary({ status: 'success', data, key: summaryKey })
      } catch (error) { if (!controller.signal.aborted) setSummary({ status: 'error', error: error.message }) }
    }, 300)
    return () => { clearTimeout(timeout); controller.abort() }
  }, [branchId, day, values.opening_amount, values.counted_amount, summaryKey, version, attempt, getAccessToken])

  async function loadClosing(id) {
    detailRequest.current?.abort()
    const controller = new AbortController()
    detailRequest.current = controller
    setDetail({ status: 'loading', id })
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const data = await djangoApi.getCashClosing(id, token, controller.signal)
      if (!controller.signal.aborted) setDetail({ status: 'success', data, id })
    } catch (error) { if (!controller.signal.aborted) setDetail({ status: 'error', error: error.message, id }) }
  }

  async function checkCurrentState(action = uncertain) {
    if (refresh.current) return
    const controller = new AbortController()
    refresh.current = controller
    setChecking(true)
    setChecked(false)
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      if (action === 'expense') {
        const data = await djangoApi.getCashExpenses({ branch_id: branchId, starts_on: today, ends_on: today, limit: 20 }, token, controller.signal)
        if (controller.signal.aborted) return
        setRecentExpenses(data.items)
      } else {
        const data = await djangoApi.getCashSummary({ branch_id: branchId, date: day, opening_amount: values.opening_amount, counted_amount: values.counted_amount }, token, controller.signal)
        if (controller.signal.aborted) return
        setSummary({ status: 'success', data, key: summaryKey })
      }
      setChecked(true)
      setVersion(value => value + 1)
    } catch (error) { if (!controller.signal.aborted) setError(`No se pudo consultar el estado: ${error.message}`) }
    finally { refresh.current = null; if (!controller.signal.aborted) setChecking(false) }
  }

  async function execute(action) {
    if (pending.current || uncertain || !branchId) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(action)
    setError('')
    setFields({})
    setNotice('')
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const data = action === 'expense'
        ? await djangoApi.registerCashExpense({ branch_id: branchId, ...expense }, token, controller.signal)
        : await djangoApi.registerCashClosing({ branch_id: branchId, closing_date: day, ...values }, token, controller.signal)
      if (controller.signal.aborted) return
      setVersion(value => value + 1)
      setConfirmation(false)
      if (action === 'expense') { setExpense({ amount: '', description: '' }); setNotice('Egreso registrado con la fecha actual.') }
      else { setNotice('Cierre registrado. Sus importes quedarán conservados.'); await loadClosing(data.id) }
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message)
        setFields(error.fields || {})
        if (error.code === 'NETWORK_ERROR' || error.code === 'INVALID_RESPONSE' || error.status >= 500) {
          setUncertain(action)
          await checkCurrentState(action)
        } else if (action === 'closing') { setConfirmation(false); setVersion(value => value + 1) }
      }
    } finally { pending.current = null; if (!controller.signal.aborted) setSaving('') }
  }

  const busy = Boolean(saving) || Boolean(uncertain)
  const ready = summary.status === 'success' && summary.key === summaryKey
  return <main className="management-page cash-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Control diario</p><h1>Gestión y cierre de caja</h1></div></header>
    <p>Jornadas según la hora de Bolivia. Los cierres históricos no bloquean operaciones posteriores.</p>
    {notice && <p role="status">{notice}</p>}
    {error && <p role="alert" className="management-form__error">{error}</p>}
    {Object.entries(fields).map(([field, message]) => <p className="management-form__error" key={field}>{field}: {message}</p>)}
    {branches.status === 'loading' && <p role="status">Cargando sucursales de caja…</p>}
    {branches.status === 'error' && <p role="alert">{branches.error} <Button onClick={() => setAttempt(value => value + 1)}>Reintentar sucursales</Button></p>}
    {branches.status === 'success' && branches.items.length === 0 && <p>No hay sucursales disponibles.</p>}
    <div className="management-page__filters">
      <label className="management-page__filter">Sucursal de caja<select className="management-page__input" disabled={busy} value={branchId} onChange={event => setBranchId(event.target.value)}><option value="">Selecciona una sucursal</option>{branches.items.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}</select></label>
      <label className="management-page__filter">Jornada de caja<input className="management-page__input" type="date" max={today} value={day} disabled={busy} onChange={event => setDay(event.target.value)} /></label>
    </div>
    {!branchId && <p>Selecciona una sucursal para consultar el resumen y registrar operaciones.</p>}
    {uncertain && <section className="management-form__error" aria-label="Revisión de operación desconocida">
      <p role="alert">El resultado anterior no está confirmado. No se reenviará automáticamente.</p>
      <Button disabled={checking} onClick={() => checkCurrentState()}>{checking ? 'Consultando estado…' : 'Consultar estado actualizado'}</Button>
      {checked && <><p>Revisa los registros y el efectivo antes de continuar.</p>{recentExpenses.map(item => <p key={item.id}>Egreso #{item.id}: {item.description} · Bs {item.amount} · {formatDateTime(item.created_at)}</p>)}<Button onClick={() => { if (uncertain === 'expense') setExpense({ amount: '', description: '' }); setUncertain(''); setChecked(false); setError(''); setRecentExpenses([]); setConfirmation(false) }}>He revisado los registros</Button></>}
    </section>}
    {branchId && <section aria-label="Jornada seleccionada">
      <div className="cash-page__closing-fields">
        {[['opening_amount', 'Efectivo inicial (Bs)'], ['counted_amount', 'Efectivo contado (Bs)']].map(([field, label]) => <label className="management-form__field" key={field}>{label}<input className="management-form__input" type="number" min="0" step="0.01" value={values[field]} disabled={busy} onChange={event => setValues(previous => ({ ...previous, [field]: event.target.value }))} /></label>)}
      </div>
      {summary.status === 'loading' && <p role="status">Calculando resumen de caja…</p>}
      {summary.status === 'error' && <p role="alert">{summary.error} <Button onClick={() => setVersion(value => value + 1)}>Reintentar resumen</Button></p>}
      {ready && <><CashSummary data={summary.data} />
        {summary.data.movements_changed && <p role="alert">Hay movimientos posteriores al cierre. El cierre guardado conserva sus importes originales.</p>}
        {summary.data.closing && <><p>Esta sucursal y jornada ya tienen un cierre. No se puede editar ni reabrir.</p><CashSummary data={summary.data.closing} title="Cierre histórico de la jornada" /><p>Responsable: {summary.data.closing.closed_by_name} · Observaciones: {summary.data.closing.observations || 'Sin observaciones'}</p></>}
      </>}
      {permissions.includes('create:cash-closings') && ready && !summary.data.closing && <form className="management-form" aria-label="Cerrar jornada" noValidate onSubmit={event => { event.preventDefault(); setConfirmation(true) }}>
        <label className="management-form__field">Observaciones del cierre<textarea className="management-form__input" disabled={busy} value={values.observations} onChange={event => setValues(previous => ({ ...previous, observations: event.target.value }))} /></label>
        <Button type="submit" disabled={busy || values.counted_amount === ''}>Revisar cierre</Button>
        {confirmation && <div className="cash-page__confirmation"><p>Confirma el cierre de {branches.items.find(branch => String(branch.id) === String(branchId))?.name} para {day}. Se conservarán los importes calculados por el servidor, aunque exista faltante o sobrante.</p><Button disabled={busy} onClick={() => execute('closing')}>{saving === 'closing' ? 'Registrando cierre…' : 'Confirmar cierre definitivo'}</Button><Button disabled={busy} onClick={() => setConfirmation(false)}>Volver sin cerrar</Button></div>}
      </form>}
      {permissions.includes('create:cash-expenses') && <form className="management-form" aria-label="Registrar egreso" noValidate onSubmit={event => { event.preventDefault(); execute('expense') }}>
        <h2>Registrar egreso de efectivo</h2><p>Se registrará en la sucursal seleccionada con la fecha actual, incluso si estás consultando otra jornada.</p>
        <label className="management-form__field">Importe del egreso (Bs)<input className="management-form__input" type="number" min="0.01" step="0.01" value={expense.amount} disabled={busy} onChange={event => setExpense(previous => ({ ...previous, amount: event.target.value }))} /></label>
        <label className="management-form__field">Descripción del egreso<textarea className="management-form__input" value={expense.description} disabled={busy} onChange={event => setExpense(previous => ({ ...previous, description: event.target.value }))} /></label>
        <Button type="submit" disabled={busy}>{saving === 'expense' ? 'Registrando egreso…' : 'Registrar egreso'}</Button>
      </form>}
    </section>}
    <CashHistory branchId={branchId} day={day} version={version} onSelectClosing={loadClosing} />
    {detail && <section aria-label="Detalle de cierre">
      {detail.status === 'loading' && <p role="status">Cargando cierre…</p>}
      {detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => loadClosing(detail.id)}>Reintentar detalle de cierre</Button></p>}
      {detail.status === 'success' && <><h2>Cierre #{detail.data.id} · {detail.data.branch_name} · {detail.data.closing_date}</h2><CashSummary data={detail.data} title="Importes históricos del cierre" /><p>Responsable: {detail.data.closed_by_name} · Registrado: {formatDateTime(detail.data.created_at)}</p><p>Observaciones: {detail.data.observations || 'Sin observaciones'}</p>{detail.data.movements_changed && <><p role="alert">Los movimientos actuales difieren del cierre histórico.</p><CashSummary data={detail.data.current_summary} title="Movimientos actuales de esa jornada" /></>}</>}
      <Button onClick={() => { detailRequest.current?.abort(); setDetail(null) }}>Cerrar detalle de caja</Button>
    </section>}
  </main>
}
