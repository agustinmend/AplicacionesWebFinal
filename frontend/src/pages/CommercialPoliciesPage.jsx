import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from '../components/Button'
import '../styles/ManagementPage.css'
import '../styles/ManagementForm.css'

const policyFields = [
  ['default_markup_percentage', 'Porcentaje de ganancia predeterminado (%)'],
  ['receptionist_sale_limit', 'Límite exclusivo de venta de recepción (Bs)'],
  ['receptionist_max_discount', 'Descuento máximo de recepción (Bs)'],
  ['minimum_deposit_percentage', 'Anticipo mínimo (%)'],
]

export default function CommercialPoliciesPage() {
  const { permissions, getAccessToken } = useSession()
  const canUpdate = permissions.includes('update:policies')
  const [policy, setPolicy] = useState(null)
  const [values, setValues] = useState({})
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [notice, setNotice] = useState('')
  const [attempt, setAttempt] = useState(0)
  const pending = useRef(null)

  useEffect(() => () => pending.current?.abort(), [])
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setStatus('loading')
      setError('')
      try {
        const token = await getAccessToken()
        if (controller.signal.aborted) return
        const data = await flaskApi.getPolicies(token, controller.signal)
        if (!controller.signal.aborted) { setPolicy(data); setValues(data); setStatus('success') }
      } catch (error) {
        if (!controller.signal.aborted) { setError(error.message || 'No se pudo consultar la configuración.'); setStatus('error') }
      }
    }
    load()
    return () => controller.abort()
  }, [attempt, getAccessToken])

  async function submit(event) {
    event.preventDefault()
    if (pending.current || !canUpdate) return
    const controller = new AbortController()
    pending.current = controller
    setStatus('saving')
    setError('')
    setNotice('')
    setFields({})
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const body = Object.fromEntries(policyFields.map(([name]) => [name, values[name]]))
      const data = await flaskApi.updatePolicies(body, token, controller.signal)
      if (!controller.signal.aborted) { setPolicy(data); setValues(data); setNotice('Políticas comerciales actualizadas.') }
    } catch (error) {
      if (!controller.signal.aborted) { setError(error.message || 'No se pudo guardar la configuración.'); setFields(error.fields || {}) }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setStatus('success')
    }
  }

  return <main className="management-page">
    <header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Configuración</p><h1>Políticas comerciales</h1><p className="management-page__description">Parámetros compartidos de precios, descuentos y anticipos.</p></div></header>
    {status === 'loading' && <p role="status">Cargando políticas comerciales…</p>}
    {error && <p className="management-form__error" role="alert">{error}</p>}
    {status === 'error' && <Button onClick={() => setAttempt(previous => previous + 1)}>Reintentar consulta</Button>}
    {notice && <p className="management-page__notice" role="status">{notice}</p>}
    {policy && <form className="management-form" onSubmit={submit} noValidate>
      {policyFields.map(([name, label]) => <div className="management-form__field" key={name}>
        <label htmlFor={`policy-${name}`}>{label}</label>
        <input className="management-form__input" id={`policy-${name}`} type="number" step="0.01" disabled={!canUpdate || status === 'saving'}
          value={values[name]} onChange={event => setValues(previous => ({ ...previous, [name]: event.target.value }))} aria-invalid={Boolean(fields[name])} />
        {fields[name] && <span className="management-form__error">{fields[name]}</span>}
      </div>)}
      {canUpdate && <Button type="submit" disabled={status === 'saving'}>{status === 'saving' ? 'Guardando…' : 'Guardar políticas'}</Button>}
      <p>Última actualización: {new Date(policy.updated_at).toLocaleString()}</p>
      <p>{policy.updated_by_id ? `Responsable: usuario ${policy.updated_by_id}` : 'Configuración inicial'}</p>
    </form>}
  </main>
}
