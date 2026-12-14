export async function requestJson(baseUrl, path, { token, signal } = {}) {
  if (!baseUrl) throw new Error('URL de API no configurada.')
  const options = { signal }
  if (token) options.headers = { Authorization: `Bearer ${token}` }
  const response = await fetch(`${baseUrl.replace(/\/$/, '')}${path}`, options)
  if (!response.ok) throw new Error('El servicio no está disponible.')
  return response.json()
}

export async function requestHealth(baseUrl, signal) {
  const data = await requestJson(baseUrl, '/health', { signal })
  if (data.status !== 'ok' || data.database !== 'ok') {
    throw new Error('Respuesta de salud inválida.')
  }
  return data
}
