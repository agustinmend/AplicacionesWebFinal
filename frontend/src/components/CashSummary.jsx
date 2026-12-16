import './CashSummary.css'

export default function CashSummary({ data, title = 'Resumen de caja' }) {
  const fields = [['opening_amount', 'Efectivo inicial'], ['cash_income', 'Ingresos en efectivo'], ['cash_expenses', 'Egresos'],
    ['cash_refunds', 'Reembolsos en efectivo'], ['net_cash', 'Movimiento neto de efectivo'], ['expected_cash', 'Efectivo esperado'], ['counted_amount', 'Efectivo contado'],
    ['qr_income', 'Ingresos QR'], ['qr_refunds', 'Reembolsos QR'], ['net_qr', 'Neto QR']]
  const difference = data.difference
  const result = difference === null || difference === undefined ? null : difference === '0.00' ? 'balanced' : difference.startsWith('-') ? 'shortage' : 'surplus'
  return <section className="cash-summary" aria-label={title}>
    <h3>{title}</h3>
    <dl className="cash-summary__amounts">{fields.map(([field, label]) => <div className="cash-summary__amount" key={field}><dt>{label}</dt><dd>{data[field] === null || data[field] === undefined ? 'Sin indicar' : `Bs ${data[field]}`}</dd></div>)}</dl>
    {result ? <p className={`cash-summary__difference cash-summary__difference--${result}`}>{result === 'balanced' ? 'Caja cuadrada' : result === 'shortage' ? 'Faltante' : 'Sobrante'}: Bs {difference}</p> : <p>Indica el efectivo contado para consultar la diferencia.</p>}
    {data.expected_cash?.startsWith('-') && <p role="alert">El efectivo esperado es negativo. Revisa los movimientos de la jornada.</p>}
    <p>Los movimientos QR se muestran por separado y no forman parte del efectivo físico.</p>
  </section>
}
