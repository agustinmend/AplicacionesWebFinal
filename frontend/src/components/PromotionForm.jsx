import { useEffect, useRef, useState } from 'react'
import Button from './Button'
import { fromDateTimeInput, toDateTimeInput } from '../utils/dates'
import '../styles/ManagementForm.css'

export default function PromotionForm({ promotion, onSave, onCancel }) {
  const [values, setValues] = useState({
    name: promotion?.name || '', description: promotion?.description || '', discount_type: promotion?.discount_type || 'PERCENTAGE',
    discount_value: promotion?.discount_value || '', starts_at: toDateTimeInput(promotion?.starts_at),
    ends_at: toDateTimeInput(promotion?.ends_at), is_active: promotion?.is_active ?? true,
  })
  const [error, setError] = useState('')
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const pending = useRef(null)

  useEffect(() => () => pending.current?.abort(), [])

  function change(field, value) {
    setValues(previous => ({ ...previous, [field]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(true)
    setError('')
    setFields({})
    const body = { ...values }
    for (const field of ['starts_at', 'ends_at']) {
      const original = promotion?.[field]
      body[field] = original && values[field] === toDateTimeInput(original) ? original : fromDateTimeInput(values[field])
    }
    try {
      await onSave(body, controller.signal)
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message || 'No se pudo guardar la promoción.')
        setFields(error.fields || {})
      }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  return <form className="management-form" onSubmit={submit} noValidate aria-labelledby="promotion-form-title">
    <h2 className="management-form__title" id="promotion-form-title">{promotion ? 'Editar promoción' : 'Registrar promoción'}</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    <div className="management-form__field">
      <label htmlFor="promotion-name">Nombre</label>
      <input className="management-form__input" id="promotion-name" maxLength={150} autoFocus disabled={saving} value={values.name} onChange={event => change('name', event.target.value)} aria-invalid={Boolean(fields.name)} />
      {fields.name && <span className="management-form__error">{fields.name}</span>}
    </div>
    <div className="management-form__field">
      <label htmlFor="promotion-description">Descripción y condiciones informativas</label>
      <textarea className="management-form__input" id="promotion-description" disabled={saving} value={values.description} onChange={event => change('description', event.target.value)} aria-invalid={Boolean(fields.description)} />
      {fields.description && <span className="management-form__error">{fields.description}</span>}
    </div>
    <div className="management-form__field">
      <label htmlFor="promotion-type">Tipo de descuento</label>
      <select className="management-form__input" id="promotion-type" disabled={saving} value={values.discount_type} onChange={event => change('discount_type', event.target.value)} aria-invalid={Boolean(fields.discount_type)}>
        <option value="PERCENTAGE">Porcentaje</option><option value="FIXED">Importe fijo</option>
      </select>
      {fields.discount_type && <span className="management-form__error">{fields.discount_type}</span>}
    </div>
    <div className="management-form__field">
      <label htmlFor="promotion-value">{values.discount_type === 'PERCENTAGE' ? 'Porcentaje de descuento (%)' : 'Descuento fijo (Bs)'}</label>
      <input className="management-form__input" id="promotion-value" type="number" min="0.01" step="0.01" disabled={saving} value={values.discount_value} onChange={event => change('discount_value', event.target.value)} aria-invalid={Boolean(fields.discount_value)} />
      {fields.discount_value && <span className="management-form__error">{fields.discount_value}</span>}
    </div>
    {[['starts_at', 'Inicio (hora de Bolivia)'], ['ends_at', 'Fin (hora de Bolivia)']].map(([field, label]) => <div className="management-form__field" key={field}>
      <label htmlFor={`promotion-${field}`}>{label}</label>
      <input className="management-form__input" id={`promotion-${field}`} type="datetime-local" step="1" disabled={saving} value={values[field]} onChange={event => change(field, event.target.value)} aria-invalid={Boolean(fields[field])} />
      {fields[field] && <span className="management-form__error">{fields[field]}</span>}
    </div>)}
    <div className="management-form__field"><label>
      <input type="checkbox" disabled={saving} checked={values.is_active} onChange={event => change('is_active', event.target.checked)} /> Promoción habilitada
    </label></div>
    {fields.is_active && <p className="management-form__error">{fields.is_active}</p>}
    <div className="management-form__actions">
      <Button type="submit" disabled={saving}>{saving ? 'Guardando…' : 'Guardar promoción'}</Button>
      <Button disabled={saving} onClick={onCancel}>Cancelar</Button>
    </div>
  </form>
}
