import { useState } from 'react'
import { djangoApi } from '../api/django'
import useReport, { initialReportQuery } from '../hooks/useReport'
import ReportFilters, { ReportState } from '../components/ReportFilters'
import ReportIndicators from '../components/ReportIndicators'
import Pagination from '../components/Pagination'
import Button from '../components/Button'
import { formatDateTime } from '../utils/dates'
import '../styles/ManagementPage.css'

export default function InventoryReportPage() {
  const [query, setQuery] = useState(() => ({ ...initialReportQuery('name', 'asc'), category_id: '', product_id: '', stock_condition: '', movement_type: '', view: 'stock' }))
  const movementView = query.view === 'movements'
  const result = useReport(djangoApi.getInventoryReport, movementView ? djangoApi.getInventoryReportMovements : djangoApi.getInventoryReportDetails, query)
  function filter(field, value) { setQuery(previous => ({ ...previous, [field]: value, page: 1 })) }
  return <main className="management-page"><header className="management-page__header"><div className="management-page__heading"><p className="management-page__eyebrow">Reportes · Existencias</p><h1>Resumen administrativo de inventario</h1></div></header>
    <p>Las existencias son actuales. El período y el tipo de movimiento filtran únicamente el historial; la condición de stock filtra las existencias.</p>
    <p>Con todas las sucursales se consolida cada producto. El mínimo se acumula, pero la alerta detecta sucursales bajas o sin registro aunque otras tengan disponibilidad.</p>
    <ReportFilters query={query} branches={result.summary?.branches || []} onChange={filter}>
      <label className="management-page__filter">Categoría<select className="management-page__input" value={query.category_id} onChange={event => filter('category_id', event.target.value)}><option value="">Todas</option>{(result.summary?.categories || []).map(category => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
      <label className="management-page__filter">Buscar producto<input className="management-page__input" type="search" value={query.search} onChange={event => filter('search', event.target.value)} /></label>
      <label className="management-page__filter">Producto por identificador<input className="management-page__input" type="number" min="1" value={query.product_id} onChange={event => filter('product_id', event.target.value)} /></label>
      <label className="management-page__filter">Condición actual<select className="management-page__input" value={query.stock_condition} onChange={event => filter('stock_condition', event.target.value)}><option value="">Todas</option><option value="LOW_STOCK">Stock bajo o igual al mínimo</option><option value="NO_STOCK">Sin disponibilidad</option><option value="AVAILABLE">Con disponibilidad</option></select></label>
      <label className="management-page__filter">Consultar inventario<select className="management-page__input" value={query.view} onChange={event => setQuery(previous => ({ ...previous, view: event.target.value, sort_by: event.target.value === 'stock' ? 'name' : 'created_at', page: 1 }))}><option value="stock">Existencias actuales</option><option value="movements">Movimientos históricos</option></select></label>
      <label className="management-page__filter">Tipo de movimiento histórico<select className="management-page__input" value={query.movement_type} onChange={event => filter('movement_type', event.target.value)}><option value="">Todos</option>{['ENTRY', 'DEFECT', 'LOSS', 'RESERVE', 'RELEASE', 'EXIT'].map(value => <option key={value}>{value}</option>)}</select></label>
      <label className="management-page__filter">Ordenar inventario<select className="management-page__input" value={query.sort_by} onChange={event => filter('sort_by', event.target.value)}>{(movementView ? [['created_at', 'Fecha'], ['quantity', 'Cantidad'], ['total_cost', 'Costo histórico']] : [['name', 'Producto'], ['available_quantity', 'Disponibles'], ['reserved_quantity', 'Reservadas'], ['defective_quantity', 'Defectuosas'], ['minimum_stock', 'Mínimo']]).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
    </ReportFilters>
    <ReportState result={result} />
    {result.status === 'success' && <>
      <ReportIndicators title="Existencias actuales" values={result.summary.current} fields={[
        ['products', 'Productos con control de stock', 'number'], ['available_quantity', 'Unidades disponibles', 'number'], ['reserved_quantity', 'Unidades reservadas', 'number'], ['defective_quantity', 'Unidades defectuosas', 'number'], ['low_stock_products', 'Productos con sucursales bajo mínimo', 'number'], ['unavailable_products', 'Productos sin disponibilidad', 'number']]} />
      <ReportIndicators title="Valoración referencial con costos actuales" values={result.summary.current} fields={[
        ['available_value', 'Disponible estimado'], ['reserved_value', 'Reservado estimado'], ['defective_value', 'Defectuoso estimado']]} />
      <p>Estas estimaciones no son una valoración contable histórica. No se utiliza FIFO, promedio ponderado ni lotes. Se incluyen productos activos e inactivos que controlan stock.</p>
      <ReportIndicators title="Defectos y pérdidas del período" values={result.summary.historical} fields={[
        ['defect_quantity', 'Defectos registrados', 'number'], ['loss_quantity', 'Pérdidas registradas', 'number'], ['defect_cost', 'Costo histórico de defectos'], ['loss_cost', 'Costo histórico de pérdidas']]} />
      {result.items.length === 0 ? <p>No hay registros de inventario para esta consulta.</p> : <div className="management-page__table-container"><table className="management-page__table"><thead><tr>{(movementView ? ['Fecha', 'Producto', 'Sucursal', 'Movimiento', 'Cantidad', 'Costo histórico', 'Pedido'] : ['Producto', 'Categoría', 'Sucursal', 'Disponibles', 'Reservadas', 'Defectuosas', 'Mínimo', 'Condición', 'Historial']).map(label => <th key={label} scope="col">{label}</th>)}</tr></thead><tbody>{result.items.map(item => movementView ? <tr key={item.id}><td>{formatDateTime(item.created_at)}</td><td>{item.product_name}</td><td>{item.branch_name}</td><td>{item.movement_type}</td><td>{item.quantity}</td><td>Bs {item.total_cost}</td><td>{item.order_id ? `#${item.order_id}` : 'No aplica'}</td></tr> : <tr key={item.product_id}><td>#{item.product_id} · {item.product_name}{!item.is_active && ' (inactivo)'}</td><td>{item.category_name}</td><td>{item.branch_name}</td><td>{item.available_quantity}</td><td>{item.reserved_quantity}</td><td>{item.defective_quantity}</td><td>{item.minimum_stock}</td><td>{item.is_low_stock ? 'Requiere reposición' : 'Sobre el mínimo'}{item.missing_branch_count > 0 && ` · Sin registro en ${item.missing_branch_count} sucursal(es)`}</td><td><Button onClick={() => setQuery(previous => ({ ...previous, view: 'movements', product_id: String(item.product_id), sort_by: 'created_at', page: 1 }))}>Ver movimientos de {item.product_name}</Button></td></tr>)}</tbody></table></div>}
      <Pagination page={query.page} pagination={result.pagination} noun="registros de inventario administrativo" onChange={page => setQuery(previous => ({ ...previous, page }))} />
    </>}
  </main>
}
