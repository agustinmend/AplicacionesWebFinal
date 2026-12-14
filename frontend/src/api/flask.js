import { requestHealth, requestJson } from './http'

export const flaskApi = {
  getHealth: (signal) => requestHealth(import.meta.env.VITE_FLASK_API_URL, signal),
  getMe: (token, signal) => requestJson(import.meta.env.VITE_FLASK_API_URL, '/auth/me', { token, signal }),
}
