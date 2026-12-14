export async function requestHealth(baseUrl, signal) {
  if (!baseUrl) throw new Error('URL de API no configurada.')
  const response = await fetch(`${baseUrl.replace(/\/$/, '')}/health`, { signal })
  if (!response.ok) throw new Error('El servicio no está disponible.')
  const data = await response.json()
  if (data.status !== 'ok' || data.database !== 'ok') {
    throw new Error('Respuesta de salud inválida.')
  }
  return data
}
