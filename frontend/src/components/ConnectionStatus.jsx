import { useEffect, useState } from 'react'

export default function ConnectionStatus({ name, description, client }) {
  const [status, setStatus] = useState('loading')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const timeout = setTimeout(() => controller.abort(), 8000)
    setStatus('loading')
    client.getHealth(controller.signal)
      .then(() => { if (active) setStatus('success') })
      .catch(() => { if (active) setStatus('error') })
      .finally(() => clearTimeout(timeout))
    return () => {
      active = false
      clearTimeout(timeout)
      controller.abort()
    }
  }, [client, attempt])

  return (
    <article className="connection-card" aria-label={name}>
      <h2>{name}</h2>
      <p>{description}</p>
      <p role="status" className={`status ${status}`}>
        {status === 'loading' && 'Comprobando conexión…'}
        {status === 'success' && 'Conexión exitosa · PostgreSQL disponible'}
        {status === 'error' && 'No se pudo conectar con el servicio.'}
      </p>
      {status === 'error' && (
        <button onClick={() => setAttempt(value => value + 1)}>Reintentar conexión</button>
      )}
    </article>
  )
}
