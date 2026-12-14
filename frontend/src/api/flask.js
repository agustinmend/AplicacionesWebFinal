import { requestHealth } from './http'

export const flaskApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_FLASK_API_URL, signal),
}
