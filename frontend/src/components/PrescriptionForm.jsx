import { useEffect, useRef, useState } from 'react'
import Button from './Button'
import CustomerPicker from './CustomerPicker'
import '../styles/ManagementForm.css'
import './PrescriptionForm.css'

export const eyeFields = [['sphere', 'Esfera'], ['cylinder', 'Cilindro'], ['axis', 'Eje'], ['addition', 'Adición'], ['pupillary_distance', 'Distancia pupilar']]
export const eyes = [['right', 'Ojo derecho'], ['left', 'Ojo izquierdo']]

export default function PrescriptionForm({ initialCustomer, branches, onSave, onCancel }) {
  const [customer, setCustomer] = useState(initialCustomer || null)
  const [values, setValues] = useState({ branch_id: '', origin: 'INTERNAL', prescribed_at: '', external_professional: '', ...Object.fromEntries(eyes.flatMap(([eye]) => eyeFields.map(([field]) => [`${eye}_${field}`, '']))) })
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const pending = useRef(null)
  useEffect(() => () => pending.current?.abort(), [])

  function change(field, value) { setValues(previous => ({ ...previous, [field]: value })) }
  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(true)
    setError('')
    setFields({})
    const body = { ...values, customer_id: customer?.id || '', external_professional: values.origin === 'EXTERNAL' ? values.external_professional.trim() || null : null }
    for (const [eye] of eyes) for (const [field] of eyeFields) body[`${eye}_${field}`] = values[`${eye}_${field}`].trim() || null
    try {
      await onSave(body, controller.signal)
    } catch (error) {
      if (!controller.signal.aborted) { setError(error.message || 'No se pudo registrar la prescripción.'); setFields(error.fields || {}) }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  return <form className="management-form prescription-form" onSubmit={submit} noValidate aria-labelledby="prescription-form-title" aria-busy={saving}>
    <h2 id="prescription-form-title" className="management-form__title">Registrar prescripción</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    <CustomerPicker label="Cliente de la prescripción" customer={customer} onChange={setCustomer} disabled={saving} />
    {fields.customer_id && <p className="management-form__error">{fields.customer_id}</p>}
    <label className="management-form__field">Sucursal del registro
      <select className="management-form__input" disabled={saving} value={values.branch_id} onChange={event => change('branch_id', event.target.value)} aria-invalid={Boolean(fields.branch_id)}>
        <option value="">Selecciona una sucursal</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}
      </select>{fields.branch_id && <span className="management-form__error">{fields.branch_id}</span>}
    </label>
    <label className="management-form__field">Origen de la prescripción
      <select className="management-form__input" disabled={saving} value={values.origin} onChange={event => change('origin', event.target.value)}><option value="INTERNAL">Interna</option><option value="EXTERNAL">Externa</option></select>
      {fields.origin && <span className="management-form__error">{fields.origin}</span>}
    </label>
    {values.origin === 'EXTERNAL' && <label className="management-form__field">Profesional externo (opcional)
      <input className="management-form__input" maxLength={150} disabled={saving} value={values.external_professional} onChange={event => change('external_professional', event.target.value)} />
      {fields.external_professional && <span className="management-form__error">{fields.external_professional}</span>}
    </label>}
    <label className="management-form__field">Fecha de prescripción
      <input className="management-form__input" type="date" disabled={saving} value={values.prescribed_at} onChange={event => change('prescribed_at', event.target.value)} aria-invalid={Boolean(fields.prescribed_at)} />
      {fields.prescribed_at && <span className="management-form__error">{fields.prescribed_at}</span>}
    </label>
    <p>Introduce al menos una medición. Los campos vacíos se guardan sin dato.</p>
    {fields.measurements && <p className="management-form__error">{fields.measurements}</p>}
    <div className="prescription-form__eyes">{eyes.map(([eye, eyeLabel]) => <fieldset className="prescription-form__eye" key={eye} disabled={saving}>
      <legend>{eyeLabel}</legend>{eyeFields.map(([field, label]) => <label className="management-form__field" key={field}>{label}
        <input className="management-form__input" type="number" step={field === 'axis' ? '1' : '0.01'} min={field === 'axis' ? '0' : field === 'pupillary_distance' ? '0.01' : undefined} max={field === 'axis' ? '180' : undefined} value={values[`${eye}_${field}`]} onChange={event => change(`${eye}_${field}`, event.target.value)} aria-invalid={Boolean(fields[`${eye}_${field}`])} />
        {fields[`${eye}_${field}`] && <span className="management-form__error">{fields[`${eye}_${field}`]}</span>}
      </label>)}</fieldset>)}</div>
    <div className="management-form__actions"><Button type="submit" disabled={saving}>{saving ? 'Guardando…' : 'Guardar prescripción'}</Button><Button disabled={saving} onClick={onCancel}>Cancelar</Button></div>
  </form>
}
