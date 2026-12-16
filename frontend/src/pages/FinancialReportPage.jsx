import { useEffect, useRef, useState } from 'react'
import { djangoApi } from '../api/django'
import { useSession } from '../auth/SessionProvider'
import useReport, { initialReportQuery } from '../hooks/useReport'
import ReportFilters, { ReportState } from '../components/ReportFilters'
import ReportIndicators from '../components/ReportIndicators'
import Pagination from '../components/Pagination'
import CashSummary from '../components/CashSummary'
import Button from '../components/Button'
import { formatDateTime } from '../utils/dates'
import { cashMovementLabels } from '../components/CashHistory'
import '../styles/ManagementPage.css'

export default function FinancialReportPage() {
  const { getAccessToken } = useSession()
  const [query, setQuery] = useState(() => ({ ...initialReportQuery('created_at'), view: 'movements', movement_type: '', has_difference: '' }))
  const result = useReport(djangoApi.getFinancialReport, djangoApi.getFinancialDetails, query)
  const [detail, setDetail] = useState(null)
  const pending = useRef(null)
  useEffect(() => () => pending.current?.abort(), [])
  useEffect(() => { pending.current?.abort(); setDetail(null) }, [query.branch_id, query.date_from, query.date_to])
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  async function loadClosing(id) {
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setDetail({ id, status: 'loading' })
    try {
      const token = await getAccessToken()
      if (controller.signal.aborted) return
      const data = await djangoApi.getFinancialClosing(id, token, controller.signal)
      if (!controller.signal.aborted) setDetail({ id, status: 'success', data })
    } catch (error) { if (!controller.signal.aborted) setDetail({ id, status: 'error', error: error.message }) }
  }
  return <main className="management-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Reportes · Movimientos y conciliación</p><h1>Resumen financiero</h1></div></header>
    <p>Movimientos por fecha de la transacción en Bolivia. El flujo monetario no equivale a utilidad; los efectivos iniciales de cierres no se suman como ingresos.</p>
    <ReportFilters query={query} branches={result.summary?.branches || []} onChange={filter}>
      <label className="management-page__filter">Detalle financiero<select className="management-page__input" value={query.view} onChange={event => setQuery(previous => ({ ...previous, view: event.target.value, sort_by: event.target.value === 'closings' ? 'closing_date' : 'created_at', page: 1 }))}><option value="movements">Movimientos</option><option value="closings">Cierres históricos</option></select></label>
      <label className="management-page__filter">Buscar en el detalle<input className="management-page__input" type="search" value={query.search} onChange={event => filter('search', event.target.value)} /></label>
      {query.view === 'movements' ? <label className="management-page__filter">Tipo del detalle<select className="management-page__input" value={query.movement_type} onChange={event => filter('movement_type', event.target.value)}><option value="">Todos</option>{Object.entries(cashMovementLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label> : <label className="management-page__filter">Diferencias del detalle<select className="management-page__input" value={query.has_difference} onChange={event => filter('has_difference', event.target.value)}><option value="">Todas</option><option value="true">Con diferencias</option><option value="false">Cuadrados</option></select></label>}
      <label className="management-page__filter">Ordenar detalle financiero<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}>{(query.view === 'movements' ? [['created_at', 'Fecha'], ['amount', 'Importe']] : [['closing_date', 'Jornada'], ['difference', 'Diferencia']]).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
    </ReportFilters>
    <ReportState result={result} />
    {result.status === 'success' && <>
      <ReportIndicators title="Movimientos del período y sucursales seleccionados" values={result.summary.movements} fields={[
        ['cash_income', 'Ingresos en efectivo'], ['qr_income', 'Ingresos QR'], ['cash_refunds', 'Reembolsos en efectivo'], ['qr_refunds', 'Reembolsos QR'], ['cash_expenses', 'Egresos'], ['net_income', 'Ingresos netos de reembolsos'], ['net_cash', 'Flujo neto en efectivo'], ['net_qr', 'Flujo neto QR'], ['total_net_flow', 'Flujo neto total']]} />
      <ReportIndicators title="Cierres históricos del período" values={result.summary.closings} fields={[
        ['count', 'Cierres', 'number'], ['shortages', 'Con faltantes', 'number'], ['surpluses', 'Con sobrantes', 'number'], ['balanced', 'Cuadrados', 'number'], ['shortage_amount', 'Faltantes acumulados'], ['surplus_amount', 'Sobrantes acumulados']]} />
      <p>La búsqueda y tipo del detalle acotan la tabla. Los indicadores abarcan todos los movimientos y cierres del período y sucursales seleccionados.</p>
      {result.items.length === 0 ? <p>No hay registros financieros para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><thead><tr>{(query.view === 'movements' ? ['Fecha', 'Sucursal', 'Tipo', 'Importe', 'Referencia'] : ['Jornada', 'Sucursal', 'Responsable', 'Esperado histórico', 'Contado', 'Diferencia', 'Observaciones', 'Detalle']).map(label => <th key={label} scope="col">{label}</th>)}</tr></thead><tbody>{result.items.map(item => query.view === 'movements' ? <tr key={`${item.movement_type}-${item.id}`}><td>{formatDateTime(item.created_at)}</td><td>{item.branch_name}</td><td>{cashMovementLabels[item.movement_type]}</td><td>Bs {item.amount}</td><td>{item.order_id ? `Pedido #${item.order_id}` : item.description}</td></tr> : <tr key={item.id}><td>{item.closing_date}</td><td>{item.branch_name}</td><td>{item.closed_by_name}</td><td>Bs {item.expected_cash}</td><td>Bs {item.counted_amount}</td><td>Bs {item.difference}</td><td>{item.observations || 'Sin observaciones'}</td><td><Button onClick={() => loadClosing(item.id)}>Consultar cierre #{item.id}</Button></td></tr>)}</tbody></table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="registros financieros" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
    {detail && <section aria-label="Cierre financiero seleccionado">
      {detail.status === 'loading' && <p role="status">Consultando cierre histórico…</p>}
      {detail.status === 'error' && <p role="alert">{detail.error} <Button onClick={() => loadClosing(detail.id)}>Reintentar cierre histórico</Button></p>}
      {detail.status === 'success' && <><h2>Cierre #{detail.id} · {detail.data.branch_name} · {detail.data.closing_date}</h2><CashSummary data={detail.data} title="Valores originales del cierre" /><p>Responsable: {detail.data.closed_by_name} · Observaciones: {detail.data.observations || 'Sin observaciones'}</p>{detail.data.movements_changed && <p role="alert">Existen movimientos posteriores; se muestran los valores originales conservados.</p>}</>}
      <Button onClick={() => { pending.current?.abort(); setDetail(null) }}>Cerrar consulta histórica</Button>
    </section>}
  </main>
}
