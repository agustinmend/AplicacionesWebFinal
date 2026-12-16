import { useEffect, useRef, useState } from 'react'
import { flaskApi } from '../api/flask'
import { useSession } from '../auth/SessionProvider'
import Button from './Button'
import ProductImage from './ProductImage'
import '../styles/ManagementForm.css'
import './ProductForm.css'

const textFields = [
  { name: 'name', label: 'Nombre', max: 150 },
  { name: 'description', label: 'Descripción' },
  { name: 'brand', label: 'Marca', max: 100 },
  { name: 'material', label: 'Material', max: 100 },
  { name: 'color', label: 'Color', max: 50 },
  { name: 'size', label: 'Tamaño', max: 50 },
  { name: 'image_url', label: 'URL de imagen (opcional)', max: 500, type: 'url' },
]

export default function ProductForm({ product, categories, onSave, onCancel }) {
  const { permissions, getAccessToken } = useSession()
  const canPrice = permissions.includes('update:prices')
  const canReadCosts = permissions.includes('read:costs')
  const canCalculate = canPrice && canReadCosts
  const [values, setValues] = useState(() => ({
    ...Object.fromEntries(textFields.map(field => [field.name, product?.[field.name] || ''])),
    category_id: product?.category_id || '', cost: product?.cost || '', sale_price: product?.sale_price || '',
    tracks_stock: product?.tracks_stock ?? true, requires_prescription: product?.requires_prescription ?? false,
    requires_manufacturing: product?.requires_manufacturing ?? false, is_active: product?.is_active ?? true,
  }))
  const [mode, setMode] = useState('percentage')
  const [value, setValue] = useState('')
  const [price, setPrice] = useState(null)
  const [confirmedLoss, setConfirmedLoss] = useState(false)
  const [fields, setFields] = useState({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')
  const pending = useRef(null)

  useEffect(() => () => pending.current?.abort(), [])

  function change(name, next) {
    setValues(previous => ({ ...previous, [name]: next }))
    if (name === 'cost' || name === 'sale_price') {
      setPrice(null)
      setConfirmedLoss(false)
    }
  }

  async function run(action, operation) {
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setBusy(action)
    setError('')
    setFields({})
    try {
      await operation(controller.signal)
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.message || 'No se pudo completar la operación.')
        setFields(error.fields || {})
      }
    } finally {
      pending.current = null
      if (!controller.signal.aborted) setBusy('')
    }
  }

  async function calculate() {
    await run('calculate', async signal => {
      const token = await getAccessToken()
      if (signal.aborted) return
      const body = { cost: values.cost, mode, ...(value !== '' ? { value } : {}) }
      const result = await flaskApi.calculatePrice(body, token, signal)
      if (!signal.aborted) { setPrice(result); setConfirmedLoss(false) }
    })
  }

  async function submit(event) {
    event.preventDefault()
    await run('save', async signal => {
      if (canCalculate) {
        const token = await getAccessToken()
        if (signal.aborted) return
        const result = await flaskApi.calculatePrice({ cost: values.cost, mode: 'manual', value: values.sale_price }, token, signal)
        if (signal.aborted) return
        setPrice(result)
        if (result.below_cost && !confirmedLoss) {
          setError('El precio es inferior al costo. Confirma la advertencia para guardar.')
          return
        }
      }
      const body = { ...values }
      if (!canPrice) { delete body.cost; delete body.sale_price }
      else if (product && !canReadCosts) delete body.cost
      await onSave(body, signal)
    })
  }

  return <form className="management-form product-form" onSubmit={submit} noValidate aria-labelledby="product-form-title">
    <h2 className="management-form__title" id="product-form-title">{product ? 'Editar producto' : 'Registrar producto'}</h2>
    {error && <p className="management-form__error" role="alert">{error}</p>}
    <fieldset className="product-form__fieldset" disabled={Boolean(busy)}>
      <legend>Datos del producto</legend>
      <div className="management-form__field">
        <label htmlFor="product-category">Categoría</label>
        <select className="management-form__input" id="product-category" value={values.category_id} onChange={event => change('category_id', event.target.value)} aria-invalid={Boolean(fields.category_id)}>
          <option value="">Selecciona una categoría</option>
          {categories.map(category => <option key={category.id} value={category.id}>{category.name}</option>)}
        </select>
        {fields.category_id && <span className="management-form__error">{fields.category_id}</span>}
      </div>
      <div className="product-form__grid">
        {textFields.map(field => <div className="management-form__field" key={field.name}>
          <label htmlFor={`product-${field.name}`}>{field.label}</label>
          <input className="management-form__input" id={`product-${field.name}`} type={field.type || 'text'} maxLength={field.max}
            value={values[field.name]} onChange={event => change(field.name, event.target.value)} aria-invalid={Boolean(fields[field.name])} />
          {fields[field.name] && <span className="management-form__error">{fields[field.name]}</span>}
        </div>)}
      </div>
      <ProductImage url={values.image_url} name={values.name || 'Producto'} />
      {[
        ['tracks_stock', 'Controla stock'], ['requires_prescription', 'Requiere prescripción'],
        ['requires_manufacturing', 'Requiere fabricación'], ['is_active', 'Producto activo'],
      ].map(([name, label]) => <label className="product-form__check" key={name}>
        <input type="checkbox" checked={values[name]} onChange={event => change(name, event.target.checked)} />{label}
      </label>)}
      {(canReadCosts || (!product && canPrice)) && <div className="management-form__field">
        <label htmlFor="product-cost">Costo interno (Bs)</label>
        <input className="management-form__input" id="product-cost" type="number" min="0" step="0.01" value={values.cost} disabled={!canPrice} onChange={event => change('cost', event.target.value)} aria-invalid={Boolean(fields.cost)} />
        {fields.cost && <span className="management-form__error">{fields.cost}</span>}
      </div>}
      <div className="management-form__field">
        <label htmlFor="product-sale-price">Precio de venta (Bs)</label>
        <input className="management-form__input" id="product-sale-price" type="number" min="0" step="0.01" value={values.sale_price} disabled={!canPrice} onChange={event => change('sale_price', event.target.value)} aria-invalid={Boolean(fields.sale_price)} />
        {fields.sale_price && <span className="management-form__error">{fields.sale_price}</span>}
      </div>
      {canCalculate && <section className="product-form__pricing" aria-label="Cálculo de precio">
        <h3>Calcular precio</h3>
        <label className="management-form__field">Modalidad
          <select className="management-form__input" value={mode} onChange={event => { setMode(event.target.value); setPrice(null); setValue(''); setConfirmedLoss(false) }}>
            <option value="percentage">Porcentaje de ganancia</option><option value="fixed_profit">Ganancia fija</option><option value="manual">Precio manual</option>
          </select>
        </label>
        <label className="management-form__field">{mode === 'percentage' ? 'Porcentaje (vacío usa la política vigente)' : mode === 'fixed_profit' ? 'Ganancia fija (Bs)' : 'Precio manual (Bs)'}
          <input className="management-form__input" type="number" step="0.01" value={value} onChange={event => { setValue(event.target.value); setPrice(null); setConfirmedLoss(false) }} aria-invalid={Boolean(fields.value)} />
        </label>
        {fields.value && <p className="management-form__error">{fields.value}</p>}
        <Button onClick={calculate}>Calcular</Button>
        {price && <div className="product-form__result" aria-live="polite">
          <p>Precio sugerido: Bs {price.suggested_price}</p><p>Precio calculado: Bs {price.sale_price}</p><p>Ganancia estimada: Bs {price.estimated_profit}</p>
          <Button onClick={() => { setValues(previous => ({ ...previous, sale_price: price.sale_price })); setConfirmedLoss(false) }}>Usar precio calculado</Button>
          {price.below_cost && <>
            <p className="product-form__warning" role="alert">Advertencia: el precio es inferior al costo.</p>
            <label className="product-form__check"><input type="checkbox" checked={confirmedLoss} onChange={event => setConfirmedLoss(event.target.checked)} />Confirmo guardar un precio inferior al costo</label>
          </>}
        </div>}
      </section>}
    </fieldset>
    <div className="management-form__actions">
      <Button type="submit" disabled={Boolean(busy)}>{busy === 'save' ? 'Guardando…' : 'Guardar producto'}</Button>
      <Button onClick={onCancel} disabled={Boolean(busy)}>Cancelar</Button>
    </div>
  </form>
}
