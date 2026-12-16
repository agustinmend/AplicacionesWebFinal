export const APP_TIMEZONE = 'America/La_Paz'

export function formatDateTime(value) {
  return new Intl.DateTimeFormat('es-BO', { timeZone: APP_TIMEZONE, dateStyle: 'short', timeStyle: 'medium', hourCycle: 'h23' }).format(new Date(value))
}

export function toDateTimeInput(value) {
  if (!value) return ''
  const parts = new Intl.DateTimeFormat('en', {
    timeZone: APP_TIMEZONE, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(value))
  const date = Object.fromEntries(parts.map(part => [part.type, part.value]))
  return `${date.year}-${date.month}-${date.day}T${date.hour}:${date.minute}:${date.second}`
}

export function fromDateTimeInput(value) {
  return value ? `${value}-04:00` : ''
}
