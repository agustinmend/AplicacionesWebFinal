import { useSession } from '../auth/SessionProvider'

export default function OrderSummary({ order }) {
  const { permissions } = useSession()
  return <section aria-label="Resumen comercial">
    <p>Tipo: {order.order_type === 'CUSTOM' ? 'Pedido personalizado' : 'Venta directa'}</p>
    <dl className="order-form__summary"><dt>Subtotal</dt><dd>Bs {order.subtotal}</dd><dt>Descuento</dt><dd>Bs {order.discount_amount}</dd><dt>Total</dt><dd>Bs {order.total}</dd>
      {order.minimum_deposit !== null && order.minimum_deposit !== undefined && <><dt>Anticipo mínimo ({order.minimum_deposit_percentage} %)</dt><dd>Bs {order.minimum_deposit}</dd></>}
      {permissions.includes('read:costs') && order.manufacturing_cost !== undefined && <><dt>Costo de fabricación</dt><dd>Bs {order.manufacturing_cost}</dd></>}
    </dl>
  </section>
}
