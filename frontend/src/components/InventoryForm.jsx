import { useEffect, useRef, useState } from 'react'
import Button from './Button'
import ProductPicker from './ProductPicker'
import '../styles/ManagementForm.css'

const titles = { entry: 'Registrar entrada', adjustment: 'Registrar defecto o pérdida', minimum: 'Configurar stock mínimo' }

export default function InventoryForm({ mode, inventory, branches, onSave, onCancel }) {
  const [values, setValues] = useState({ product_id: inventory?.product_id || '', branch_id: inventory?.branch_id || '',
    quantity: '', defective_quantity: '0', unit_cost: '', movement_type: 'DEFECT', reason: '', minimum_stock: String(inventory?.minimum_stock ?? 0) })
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
    const body = { product_id: values.product_id, branch_id: values.branch_id }
    if (mode === 'entry') Object.assign(body, { quantity: values.quantity, defective_quantity: values.defective_quantity, unit_cost: values.unit_cost })
    if (mode === 'adjustment') Object.assign(body, { movement_type: values.movement_type, quantity: values.quantity, reason: values.reason })
    if (mode === 'minimum') body.minimum_stock = values.minimum_stock
    try { await onSave(mode, body, controller.signal) }
    catch (error) {
      if (!controller.signal.aborted) { setError(error.message || 'No se pudo guardar la operación.'); setFields(error.fields || {}) }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setSaving(false)
    }
  }

  const numeric = mode === 'minimum' ? [['minimum_stock', 'Stock mínimo']]
    : mode === 'entry' ? [['quantity', 'Cantidad recibida'], ['defective_quantity', 'Cantidad defectuosa recibida'], ['unit_cost', 'Costo unitario de la entrada (Bs)']]
      : [['quantity', 'Cantidad afectada']]
  return <form className="management-form" onSubmit={submit} noValidate aria-labelledby="inventory-form-title">
    <h2 className="management-form__title" id="inventory-form-title">{titles[mode]}</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    <ProductPicker value={values.product_id} initialProduct={inventory ? { id: inventory.product_id, name: inventory.product_name } : null} onChange={value => change('product_id', value)} disabled={saving} />
    {fields.product_id && <p className="management-form__error">{fields.product_id}</p>}
    <label className="management-form__field">Sucursal
      <select className="management-form__input" disabled={saving} value={values.branch_id} onChange={event => change('branch_id', event.target.value)} aria-invalid={Boolean(fields.branch_id)}>
        <option value="">Selecciona una sucursal</option>{branches.map(branch => <option key={branch.id} value={branch.id}>{branch.name}</option>)}
      </select>
    </label>
    {fields.branch_id && <p className="management-form__error">{fields.branch_id}</p>}
    {mode === 'adjustment' && <label className="management-form__field">Tipo de ajuste
      <select className="management-form__input" disabled={saving} value={values.movement_type} onChange={event => change('movement_type', event.target.value)}>
        <option value="DEFECT">Defecto</option><option value="LOSS">Pérdida</option>
      </select>
    </label>}
    {numeric.map(([field, label]) => <div className="management-form__field" key={field}>
      <label htmlFor={`inventory-${field}`}>{label}</label>
      <input className="management-form__input" id={`inventory-${field}`} type="number" step={field === 'unit_cost' ? '0.01' : '1'} min="0" disabled={saving} value={values[field]} onChange={event => change(field, event.target.value)} aria-invalid={Boolean(fields[field])} />
      {fields[field] && <span className="management-form__error">{fields[field]}</span>}
    </div>)}
    {mode === 'adjustment' && <label className="management-form__field">Motivo
      <textarea className="management-form__input" disabled={saving} value={values.reason} onChange={event => change('reason', event.target.value)} aria-invalid={Boolean(fields.reason)} />
      {fields.reason && <span className="management-form__error">{fields.reason}</span>}
    </label>}
    <div className="management-form__actions"><Button type="submit" disabled={saving}>{saving ? 'Guardando…' : 'Guardar operación'}</Button><Button disabled={saving} onClick={onCancel}>Cancelar</Button></div>
  </form>
}
