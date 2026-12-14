import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ConnectionStatus from './ConnectionStatus'

afterEach(cleanup)

describe('Conexión con una API', () => {
  it('muestra la carga mientras espera', () => {
    const client = { getHealth: vi.fn(() => new Promise(() => {})) }
    render(<ConnectionStatus name="Flask" client={client} />)
    expect(screen.getByRole('status').textContent).toContain('Comprobando')
  })

  it('muestra éxito', async () => {
    const client = { getHealth: vi.fn().mockResolvedValue({ status: 'ok' }) }
    render(<ConnectionStatus name="Django" client={client} />)
    expect(await screen.findByText(/Conexión exitosa/)).toBeTruthy()
  })

  it('permite reintentar después de un error', async () => {
    const client = { getHealth: vi.fn().mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({ status: 'ok' }) }
    render(<ConnectionStatus name="Flask" client={client} />)
    const button = await screen.findByRole('button', { name: 'Reintentar conexión' })
    expect(screen.getByRole('status').textContent).toContain('No se pudo conectar')
    fireEvent.click(button)
    expect(await screen.findByText(/Conexión exitosa/)).toBeTruthy()
    expect(client.getHealth).toHaveBeenCalledTimes(2)
  })
})
