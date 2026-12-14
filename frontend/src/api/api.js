import { ApiError } from './ApiError'

export async function requestJson(baseUrl, path, { token, signal, method = 'GET', body } = {}) {
  if (!baseUrl) throw new ApiError('URL de API no configurada.', 0, 'CONFIGURATION_ERROR')
  const options = { signal }
  if (token) options.headers = { Authorization: `Bearer ${token}` }
  if (method !== 'GET') options.method = method
  if (body !== undefined) {
    options.headers = { ...options.headers, 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }
  let response
  try {
    response = await fetch(`${baseUrl.replace(/\/$/, '')}${path}`, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError('No se pudo conectar con el servicio.', 0, 'NETWORK_ERROR')
  }
  let data
  try {
    data = await response.json()
  } catch (error) {
    if (error.name === 'AbortError') throw error
    if (response.ok) throw new ApiError('Respuesta de API inválida.', response.status, 'INVALID_RESPONSE')
  }
  if (!response.ok) {
    throw new ApiError(
      data?.error?.message || 'El servicio no está disponible.',
      response.status,
      data?.error?.code || 'HTTP_ERROR',
      data?.error?.fields || {},
    )
  }
  return data
}

export async function requestHealth(baseUrl, signal) {
  const data = await requestJson(baseUrl, '/health', { signal })
  if (data?.status !== 'ok' || data?.database !== 'ok') {
    throw new ApiError('Respuesta de salud inválida.', 200, 'INVALID_RESPONSE')
  }
  return data
}
