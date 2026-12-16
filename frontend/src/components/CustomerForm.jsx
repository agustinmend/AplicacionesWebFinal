import { useEffect, useRef, useState } from 'react'
import Button from './Button'
import '../styles/ManagementForm.css'

export default function CustomerForm({ customer, onSave, onCancel }) {
  const [values, setValues] = useState({ full_name: customer?.full_name || '', phone: customer?.phone || '', email: customer?.email || '' })
  const [fields, setFields] = useState({})
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const pending = useRef(null)

  useEffect(() => () => pending.current?.abort(), [])

  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setSaving(true)
    setFields({})
    setError('')
    try {
      await onSave(values, controller.signal)
    } catch (error) {
      if (!controller.signal.aborted) {
        setFields(error.fields || {})
        setError(error.message || 'No se pudo guardar el cliente.')
      }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  return <form className="management-form" onSubmit={submit} noValidate aria-labelledby="customer-form-title">
    <h2 className="management-form__title" id="customer-form-title">{customer ? 'Editar cliente' : 'Registrar cliente'}</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    {[
      { name: 'full_name', label: 'Nombre completo', max: 150, type: 'text', autocomplete: 'name' },
      { name: 'phone', label: 'Teléfono', max: 20, type: 'tel', autocomplete: 'tel' },
      { name: 'email', label: 'Correo electrónico (opcional)', max: 255, type: 'email', autocomplete: 'email' },
    ].map(field => <div className="management-form__field" key={field.name}>
      <label className="management-form__label" htmlFor={`customer-${field.name}`}>{field.label}</label>
      <input className="management-form__input" id={`customer-${field.name}`} name={field.name} type={field.type}
        autoComplete={field.autocomplete} autoFocus={field.name === 'full_name'} maxLength={field.max} required={field.name !== 'email'} disabled={saving}
        value={values[field.name]} onChange={event => setValues(previous => ({ ...previous, [field.name]: event.target.value }))}
        aria-invalid={Boolean(fields[field.name])} aria-describedby={fields[field.name] ? `customer-${field.name}-error` : undefined} />
      {fields[field.name] && <span className="management-form__error" id={`customer-${field.name}-error`}>{fields[field.name]}</span>}
    </div>)}
    <div className="management-form__actions">
      <Button type="submit" disabled={saving}>{saving ? 'Guardando…' : 'Guardar cliente'}</Button>
      <Button onClick={onCancel} disabled={saving}>Cancelar</Button>
    </div>
  </form>
}
