import { useState } from 'react'
import { djangoApi } from '../api/django'
import useReport, { initialReportQuery } from '../hooks/useReport'
import ReportFilters, { ReportState } from '../components/ReportFilters'
import ReportIndicators from '../components/ReportIndicators'
import Pagination from '../components/Pagination'
import { formatDateTime } from '../utils/dates'
import '../styles/ManagementPage.css'

const profitFields = [['count', 'Pedidos', 'number'], ['net_revenue', 'Ingreso neto'], ['discount_amount', 'Descuentos ya incluidos'],
  ['recognized_cost', 'Costo histórico reconocido'], ['manufacturing_cost', 'Costo externo de fabricación'], ['result', 'Resultado comercial'], ['profit_margin_percentage', 'Margen', 'percent']]

export default function ProfitsReportPage() {
  const [query, setQuery] = useState(() => ({ ...initialReportQuery(), group: 'DELIVERED' }))
  const result = useReport(djangoApi.getProfitsReport, djangoApi.getProfitDetails, query)
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  return <main className="management-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Reportes · Resultados comerciales</p><h1>Reporte de utilidades</h1></div></header>
    <p>Entregados: período de entrega. Cancelados y activos: período de registro del pedido. Se consideran todos sus pagos y reembolsos, aunque tengan otras fechas.</p>
    <p>El modelo no registra la fecha de cancelación. Su resultado se muestra por fecha de registro y puede cambiar con reembolsos posteriores.</p>
    <ReportFilters query={query} branches={result.summary?.branches || []} onChange={filter}>
      <label className="management-page__filter">Buscar pedido o sucursal<input className="management-page__input" type="search" value={query.search} onChange={event => filter('search', event.target.value)} /></label>
      <label className="management-page__filter">Detalle de operaciones<select className="management-page__input" value={query.group} onChange={event => setQuery(previous => ({ ...previous, group: event.target.value, sort_by: 'reference_date', page: 1 }))}><option value="DELIVERED">Entregadas</option><option value="CANCELLED">Canceladas</option><option value="ACTIVE">Activas con anticipos</option></select></label>
      <label className="management-page__filter">Ordenar operaciones<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}><option value="reference_date">Fecha de referencia</option><option value="id">Pedido</option><option value="net_revenue">Ingreso neto</option>{query.group !== 'ACTIVE' && <><option value="recognized_cost">Costo reconocido</option><option value="result">Resultado</option></>}</select></label>
    </ReportFilters>
    <ReportState result={result} />
    {result.status === 'success' && <>
      <ReportIndicators title="Utilidad de entregados" values={result.summary.delivered} fields={profitFields} />
      <ReportIndicators title="Resultado separado de cancelados" values={result.summary.cancelled} fields={[...profitFields, ['maximum_refundable', 'Importe aún potencialmente reembolsable'], ['potential_refund_count', 'Pedidos con posible devolución', 'number']]} />
      <p>El importe retenido en cancelados no es una utilidad definitiva mientras pueda requerir devolución. Los materiales recuperados no se cargan como consumo.</p>
      <ReportIndicators title="Anticipos netos de pedidos activos registrados en el período" values={result.summary.active} fields={[
        ['count', 'Pedidos activos', 'number'], ['commercial_total', 'Importe comercial'], ['paid_amount', 'Pagos'], ['refunded_amount', 'Reembolsos'], ['net_revenue', 'Anticipos netos sin reconocer como utilidad']]} />
      <ReportIndicators title="Defectos y pérdidas históricos del período" values={result.summary.inventory_losses} fields={[
        ['defect_cost', 'Costo registrado de defectos'], ['loss_cost', 'Costo registrado de pérdidas'], ['included_in_delivered_cost', 'Ya incluido en costos de entregados'], ['not_in_delivered_cost', 'Costo no incluido en entregados']]} />
      <p>Egresos de caja separados: Bs {result.summary.cash_expenses}. No se restan indiscriminadamente para producir una utilidad contable.</p>
      <h2>Detalle de {query.group === 'DELIVERED' ? 'entregados' : query.group === 'CANCELLED' ? 'cancelados' : 'anticipos activos'}</h2>
      {result.items.length === 0 ? <p>No hay operaciones para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><thead><tr>{['Pedido', 'Sucursal', 'Tipo / estado', 'Referencia', 'Ingreso neto', 'Costo histórico', 'Fabricación', 'Resultado', 'Posible devolución'].map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead><tbody>{result.items.map(item => <tr key={item.id}><td>#{item.id}</td><td>{item.branch_name}</td><td>{item.order_type} · {item.status}</td><td>{formatDateTime(item.reference_date)} · {item.reference_basis === 'delivered_at' ? 'Entrega' : 'Registro'}</td><td>Bs {item.net_revenue}</td><td>{item.recognized_cost === null ? 'No reconocido' : `Bs ${item.recognized_cost}`}</td><td>{item.manufacturing_cost === null ? 'No reconocido' : `Bs ${item.manufacturing_cost}`}</td><td>{item.result === null ? 'Sin utilidad realizada' : `Bs ${item.result}`}</td><td>{item.maximum_refundable === null ? 'No aplica' : `Bs ${item.maximum_refundable}`}</td></tr>)}</tbody></table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="operaciones" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </main>
}
