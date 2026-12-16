import { afterEach, expect, it, vi } from 'vitest'
import { requestHealth, requestJson } from './api'
import { ApiError } from './ApiError'

afterEach(() => vi.unstubAllGlobals())

it('usa la URL pública configurada y devuelve la salud', async () => {
  const data = { status: 'ok', database: 'ok' }
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => data })
  vi.stubGlobal('fetch', fetchMock)
  expect(await requestHealth('http://localhost:8001/api/')).toEqual(data)
  expect(fetchMock).toHaveBeenCalledWith('http://localhost:8001/api/health', { signal: undefined })
})

it('rechaza errores HTTP', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: false, status: 403,
    json: async () => ({ error: { code: 'FORBIDDEN', message: 'Acceso denegado.' } }),
  }))
  await expect(requestJson('http://localhost:8000/api', '/auth/me')).rejects.toMatchObject({
    name: 'ApiError', status: 403, code: 'FORBIDDEN', message: 'Acceso denegado.',
  })
})

it('conserva el estado HTTP cuando el servidor no devuelve JSON', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: false, status: 503, json: async () => { throw new SyntaxError() },
  }))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toMatchObject({ status: 503, code: 'HTTP_ERROR' })
})

it('rechaza JSON inválido en respuestas exitosas', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: true, status: 200, json: async () => { throw new SyntaxError() },
  }))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toMatchObject({ code: 'INVALID_RESPONSE' })
})

it('traduce errores de red a ApiError', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toBeInstanceOf(ApiError)
  await expect(requestHealth('http://localhost:8000/api')).rejects.toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
})

it('conserva la cancelación de solicitudes', async () => {
  const error = new DOMException('Cancelado', 'AbortError')
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(error))
  await expect(requestHealth('http://localhost:8000/api')).rejects.toBe(error)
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

it('envía JSON con método y Access Token para guardar un cliente', async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ id: 2 }) })
  vi.stubGlobal('fetch', fetchMock)
  const body = { full_name: 'Ana Pérez', phone: '70012345', email: null }
  await requestJson('http://localhost:8001/api', '/customers', { token: 'access-token', method: 'POST', body })
  expect(fetchMock).toHaveBeenCalledWith('http://localhost:8001/api/customers', {
    signal: undefined, method: 'POST', body: JSON.stringify(body),
    headers: { Authorization: 'Bearer access-token', 'Content-Type': 'application/json' },
  })
})

it('conserva los errores asociados a campos para el formulario', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: false, status: 400,
    json: async () => ({ error: { code: 'VALIDATION_ERROR', message: 'Revisa los datos.', fields: { phone: 'Teléfono obligatorio.' } } }),
  }))
  await expect(requestJson('http://localhost:8001/api', '/customers')).rejects.toMatchObject({
    status: 400, fields: { phone: 'Teléfono obligatorio.' },
  })
})
