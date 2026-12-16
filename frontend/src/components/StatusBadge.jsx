import './StatusBadge.css'

const tones = { PENDING_REVIEW: 'warning', REGISTERED: 'neutral', CONFIRMED: 'info', IN_MANUFACTURING: 'info', READY: 'success', DELIVERED: 'success', CANCELLED: 'neutral', REJECTED: 'danger' }

export default function StatusBadge({ status, tone, children }) {
  return <span className={`status-badge status-badge--${tone || tones[status] || 'neutral'}`}>{children || status}</span>
}
