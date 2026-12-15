import { expect, it } from 'vitest'
import { APP_TIMEZONE, formatDateTime, fromDateTimeInput, toDateTimeInput } from './dates'

it('convierte UTC a la hora de la aplicación sin depender de la zona del navegador', () => {
  expect(APP_TIMEZONE).toBe('America/La_Paz')
  expect(toDateTimeInput('2026-12-20T12:34:56Z')).toBe('2026-12-20T08:34:56')
  expect(new Date(fromDateTimeInput('2026-12-20T08:34:56')).toISOString()).toBe('2026-12-20T12:34:56.000Z')
  expect(formatDateTime('2026-12-20T12:34:56Z')).toContain('08:34:56')
})

it('conserva el cambio de día y deja vacías las fechas no introducidas', () => {
  expect(toDateTimeInput('2026-12-20T02:00:00Z')).toBe('2026-12-19T22:00:00')
  expect(fromDateTimeInput('')).toBe('')
  expect(toDateTimeInput(null)).toBe('')
})
