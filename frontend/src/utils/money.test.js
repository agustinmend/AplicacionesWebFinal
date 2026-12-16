import { expect, it } from 'vitest'
import { formatCents, toCents } from './money'

it.each([['', 0n], ['0', 0n], ['0.10', 10n], ['20.50', 2050n], ['1.', 100n], ['1000.01', 100001n]])('convierte %s a centavos sin float', (value, expected) => expect(toCents(value)).toBe(expected))
it.each(['-1', 'NaN', 'Infinity', '1.005', 'abc', '1.2.3'])('rechaza %s en la vista previa', value => expect(toCents(value)).toBeNull())
it('suma centavos exactamente y conserva signo al mostrar diferencias', () => {
  expect(formatCents(toCents('0.10') + toCents('0.20'))).toBe('0.30')
  expect(formatCents(-1n)).toBe('-0.01')
})
