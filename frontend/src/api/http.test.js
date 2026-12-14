import { afterEach, expect, it, vi } from 'vitest'
import { requestHealth, requestJson } from './http'

afterEach(() => vi.unstubAllGlobals())

it('usa la URL pública configurada y devuelve la salud', async () => {
  const data = { status: 'ok', database: 'ok' }
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => data })
  vi.stubGlobal('fetch', fetchMock)
  expect(await requestHealth('http://localhost:8001/api/')).toEqual(data)
  expect(fetchMock).toHaveBeenCalledWith('http://localhost:8001/api/health', { signal: undefined })
})

it('rechaza errores HTTP', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false }))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toThrow('no está disponible')
})

it('rechaza respuestas sin el contrato de salud', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toThrow('inválida')
})

it('rechaza una URL ausente', async () => {
  await expect(requestHealth('')).rejects.toThrow('no configurada')
})

it('adjunta Bearer únicamente a la solicitud privada', async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ id: 1 }) })
  vi.stubGlobal('fetch', fetchMock)
  await requestJson('http://localhost:8000/api', '/auth/me', { token: 'test-access-token' })
  expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/auth/me', {
    signal: undefined, headers: { Authorization: 'Bearer test-access-token' },
  })
})
