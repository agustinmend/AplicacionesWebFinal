export function toCents(value) {
  if (value.trim() === '') return 0n
  const parts = value.trim().split('.')
  if (parts.length > 2 || !parts[0] || (parts[1]?.length || 0) > 2) return null
  if (!parts.every(part => [...part].every(character => character >= '0' && character <= '9'))) return null
  return BigInt(parts[0]) * 100n + BigInt((parts[1] || '').padEnd(2, '0'))
}

export function formatCents(value) {
  const sign = value < 0n ? '-' : ''
  const absolute = value < 0n ? -value : value
  return `${sign}${absolute / 100n}.${String(absolute % 100n).padStart(2, '0')}`
}
