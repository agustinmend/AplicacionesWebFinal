import { useSession } from '../auth/SessionProvider'

export default function OrderSummary({ order }) {
  const { permissions } = useSession()
  return <section aria-label="Resumen comercial">
    <p>Tipo: {order.order_type === 'CUSTOM' ? 'Pedido personalizado' : 'Venta directa'}</p>
    <dl className="order-form__summary"><dt>Subtotal</dt><dd>Bs {order.subtotal}</dd><dt>Descuento</dt><dd>Bs {order.discount_amount}</dd><dt>Total</dt><dd>Bs {order.total}</dd>
      {order.minimum_deposit !== null && order.minimum_deposit !== undefined && <><dt>Anticipo mínimo ({order.minimum_deposit_percentage} %)</dt><dd>Bs {order.minimum_deposit}</dd></>}
      {order.paid_amount !== undefined && <><dt>Importe pagado</dt><dd>Bs {order.paid_amount}</dd><dt>Importe reembolsado</dt><dd>Bs {order.refunded_amount}</dd><dt>Importe neto pagado</dt><dd>Bs {order.net_paid_amount}</dd>{['CANCELLED', 'REJECTED'].includes(order.status) ? <><dt>Obligación comercial</dt><dd>{order.status === 'CANCELLED' ? 'Finalizada por cancelación, sin saldo exigible.' : 'Solicitud rechazada, sin saldo exigible.'}</dd></> : <><dt>Saldo pendiente</dt><dd>Bs {order.pending_amount}</dd><dt>Porcentaje pagado</dt><dd>{order.paid_percentage} %</dd></>}</>}
      {permissions.includes('read:costs') && order.manufacturing_cost !== undefined && <><dt>Costo de fabricación</dt><dd>Bs {order.manufacturing_cost}</dd></>}
    </dl>
  </section>
}
